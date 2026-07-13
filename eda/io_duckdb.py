from __future__ import annotations

from pathlib import Path

import duckdb

from .config import (
    H2O_HYAKKATEN_MS_PATH,
    H2O_HYAKKATEN_TR_PATH,
    H2O_MS_PATH,
    H2O_TR_PATH,
    NANKAI_IC_GLOB,
    NANKAI_QR_GLOB,
    NANKAI_VISA_GLOB,
    OUTPUT_DIR,
)


def sql_quote(value: str) -> str:
    return value.replace("'", "''")


def configure_connection(con: duckdb.DuckDBPyConnection, threads: int) -> None:
    con.execute(f"PRAGMA threads={threads}")
    con.execute(f"PRAGMA temp_directory='{sql_quote(str(OUTPUT_DIR / 'duckdb_tmp'))}'")
    con.execute("PRAGMA enable_progress_bar=false")
    con.execute("PRAGMA preserve_insertion_order=false")
    con.execute("PRAGMA memory_limit='3GB'")


def build_views(con: duckdb.DuckDBPyConnection) -> None:
    h2o_tr_path = sql_quote(str(H2O_TR_PATH))
    h2o_ms_path = sql_quote(str(H2O_MS_PATH))
    h2o_hyakkaten_tr_path = sql_quote(str(H2O_HYAKKATEN_TR_PATH))
    h2o_hyakkaten_ms_path = sql_quote(str(H2O_HYAKKATEN_MS_PATH))
    nankai_ic_glob = sql_quote(str(NANKAI_IC_GLOB))
    nankai_visa_glob = sql_quote(str(NANKAI_VISA_GLOB))
    nankai_qr_glob = sql_quote(str(NANKAI_QR_GLOB))

    con.execute(
        f"""
        CREATE OR REPLACE VIEW h2o_tr AS
        SELECT
            NULLIF(TRIM(customer_id_foods), '') AS customer_id_foods,
            NULLIF(TRIM(customer_id_hyakkaten), '') AS customer_id_hyakkaten,
            CAST(raitenbi AS DATE) AS visit_date,
            TRY_CAST(NULLIF(TRIM(raitenjihunbyou), '') AS TIME) AS visit_time,
            CASE
                WHEN NULLIF(TRIM(raitenjihunbyou), '') IS NULL THEN NULL
                ELSE CAST(EXTRACT(HOUR FROM TRY_CAST(raitenjihunbyou AS TIME)) AS INTEGER)
            END AS visit_hour,
            NULLIF(TRIM(tenpomei), '') AS store_name,
            TRY_CAST(NULLIF(TRIM(kosuu), '') AS DOUBLE) AS quantity,
            TRY_CAST(NULLIF(TRIM(nebikizumizeinukikaiagekingaku), '') AS DOUBLE) AS amount_ex_tax,
            NULLIF(TRIM(depart), '') AS depart,
            NULLIF(TRIM(line), '') AS line,
            NULLIF(TRIM(class), '') AS class
        FROM read_csv(
            '{h2o_tr_path}',
            header = true,
            columns = {{
                'customer_id_foods': 'VARCHAR',
                'customer_id_hyakkaten': 'VARCHAR',
                'raitenbi': 'VARCHAR',
                'raitenjihunbyou': 'VARCHAR',
                'tenpomei': 'VARCHAR',
                'kosuu': 'VARCHAR',
                'nebikizumizeinukikaiagekingaku': 'VARCHAR',
                'depart': 'VARCHAR',
                'line': 'VARCHAR',
                'class': 'VARCHAR'
            }}
        )
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE VIEW h2o_ms AS
        SELECT
            NULLIF(TRIM(customer_id_foods), '') AS customer_id_foods,
            CASE
                WHEN NULLIF(TRIM(seibetsu), '') = '1' THEN '男性'
                WHEN NULLIF(TRIM(seibetsu), '') = '2' THEN '女性'
                WHEN NULLIF(TRIM(seibetsu), '') = '9' THEN 'その他'
                ELSE '不明'
            END AS gender_label,
            TRY_CAST(NULLIF(TRIM(seibetsu), '') AS INTEGER) AS gender_code,
            COALESCE(NULLIF(TRIM(age_range), ''), '不明') AS age_range,
            COALESCE(NULLIF(TRIM(address1), ''), '不明') AS prefecture,
            COALESCE(NULLIF(TRIM(address2), ''), '不明') AS city,
            COALESCE(NULLIF(TRIM(address3), ''), '不明') AS ward
        FROM read_csv(
            '{h2o_ms_path}',
            header = true,
            columns = {{
                'customer_id_foods': 'VARCHAR',
                'seibetsu': 'VARCHAR',
                'age_range': 'VARCHAR',
                'address1': 'VARCHAR',
                'address2': 'VARCHAR',
                'address3': 'VARCHAR'
            }}
        )
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE VIEW h2o_hyakkaten_tr AS
        SELECT
            NULLIF(TRIM(customer_id_hyakkaten), '') AS customer_id_hyakkaten,
            NULLIF(TRIM(customer_id_foods), '') AS customer_id_foods,
            CAST(TRY_STRPTIME(NULLIF(TRIM(keijouymd), ''), '%Y%m%d') AS DATE) AS accounting_date,
            NULLIF(TRIM(tenponmkj), '') AS store_name,
            TRY_CAST(NULLIF(TRIM(uriageshuukeikeijousuu), '') AS DOUBLE) AS quantity,
            TRY_CAST(NULLIF(TRIM(keijougaku), '') AS DOUBLE) AS accounting_amount,
            COALESCE(NULLIF(TRIM(mddaibunnm), ''), '不明') AS major_category,
            COALESCE(NULLIF(TRIM(mdchuubunnm), ''), '不明') AS middle_category
        FROM read_csv(
            '{h2o_hyakkaten_tr_path}',
            header = true,
            columns = {{
                'customer_id_foods': 'VARCHAR',
                'customer_id_hyakkaten': 'VARCHAR',
                'keijouymd': 'VARCHAR',
                'tenponmkj': 'VARCHAR',
                'keijougaku': 'VARCHAR',
                'uriageshuukeikeijousuu': 'VARCHAR',
                'mddaibunnm': 'VARCHAR',
                'mdchuubunnm': 'VARCHAR'
            }}
        )
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE VIEW h2o_hyakkaten_ms AS
        SELECT
            NULLIF(TRIM(customer_id_hyakkaten), '') AS customer_id_hyakkaten,
            CASE
                WHEN NULLIF(TRIM(seibetsu), '') = '1' THEN '男性'
                WHEN NULLIF(TRIM(seibetsu), '') = '2' THEN '女性'
                WHEN NULLIF(TRIM(seibetsu), '') = '9' THEN 'その他'
                ELSE '不明'
            END AS gender_label,
            TRY_CAST(NULLIF(TRIM(seibetsu), '') AS INTEGER) AS gender_code,
            COALESCE(NULLIF(TRIM(age_range), ''), '不明') AS age_range,
            COALESCE(NULLIF(TRIM(address1), ''), '不明') AS prefecture,
            COALESCE(NULLIF(TRIM(address2), ''), '不明') AS city,
            COALESCE(NULLIF(TRIM(address3), ''), '不明') AS ward
        FROM read_csv(
            '{h2o_hyakkaten_ms_path}',
            header = true,
            columns = {{
                'customer_id_hyakkaten': 'VARCHAR',
                'seibetsu': 'VARCHAR',
                'age_range': 'VARCHAR',
                'address1': 'VARCHAR',
                'address2': 'VARCHAR',
                'address3': 'VARCHAR'
            }}
        )
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE VIEW nankai_ic AS
        WITH parsed AS (
            SELECT
                NULLIF(TRIM("乗車駅"), '') AS board_station,
                NULLIF(TRIM("降車駅"), '') AS alight_station,
                CAST(TRY_STRPTIME("乗車日", '%Y%m%d') AS DATE) AS board_date,
                CAST(TRY_STRPTIME("乗車時刻", '%H:%M') AS TIME) AS board_time,
                CAST(TRY_STRPTIME("降車時刻", '%H:%M') AS TIME) AS alight_time,
                NULLIF(TRIM("乗車日"), '') AS board_date_raw,
                NULLIF(TRIM("乗車時刻"), '') AS board_time_raw,
                NULLIF(TRIM("降車時刻"), '') AS alight_time_raw
            FROM read_csv(
                '{nankai_ic_glob}',
                header = true,
                columns = {{
                    '乗車駅': 'VARCHAR',
                    '降車駅': 'VARCHAR',
                    '乗車日': 'VARCHAR',
                    '乗車時刻': 'VARCHAR',
                    '降車時刻': 'VARCHAR'
                }}
            )
        )
        SELECT
            board_station,
            alight_station,
            board_date,
            board_time,
            alight_time,
            board_date_raw,
            board_time_raw,
            alight_time_raw,
            CAST(EXTRACT(HOUR FROM board_time) AS INTEGER) AS board_hour,
            CAST(EXTRACT(HOUR FROM alight_time) AS INTEGER) AS alight_hour,
            CASE
                WHEN board_date IS NULL THEN NULL
                WHEN board_time IS NULL OR alight_time IS NULL THEN board_date
                WHEN alight_time < board_time THEN board_date + INTERVAL 1 DAY
                ELSE board_date
            END AS alight_date,
            CASE
                WHEN board_time IS NULL OR alight_time IS NULL THEN FALSE
                ELSE alight_time < board_time
            END AS is_overnight
        FROM parsed
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE VIEW nankai_visa AS
        WITH parsed AS (
            SELECT
                NULLIF(TRIM("乗車駅"), '') AS board_station,
                NULLIF(TRIM("降車駅"), '') AS alight_station,
                TRY_CAST("乗車日" AS DATE) AS board_date,
                TRY_CAST("乗車時刻" AS TIME) AS board_time,
                TRY_CAST("降車時刻" AS TIME) AS alight_time,
                NULLIF(TRIM("乗車日"), '') AS board_date_raw,
                NULLIF(TRIM("乗車時刻"), '') AS board_time_raw,
                NULLIF(TRIM("降車時刻"), '') AS alight_time_raw
            FROM read_csv(
                '{nankai_visa_glob}',
                header = true,
                columns = {{
                    '乗車駅': 'VARCHAR',
                    '降車駅': 'VARCHAR',
                    '乗車日': 'VARCHAR',
                    '乗車時刻': 'VARCHAR',
                    '降車時刻': 'VARCHAR'
                }}
            )
        )
        SELECT
            board_station,
            alight_station,
            board_date,
            board_time,
            alight_time,
            board_date_raw,
            board_time_raw,
            alight_time_raw,
            CAST(EXTRACT(HOUR FROM board_time) AS INTEGER) AS board_hour,
            CAST(EXTRACT(HOUR FROM alight_time) AS INTEGER) AS alight_hour,
            CASE
                WHEN board_date IS NULL THEN NULL
                WHEN board_time IS NULL OR alight_time IS NULL THEN board_date
                WHEN alight_time < board_time THEN board_date + INTERVAL 1 DAY
                ELSE board_date
            END AS alight_date,
            CASE
                WHEN board_time IS NULL OR alight_time IS NULL THEN FALSE
                ELSE alight_time < board_time
            END AS is_overnight
        FROM parsed
        """
    )

    con.execute(
        f"""
        CREATE OR REPLACE VIEW nankai_qr AS
        SELECT
            COALESCE(NULLIF(TRIM(use_kind), ''), '不明') AS use_kind,
            TRY_CAST(use_datetime AS TIMESTAMP) AS use_timestamp,
            CAST(TRY_CAST(use_datetime AS TIMESTAMP) AS DATE) AS event_date,
            CAST(EXTRACT(HOUR FROM TRY_CAST(use_datetime AS TIMESTAMP)) AS INTEGER) AS event_hour,
            COALESCE(NULLIF(TRIM(station_name), ''), '不明') AS station_name,
            NULLIF(TRIM(use_datetime), '') AS use_datetime_raw
        FROM read_csv(
            '{nankai_qr_glob}',
            header = true,
            columns = {{
                'use_kind': 'VARCHAR',
                'use_datetime': 'VARCHAR',
                'station_name': 'VARCHAR'
            }}
        )
        """
    )

    con.execute(
        """
        CREATE OR REPLACE VIEW nankai_trip_unified AS
        SELECT
            'IC_磁気' AS channel,
            board_station,
            alight_station,
            board_date,
            alight_date,
            board_time,
            alight_time,
            board_hour,
            alight_hour,
            is_overnight
        FROM nankai_ic
        UNION ALL
        SELECT
            'Visaタッチ' AS channel,
            board_station,
            alight_station,
            board_date,
            alight_date,
            board_time,
            alight_time,
            board_hour,
            alight_hour,
            is_overnight
        FROM nankai_visa
        """
    )

    con.execute(
        """
        CREATE OR REPLACE VIEW nankai_station_events AS
        SELECT
            channel,
            '乗車' AS event_kind,
            board_date AS event_date,
            board_hour AS event_hour,
            board_station AS station_name
        FROM nankai_trip_unified
        UNION ALL
        SELECT
            channel,
            '降車' AS event_kind,
            CAST(alight_date AS DATE) AS event_date,
            alight_hour AS event_hour,
            alight_station AS station_name
        FROM nankai_trip_unified
        UNION ALL
        SELECT
            'QR' AS channel,
            use_kind AS event_kind,
            event_date,
            event_hour,
            station_name
        FROM nankai_qr
        """
    )


def build_tables(con: duckdb.DuckDBPyConnection, include_heavy_tables: bool) -> None:
    con.execute(
        """
        CREATE OR REPLACE TABLE dataset_inventory AS
        SELECT
            'H2O_POS' AS dataset_id,
            '商品明細行' AS record_grain,
            COUNT(*) AS row_count,
            MIN(visit_date) AS start_date,
            MAX(visit_date) AS end_date,
            1 AS source_files,
            '1行=商品明細。来店単位ではない。' AS note
        FROM h2o_tr
        UNION ALL
        SELECT
            'H2O_FoodMS',
            '会員マスタ',
            COUNT(*),
            NULL,
            NULL,
            1,
            '1行=1会員。期間属性は持たない。'
        FROM h2o_ms
        UNION ALL
        SELECT
            'H2O_HyakkatenTR',
            '百貨店購買明細行',
            COUNT(*),
            MIN(accounting_date),
            MAX(accounting_date),
            1,
            '1行=百貨店購買明細。食品スーパー明細とは金額・日付口径が異なる。'
        FROM h2o_hyakkaten_tr
        UNION ALL
        SELECT
            'H2O_HyakkatenMS',
            '百貨店会員マスタ',
            COUNT(*),
            NULL,
            NULL,
            1,
            '1行=1百貨店会員。期間属性は持たない。'
        FROM h2o_hyakkaten_ms
        UNION ALL
        SELECT
            'NANKAI_IC',
            'OD行程',
            COUNT(*),
            MIN(board_date),
            MAX(board_date),
            12,
            '1行=1回の乗車OD。降車が翌日になる行がある。'
        FROM nankai_ic
        UNION ALL
        SELECT
            'NANKAI_VISA',
            'OD行程',
            COUNT(*),
            MIN(board_date),
            MAX(board_date),
            12,
            '1行=1回の乗車OD。降車が翌日になる行がある。'
        FROM nankai_visa
        UNION ALL
        SELECT
            'NANKAI_QR',
            'tapイベント',
            COUNT(*),
            MIN(event_date),
            MAX(event_date),
            12,
            '1行=単独tap。ODではない。'
        FROM nankai_qr
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE quality_flags AS
        WITH h2o_pos_stats AS (
            SELECT
                COUNT(*) FILTER (WHERE customer_id_foods IS NULL) AS blank_food_member_rows,
                COUNT(*) FILTER (WHERE customer_id_hyakkaten IS NULL) AS blank_hyakkaten_member_rows,
                COUNT(*) FILTER (WHERE visit_time IS NULL) AS missing_visit_time_rows,
                APPROX_COUNT_DISTINCT(store_name) AS approx_distinct_stores,
                APPROX_COUNT_DISTINCT(depart) AS approx_distinct_departs,
                APPROX_COUNT_DISTINCT(line) AS approx_distinct_lines,
                APPROX_COUNT_DISTINCT(class) AS approx_distinct_classes
            FROM h2o_tr
        ),
        h2o_active AS (
            SELECT customer_id_foods
            FROM h2o_tr
            WHERE customer_id_foods IS NOT NULL
            GROUP BY 1
        ),
        h2o_ms_stats AS (
            SELECT
                COUNT(*) FILTER (WHERE gender_code IS NULL) AS missing_gender_rows,
                COUNT(*) FILTER (WHERE age_range = '不明') AS missing_age_rows,
                APPROX_COUNT_DISTINCT(city) AS distinct_cities,
                APPROX_COUNT_DISTINCT(ward) AS distinct_wards,
                COUNT(*) FILTER (WHERE active.customer_id_foods IS NOT NULL) AS active_members
            FROM h2o_ms ms
            LEFT JOIN h2o_active active USING (customer_id_foods)
        ),
        hyakkaten_active AS (
            SELECT customer_id_hyakkaten
            FROM h2o_hyakkaten_tr
            WHERE customer_id_hyakkaten IS NOT NULL
            GROUP BY 1
        ),
        hyakkaten_tr_stats AS (
            SELECT
                COUNT(*) FILTER (WHERE customer_id_hyakkaten IS NULL) AS blank_hyakkaten_member_rows,
                COUNT(*) FILTER (WHERE customer_id_foods IS NULL) AS blank_food_member_rows,
                COUNT(*) FILTER (WHERE accounting_date IS NULL) AS invalid_accounting_date_rows,
                APPROX_COUNT_DISTINCT(store_name) AS approx_distinct_stores,
                APPROX_COUNT_DISTINCT(major_category) AS approx_distinct_major_categories,
                APPROX_COUNT_DISTINCT(middle_category) AS approx_distinct_middle_categories
            FROM h2o_hyakkaten_tr
        ),
        hyakkaten_ms_stats AS (
            SELECT
                COUNT(*) FILTER (WHERE gender_code IS NULL) AS missing_gender_rows,
                COUNT(*) FILTER (WHERE age_range = '不明') AS missing_age_rows,
                APPROX_COUNT_DISTINCT(city) AS distinct_cities,
                APPROX_COUNT_DISTINCT(ward) AS distinct_wards,
                COUNT(*) FILTER (WHERE active.customer_id_hyakkaten IS NOT NULL) AS active_members
            FROM h2o_hyakkaten_ms ms
            LEFT JOIN hyakkaten_active active USING (customer_id_hyakkaten)
        ),
        nankai_ic_stats AS (
            SELECT
                COUNT(*) FILTER (WHERE is_overnight) AS overnight_trips,
                COUNT(*) FILTER (WHERE board_date IS NULL) AS invalid_board_date_rows,
                COUNT(*) FILTER (WHERE board_time IS NULL) AS invalid_board_time_rows,
                COUNT(*) FILTER (WHERE alight_time IS NULL) AS invalid_alight_time_rows,
                APPROX_COUNT_DISTINCT(board_station) AS distinct_board_stations,
                APPROX_COUNT_DISTINCT(alight_station) AS distinct_alight_stations
            FROM nankai_ic
        ),
        nankai_visa_stats AS (
            SELECT
                COUNT(*) FILTER (WHERE is_overnight) AS overnight_trips,
                COUNT(*) FILTER (WHERE board_date IS NULL) AS invalid_board_date_rows,
                COUNT(*) FILTER (WHERE board_time IS NULL) AS invalid_board_time_rows,
                COUNT(*) FILTER (WHERE alight_time IS NULL) AS invalid_alight_time_rows,
                APPROX_COUNT_DISTINCT(board_station) AS distinct_board_stations,
                APPROX_COUNT_DISTINCT(alight_station) AS distinct_alight_stations
            FROM nankai_visa
        ),
        nankai_qr_stats AS (
            SELECT
                COUNT(*) FILTER (WHERE use_kind = '乗車') AS board_events,
                COUNT(*) FILTER (WHERE use_kind = '降車') AS alight_events,
                COUNT(*) FILTER (WHERE use_timestamp IS NULL) AS invalid_use_datetime_rows,
                APPROX_COUNT_DISTINCT(station_name) AS distinct_stations
            FROM nankai_qr
        )
        SELECT * FROM (
            SELECT 'H2O_POS' AS dataset_id, 'blank_food_member_rows' AS metric_name, blank_food_member_rows AS metric_value, 'rows' AS metric_unit, '食品会員ID欠損行数' AS note FROM h2o_pos_stats
            UNION ALL
            SELECT 'H2O_POS', 'blank_hyakkaten_member_rows', blank_hyakkaten_member_rows, 'rows', '百貨店会員ID欠損行数' FROM h2o_pos_stats
            UNION ALL
            SELECT 'H2O_POS', 'missing_visit_time_rows', missing_visit_time_rows, 'rows', '来店時刻欠損行数' FROM h2o_pos_stats
            UNION ALL
            SELECT 'H2O_POS', 'approx_distinct_stores', approx_distinct_stores, 'count', '店舗数の近似値' FROM h2o_pos_stats
            UNION ALL
            SELECT 'H2O_POS', 'approx_distinct_departs', approx_distinct_departs, 'count', 'depart数の近似値' FROM h2o_pos_stats
            UNION ALL
            SELECT 'H2O_POS', 'approx_distinct_lines', approx_distinct_lines, 'count', 'line数の近似値' FROM h2o_pos_stats
            UNION ALL
            SELECT 'H2O_POS', 'approx_distinct_classes', approx_distinct_classes, 'count', 'class数の近似值' FROM h2o_pos_stats
            UNION ALL
            SELECT 'H2O_FoodMS', 'missing_gender_rows', missing_gender_rows, 'rows', '性别缺失行数' FROM h2o_ms_stats
            UNION ALL
            SELECT 'H2O_FoodMS', 'missing_age_rows', missing_age_rows, 'rows', '年龄段缺失行数' FROM h2o_ms_stats
            UNION ALL
            SELECT 'H2O_FoodMS', 'distinct_cities', distinct_cities, 'count', '城市数近似值' FROM h2o_ms_stats
            UNION ALL
            SELECT 'H2O_FoodMS', 'distinct_wards', distinct_wards, 'count', '区级数近似值' FROM h2o_ms_stats
            UNION ALL
            SELECT 'H2O_FoodMS', 'active_members', active_members, 'members', '在POS里出现过的会员数' FROM h2o_ms_stats
            UNION ALL
            SELECT 'H2O_HyakkatenTR', 'blank_hyakkaten_member_rows', blank_hyakkaten_member_rows, 'rows', '百貨店会員ID欠損行数' FROM hyakkaten_tr_stats
            UNION ALL
            SELECT 'H2O_HyakkatenTR', 'blank_food_member_rows', blank_food_member_rows, 'rows', '食品会員ID欠損行数' FROM hyakkaten_tr_stats
            UNION ALL
            SELECT 'H2O_HyakkatenTR', 'invalid_accounting_date_rows', invalid_accounting_date_rows, 'rows', '計上日解析失敗行数' FROM hyakkaten_tr_stats
            UNION ALL
            SELECT 'H2O_HyakkatenTR', 'approx_distinct_stores', approx_distinct_stores, 'count', '百貨店店舗数の近似値' FROM hyakkaten_tr_stats
            UNION ALL
            SELECT 'H2O_HyakkatenTR', 'approx_distinct_major_categories', approx_distinct_major_categories, 'count', '大分類数の近似値' FROM hyakkaten_tr_stats
            UNION ALL
            SELECT 'H2O_HyakkatenTR', 'approx_distinct_middle_categories', approx_distinct_middle_categories, 'count', '中分類数の近似値' FROM hyakkaten_tr_stats
            UNION ALL
            SELECT 'H2O_HyakkatenMS', 'missing_gender_rows', missing_gender_rows, 'rows', '性別欠損行数' FROM hyakkaten_ms_stats
            UNION ALL
            SELECT 'H2O_HyakkatenMS', 'missing_age_rows', missing_age_rows, 'rows', '年代欠損行数' FROM hyakkaten_ms_stats
            UNION ALL
            SELECT 'H2O_HyakkatenMS', 'distinct_cities', distinct_cities, 'count', '市数の近似値' FROM hyakkaten_ms_stats
            UNION ALL
            SELECT 'H2O_HyakkatenMS', 'distinct_wards', distinct_wards, 'count', '区数の近似値' FROM hyakkaten_ms_stats
            UNION ALL
            SELECT 'H2O_HyakkatenMS', 'active_members', active_members, 'members', '百貨店TRに出現した会員数' FROM hyakkaten_ms_stats
            UNION ALL
            SELECT 'NANKAI_IC', 'overnight_trips', overnight_trips, 'rows', '跨日OD行数' FROM nankai_ic_stats
            UNION ALL
            SELECT 'NANKAI_IC', 'invalid_board_date_rows', invalid_board_date_rows, 'rows', '乘车日解析失败行数' FROM nankai_ic_stats
            UNION ALL
            SELECT 'NANKAI_IC', 'invalid_board_time_rows', invalid_board_time_rows, 'rows', '乘车时刻解析失败行数' FROM nankai_ic_stats
            UNION ALL
            SELECT 'NANKAI_IC', 'invalid_alight_time_rows', invalid_alight_time_rows, 'rows', '降车时刻解析失败行数' FROM nankai_ic_stats
            UNION ALL
            SELECT 'NANKAI_IC', 'distinct_board_stations', distinct_board_stations, 'count', '乘车站数近似值' FROM nankai_ic_stats
            UNION ALL
            SELECT 'NANKAI_IC', 'distinct_alight_stations', distinct_alight_stations, 'count', '降车站数近似值' FROM nankai_ic_stats
            UNION ALL
            SELECT 'NANKAI_VISA', 'overnight_trips', overnight_trips, 'rows', '跨日OD行数' FROM nankai_visa_stats
            UNION ALL
            SELECT 'NANKAI_VISA', 'invalid_board_date_rows', invalid_board_date_rows, 'rows', '乘车日解析失败行数' FROM nankai_visa_stats
            UNION ALL
            SELECT 'NANKAI_VISA', 'invalid_board_time_rows', invalid_board_time_rows, 'rows', '乘车时刻解析失败行数' FROM nankai_visa_stats
            UNION ALL
            SELECT 'NANKAI_VISA', 'invalid_alight_time_rows', invalid_alight_time_rows, 'rows', '降车时刻解析失败行数' FROM nankai_visa_stats
            UNION ALL
            SELECT 'NANKAI_VISA', 'distinct_board_stations', distinct_board_stations, 'count', '乘车站数近似值' FROM nankai_visa_stats
            UNION ALL
            SELECT 'NANKAI_VISA', 'distinct_alight_stations', distinct_alight_stations, 'count', '降车站数近似值' FROM nankai_visa_stats
            UNION ALL
            SELECT 'NANKAI_QR', 'board_events', board_events, 'rows', 'QR乘车tap事件数' FROM nankai_qr_stats
            UNION ALL
            SELECT 'NANKAI_QR', 'alight_events', alight_events, 'rows', 'QR降车tap事件数' FROM nankai_qr_stats
            UNION ALL
            SELECT 'NANKAI_QR', 'invalid_use_datetime_rows', invalid_use_datetime_rows, 'rows', 'QR时间解析失败行数' FROM nankai_qr_stats
            UNION ALL
            SELECT 'NANKAI_QR', 'distinct_stations', distinct_stations, 'count', 'QR出现站点数近似值' FROM nankai_qr_stats
        )
        ORDER BY dataset_id, metric_name
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_daily_metrics AS
        SELECT
            visit_date,
            STRFTIME(visit_date, '%Y-%m') AS month_id,
            CAST(EXTRACT(ISODOW FROM visit_date) AS INTEGER) AS iso_weekday,
            CASE WHEN EXTRACT(ISODOW FROM visit_date) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
            COUNT(*) AS item_rows,
            SUM(COALESCE(quantity, 0)) AS total_quantity,
            SUM(COALESCE(amount_ex_tax, 0)) AS total_sales_amount,
            COUNT(*) FILTER (WHERE customer_id_foods IS NOT NULL) AS member_linked_item_rows,
            APPROX_COUNT_DISTINCT(customer_id_foods) FILTER (WHERE customer_id_foods IS NOT NULL) AS approx_unique_food_members
        FROM h2o_tr
        GROUP BY 1, 2, 3, 4
        ORDER BY visit_date
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_daily_store_metrics AS
        SELECT
            visit_date,
            store_name,
            COUNT(*) AS item_rows,
            SUM(COALESCE(quantity, 0)) AS total_quantity,
            SUM(COALESCE(amount_ex_tax, 0)) AS total_sales_amount,
            APPROX_COUNT_DISTINCT(customer_id_foods) FILTER (WHERE customer_id_foods IS NOT NULL) AS approx_unique_food_members
        FROM h2o_tr
        GROUP BY 1, 2
        ORDER BY visit_date, total_sales_amount DESC
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_hourly_metrics AS
        SELECT
            visit_hour,
            COUNT(*) AS item_rows,
            SUM(COALESCE(quantity, 0)) AS total_quantity,
            SUM(COALESCE(amount_ex_tax, 0)) AS total_sales_amount
        FROM h2o_tr
        WHERE visit_hour IS NOT NULL
        GROUP BY 1
        ORDER BY visit_hour
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_category_metrics AS
        SELECT
            depart,
            line,
            class,
            COUNT(*) AS item_rows,
            SUM(COALESCE(quantity, 0)) AS total_quantity,
            SUM(COALESCE(amount_ex_tax, 0)) AS total_sales_amount
        FROM h2o_tr
        GROUP BY 1, 2, 3
        ORDER BY total_sales_amount DESC
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_member_profile AS
        WITH active AS (
            SELECT customer_id_foods
            FROM h2o_tr
            WHERE customer_id_foods IS NOT NULL
            GROUP BY 1
        )
        SELECT
            gender_label,
            age_range,
            prefecture,
            city,
            ward,
            COUNT(*) AS member_count,
            COUNT(*) FILTER (WHERE active.customer_id_foods IS NOT NULL) AS active_member_count
        FROM h2o_ms
        LEFT JOIN active USING (customer_id_foods)
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY member_count DESC
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_hyakkaten_daily_metrics AS
        SELECT
            accounting_date,
            STRFTIME(accounting_date, '%Y-%m') AS month_id,
            CAST(EXTRACT(ISODOW FROM accounting_date) AS INTEGER) AS iso_weekday,
            CASE WHEN EXTRACT(ISODOW FROM accounting_date) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
            COUNT(*) AS item_rows,
            SUM(COALESCE(quantity, 0)) AS total_quantity,
            SUM(COALESCE(accounting_amount, 0)) AS total_sales_amount,
            COUNT(*) FILTER (WHERE customer_id_foods IS NOT NULL) AS food_member_linked_item_rows,
            APPROX_COUNT_DISTINCT(customer_id_hyakkaten) AS approx_unique_hyakkaten_members,
            APPROX_COUNT_DISTINCT(customer_id_foods) FILTER (WHERE customer_id_foods IS NOT NULL) AS approx_unique_food_members
        FROM h2o_hyakkaten_tr
        GROUP BY 1, 2, 3, 4
        ORDER BY accounting_date
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_hyakkaten_store_metrics AS
        SELECT
            store_name,
            COUNT(*) AS item_rows,
            SUM(COALESCE(quantity, 0)) AS total_quantity,
            SUM(COALESCE(accounting_amount, 0)) AS total_sales_amount,
            APPROX_COUNT_DISTINCT(customer_id_hyakkaten) AS approx_unique_hyakkaten_members
        FROM h2o_hyakkaten_tr
        GROUP BY 1
        ORDER BY total_sales_amount DESC
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_hyakkaten_category_metrics AS
        SELECT
            major_category,
            middle_category,
            COUNT(*) AS item_rows,
            SUM(COALESCE(quantity, 0)) AS total_quantity,
            SUM(COALESCE(accounting_amount, 0)) AS total_sales_amount,
            APPROX_COUNT_DISTINCT(customer_id_hyakkaten) AS approx_unique_hyakkaten_members
        FROM h2o_hyakkaten_tr
        GROUP BY 1, 2
        ORDER BY total_sales_amount DESC
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_hyakkaten_member_profile AS
        WITH active AS (
            SELECT customer_id_hyakkaten
            FROM h2o_hyakkaten_tr
            GROUP BY 1
        )
        SELECT
            gender_label,
            age_range,
            prefecture,
            city,
            ward,
            COUNT(*) AS member_count,
            COUNT(*) FILTER (WHERE active.customer_id_hyakkaten IS NOT NULL) AS active_member_count
        FROM h2o_hyakkaten_ms
        LEFT JOIN active USING (customer_id_hyakkaten)
        GROUP BY 1, 2, 3, 4, 5
        ORDER BY member_count DESC
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_cross_business_member_metrics AS
        WITH food_members AS (
            SELECT customer_id_foods, MAX(customer_id_hyakkaten) AS linked_hyakkaten_id
            FROM h2o_tr
            WHERE customer_id_foods IS NOT NULL
            GROUP BY 1
        ),
        department_members AS (
            SELECT customer_id_hyakkaten, MAX(customer_id_foods) AS linked_food_id
            FROM h2o_hyakkaten_tr
            WHERE customer_id_hyakkaten IS NOT NULL
            GROUP BY 1
        )
        SELECT '食品TRアクティブ会員' AS population, COUNT(*) AS member_count FROM food_members
        UNION ALL
        SELECT '食品TR内百貨店ID連携会員', COUNT(*) FILTER (WHERE linked_hyakkaten_id IS NOT NULL) FROM food_members
        UNION ALL
        SELECT '百貨店TRアクティブ会員', COUNT(*) FROM department_members
        UNION ALL
        SELECT '百貨店TR内食品ID連携会員', COUNT(*) FILTER (WHERE linked_food_id IS NOT NULL) FROM department_members
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE nankai_monthly_channel_metrics AS
        SELECT
            channel,
            month_id,
            metric_grain,
            metric_value
        FROM (
            SELECT
                'IC_磁気' AS channel,
                STRFTIME(board_date, '%Y-%m') AS month_id,
                'trip_count' AS metric_grain,
                COUNT(*) AS metric_value
            FROM nankai_ic
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'Visaタッチ',
                STRFTIME(board_date, '%Y-%m'),
                'trip_count',
                COUNT(*)
            FROM nankai_visa
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'QR',
                STRFTIME(event_date, '%Y-%m'),
                'tap_event_count',
                COUNT(*)
            FROM nankai_qr
            GROUP BY 1, 2, 3
        )
        ORDER BY month_id, channel
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE nankai_daily_channel_metrics AS
        WITH aggregated AS (
            SELECT
                'IC_磁気' AS channel,
                board_date AS event_date,
                '乗車' AS event_kind,
                COUNT(*) AS event_count
            FROM nankai_ic
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'IC_磁気',
                CAST(alight_date AS DATE) AS event_date,
                '降車',
                COUNT(*)
            FROM nankai_ic
            WHERE alight_date IS NOT NULL
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'Visaタッチ',
                board_date,
                '乗車',
                COUNT(*)
            FROM nankai_visa
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'Visaタッチ',
                CAST(alight_date AS DATE),
                '降車',
                COUNT(*)
            FROM nankai_visa
            WHERE alight_date IS NOT NULL
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'QR',
                event_date,
                use_kind,
                COUNT(*)
            FROM nankai_qr
            WHERE event_date IS NOT NULL
            GROUP BY 1, 2, 3
        )
        SELECT
            channel,
            event_date,
            STRFTIME(event_date, '%Y-%m') AS month_id,
            CAST(EXTRACT(ISODOW FROM event_date) AS INTEGER) AS iso_weekday,
            CASE WHEN EXTRACT(ISODOW FROM event_date) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
            event_kind,
            SUM(event_count) AS event_count
        FROM aggregated
        GROUP BY 1, 2, 3, 4, 5, 6
        ORDER BY event_date, channel, event_kind
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE nankai_hourly_channel_metrics AS
        WITH aggregated AS (
            SELECT
                'IC_磁気' AS channel,
                '乗車' AS event_kind,
                board_hour AS event_hour,
                COUNT(*) AS event_count
            FROM nankai_ic
            WHERE board_hour IS NOT NULL
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'IC_磁気',
                '降車',
                alight_hour,
                COUNT(*)
            FROM nankai_ic
            WHERE alight_hour IS NOT NULL
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'Visaタッチ',
                '乗車',
                board_hour,
                COUNT(*)
            FROM nankai_visa
            WHERE board_hour IS NOT NULL
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'Visaタッチ',
                '降車',
                alight_hour,
                COUNT(*)
            FROM nankai_visa
            WHERE alight_hour IS NOT NULL
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'QR',
                use_kind,
                event_hour,
                COUNT(*)
            FROM nankai_qr
            WHERE event_hour IS NOT NULL
            GROUP BY 1, 2, 3
        )
        SELECT
            channel,
            event_kind,
            event_hour,
            SUM(event_count) AS event_count
        FROM aggregated
        GROUP BY 1, 2, 3
        ORDER BY channel, event_kind, event_hour
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE nankai_station_channel_metrics AS
        WITH aggregated AS (
            SELECT
                'IC_磁気' AS channel,
                '乗車' AS event_kind,
                board_station AS station_name,
                COUNT(*) AS event_count
            FROM nankai_ic
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'IC_磁気',
                '降車',
                alight_station,
                COUNT(*)
            FROM nankai_ic
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'Visaタッチ',
                '乗車',
                board_station,
                COUNT(*)
            FROM nankai_visa
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'Visaタッチ',
                '降車',
                alight_station,
                COUNT(*)
            FROM nankai_visa
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'QR',
                use_kind,
                station_name,
                COUNT(*)
            FROM nankai_qr
            GROUP BY 1, 2, 3
        )
        SELECT
            channel,
            event_kind,
            station_name,
            SUM(event_count) AS event_count
        FROM aggregated
        GROUP BY 1, 2, 3
        ORDER BY channel, event_count DESC
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE nankai_od_channel_metrics AS
        SELECT
            channel,
            board_station,
            alight_station,
            SUM(trip_count) AS trip_count
        FROM (
            SELECT
                'IC_磁気' AS channel,
                board_station,
                alight_station,
                COUNT(*) AS trip_count
            FROM nankai_ic
            GROUP BY 1, 2, 3
            UNION ALL
            SELECT
                'Visaタッチ',
                board_station,
                alight_station,
                COUNT(*)
            FROM nankai_visa
            GROUP BY 1, 2, 3
        )
        GROUP BY 1, 2, 3
        ORDER BY channel, trip_count DESC
        """
    )

    if include_heavy_tables:
        con.execute(
            """
            CREATE OR REPLACE TABLE nankai_daily_station_channel_metrics AS
            WITH aggregated AS (
                SELECT
                    'IC_磁気' AS channel,
                    '乗車' AS event_kind,
                    board_date AS event_date,
                    board_station AS station_name,
                    COUNT(*) AS event_count
                FROM nankai_ic
                GROUP BY 1, 2, 3, 4
                UNION ALL
                SELECT
                    'IC_磁気',
                    '降車',
                    CAST(alight_date AS DATE),
                    alight_station,
                    COUNT(*)
                FROM nankai_ic
                WHERE alight_date IS NOT NULL
                GROUP BY 1, 2, 3, 4
                UNION ALL
                SELECT
                    'Visaタッチ',
                    '乗車',
                    board_date,
                    board_station,
                    COUNT(*)
                FROM nankai_visa
                GROUP BY 1, 2, 3, 4
                UNION ALL
                SELECT
                    'Visaタッチ',
                    '降車',
                    CAST(alight_date AS DATE),
                    alight_station,
                    COUNT(*)
                FROM nankai_visa
                WHERE alight_date IS NOT NULL
                GROUP BY 1, 2, 3, 4
                UNION ALL
                SELECT
                    'QR',
                    use_kind,
                    event_date,
                    station_name,
                    COUNT(*)
                FROM nankai_qr
                WHERE event_date IS NOT NULL
                GROUP BY 1, 2, 3, 4
            )
            SELECT
                channel,
                event_kind,
                event_date,
                station_name,
                SUM(event_count) AS event_count
            FROM aggregated
            GROUP BY 1, 2, 3, 4
            ORDER BY event_date, channel, event_count DESC
            """
        )

        con.execute(
            """
            CREATE OR REPLACE TABLE nankai_daily_od_top_metrics AS
            WITH top_pairs AS (
                SELECT
                    channel,
                    board_station,
                    alight_station
                FROM nankai_od_channel_metrics
                QUALIFY ROW_NUMBER() OVER (PARTITION BY channel ORDER BY trip_count DESC) <= 50
            ),
            ic_daily AS (
                SELECT
                    'IC_磁気' AS channel,
                    board_date,
                    board_station,
                    alight_station,
                    COUNT(*) AS trip_count
                FROM nankai_ic
                INNER JOIN top_pairs
                    ON top_pairs.channel = 'IC_磁気'
                   AND top_pairs.board_station = nankai_ic.board_station
                   AND top_pairs.alight_station = nankai_ic.alight_station
                GROUP BY 1, 2, 3, 4
            ),
            visa_daily AS (
                SELECT
                    'Visaタッチ' AS channel,
                    board_date,
                    board_station,
                    alight_station,
                    COUNT(*) AS trip_count
                FROM nankai_visa
                INNER JOIN top_pairs
                    ON top_pairs.channel = 'Visaタッチ'
                   AND top_pairs.board_station = nankai_visa.board_station
                   AND top_pairs.alight_station = nankai_visa.alight_station
                GROUP BY 1, 2, 3, 4
            )
            SELECT *
            FROM (
                SELECT * FROM ic_daily
                UNION ALL
                SELECT * FROM visa_daily
            )
            ORDER BY board_date, channel, trip_count DESC
            """
        )

    con.execute(
        """
        CREATE OR REPLACE TABLE cross_source_calendar_view AS
        WITH date_spine AS (
            SELECT CAST(day AS DATE) AS metric_date
            FROM generate_series(DATE '2025-04-01', DATE '2026-03-31', INTERVAL 1 DAY) AS t(day)
        ),
        h2o_food AS (
            SELECT
                visit_date AS metric_date,
                item_rows,
                total_sales_amount
            FROM h2o_daily_metrics
        ),
        h2o_hyakkaten AS (
            SELECT
                accounting_date AS metric_date,
                item_rows,
                total_sales_amount
            FROM h2o_hyakkaten_daily_metrics
        ),
        ic AS (
            SELECT
                board_date AS metric_date,
                COUNT(*) AS ic_trip_count
            FROM nankai_ic
            GROUP BY 1
        ),
        visa AS (
            SELECT
                board_date AS metric_date,
                COUNT(*) AS visa_trip_count
            FROM nankai_visa
            GROUP BY 1
        ),
        qr AS (
            SELECT
                event_date AS metric_date,
                COUNT(*) AS qr_event_count
            FROM nankai_qr
            GROUP BY 1
        ),
        merged AS (
            SELECT
                d.metric_date,
                STRFTIME(d.metric_date, '%Y-%m') AS month_id,
                CAST(EXTRACT(ISODOW FROM d.metric_date) AS INTEGER) AS iso_weekday,
                CASE WHEN EXTRACT(ISODOW FROM d.metric_date) IN (6, 7) THEN TRUE ELSE FALSE END AS is_weekend,
                COALESCE(h2o_food.item_rows, 0) AS h2o_item_rows,
                COALESCE(h2o_food.total_sales_amount, 0) AS h2o_sales_amount,
                COALESCE(h2o_hyakkaten.item_rows, 0) AS h2o_hyakkaten_item_rows,
                COALESCE(h2o_hyakkaten.total_sales_amount, 0) AS h2o_hyakkaten_sales_amount,
                COALESCE(ic.ic_trip_count, 0) AS nankai_ic_trip_count,
                COALESCE(visa.visa_trip_count, 0) AS nankai_visa_trip_count,
                COALESCE(qr.qr_event_count, 0) AS nankai_qr_event_count
            FROM date_spine d
            LEFT JOIN h2o_food USING (metric_date)
            LEFT JOIN h2o_hyakkaten USING (metric_date)
            LEFT JOIN ic USING (metric_date)
            LEFT JOIN visa USING (metric_date)
            LEFT JOIN qr USING (metric_date)
        )
        SELECT
            *,
            100.0 * h2o_item_rows / AVG(h2o_item_rows) OVER () AS h2o_item_rows_index,
            100.0 * h2o_sales_amount / AVG(h2o_sales_amount) OVER () AS h2o_sales_index,
            100.0 * h2o_hyakkaten_item_rows / AVG(h2o_hyakkaten_item_rows) OVER () AS h2o_hyakkaten_item_rows_index,
            100.0 * h2o_hyakkaten_sales_amount / AVG(h2o_hyakkaten_sales_amount) OVER () AS h2o_hyakkaten_sales_index,
            100.0 * nankai_ic_trip_count / AVG(nankai_ic_trip_count) OVER () AS nankai_ic_index,
            100.0 * nankai_visa_trip_count / AVG(nankai_visa_trip_count) OVER () AS nankai_visa_index,
            100.0 * nankai_qr_event_count / AVG(nankai_qr_event_count) OVER () AS nankai_qr_index
        FROM merged
        ORDER BY metric_date
        """
    )

    con.execute(
        """
        CREATE OR REPLACE TABLE h2o_hyakkaten_nankai_alignment_metrics AS
        SELECT
            CASE
                WHEN GROUPING(is_weekend) = 1 THEN 'all_days'
                WHEN is_weekend THEN 'weekend'
                ELSE 'weekday'
            END AS day_segment,
            COUNT(*) AS day_count,
            CORR(h2o_hyakkaten_sales_amount, nankai_ic_trip_count) AS corr_hyakkaten_sales_ic,
            CORR(h2o_hyakkaten_sales_amount, nankai_visa_trip_count) AS corr_hyakkaten_sales_visa,
            CORR(h2o_hyakkaten_sales_amount, nankai_qr_event_count) AS corr_hyakkaten_sales_qr,
            AVG(h2o_hyakkaten_sales_amount) AS avg_hyakkaten_sales,
            AVG(nankai_ic_trip_count) AS avg_ic_trips
        FROM cross_source_calendar_view
        GROUP BY GROUPING SETS ((), (is_weekend))
        ORDER BY CASE day_segment WHEN 'all_days' THEN 1 WHEN 'weekday' THEN 2 ELSE 3 END
        """
    )


def export_table(con: duckdb.DuckDBPyConnection, table_name: str, output_path: Path) -> None:
    con.execute(
        f"""
        COPY {table_name}
        TO '{sql_quote(str(output_path))}'
        WITH (HEADER, DELIMITER ',')
        """
    )
