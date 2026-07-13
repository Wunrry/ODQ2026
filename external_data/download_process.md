# 外部数据下载过程记录

执行开始（UTC）：`2026-07-12T08:06:43.338824+00:00`
执行结束（UTC）：`2026-07-12T08:06:43.645992+00:00`

## 1. 执行命令

```bash
uv run odq2026-download-external --allow-failures
```

如需强制重新下载并保留不可达源的失败记录：

```bash
uv run odq2026-download-external --force --allow-failures
```

## 2. 保存位置

- 原始下载文件：`external_data/raw/`
- 解析/整理后的派生文件：`external_data/processed/`
- 下载清单：`external_data/download_inventory.csv`
- 机器可读结果：`external_data/download_results.json`

说明：`external_data/raw/` 和 `external_data/processed/` 已在 `.gitignore` 中排除，避免把外部大文件提交到 git；下载过程文档和 inventory 可以提交。

## 3. 本次执行结果

- 数据项总数：`38`
- 新下载/新生成：`1`
- 已存在跳过：`37`
- 失败：`0`
- 文件总大小：`104.91 MB`

## 4. 下载明细

| 数据ID | 状态 | 大小MB | 保存路径 | 用途 |
|---|---:|---:|---|---|
| `osaka_city_chome_daytime_population` | `skipped_existing` | 0.18 | `external_data/raw/osaka_city/population/chukanjinko.csv` | 町丁目単位で常住人口・昼間人口・通学者/就業者を把握する |
| `osaka_city_age_estimated_population` | `skipped_existing` | 0.77 | `external_data/raw/osaka_city/population/nenrei202011_202605.csv` | 区単位の年齢構成を補助的に把握する |
| `osaka_city_open_data_resource_catalog` | `skipped_existing` | 0.74 | `external_data/raw/osaka_city/metadata/resource.csv` | 大阪市の施設点位データ URL を確認するための目録 |
| `osaka_city_school_childcare_points` | `skipped_existing` | 0.36 | `external_data/raw/osaka_city/poi/opendata_1002_school_childcare.csv` | 学校・保育所密度を学生/家庭客群の代理変数にする |
| `osaka_city_station_bus_stop_points` | `skipped_existing` | 0.44 | `external_data/raw/osaka_city/poi/opendata_1009_station_bus_stop.csv` | 鉄道以外の接続交通・乗換利便性を把握する |
| `osaka_city_parking_bicycle_points` | `skipped_existing` | 0.83 | `external_data/raw/osaka_city/poi/opendata_1010_parking_bicycle.csv` | 駅周辺で消費へ転換しやすい接続環境を把握する |
| `osaka_city_food_business_licenses` | `skipped_existing` | 17.35 | `external_data/raw/osaka_city/business/271004_food_business_all_20211231.csv` | 食品・飲食商圏密度の代理変数にする |
| `osaka_city_lodging_private_stay` | `skipped_existing` | 1.74 | `external_data/raw/osaka_city/tourism/ketsugo_lodging_private_stay.csv` | 生活商圏と観光/短期滞在需要を切り分ける |
| `sakai_city_small_area_basic_unit_population` | `skipped_existing` | 0.78 | `external_data/raw/sakai_city/census/2020_small_area_table_1_basic_unit_population.csv` | 基本単位区別の人口・世帯数を把握する |
| `sakai_city_commute_population_table_1_1` | `skipped_existing` | 0.09 | `external_data/raw/sakai_city/census/2020_commute_table_1_1_population_day_night_ratio.xlsx` | 昼夜間人口比率と通勤通学属性を把握する |
| `sakai_city_commute_workers_table_1_2` | `skipped_existing` | 0.08 | `external_data/raw/sakai_city/census/2020_commute_table_1_2_workers.xlsx` | 就業者数の常住地/従業地差を把握する |
| `sakai_city_bicycle_parking` | `skipped_existing` | 0.01 | `external_data/raw/sakai_city/poi/sakai_churinzyo.csv` | 駐輪場の駅接続性・一時利用可否を把握する |
| `sakai_city_high_school` | `skipped_existing` | 0.00 | `external_data/raw/sakai_city/poi/sakai_high_school.csv` | 通学需要・学生人口の代理変数にする |
| `izumi_city_h27_census_population_csv` | `skipped_existing` | 0.01 | `external_data/raw/izumi_city/census/danjo-jinkou-setai_h27kokusei_izumi-shi.csv` | 町丁目単位の人口・世帯構造を先行把握する |
| `izumi_city_h27_census_population_geojson` | `skipped_existing` | 0.28 | `external_data/raw/izumi_city/census/mappolygon_izumi-shi.geojson` | 駅勢圏バッファとの空間 join に使う |
| `estat_r2_census_small_area_basic_osaka` | `skipped_existing` | 1.08 | `external_data/raw/estat/census_2020/osaka_h08_01_27_basic_small_area.csv` | 大阪府全体を同口径で比較する人口・世帯の基礎表 |
| `estat_r2_census_small_area_commute_osaka` | `skipped_existing` | 3.29 | `external_data/raw/estat/census_2020/osaka_h16_01_27_commute_small_area.csv` | 町丁・字等単位の従業地・通学地別人口を把握する |
| `estat_r2_census_commute_municipal_osaka` | `skipped_existing` | 0.76 | `external_data/raw/estat/census_2020/osaka_ed01_01_27_commute_municipal.xlsx` | 市区町村単位の昼夜間人口比率を確認する |
| `estat_r3_economic_census_osaka` | `skipped_existing` | 1.72 | `external_data/raw/estat/economic_census_2021/osaka_b2_032-2_27.xlsx` | 産業別事業所・従業者密度で商圏機能を把握する |
| `mlit_ksj_station_passenger_s12_latest` | `skipped_existing` | 6.59 | `external_data/raw/mlit_ksj/railway/S12-25_GML.zip` | NANKAI データに対する外部の駅別乗降客数ベンチマーク |
| `mlit_ksj_railway_n02_latest` | `skipped_existing` | 14.21 | `external_data/raw/mlit_ksj/railway/N02-25_GML.zip` | 鉄道路線・駅位置・運営会社の標準 GIS レイヤ |
| `mlit_ksj_zoning_a29_osaka` | `skipped_existing` | 10.94 | `external_data/raw/mlit_ksj/land_use/A29-19_27_GML.zip` | 住居系/商業系/工業系用途地域の構造を把握する |
| `mlit_ksj_land_use_mesh_l03b_5135` | `skipped_existing` | 20.53 | `external_data/raw/mlit_ksj/land_use/L03-b-21_5135-jgd2011_GML.zip` | 大阪南部・堺・和泉中央周辺の土地利用構成を把握する |
| `mlit_ksj_land_use_mesh_l03b_5235` | `skipped_existing` | 21.63 | `external_data/raw/mlit_ksj/land_use/L03-b-21_5235-jgd2011_GML.zip` | 難波・大阪中心部寄りの補助分析に使う |
| `cao_japan_public_holidays` | `skipped_existing` | 0.02 | `external_data/raw/cabinet_office/holidays/syukujitsu.csv` | 日度表に祝日フラグを追加する |
| `jma_osaka_daily_html_2025_04` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_04.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2025_05` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_05.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2025_06` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_06.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2025_07` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_07.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2025_08` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_08.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2025_09` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_09.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2025_10` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_10.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2025_11` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_11.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2025_12` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2025_12.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2026_01` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2026_01.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2026_02` | `skipped_existing` | 0.03 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2026_02.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_html_2026_03` | `skipped_existing` | 0.04 | `external_data/raw/jma/osaka_daily_html/jma_osaka_daily_2026_03.html` | 日別天気・気温・降水量を H2O/NANKAI 日度表へ join する |
| `jma_osaka_daily_weather_2025_2026_processed` | `generated` | 0.04 | `external_data/processed/jma/osaka_daily_weather_2025-04_2026-03.csv` | date 粒度で内部日度表と直接 join する |

## 5. 数据整理原则

- 保留官方原始文件，不直接覆盖或改写。
- 对需要日度 join 的气象数据，额外生成 `external_data/processed/jma/osaka_daily_weather_2025-04_2026-03.csv`。
- e-Stat / BODIK / 大阪市 CSV 中可能混用 `UTF-8 with BOM`、`Shift_JIS`、`CP932`；后续读取时应显式指定编码或让 DuckDB 自动探测。
- 国土数値情報的 GIS 文件暂保留 zip 原包，后续空间分析再按需要解压和转换。

## 6. 失败项

- 无。
