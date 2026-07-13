from __future__ import annotations

from pathlib import Path

import duckdb

from .config import FIGURES_DIR
from .helpers import fetch_rows


plt = None
FuncFormatter = None


def ensure_plotting_imports() -> None:
    global plt, FuncFormatter
    if plt is not None and FuncFormatter is not None:
        return
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as imported_plt
    from matplotlib.ticker import FuncFormatter as imported_func_formatter

    try:
        import japanize_matplotlib  # noqa: F401
    except ImportError:  # pragma: no cover - optional runtime enhancement
        pass

    matplotlib.rcParams["font.family"] = ["AR PL UMing TW MBE", "DejaVu Sans"]
    matplotlib.rcParams["axes.unicode_minus"] = False

    plt = imported_plt
    FuncFormatter = imported_func_formatter


def figure_size(width: float = 12, height: float = 6) -> tuple[float, float]:
    return width, height


def metric_formatter():
    ensure_plotting_imports()
    return FuncFormatter(
        lambda value, _pos: f"{value/1_000_000:.1f}M"
        if abs(value) >= 1_000_000
        else f"{value/1_000:.0f}K"
        if abs(value) >= 1_000
        else f"{value:.0f}"
    )


def plot_h2o_daily(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT visit_date, item_rows, total_sales_amount
        FROM h2o_daily_metrics
        ORDER BY visit_date
        """,
    )
    dates = [row["visit_date"] for row in rows]
    item_rows = [float(row["item_rows"]) for row in rows]
    sales = [float(row["total_sales_amount"]) for row in rows]
    fig, axes = plt.subplots(2, 1, figsize=figure_size(14, 8), sharex=True)
    axes[0].plot(dates, item_rows, color="#2b6cb0", linewidth=1.5)
    axes[0].set_title("H2O 日度商品明细行数")
    axes[0].yaxis.set_major_formatter(metric_formatter())
    axes[0].grid(alpha=0.2)
    axes[1].plot(dates, sales, color="#dd6b20", linewidth=1.5)
    axes[1].set_title("H2O 日度税抜销售额")
    axes[1].yaxis.set_major_formatter(metric_formatter())
    axes[1].grid(alpha=0.2)
    fig.tight_layout()
    path = FIGURES_DIR / "h2o_daily_metrics.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_h2o_hourly(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT visit_hour, item_rows
        FROM h2o_hourly_metrics
        ORDER BY visit_hour
        """,
    )
    hours = [int(row["visit_hour"]) for row in rows]
    values = [float(row["item_rows"]) for row in rows]
    fig, ax = plt.subplots(figsize=figure_size())
    ax.bar(hours, values, color="#3182ce")
    ax.set_title("H2O 时段分布（商品明细行数）")
    ax.set_xlabel("Hour")
    ax.set_ylabel("Item rows")
    ax.yaxis.set_major_formatter(metric_formatter())
    ax.grid(axis="y", alpha=0.2)
    path = FIGURES_DIR / "h2o_hourly_item_rows.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_h2o_top_stores(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT store_name, SUM(total_sales_amount) AS total_sales_amount
        FROM h2o_daily_store_metrics
        GROUP BY 1
        ORDER BY total_sales_amount DESC
        LIMIT 15
        """,
    )
    stores = [str(row["store_name"]) for row in rows][::-1]
    sales = [float(row["total_sales_amount"]) for row in rows][::-1]
    fig, ax = plt.subplots(figsize=figure_size(12, 8))
    ax.barh(stores, sales, color="#38a169")
    ax.set_title("H2O 销售额 Top 15 门店")
    ax.xaxis.set_major_formatter(metric_formatter())
    ax.grid(axis="x", alpha=0.2)
    path = FIGURES_DIR / "h2o_top_stores.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_h2o_top_departs(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT depart, SUM(total_sales_amount) AS total_sales_amount
        FROM h2o_category_metrics
        GROUP BY 1
        ORDER BY total_sales_amount DESC
        LIMIT 15
        """,
    )
    labels = [str(row["depart"]) for row in rows][::-1]
    sales = [float(row["total_sales_amount"]) for row in rows][::-1]
    fig, ax = plt.subplots(figsize=figure_size(12, 8))
    ax.barh(labels, sales, color="#805ad5")
    ax.set_title("H2O 销售额 Top 15 depart")
    ax.xaxis.set_major_formatter(metric_formatter())
    ax.grid(axis="x", alpha=0.2)
    path = FIGURES_DIR / "h2o_top_departs.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_h2o_member_age_gender(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT age_range, gender_label, SUM(member_count) AS member_count
        FROM h2o_member_profile
        GROUP BY 1, 2
        """,
    )
    age_order = ["10代", "20代", "30代", "40代", "50代", "60代", "70代", "80代", "その他", "不明"]
    gender_order = ["男性", "女性", "その他", "不明"]
    matrix = {age: {gender: 0.0 for gender in gender_order} for age in age_order}
    for row in rows:
        age = str(row["age_range"])
        gender = str(row["gender_label"])
        if age not in matrix:
            matrix[age] = {g: 0.0 for g in gender_order}
        if gender not in matrix[age]:
            matrix[age][gender] = 0.0
        matrix[age][gender] += float(row["member_count"])
    ages = [age for age in age_order if age in matrix]
    fig, ax = plt.subplots(figsize=figure_size())
    bottom = [0.0] * len(ages)
    colors = {"男性": "#3182ce", "女性": "#d53f8c", "その他": "#38a169", "不明": "#a0aec0"}
    for gender in gender_order:
        values = [matrix[age].get(gender, 0.0) for age in ages]
        ax.bar(ages, values, bottom=bottom, label=gender, color=colors[gender])
        bottom = [left + right for left, right in zip(bottom, values)]
    ax.set_title("H2O 会员年龄 × 性别结构")
    ax.yaxis.set_major_formatter(metric_formatter())
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    path = FIGURES_DIR / "h2o_member_age_gender.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_h2o_hyakkaten_daily(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT accounting_date, item_rows, total_sales_amount
        FROM h2o_hyakkaten_daily_metrics
        ORDER BY accounting_date
        """,
    )
    dates = [row["accounting_date"] for row in rows]
    item_rows = [float(row["item_rows"]) for row in rows]
    sales = [float(row["total_sales_amount"]) for row in rows]
    fig, axes = plt.subplots(2, 1, figsize=figure_size(14, 8), sharex=True)
    axes[0].plot(dates, item_rows, color="#805ad5", linewidth=1.5)
    axes[0].set_title("H2O 百货店日度明细行数")
    axes[0].yaxis.set_major_formatter(metric_formatter())
    axes[0].grid(alpha=0.2)
    axes[1].plot(dates, sales, color="#c05621", linewidth=1.5)
    axes[1].set_title("H2O 百货店日度计上额")
    axes[1].yaxis.set_major_formatter(metric_formatter())
    axes[1].grid(alpha=0.2)
    fig.tight_layout()
    path = FIGURES_DIR / "h2o_hyakkaten_daily_metrics.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_h2o_hyakkaten_top_categories(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT major_category, SUM(total_sales_amount) AS total_sales_amount
        FROM h2o_hyakkaten_category_metrics
        GROUP BY 1
        ORDER BY total_sales_amount DESC
        LIMIT 15
        """,
    )
    labels = [str(row["major_category"]) for row in rows][::-1]
    values = [float(row["total_sales_amount"]) for row in rows][::-1]
    fig, ax = plt.subplots(figsize=figure_size(12, 8))
    ax.barh(labels, values, color="#805ad5")
    ax.set_title("H2O 百货店计上额 Top 15 大分类")
    ax.xaxis.set_major_formatter(metric_formatter())
    ax.grid(axis="x", alpha=0.2)
    path = FIGURES_DIR / "h2o_hyakkaten_top_categories.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_nankai_monthly_channels(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT channel, month_id, metric_value
        FROM nankai_monthly_channel_metrics
        ORDER BY month_id, channel
        """,
    )
    month_ids = sorted({str(row["month_id"]) for row in rows})
    channels = ["IC_磁気", "Visaタッチ", "QR"]
    data = {channel: {month: 0.0 for month in month_ids} for channel in channels}
    for row in rows:
        data[str(row["channel"])][str(row["month_id"])] = float(row["metric_value"])
    fig, ax = plt.subplots(figsize=figure_size(14, 6))
    for channel, color in [("IC_磁気", "#2d3748"), ("Visaタッチ", "#3182ce"), ("QR", "#dd6b20")]:
        ax.plot(month_ids, [data[channel][month] for month in month_ids], label=channel, marker="o", linewidth=2, color=color)
    ax.set_title("NANKAI 月度量级（按原始记录粒度）")
    ax.yaxis.set_major_formatter(metric_formatter())
    ax.legend()
    ax.grid(alpha=0.2)
    plt.xticks(rotation=45)
    path = FIGURES_DIR / "nankai_monthly_channels.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_nankai_hourly(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT channel, event_hour, SUM(event_count) AS event_count
        FROM nankai_hourly_channel_metrics
        WHERE event_kind = '乗車'
        GROUP BY 1, 2
        ORDER BY channel, event_hour
        """,
    )
    hour_map: dict[str, dict[int, float]] = {}
    for row in rows:
        hour_map.setdefault(str(row["channel"]), {})[int(row["event_hour"])] = float(row["event_count"])
    fig, ax = plt.subplots(figsize=figure_size())
    for channel, color in [("IC_磁気", "#2d3748"), ("Visaタッチ", "#3182ce"), ("QR", "#dd6b20")]:
        hours = list(range(24))
        values = [hour_map.get(channel, {}).get(hour, 0.0) for hour in hours]
        ax.plot(hours, values, marker="o", linewidth=2, label=channel, color=color)
    ax.set_title("NANKAI 乘车侧小时分布")
    ax.set_xlabel("Hour")
    ax.yaxis.set_major_formatter(metric_formatter())
    ax.legend()
    ax.grid(alpha=0.2)
    path = FIGURES_DIR / "nankai_hourly_board_events.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_nankai_top_stations(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT station_name, SUM(event_count) AS total_events
        FROM nankai_station_channel_metrics
        GROUP BY 1
        ORDER BY total_events DESC
        LIMIT 15
        """,
    )
    labels = [str(row["station_name"]) for row in rows][::-1]
    values = [float(row["total_events"]) for row in rows][::-1]
    fig, ax = plt.subplots(figsize=figure_size(12, 8))
    ax.barh(labels, values, color="#4a5568")
    ax.set_title("NANKAI 总事件量 Top 15 站点")
    ax.xaxis.set_major_formatter(metric_formatter())
    ax.grid(axis="x", alpha=0.2)
    path = FIGURES_DIR / "nankai_top_stations.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_nankai_top_ods(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT board_station || ' → ' || alight_station AS od_pair, SUM(trip_count) AS total_trips
        FROM nankai_od_channel_metrics
        GROUP BY 1
        ORDER BY total_trips DESC
        LIMIT 15
        """,
    )
    labels = [str(row["od_pair"]) for row in rows][::-1]
    values = [float(row["total_trips"]) for row in rows][::-1]
    fig, ax = plt.subplots(figsize=figure_size(13, 8))
    ax.barh(labels, values, color="#2b6cb0")
    ax.set_title("NANKAI 总量 Top 15 OD")
    ax.xaxis.set_major_formatter(metric_formatter())
    ax.grid(axis="x", alpha=0.2)
    path = FIGURES_DIR / "nankai_top_od_pairs.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_cross_source_monthly_index(con: duckdb.DuckDBPyConnection) -> Path:
    ensure_plotting_imports()
    rows = fetch_rows(
        con,
        """
        SELECT
            month_id,
            AVG(h2o_sales_index) AS h2o_sales_index,
            AVG(h2o_hyakkaten_sales_index) AS h2o_hyakkaten_sales_index,
            AVG(nankai_ic_index) AS nankai_ic_index,
            AVG(nankai_visa_index) AS nankai_visa_index,
            AVG(nankai_qr_index) AS nankai_qr_index
        FROM cross_source_calendar_view
        GROUP BY 1
        ORDER BY 1
        """,
    )
    month_ids = [str(row["month_id"]) for row in rows]
    fig, ax = plt.subplots(figsize=figure_size(14, 6))
    for label, color in [
        ("h2o_sales_index", "#38a169"),
        ("h2o_hyakkaten_sales_index", "#805ad5"),
        ("nankai_ic_index", "#2d3748"),
        ("nankai_visa_index", "#3182ce"),
        ("nankai_qr_index", "#dd6b20"),
    ]:
        ax.plot(month_ids, [float(row[label]) for row in rows], marker="o", linewidth=2, label=label, color=color)
    ax.axhline(100, color="#a0aec0", linestyle="--", linewidth=1)
    ax.set_title("跨源月度指数（全期均值 = 100）")
    ax.legend()
    ax.grid(alpha=0.2)
    plt.xticks(rotation=45)
    path = FIGURES_DIR / "cross_source_monthly_index.png"
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)
    return path


def generate_figures(con: duckdb.DuckDBPyConnection) -> list[Path]:
    return [
        plot_h2o_daily(con),
        plot_h2o_hourly(con),
        plot_h2o_top_stores(con),
        plot_h2o_top_departs(con),
        plot_h2o_member_age_gender(con),
        plot_h2o_hyakkaten_daily(con),
        plot_h2o_hyakkaten_top_categories(con),
        plot_nankai_monthly_channels(con),
        plot_nankai_hourly(con),
        plot_nankai_top_stations(con),
        plot_nankai_top_ods(con),
        plot_cross_source_monthly_index(con),
    ]
