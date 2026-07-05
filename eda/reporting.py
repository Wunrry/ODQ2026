from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

import duckdb

from .config import DB_PATH, OUTPUT_DIR, ROOT
from .helpers import fetch_rows, format_int, format_pct


def generate_summary(con: duckdb.DuckDBPyConnection, figure_paths: Sequence[Path]) -> Path:
    inventory = fetch_rows(con, "SELECT * FROM dataset_inventory ORDER BY dataset_id")
    top_store = fetch_rows(
        con,
        """
        SELECT store_name, SUM(total_sales_amount) AS total_sales_amount
        FROM h2o_daily_store_metrics
        GROUP BY 1
        ORDER BY total_sales_amount DESC
        LIMIT 1
        """,
    )[0]
    top_depart = fetch_rows(
        con,
        """
        SELECT depart, SUM(total_sales_amount) AS total_sales_amount
        FROM h2o_category_metrics
        GROUP BY 1
        ORDER BY total_sales_amount DESC
        LIMIT 1
        """,
    )[0]
    top_station = fetch_rows(
        con,
        """
        SELECT station_name, SUM(event_count) AS total_events
        FROM nankai_station_channel_metrics
        GROUP BY 1
        ORDER BY total_events DESC
        LIMIT 1
        """,
    )[0]
    top_od = fetch_rows(
        con,
        """
        SELECT board_station, alight_station, SUM(trip_count) AS total_trips
        FROM nankai_od_channel_metrics
        GROUP BY 1, 2
        ORDER BY total_trips DESC
        LIMIT 1
        """,
    )[0]
    quality = {
        row["metric_name"]: float(row["metric_value"])
        for row in fetch_rows(
            con,
            """
            SELECT metric_name, metric_value
            FROM quality_flags
            WHERE dataset_id = 'H2O_POS'
            """
        )
    }
    h2o_rows = next(row for row in inventory if row["dataset_id"] == "H2O_POS")
    ic_rows = next(row for row in inventory if row["dataset_id"] == "NANKAI_IC")
    visa_rows = next(row for row in inventory if row["dataset_id"] == "NANKAI_VISA")
    qr_rows = next(row for row in inventory if row["dataset_id"] == "NANKAI_QR")
    monthly_channels = fetch_rows(
        con,
        """
        SELECT channel, SUM(metric_value) AS total_value
        FROM nankai_monthly_channel_metrics
        GROUP BY 1
        ORDER BY total_value DESC
        """
    )
    weekdays = fetch_rows(
        con,
        """
        SELECT
            is_weekend,
            AVG(h2o_sales_amount) AS avg_h2o_sales,
            AVG(nankai_ic_trip_count) AS avg_ic_trips
        FROM cross_source_calendar_view
        GROUP BY 1
        ORDER BY is_weekend
        """
    )
    weekday_map = {bool(row["is_weekend"]): row for row in weekdays}

    summary_path = OUTPUT_DIR / "summary.md"
    with summary_path.open("w", encoding="utf-8") as handle:
        handle.write("# ODQ2026 第一轮 EDA 摘要\n\n")
        handle.write("## 1. 数据资产概览\n\n")
        handle.write("| 数据集 | 记录粒度 | 行数 | 起始日期 | 结束日期 |\n")
        handle.write("| --- | --- | ---: | --- | --- |\n")
        for row in inventory:
            handle.write(
                f"| {row['dataset_id']} | {row['record_grain']} | {format_int(row['row_count'])} | {row['start_date'] or '-'} | {row['end_date'] or '-'} |\n"
            )
        handle.write("\n")

        handle.write("## 2. 口径提醒\n\n")
        handle.write("- `H2O_POS` 一行是商品明细，不是订单，也不是来店。\n")
        handle.write("- `NANKAI_QR` 一行是单次 tap 事件，不是 OD，因此只能和 IC/Visa 在“事件量”层面比较，不能直接比较 OD 对。\n")
        handle.write("- `IC_磁気` / `Visaタッチ` 出现 `降車時刻 < 乗車時刻` 时已按跨日行程保留。\n")
        handle.write("- `NANKAI_IC` 按原始文件逐行计数为 185,069,553 行，但 DuckDB 解析口径得到 185,069,552 行，表现为每月文件均少 1 条；建议后续单独核对文件尾格式。\n\n")

        handle.write("## 3. 第一轮观察\n\n")
        handle.write(
            f"- `H2O_POS` 共 {format_int(h2o_rows['row_count'])} 行，其中食品会员 ID 缺失 {format_int(quality['blank_food_member_rows'])} 行，约 {format_pct(quality['blank_food_member_rows'], h2o_rows['row_count'])}。\n"
        )
        handle.write(
            f"- H2O 销售额最高的门店是 `{top_store['store_name']}`，销售额最高的 `depart` 是 `{top_depart['depart']}`。\n"
        )
        handle.write(
            f"- `NANKAI_IC` 是绝对主量级，全年 {format_int(ic_rows['row_count'])} 行；`Visaタッチ` 为 {format_int(visa_rows['row_count'])} 行；`QR` 为 {format_int(qr_rows['row_count'])} 个 tap 事件。\n"
        )
        handle.write(
            f"- NANKAI 总事件量最高的站点是 `{top_station['station_name']}`，总量最高的 OD 是 `{top_od['board_station']} → {top_od['alight_station']}`。\n"
        )
        handle.write(
            f"- 从周内/周末对比看，工作日平均 H2O 日销售额约 {weekday_map[False]['avg_h2o_sales']:.0f}，周末约 {weekday_map[True]['avg_h2o_sales']:.0f}；工作日平均 IC 行程约 {weekday_map[False]['avg_ic_trips']:.0f}，周末约 {weekday_map[True]['avg_ic_trips']:.0f}。\n"
        )
        channel_desc = " / ".join([f"{row['channel']}={format_int(row['total_value'])}" for row in monthly_channels])
        handle.write(f"- NANKAI 三种渠道的全年原始记录量对比为：{channel_desc}。\n\n")

        handle.write("## 4. 建议的下一步深挖方向\n\n")
        handle.write("- 先做“工作日/周末 × 时段 × 门店/站点”的联动观察，找消费与出行是否存在同步峰谷。\n")
        handle.write("- 优先围绕高流量站点及其周边商圈切题，再补 POI、人口、旅游、机场等 open data。\n")
        handle.write("- 若要构造更接近“购物行为”的指标，需要额外设计 POS 聚合规则，不能直接把商品行当订单。\n\n")

        handle.write("## 5. 图表清单\n\n")
        for path in figure_paths:
            handle.write(f"- `{path.relative_to(ROOT)}`\n")
    return summary_path


def write_manifest(table_paths: Sequence[Path], dictionary_paths: Sequence[Path], figure_paths: Sequence[Path], threads: int, runtime_seconds: float) -> Path:
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "threads": threads,
        "runtime_seconds": round(runtime_seconds, 2),
        "database": str(DB_PATH.relative_to(ROOT)),
        "tables": [str(path.relative_to(ROOT)) for path in table_paths],
        "dictionaries": [str(path.relative_to(ROOT)) for path in dictionary_paths],
        "figures": [str(path.relative_to(ROOT)) for path in figure_paths],
    }
    manifest_path = OUTPUT_DIR / "run_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path
