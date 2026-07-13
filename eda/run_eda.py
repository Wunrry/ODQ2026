from __future__ import annotations

import argparse
import os
import time
from pathlib import Path

import duckdb

if __package__ in (None, ""):
    import sys

    sys.path.append(str(Path(__file__).resolve().parents[1]))
    from eda.config import DB_PATH, TABLES_DIR, ensure_dirs
    from eda.dictionaries import export_dictionaries
    from eda.figures import generate_figures
    from eda.io_duckdb import build_tables, build_views, configure_connection, export_table
    from eda.reporting import generate_summary, write_manifest
else:
    from .config import DB_PATH, TABLES_DIR, ensure_dirs
    from .dictionaries import export_dictionaries
    from .figures import generate_figures
    from .io_duckdb import build_tables, build_views, configure_connection, export_table
    from .reporting import generate_summary, write_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run first-pass EDA for ODQ2026 datasets.")
    parser.add_argument("--threads", type=int, default=min(8, max(1, os.cpu_count() or 4)), help="DuckDB thread count.")
    parser.add_argument("--skip-figures", action="store_true", help="Skip PNG figure generation.")
    parser.add_argument("--include-heavy-tables", action="store_true", help="Also materialize heavy daily station / top-OD tables.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ensure_dirs()
    start = time.time()

    con = duckdb.connect(str(DB_PATH))
    configure_connection(con, args.threads)
    build_views(con)
    build_tables(con, include_heavy_tables=args.include_heavy_tables)

    export_names = [
        "dataset_inventory",
        "quality_flags",
        "h2o_daily_metrics",
        "h2o_daily_store_metrics",
        "h2o_hourly_metrics",
        "h2o_category_metrics",
        "h2o_member_profile",
        "h2o_hyakkaten_daily_metrics",
        "h2o_hyakkaten_store_metrics",
        "h2o_hyakkaten_category_metrics",
        "h2o_hyakkaten_member_profile",
        "h2o_cross_business_member_metrics",
        "h2o_hyakkaten_nankai_alignment_metrics",
        "nankai_monthly_channel_metrics",
        "nankai_daily_channel_metrics",
        "nankai_hourly_channel_metrics",
        "nankai_station_channel_metrics",
        "nankai_od_channel_metrics",
        "cross_source_calendar_view",
    ]
    if args.include_heavy_tables:
        export_names.extend(
            [
                "nankai_daily_station_channel_metrics",
                "nankai_daily_od_top_metrics",
            ]
        )

    table_paths: list[Path] = []
    for table_name in export_names:
        output_path = TABLES_DIR / f"{table_name}.csv"
        export_table(con, table_name, output_path)
        table_paths.append(output_path)

    dictionary_paths = export_dictionaries()
    figure_paths = [] if args.skip_figures else generate_figures(con)
    summary_path = generate_summary(con, figure_paths)
    runtime_seconds = time.time() - start
    manifest_path = write_manifest(table_paths + [summary_path], dictionary_paths, figure_paths, args.threads, runtime_seconds)

    print(f"EDA complete in {runtime_seconds:.1f}s")
    print(f"Summary: {summary_path}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
