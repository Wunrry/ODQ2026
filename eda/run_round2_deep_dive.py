from __future__ import annotations

import argparse
import csv
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path

import duckdb

if __package__ in (None, ""):
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from eda.config import ROUND2_DB_PATH, ROUND2_DIR, ROUND2_FIGURES_DIR, ROUND2_TABLES_DIR, ROOT, ensure_dirs, ensure_round2_dirs
    import eda.figures as figure_utils
    from eda.helpers import fetch_rows, format_int, pearson_corr, write_dict_rows
    from eda.io_duckdb import build_views, configure_connection, export_table
else:
    from .config import ROUND2_DB_PATH, ROUND2_DIR, ROUND2_FIGURES_DIR, ROUND2_TABLES_DIR, ROOT, ensure_dirs, ensure_round2_dirs
    from . import figures as figure_utils
    from .helpers import fetch_rows, format_int, pearson_corr, write_dict_rows
    from .io_duckdb import build_views, configure_connection, export_table


@dataclass(frozen=True)
class AreaConfig:
    area_name: str
    h2o_store_name: str
    nankai_station_name: str


TARGET_AREAS: list[AreaConfig] = [
    AreaConfig(area_name="天下茶屋", h2o_store_name="Ｉ天下茶屋", nankai_station_name="天下茶屋"),
    AreaConfig(area_name="中百舌鳥", h2o_store_name="Ｑ中百舌鳥", nankai_station_name="中百舌鳥"),
    AreaConfig(area_name="和泉中央", h2o_store_name="Ｉ和泉中央", nankai_station_name="和泉中央"),
]

FIRST_ROUND_CROSS_SOURCE = ROOT / "eda" / "output" / "tables" / "cross_source_calendar_view.csv"


def sql_quote(value: str) -> str:
    return value.replace("'", "''")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run second-pass deep dive for ODQ2026.")
    parser.add_argument("--threads", type=int, default=min(4, max(1, os.cpu_count() or 4)), help="DuckDB thread count.")
    parser.add_argument("--skip-figures", action="store_true", help="Skip PNG figure generation.")
    return parser.parse_args()


def area_map_values_sql() -> str:
    return ", ".join(
        f"('{sql_quote(area.area_name)}', '{sql_quote(area.h2o_store_name)}', '{sql_quote(area.nankai_station_name)}')"
        for area in TARGET_AREAS
    )


def build_round2_tables(con: duckdb.DuckDBPyConnection) -> None:
    area_values = area_map_values_sql()

    con.execute(
        f"""
        CREATE OR REPLACE TABLE round2_h2o_area_event_hourly AS
        WITH area_map(area_name, h2o_store_name, nankai_station_name) AS (
            VALUES {area_values}
        )
        SELECT
            area_map.area_name,
            visit_date AS event_date,
            CAST(EXTRACT(ISODOW FROM visit_date) AS INTEGER) AS iso_weekday,
            CASE WHEN EXTRACT(ISODOW FROM visit_date) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
            visit_hour AS event_hour,
            COUNT(*) AS item_rows,
            SUM(COALESCE(quantity, 0)) AS total_quantity,
            SUM(COALESCE(amount_ex_tax, 0)) AS total_sales_amount,
            COUNT(*) FILTER (WHERE customer_id_foods IS NOT NULL) AS member_linked_item_rows
        FROM h2o_tr
        INNER JOIN area_map
            ON h2o_tr.store_name = area_map.h2o_store_name
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY area_name, event_date, event_hour
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE TABLE round2_nankai_area_event_hourly AS
        WITH area_map(area_name, h2o_store_name, nankai_station_name) AS (
            VALUES {area_values}
        ),
        aggregated AS (
            SELECT
                area_map.area_name,
                board_date AS event_date,
                board_hour AS event_hour,
                'IC_磁気' AS channel,
                '乗車' AS event_kind,
                COUNT(*) AS event_count
            FROM nankai_ic
            INNER JOIN area_map
                ON nankai_ic.board_station = area_map.nankai_station_name
            GROUP BY 1, 2, 3, 4, 5

            UNION ALL

            SELECT
                area_map.area_name,
                CAST(alight_date AS DATE) AS event_date,
                alight_hour AS event_hour,
                'IC_磁気' AS channel,
                '降車' AS event_kind,
                COUNT(*) AS event_count
            FROM nankai_ic
            INNER JOIN area_map
                ON nankai_ic.alight_station = area_map.nankai_station_name
            WHERE alight_date IS NOT NULL
            GROUP BY 1, 2, 3, 4, 5

            UNION ALL

            SELECT
                area_map.area_name,
                board_date AS event_date,
                board_hour AS event_hour,
                'Visaタッチ' AS channel,
                '乗車' AS event_kind,
                COUNT(*) AS event_count
            FROM nankai_visa
            INNER JOIN area_map
                ON nankai_visa.board_station = area_map.nankai_station_name
            GROUP BY 1, 2, 3, 4, 5

            UNION ALL

            SELECT
                area_map.area_name,
                CAST(alight_date AS DATE) AS event_date,
                alight_hour AS event_hour,
                'Visaタッチ' AS channel,
                '降車' AS event_kind,
                COUNT(*) AS event_count
            FROM nankai_visa
            INNER JOIN area_map
                ON nankai_visa.alight_station = area_map.nankai_station_name
            WHERE alight_date IS NOT NULL
            GROUP BY 1, 2, 3, 4, 5

            UNION ALL

            SELECT
                area_map.area_name,
                event_date,
                event_hour,
                'QR' AS channel,
                use_kind AS event_kind,
                COUNT(*) AS event_count
            FROM nankai_qr
            INNER JOIN area_map
                ON nankai_qr.station_name = area_map.nankai_station_name
            WHERE event_date IS NOT NULL
            GROUP BY 1, 2, 3, 4, 5
        )
        SELECT
            area_name,
            event_date,
            CAST(EXTRACT(ISODOW FROM event_date) AS INTEGER) AS iso_weekday,
            CASE WHEN EXTRACT(ISODOW FROM event_date) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
            event_hour,
            channel,
            event_kind,
            SUM(event_count) AS event_count
        FROM aggregated
        GROUP BY 1, 2, 3, 4, 5, 6, 7
        ORDER BY area_name, event_date, channel, event_kind, event_hour
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE TABLE area_daily_alignment AS
        WITH area_map(area_name, h2o_store_name, nankai_station_name) AS (
            VALUES {area_values}
        ),
        date_spine AS (
            SELECT
                area_map.area_name,
                CAST(day AS DATE) AS event_date,
                CAST(EXTRACT(ISODOW FROM CAST(day AS DATE)) AS INTEGER) AS iso_weekday,
                CASE WHEN EXTRACT(ISODOW FROM CAST(day AS DATE)) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend
            FROM area_map
            CROSS JOIN generate_series(DATE '2025-04-01', DATE '2026-03-31', INTERVAL 1 DAY) AS t(day)
        ),
        h2o_daily AS (
            SELECT
                area_name,
                event_date,
                SUM(item_rows) AS h2o_item_rows,
                SUM(total_quantity) AS h2o_total_quantity,
                SUM(total_sales_amount) AS h2o_sales_amount,
                SUM(member_linked_item_rows) AS member_linked_item_rows
            FROM round2_h2o_area_event_hourly
            GROUP BY 1, 2
        ),
        nankai_daily AS (
            SELECT
                area_name,
                event_date,
                SUM(event_count) FILTER (WHERE channel = 'IC_磁気' AND event_kind = '乗車') AS ic_board,
                SUM(event_count) FILTER (WHERE channel = 'IC_磁気' AND event_kind = '降車') AS ic_alight,
                SUM(event_count) FILTER (WHERE channel = 'Visaタッチ' AND event_kind = '乗車') AS visa_board,
                SUM(event_count) FILTER (WHERE channel = 'Visaタッチ' AND event_kind = '降車') AS visa_alight,
                SUM(event_count) FILTER (WHERE channel = 'QR' AND event_kind = '乗車') AS qr_board,
                SUM(event_count) FILTER (WHERE channel = 'QR' AND event_kind = '降車') AS qr_alight
            FROM round2_nankai_area_event_hourly
            GROUP BY 1, 2
        )
        SELECT
            date_spine.area_name,
            date_spine.event_date,
            STRFTIME(date_spine.event_date, '%Y-%m') AS month_id,
            date_spine.iso_weekday,
            date_spine.is_weekend,
            COALESCE(h2o_daily.h2o_item_rows, 0) AS h2o_item_rows,
            COALESCE(h2o_daily.h2o_total_quantity, 0) AS h2o_total_quantity,
            COALESCE(h2o_daily.h2o_sales_amount, 0) AS h2o_sales_amount,
            COALESCE(h2o_daily.member_linked_item_rows, 0) AS member_linked_item_rows,
            COALESCE(nankai_daily.ic_board, 0) AS ic_board,
            COALESCE(nankai_daily.ic_alight, 0) AS ic_alight,
            COALESCE(nankai_daily.visa_board, 0) AS visa_board,
            COALESCE(nankai_daily.visa_alight, 0) AS visa_alight,
            COALESCE(nankai_daily.qr_board, 0) AS qr_board,
            COALESCE(nankai_daily.qr_alight, 0) AS qr_alight
        FROM date_spine
        LEFT JOIN h2o_daily
            ON date_spine.area_name = h2o_daily.area_name
           AND date_spine.event_date = h2o_daily.event_date
        LEFT JOIN nankai_daily
            ON date_spine.area_name = nankai_daily.area_name
           AND date_spine.event_date = nankai_daily.event_date
        ORDER BY area_name, event_date
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE TABLE area_hourly_patterns AS
        WITH area_map(area_name, h2o_store_name, nankai_station_name) AS (
            VALUES {area_values}
        ),
        segment_spine AS (
            SELECT
                area_map.area_name,
                weekend_flag.is_weekend,
                hour_values.event_hour
            FROM area_map
            CROSS JOIN (VALUES (FALSE), (TRUE)) AS weekend_flag(is_weekend)
            CROSS JOIN generate_series(0, 23) AS hour_values(event_hour)
        ),
        day_counts AS (
            SELECT
                area_name,
                is_weekend,
                COUNT(*) AS day_count
            FROM area_daily_alignment
            GROUP BY 1, 2
        ),
        h2o_hourly AS (
            SELECT
                area_name,
                is_weekend,
                event_hour,
                SUM(item_rows) AS total_item_rows,
                SUM(total_sales_amount) AS total_sales_amount
            FROM round2_h2o_area_event_hourly
            WHERE event_hour IS NOT NULL
            GROUP BY 1, 2, 3
        ),
        nankai_hourly AS (
            SELECT
                area_name,
                is_weekend,
                event_hour,
                SUM(event_count) FILTER (WHERE channel = 'IC_磁気' AND event_kind = '乗車') AS ic_board,
                SUM(event_count) FILTER (WHERE channel = 'IC_磁気' AND event_kind = '降車') AS ic_alight,
                SUM(event_count) FILTER (WHERE channel = 'Visaタッチ' AND event_kind = '乗車') AS visa_board,
                SUM(event_count) FILTER (WHERE channel = 'Visaタッチ' AND event_kind = '降車') AS visa_alight,
                SUM(event_count) FILTER (WHERE channel = 'QR' AND event_kind = '乗車') AS qr_board,
                SUM(event_count) FILTER (WHERE channel = 'QR' AND event_kind = '降車') AS qr_alight
            FROM round2_nankai_area_event_hourly
            WHERE event_hour IS NOT NULL
            GROUP BY 1, 2, 3
        )
        SELECT
            segment_spine.area_name,
            segment_spine.is_weekend,
            segment_spine.event_hour AS hour,
            day_counts.day_count,
            COALESCE(h2o_hourly.total_sales_amount, 0) / day_counts.day_count AS avg_h2o_sales,
            COALESCE(h2o_hourly.total_item_rows, 0) / day_counts.day_count AS avg_h2o_item_rows,
            COALESCE(nankai_hourly.ic_board, 0) / day_counts.day_count AS avg_ic_board,
            COALESCE(nankai_hourly.ic_alight, 0) / day_counts.day_count AS avg_ic_alight,
            COALESCE(nankai_hourly.visa_board, 0) / day_counts.day_count AS avg_visa_board,
            COALESCE(nankai_hourly.visa_alight, 0) / day_counts.day_count AS avg_visa_alight,
            COALESCE(nankai_hourly.qr_board, 0) / day_counts.day_count AS avg_qr_board,
            COALESCE(nankai_hourly.qr_alight, 0) / day_counts.day_count AS avg_qr_alight,
            (COALESCE(nankai_hourly.ic_board, 0) + COALESCE(nankai_hourly.visa_board, 0) + COALESCE(nankai_hourly.qr_board, 0)) / day_counts.day_count AS avg_nankai_board_events,
            (COALESCE(nankai_hourly.ic_alight, 0) + COALESCE(nankai_hourly.visa_alight, 0) + COALESCE(nankai_hourly.qr_alight, 0)) / day_counts.day_count AS avg_nankai_alight_events
        FROM segment_spine
        INNER JOIN day_counts
            ON segment_spine.area_name = day_counts.area_name
           AND segment_spine.is_weekend = day_counts.is_weekend
        LEFT JOIN h2o_hourly
            ON segment_spine.area_name = h2o_hourly.area_name
           AND segment_spine.is_weekend = h2o_hourly.is_weekend
           AND segment_spine.event_hour = h2o_hourly.event_hour
        LEFT JOIN nankai_hourly
            ON segment_spine.area_name = nankai_hourly.area_name
           AND segment_spine.is_weekend = nankai_hourly.is_weekend
           AND segment_spine.event_hour = nankai_hourly.event_hour
        ORDER BY area_name, is_weekend, hour
        """
    )


def load_cross_source_rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    with FIRST_ROUND_CROSS_SOURCE.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            rows.append(
                {
                    "is_weekend": row["is_weekend"].lower() == "true",
                    "h2o_sales_amount": float(row["h2o_sales_amount"]),
                    "h2o_item_rows": float(row["h2o_item_rows"]),
                    "nankai_ic_trip_count": float(row["nankai_ic_trip_count"]),
                    "nankai_visa_trip_count": float(row["nankai_visa_trip_count"]),
                    "nankai_qr_event_count": float(row["nankai_qr_event_count"]),
                }
            )
    return rows


def build_overall_alignment_metrics() -> list[dict[str, object]]:
    rows = load_cross_source_rows()
    segments = {
        "all": rows,
        "weekday": [row for row in rows if not row["is_weekend"]],
        "weekend": [row for row in rows if row["is_weekend"]],
    }
    channel_map = {
        "IC_磁気": "nankai_ic_trip_count",
        "Visaタッチ": "nankai_visa_trip_count",
        "QR": "nankai_qr_event_count",
    }
    output: list[dict[str, object]] = []
    for segment_name, segment_rows in segments.items():
        for channel_name, key in channel_map.items():
            output.append(
                {
                    "segment": segment_name,
                    "channel": channel_name,
                    "corr_h2o_sales": round(
                        pearson_corr(
                            [float(row["h2o_sales_amount"]) for row in segment_rows],
                            [float(row[key]) for row in segment_rows],
                        ),
                        4,
                    ),
                    "corr_h2o_items": round(
                        pearson_corr(
                            [float(row["h2o_item_rows"]) for row in segment_rows],
                            [float(row[key]) for row in segment_rows],
                        ),
                        4,
                    ),
                    "avg_h2o_sales": round(sum(float(row["h2o_sales_amount"]) for row in segment_rows) / len(segment_rows), 2),
                    "avg_h2o_items": round(sum(float(row["h2o_item_rows"]) for row in segment_rows) / len(segment_rows), 2),
                    "avg_nankai_metric": round(sum(float(row[key]) for row in segment_rows) / len(segment_rows), 2),
                }
            )
    return output


def build_area_peak_windows(hourly_rows: list[dict[str, object]]) -> list[dict[str, object]]:
    by_area: dict[str, list[dict[str, object]]] = {}
    for row in hourly_rows:
        by_area.setdefault(str(row["area_name"]), []).append(row)

    output: list[dict[str, object]] = []
    for area_name, rows in by_area.items():
        weekday_rows = [row for row in rows if not bool(row["is_weekend"])]
        weekend_rows = [row for row in rows if bool(row["is_weekend"])]

        def pick_peak(items: list[dict[str, object]], value_key: str) -> tuple[int, float]:
            chosen = max(items, key=lambda row: (float(row[value_key]), -int(row["hour"])))
            return int(chosen["hour"]), float(chosen[value_key])

        h2o_weekday_hour, h2o_weekday_value = pick_peak(weekday_rows, "avg_h2o_sales")
        h2o_weekend_hour, h2o_weekend_value = pick_peak(weekend_rows, "avg_h2o_sales")
        nankai_weekday_hour, nankai_weekday_value = pick_peak(weekday_rows, "avg_nankai_board_events")
        nankai_weekend_hour, nankai_weekend_value = pick_peak(weekend_rows, "avg_nankai_board_events")

        output.append(
            {
                "area_name": area_name,
                "peak_h2o_weekday_hour": h2o_weekday_hour,
                "peak_h2o_weekday_sales": round(h2o_weekday_value, 2),
                "peak_h2o_weekend_hour": h2o_weekend_hour,
                "peak_h2o_weekend_sales": round(h2o_weekend_value, 2),
                "peak_nankai_weekday_hour": nankai_weekday_hour,
                "peak_nankai_weekday_board_events": round(nankai_weekday_value, 2),
                "peak_nankai_weekend_hour": nankai_weekend_hour,
                "peak_nankai_weekend_board_events": round(nankai_weekend_value, 2),
                "weekday_peak_hour_gap": abs(h2o_weekday_hour - nankai_weekday_hour),
                "weekend_peak_hour_gap": abs(h2o_weekend_hour - nankai_weekend_hour),
            }
        )
    return sorted(output, key=lambda row: row["area_name"])


def rank_map(rows: list[dict[str, object]], key: str, descending: bool = True) -> dict[str, int]:
    sorted_rows = sorted(rows, key=lambda row: float(row[key]), reverse=descending)
    return {str(row["area_name"]): index + 1 for index, row in enumerate(sorted_rows)}


def build_candidate_area_scorecard(daily_rows: list[dict[str, object]], hourly_rows: list[dict[str, object]], peak_rows: list[dict[str, object]]) -> list[dict[str, object]]:
    peak_by_area = {str(row["area_name"]): row for row in peak_rows}
    areas: dict[str, list[dict[str, object]]] = {}
    for row in daily_rows:
        areas.setdefault(str(row["area_name"]), []).append(row)

    output: list[dict[str, object]] = []
    for area in TARGET_AREAS:
        rows = sorted(areas[area.area_name], key=lambda row: row["event_date"])
        weekday_rows = [row for row in rows if not bool(row["is_weekend"])]
        weekend_rows = [row for row in rows if bool(row["is_weekend"])]

        def total_nankai(row: dict[str, object]) -> float:
            return float(row["ic_board"]) + float(row["ic_alight"]) + float(row["visa_board"]) + float(row["visa_alight"]) + float(row["qr_board"]) + float(row["qr_alight"])

        def total_channel(row: dict[str, object], prefix: str) -> float:
            return float(row[f"{prefix}_board"]) + float(row[f"{prefix}_alight"])

        avg_weekday_h2o = sum(float(row["h2o_sales_amount"]) for row in weekday_rows) / len(weekday_rows)
        avg_weekend_h2o = sum(float(row["h2o_sales_amount"]) for row in weekend_rows) / len(weekend_rows)
        avg_weekday_nankai = sum(total_nankai(row) for row in weekday_rows) / len(weekday_rows)
        avg_weekend_nankai = sum(total_nankai(row) for row in weekend_rows) / len(weekend_rows)

        peak = peak_by_area[area.area_name]
        output.append(
            {
                "area_name": area.area_name,
                "h2o_store_name": area.h2o_store_name,
                "nankai_station_name": area.nankai_station_name,
                "total_h2o_sales": round(sum(float(row["h2o_sales_amount"]) for row in rows), 2),
                "total_h2o_item_rows": int(round(sum(float(row["h2o_item_rows"]) for row in rows))),
                "total_nankai_events": int(round(sum(total_nankai(row) for row in rows))),
                "avg_weekday_h2o_sales": round(avg_weekday_h2o, 2),
                "avg_weekend_h2o_sales": round(avg_weekend_h2o, 2),
                "avg_weekday_nankai_events": round(avg_weekday_nankai, 2),
                "avg_weekend_nankai_events": round(avg_weekend_nankai, 2),
                "h2o_weekend_lift_pct": round((avg_weekend_h2o / avg_weekday_h2o - 1.0) * 100.0, 2),
                "nankai_weekend_lift_pct": round((avg_weekend_nankai / avg_weekday_nankai - 1.0) * 100.0, 2),
                "corr_all_total": round(pearson_corr([float(row["h2o_sales_amount"]) for row in rows], [total_nankai(row) for row in rows]), 4),
                "corr_weekday_total": round(pearson_corr([float(row["h2o_sales_amount"]) for row in weekday_rows], [total_nankai(row) for row in weekday_rows]), 4),
                "corr_weekend_total": round(pearson_corr([float(row["h2o_sales_amount"]) for row in weekend_rows], [total_nankai(row) for row in weekend_rows]), 4),
                "corr_all_ic": round(pearson_corr([float(row["h2o_sales_amount"]) for row in rows], [total_channel(row, "ic") for row in rows]), 4),
                "corr_all_visa": round(pearson_corr([float(row["h2o_sales_amount"]) for row in rows], [total_channel(row, "visa") for row in rows]), 4),
                "corr_all_qr": round(pearson_corr([float(row["h2o_sales_amount"]) for row in rows], [total_channel(row, "qr") for row in rows]), 4),
                "peak_h2o_weekday_hour": peak["peak_h2o_weekday_hour"],
                "peak_h2o_weekend_hour": peak["peak_h2o_weekend_hour"],
                "peak_nankai_weekday_hour": peak["peak_nankai_weekday_hour"],
                "peak_nankai_weekend_hour": peak["peak_nankai_weekend_hour"],
            }
        )

    sales_rank = rank_map(output, "total_h2o_sales")
    traffic_rank = rank_map(output, "total_nankai_events")
    corr_rank = rank_map(output, "corr_all_total")
    for row in output:
        area_name = str(row["area_name"])
        row["priority_rank_score"] = sales_rank[area_name] + traffic_rank[area_name] + corr_rank[area_name]

    output.sort(key=lambda row: (int(row["priority_rank_score"]), -float(row["corr_all_total"]), -float(row["total_h2o_sales"])))
    for index, row in enumerate(output, start=1):
        row["story_priority_rank"] = index
        row["story_priority"] = "High" if index == 1 else "Medium" if index == 2 else "Watch"
    return output


def plot_global_correlations(overall_rows: list[dict[str, object]]) -> Path:
    figure_utils.ensure_plotting_imports()
    segments = ["all", "weekday", "weekend"]
    channels = ["IC_磁気", "Visaタッチ", "QR"]
    value_map = {(str(row["segment"]), str(row["channel"])): float(row["corr_h2o_sales"]) for row in overall_rows}
    x_positions = list(range(len(channels)))
    width = 0.22
    fig, ax = figure_utils.plt.subplots(figsize=(12, 6))
    colors = {"all": "#4a5568", "weekday": "#3182ce", "weekend": "#dd6b20"}
    for index, segment in enumerate(segments):
        offset = (index - 1) * width
        ax.bar(
            [x + offset for x in x_positions],
            [value_map[(segment, channel)] for channel in channels],
            width=width,
            label=segment,
            color=colors[segment],
        )
    ax.axhline(0, color="#a0aec0", linewidth=1)
    ax.set_xticks(x_positions)
    ax.set_xticklabels(channels)
    ax.set_ylabel("Pearson corr with H2O sales")
    ax.set_title("全局层面：H2O 销售与 NANKAI 客流相关性")
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    path = ROUND2_FIGURES_DIR / "global_correlations.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    figure_utils.plt.close(fig)
    return path


def normalize_index(values: list[float]) -> list[float]:
    peak = max(values) if values else 0.0
    if peak == 0:
        return [0.0 for _ in values]
    return [100.0 * value / peak for value in values]


def plot_area_hourly_alignment(area_name: str, hourly_rows: list[dict[str, object]]) -> Path:
    figure_utils.ensure_plotting_imports()
    area_rows = [row for row in hourly_rows if str(row["area_name"]) == area_name]
    weekday_rows = sorted([row for row in area_rows if not bool(row["is_weekend"])], key=lambda row: int(row["hour"]))
    weekend_rows = sorted([row for row in area_rows if bool(row["is_weekend"])], key=lambda row: int(row["hour"]))

    def values(rows: list[dict[str, object]]) -> tuple[list[int], list[float], list[float]]:
        hours = [int(row["hour"]) for row in rows]
        h2o_sales = [float(row["avg_h2o_sales"]) for row in rows]
        nankai_total = [float(row["avg_nankai_board_events"]) + float(row["avg_nankai_alight_events"]) for row in rows]
        return hours, normalize_index(h2o_sales), normalize_index(nankai_total)

    weekday_hours, weekday_h2o, weekday_nankai = values(weekday_rows)
    weekend_hours, weekend_h2o, weekend_nankai = values(weekend_rows)

    fig, axes = figure_utils.plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    axes[0].plot(weekday_hours, weekday_h2o, label="H2O sales index", color="#38a169", linewidth=2)
    axes[0].plot(weekday_hours, weekday_nankai, label="NANKAI events index", color="#2b6cb0", linewidth=2)
    axes[0].set_title(f"{area_name} 工作日小时模式")
    axes[0].set_xlabel("Hour")
    axes[0].set_ylabel("Index (peak=100)")
    axes[0].grid(alpha=0.2)
    axes[1].plot(weekend_hours, weekend_h2o, label="H2O sales index", color="#38a169", linewidth=2)
    axes[1].plot(weekend_hours, weekend_nankai, label="NANKAI events index", color="#2b6cb0", linewidth=2)
    axes[1].set_title(f"{area_name} 周末小时模式")
    axes[1].set_xlabel("Hour")
    axes[1].grid(alpha=0.2)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2)
    fig.suptitle(f"{area_name}：零售消费与站点事件的小时联动")
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    path = ROUND2_FIGURES_DIR / f"{area_name}_hourly_alignment.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    figure_utils.plt.close(fig)
    return path


def plot_weekend_lift_comparison(scorecard_rows: list[dict[str, object]]) -> Path:
    figure_utils.ensure_plotting_imports()
    area_names = [str(row["area_name"]) for row in scorecard_rows]
    h2o_lift = [float(row["h2o_weekend_lift_pct"]) for row in scorecard_rows]
    nankai_lift = [float(row["nankai_weekend_lift_pct"]) for row in scorecard_rows]
    x_positions = list(range(len(area_names)))
    width = 0.35
    fig, ax = figure_utils.plt.subplots(figsize=(12, 6))
    ax.bar([x - width / 2 for x in x_positions], h2o_lift, width=width, label="H2O weekend lift %", color="#38a169")
    ax.bar([x + width / 2 for x in x_positions], nankai_lift, width=width, label="NANKAI weekend lift %", color="#2b6cb0")
    ax.axhline(0, color="#a0aec0", linewidth=1)
    ax.set_xticks(x_positions)
    ax.set_xticklabels(area_names)
    ax.set_ylabel("Weekend lift % vs weekday average")
    ax.set_title("区域比较：工作日 / 周末抬升幅度")
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    path = ROUND2_FIGURES_DIR / "area_weekend_lifts.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    figure_utils.plt.close(fig)
    return path


def plot_peak_hour_comparison(peak_rows: list[dict[str, object]]) -> Path:
    figure_utils.ensure_plotting_imports()
    area_names = [str(row["area_name"]) for row in peak_rows]
    x_positions = list(range(len(area_names)))
    fig, axes = figure_utils.plt.subplots(1, 2, figsize=(14, 5), sharey=True)

    axes[0].plot(x_positions, [int(row["peak_h2o_weekday_hour"]) for row in peak_rows], marker="o", label="H2O", color="#38a169")
    axes[0].plot(x_positions, [int(row["peak_nankai_weekday_hour"]) for row in peak_rows], marker="o", label="NANKAI", color="#2b6cb0")
    axes[0].set_title("工作日峰值小时")
    axes[0].set_xticks(x_positions)
    axes[0].set_xticklabels(area_names)
    axes[0].set_ylabel("Hour")
    axes[0].grid(alpha=0.2)

    axes[1].plot(x_positions, [int(row["peak_h2o_weekend_hour"]) for row in peak_rows], marker="o", label="H2O", color="#38a169")
    axes[1].plot(x_positions, [int(row["peak_nankai_weekend_hour"]) for row in peak_rows], marker="o", label="NANKAI", color="#2b6cb0")
    axes[1].set_title("周末峰值小时")
    axes[1].set_xticks(x_positions)
    axes[1].set_xticklabels(area_names)
    axes[1].grid(alpha=0.2)

    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2)
    fig.suptitle("区域比较：H2O 与 NANKAI 的峰值时段")
    fig.tight_layout(rect=[0, 0, 1, 0.92])
    path = ROUND2_FIGURES_DIR / "area_peak_hour_comparison.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    figure_utils.plt.close(fig)
    return path


def generate_round2_figures(overall_rows: list[dict[str, object]], hourly_rows: list[dict[str, object]], scorecard_rows: list[dict[str, object]], peak_rows: list[dict[str, object]]) -> list[Path]:
    figure_paths = [plot_global_correlations(overall_rows)]
    for area in TARGET_AREAS:
        figure_paths.append(plot_area_hourly_alignment(area.area_name, hourly_rows))
    figure_paths.append(plot_weekend_lift_comparison(scorecard_rows))
    figure_paths.append(plot_peak_hour_comparison(peak_rows))
    return figure_paths


def describe_area_pattern(scorecard_row: dict[str, object], peak_row: dict[str, object]) -> str:
    corr_all = float(scorecard_row["corr_all_total"])
    weekend_relation = "周末联动更强" if float(scorecard_row["corr_weekend_total"]) > float(scorecard_row["corr_weekday_total"]) else "工作日联动更强或相近"
    if float(scorecard_row["nankai_weekend_lift_pct"]) < -10 and int(peak_row["peak_nankai_weekday_hour"]) <= 9:
        traffic_shape = "交通侧更偏工作日通勤型"
    elif float(scorecard_row["nankai_weekend_lift_pct"]) > 5:
        traffic_shape = "交通侧更偏周末生活 / 休闲型"
    else:
        traffic_shape = "交通侧呈混合型"

    if float(scorecard_row["h2o_weekend_lift_pct"]) > 5:
        retail_shape = "零售侧周末抬升明显"
    elif float(scorecard_row["h2o_weekend_lift_pct"]) < -5:
        retail_shape = "零售侧工作日更强"
    else:
        retail_shape = "零售侧工作日与周末差异有限"

    if corr_all <= -0.1:
        linkage = "整体上更像客流与消费错峰或脱钩"
    elif corr_all >= 0.1:
        linkage = "整体上存在弱同步"
    else:
        linkage = "整体上同步性较弱"

    return f"{traffic_shape}；{retail_shape}；{weekend_relation}；{linkage}。"


def next_open_data_hint(area_name: str) -> str:
    hints = {
        "天下茶屋": "建议补站点周边商业 POI、换乘设施、住宅人口密度，判断高客流是否能更有效转化为商圈消费。",
        "中百舌鳥": "建议补大学 / 办公 / 换乘相关 POI 与通勤通学人口，判断其更偏通勤节点还是多功能生活节点。",
        "和泉中央": "建议补住宅区、家庭人口、郊区商业设施与停车相关数据，判断其是否更偏郊区家庭消费场景。",
    }
    return hints.get(area_name, "建议补站点周边 POI 与人口结构数据。")


def top_area_reason(scorecard_row: dict[str, object], peak_row: dict[str, object]) -> str:
    corr_all = float(scorecard_row["corr_all_total"])
    if corr_all <= -0.1:
        return "它同时具备最大的零售体量和交通体量，而且客流与消费存在明显错位，适合围绕“高流量未必转化为商圈消费”来讲问题。"
    if corr_all >= 0.1:
        return "它在量级和区域联动上都更有故事性，适合作为“局部同步”场景优先展开。"
    return "它在量级上最重要，同时同步性并不强，适合继续判断交通与消费之间是否存在结构性断层。"


def generate_round2_summary(overall_rows: list[dict[str, object]], scorecard_rows: list[dict[str, object]], peak_rows: list[dict[str, object]], figure_paths: list[Path]) -> Path:
    scorecard_by_area = {str(row["area_name"]): row for row in scorecard_rows}
    peak_by_area = {str(row["area_name"]): row for row in peak_rows}

    strongest_global = max(overall_rows, key=lambda row: float(row["corr_h2o_sales"]))
    weakest_global = min(overall_rows, key=lambda row: float(row["corr_h2o_sales"]))
    top_area = scorecard_rows[0]

    summary_path = ROUND2_DIR / "summary.md"
    with summary_path.open("w", encoding="utf-8") as handle:
        handle.write("# ODQ2026 第二轮深挖摘要\n\n")

        handle.write("## 1. 为什么全局不够\n\n")
        handle.write(
            f"- 第一轮已经提示“全局层面先看时间联动”，这轮复核后发现，全局层面的相关性整体偏弱；最强的是 `{strongest_global['segment']} × {strongest_global['channel']}`，`corr_h2o_sales={strongest_global['corr_h2o_sales']}`。\n"
        )
        handle.write(
            f"- 最弱的是 `{weakest_global['segment']} × {weakest_global['channel']}`，`corr_h2o_sales={weakest_global['corr_h2o_sales']}`，说明把全大阪南部的消费和客流直接压成单一总量，不足以支撑有力故事。\n"
        )
        handle.write("- 因此第二轮改为区域级联动：只看门店名与站名能够直接对应的场景，避免在全局平均里稀释局部信号。\n\n")

        handle.write("## 2. 哪些区域最值得继续讲故事\n\n")
        handle.write("| 区域 | H2O年销售额 | NANKAI年事件量 | 日度相关性 | H2O周末抬升 | NANKAI周末抬升 | 优先级 |\n")
        handle.write("| --- | ---: | ---: | ---: | ---: | ---: | --- |\n")
        for row in scorecard_rows:
            handle.write(
                f"| {row['area_name']} | {format_int(row['total_h2o_sales'])} | {format_int(row['total_nankai_events'])} | {row['corr_all_total']:.4f} | {row['h2o_weekend_lift_pct']:.2f}% | {row['nankai_weekend_lift_pct']:.2f}% | {row['story_priority']} |\n"
            )
        handle.write("\n")
        handle.write(
            f"- 当前最值得优先讲的是 `{top_area['area_name']}`：{top_area_reason(top_area, peak_by_area[str(top_area['area_name'])])}\n\n"
        )

        handle.write("## 3. 三个区域的联动特征\n\n")
        for area in TARGET_AREAS:
            scorecard_row = scorecard_by_area[area.area_name]
            peak_row = peak_by_area[area.area_name]
            handle.write(f"### {area.area_name}\n\n")
            handle.write(f"- **现象**：{describe_area_pattern(scorecard_row, peak_row)}\n")
            handle.write(
                f"- **数据证据**：年销售额 {format_int(scorecard_row['total_h2o_sales'])}，年站点事件量 {format_int(scorecard_row['total_nankai_events'])}，全期相关性 {scorecard_row['corr_all_total']:.4f}。\n"
            )
            handle.write(
                f"- **峰值窗口**：H2O 工作日峰值 {peak_row['peak_h2o_weekday_hour']} 时、周末峰值 {peak_row['peak_h2o_weekend_hour']} 时；NANKAI 工作日峰值 {peak_row['peak_nankai_weekday_hour']} 时、周末峰值 {peak_row['peak_nankai_weekend_hour']} 时。\n"
            )
            handle.write(f"- **可能解释**：{next_open_data_hint(area.area_name)}\n\n")

        handle.write("## 4. 下一轮应该补什么外部数据\n\n")
        for area in TARGET_AREAS:
            handle.write(f"- **{area.area_name}**：{next_open_data_hint(area.area_name)}\n")
        handle.write("\n")

        handle.write("## 5. 图表清单\n\n")
        for path in figure_paths:
            handle.write(f"- `{path.relative_to(ROOT)}`\n")
    return summary_path


def main() -> None:
    args = parse_args()
    ensure_dirs()
    ensure_round2_dirs()
    start = time.time()

    con = duckdb.connect(str(ROUND2_DB_PATH))
    configure_connection(con, args.threads)
    build_views(con)
    build_round2_tables(con)

    export_table(con, "area_daily_alignment", ROUND2_TABLES_DIR / "area_daily_alignment.csv")
    export_table(con, "area_hourly_patterns", ROUND2_TABLES_DIR / "area_hourly_patterns.csv")

    daily_rows = fetch_rows(con, "SELECT * FROM area_daily_alignment ORDER BY area_name, event_date")
    hourly_rows = fetch_rows(con, "SELECT * FROM area_hourly_patterns ORDER BY area_name, is_weekend, hour")
    peak_rows = build_area_peak_windows(hourly_rows)
    scorecard_rows = build_candidate_area_scorecard(daily_rows, hourly_rows, peak_rows)
    overall_rows = build_overall_alignment_metrics()

    write_dict_rows(ROUND2_TABLES_DIR / "overall_alignment_metrics.csv", overall_rows)
    write_dict_rows(ROUND2_TABLES_DIR / "candidate_area_scorecard.csv", scorecard_rows)
    write_dict_rows(ROUND2_TABLES_DIR / "area_peak_windows.csv", peak_rows)

    figure_paths = [] if args.skip_figures else generate_round2_figures(overall_rows, hourly_rows, scorecard_rows, peak_rows)
    summary_path = generate_round2_summary(overall_rows, scorecard_rows, peak_rows, figure_paths)

    runtime_seconds = time.time() - start
    print(f"Round-two deep dive complete in {runtime_seconds:.1f}s")
    print(f"Summary: {summary_path}")
    print(f"Tables: {ROUND2_TABLES_DIR}")
    if figure_paths:
        print(f"Figures: {ROUND2_FIGURES_DIR}")


if __name__ == "__main__":
    main()
