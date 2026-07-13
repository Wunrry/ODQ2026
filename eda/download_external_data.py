from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import shutil
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable


ROOT_DIR = Path(__file__).resolve().parents[1]
EXTERNAL_DIR = ROOT_DIR / "external_data"
RAW_DIR = EXTERNAL_DIR / "raw"
PROCESSED_DIR = EXTERNAL_DIR / "processed"
INVENTORY_PATH = EXTERNAL_DIR / "download_inventory.csv"
RESULTS_PATH = EXTERNAL_DIR / "download_results.json"
PROCESS_DOC_PATH = EXTERNAL_DIR / "download_process.md"

USER_AGENT = "ODQ2026-EDA/0.1 (+https://www.e-stat.go.jp/; student research)"
DOWNLOAD_TIMEOUT_SECONDS = 180
DOWNLOAD_RETRIES = 3
RETRY_SLEEP_SECONDS = 3


@dataclass(frozen=True)
class Dataset:
    dataset_id: str
    title: str
    source: str
    url: str
    relative_path: str
    priority: str
    area: str
    use_case: str
    notes: str = ""


DATASETS: tuple[Dataset, ...] = (
    Dataset(
        "osaka_city_chome_daytime_population",
        "大阪市 町丁目別昼間人口",
        "大阪市オープンデータ",
        "https://www.city.osaka.lg.jp/contents/wdu290/opendata/dataset/data-00000587/chukanjinko.csv",
        "osaka_city/population/chukanjinko.csv",
        "A",
        "天下茶屋",
        "町丁目単位で常住人口・昼間人口・通学者/就業者を把握する",
    ),
    Dataset(
        "osaka_city_age_estimated_population",
        "大阪市 年齢別推計人口",
        "大阪市オープンデータ",
        "https://www.city.osaka.lg.jp/contents/wdu290/opendata/dataset/data-00000125/nenrei202011_202605.csv",
        "osaka_city/population/nenrei202011_202605.csv",
        "A",
        "天下茶屋",
        "区単位の年齢構成を補助的に把握する",
    ),
    Dataset(
        "osaka_city_open_data_resource_catalog",
        "大阪市オープンデータ リソース一覧",
        "大阪市オープンデータ",
        "https://www.city.osaka.lg.jp/contents/wdu290/opendata/csv/resource.csv",
        "osaka_city/metadata/resource.csv",
        "A",
        "天下茶屋",
        "大阪市の施設点位データ URL を確認するための目録",
    ),
    Dataset(
        "osaka_city_school_childcare_points",
        "大阪市 学校・保育所施設ポイント",
        "大阪市マップナビ",
        "https://www.mapnavi.city.osaka.lg.jp/osakacity/osakacity/opendatafile/map_1/CSV/opendata_1002.csv",
        "osaka_city/poi/opendata_1002_school_childcare.csv",
        "A",
        "天下茶屋",
        "学校・保育所密度を学生/家庭客群の代理変数にする",
        "マップナビは単体ファイルの応答が遅いことがある",
    ),
    Dataset(
        "osaka_city_station_bus_stop_points",
        "大阪市 駅・バス停施設ポイント",
        "大阪市マップナビ",
        "https://www.mapnavi.city.osaka.lg.jp/osakacity/osakacity/opendatafile/map_1/CSV/opendata_1009.csv",
        "osaka_city/poi/opendata_1009_station_bus_stop.csv",
        "A",
        "天下茶屋",
        "鉄道以外の接続交通・乗換利便性を把握する",
        "マップナビは単体ファイルの応答が遅いことがある",
    ),
    Dataset(
        "osaka_city_parking_bicycle_points",
        "大阪市 駐車場・駐輪場施設ポイント",
        "大阪市マップナビ",
        "https://www.mapnavi.city.osaka.lg.jp/osakacity/osakacity/opendatafile/map_1/CSV/opendata_1010.csv",
        "osaka_city/poi/opendata_1010_parking_bicycle.csv",
        "A",
        "天下茶屋",
        "駅周辺で消費へ転換しやすい接続環境を把握する",
        "マップナビは単体ファイルの応答が遅いことがある",
    ),
    Dataset(
        "osaka_city_food_business_licenses",
        "大阪市 食品営業許可施設一覧",
        "大阪市オープンデータ",
        "https://www.city.osaka.lg.jp/contents/wdu290/opendata/dataset/data-00000382/271004_food_business_all_20211231.csv",
        "osaka_city/business/271004_food_business_all_20211231.csv",
        "B",
        "天下茶屋",
        "食品・飲食商圏密度の代理変数にする",
    ),
    Dataset(
        "osaka_city_lodging_private_stay",
        "大阪市 旅館業・特区民泊・住宅宿泊事業施設一覧",
        "大阪市オープンデータ",
        "https://www.city.osaka.lg.jp/contents/wdu290/opendata/dataset/data-00000375/ketsugo.csv",
        "osaka_city/tourism/ketsugo_lodging_private_stay.csv",
        "B",
        "天下茶屋",
        "生活商圏と観光/短期滞在需要を切り分ける",
    ),
    Dataset(
        "sakai_city_small_area_basic_unit_population",
        "堺市 令和2年国勢調査 小地域集計 第1表",
        "BODIK / 堺市",
        "https://data.bodik.jp/dataset/3b4823d8-b164-43b1-bb9d-bed077859425/resource/97e6e456-5692-43c1-8881-4b2861b46280/download/1-.csv",
        "sakai_city/census/2020_small_area_table_1_basic_unit_population.csv",
        "A",
        "中百舌鳥",
        "基本単位区別の人口・世帯数を把握する",
        "Shift_JIS 系の CSV",
    ),
    Dataset(
        "sakai_city_commute_population_table_1_1",
        "堺市 従業地・通学地 第1-1表",
        "BODIK / 堺市",
        "https://data.bodik.jp/dataset/e1fbc5e0-9809-46cd-ac19-d83f857ea151/resource/d0047f4c-cea4-40dd-9687-f88d32e8a7b5/download/1-1-5.xlsx",
        "sakai_city/census/2020_commute_table_1_1_population_day_night_ratio.xlsx",
        "A",
        "中百舌鳥",
        "昼夜間人口比率と通勤通学属性を把握する",
    ),
    Dataset(
        "sakai_city_commute_workers_table_1_2",
        "堺市 従業地・通学地 第1-2表",
        "BODIK / 堺市",
        "https://data.bodik.jp/dataset/e1fbc5e0-9809-46cd-ac19-d83f857ea151/resource/f0488416-9661-45c4-9621-992317b3b032/download/1-2-5.xlsx",
        "sakai_city/census/2020_commute_table_1_2_workers.xlsx",
        "A",
        "中百舌鳥",
        "就業者数の常住地/従業地差を把握する",
    ),
    Dataset(
        "sakai_city_bicycle_parking",
        "堺市 市営駐輪場一覧",
        "BODIK / 堺市",
        "https://data.bodik.jp/dataset/db37c2a6-4bfe-4ee5-a021-818cb099991a/resource/8c6742c6-b76b-48ba-b8f4-72493d7f4016/download/sakai_churinzyo.csv",
        "sakai_city/poi/sakai_churinzyo.csv",
        "A",
        "中百舌鳥",
        "駐輪場の駅接続性・一時利用可否を把握する",
    ),
    Dataset(
        "sakai_city_high_school",
        "堺市 高等学校一覧",
        "BODIK / 堺市",
        "https://data.bodik.jp/dataset/abd0f83a-3e1b-43b5-aebb-5f5a488f7516/resource/1b185713-72fd-4531-96ee-d32af5d5501d/download/sakai_koutougakkou-kyoiku.csv",
        "sakai_city/poi/sakai_high_school.csv",
        "B",
        "中百舌鳥",
        "通学需要・学生人口の代理変数にする",
    ),
    Dataset(
        "izumi_city_h27_census_population_csv",
        "和泉市 男女別人口総数及び世帯総数（平成27年国勢調査）CSV",
        "BODIK / 和泉市",
        "https://data.bodik.jp/dataset/04dc6bbf-d204-4f0b-a018-f73063f17678/resource/2e82778e-d9ca-4eec-92d8-577e4dbeea42/download/danjo-jinkou-setai_h27kokusei_izumi-shi.csv",
        "izumi_city/census/danjo-jinkou-setai_h27kokusei_izumi-shi.csv",
        "A",
        "和泉中央",
        "町丁目単位の人口・世帯構造を先行把握する",
        "平成27年のため構造的説明変数として扱う",
    ),
    Dataset(
        "izumi_city_h27_census_population_geojson",
        "和泉市 国勢調査 塗分け用ポリゴン GeoJSON",
        "BODIK / 和泉市",
        "https://data.bodik.jp/dataset/04dc6bbf-d204-4f0b-a018-f73063f17678/resource/d3a8c861-50a1-45e5-8a5b-177ae6c53132/download/mappolygon_izumi-shi.geojson",
        "izumi_city/census/mappolygon_izumi-shi.geojson",
        "A",
        "和泉中央",
        "駅勢圏バッファとの空間 join に使う",
        "平成27年のため構造的説明変数として扱う",
    ),
    Dataset(
        "estat_r2_census_small_area_basic_osaka",
        "e-Stat 令和2年国勢調査 小地域集計 大阪府 第1表",
        "e-Stat / 総務省統計局",
        "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000032163495&fileKind=1",
        "estat/census_2020/osaka_h08_01_27_basic_small_area.csv",
        "A",
        "三重点区域",
        "大阪府全体を同口径で比較する人口・世帯の基礎表",
        "statInfId=000032163495",
    ),
    Dataset(
        "estat_r2_census_small_area_commute_osaka",
        "e-Stat 令和2年国勢調査 小地域集計 大阪府 第16-1表",
        "e-Stat / 総務省統計局",
        "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000032226856&fileKind=1",
        "estat/census_2020/osaka_h16_01_27_commute_small_area.csv",
        "A",
        "三重点区域",
        "町丁・字等単位の従業地・通学地別人口を把握する",
        "statInfId=000032226856",
    ),
    Dataset(
        "estat_r2_census_commute_municipal_osaka",
        "e-Stat 令和2年国勢調査 従業地・通学地 大阪府 第1-1表",
        "e-Stat / 総務省統計局",
        "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000032222002&fileKind=0",
        "estat/census_2020/osaka_ed01_01_27_commute_municipal.xlsx",
        "A",
        "三重点区域",
        "市区町村単位の昼夜間人口比率を確認する",
        "statInfId=000032222002",
    ),
    Dataset(
        "estat_r3_economic_census_osaka",
        "e-Stat 令和3年経済センサス 活動調査 大阪府 小地域系表",
        "e-Stat / 総務省統計局・経済産業省",
        "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040068200&fileKind=0",
        "estat/economic_census_2021/osaka_b2_032-2_27.xlsx",
        "A",
        "三重点区域",
        "産業別事業所・従業者密度で商圏機能を把握する",
        "statInfId=000040068200",
    ),
    Dataset(
        "mlit_ksj_station_passenger_s12_latest",
        "国土数値情報 駅別乗降客数 S12",
        "国土数値情報 / 国土交通省",
        "https://nlftp.mlit.go.jp/ksj/gml/data/S12/S12-25/S12-25_GML.zip",
        "mlit_ksj/railway/S12-25_GML.zip",
        "A",
        "三重点区域",
        "NANKAI データに対する外部の駅別乗降客数ベンチマーク",
    ),
    Dataset(
        "mlit_ksj_railway_n02_latest",
        "国土数値情報 鉄道時系列 N02",
        "国土数値情報 / 国土交通省",
        "https://nlftp.mlit.go.jp/ksj/gml/data/N02/N02-25/N02-25_GML.zip",
        "mlit_ksj/railway/N02-25_GML.zip",
        "A",
        "三重点区域",
        "鉄道路線・駅位置・運営会社の標準 GIS レイヤ",
    ),
    Dataset(
        "mlit_ksj_zoning_a29_osaka",
        "国土数値情報 用途地域 A29 大阪府",
        "国土数値情報 / 国土交通省",
        "https://nlftp.mlit.go.jp/ksj/gml/data/A29/A29-19/A29-19_27_GML.zip",
        "mlit_ksj/land_use/A29-19_27_GML.zip",
        "A",
        "三重点区域",
        "住居系/商業系/工業系用途地域の構造を把握する",
    ),
    Dataset(
        "mlit_ksj_land_use_mesh_l03b_5135",
        "国土数値情報 土地利用細分メッシュ L03-b 5135",
        "国土数値情報 / 国土交通省",
        "https://nlftp.mlit.go.jp/ksj/gml/data/L03-b/L03-b-21/L03-b-21_5135-jgd2011_GML.zip",
        "mlit_ksj/land_use/L03-b-21_5135-jgd2011_GML.zip",
        "A",
        "三重点区域",
        "大阪南部・堺・和泉中央周辺の土地利用構成を把握する",
    ),
    Dataset(
        "mlit_ksj_land_use_mesh_l03b_5235",
        "国土数値情報 土地利用細分メッシュ L03-b 5235",
        "国土数値情報 / 国土交通省",
        "https://nlftp.mlit.go.jp/ksj/gml/data/L03-b/L03-b-21/L03-b-21_5235-jgd2011_GML.zip",
        "mlit_ksj/land_use/L03-b-21_5235-jgd2011_GML.zip",
        "B",
        "大阪市北側補助",
        "難波・大阪中心部寄りの補助分析に使う",
    ),
    Dataset(
        "cao_japan_public_holidays",
        "内閣府 国民の祝日 CSV",
        "内閣府",
        "https://www8.cao.go.jp/chosei/shukujitsu/syukujitsu.csv",
        "cabinet_office/holidays/syukujitsu.csv",
        "A",
        "三重点区域",
        "日度表に祝日フラグを追加する",
    ),
)

JMA_OSAKA_MONTHS: tuple[tuple[int, int], ...] = (
    (2025, 4),
    (2025, 5),
    (2025, 6),
    (2025, 7),
    (2025, 8),
    (2025, 9),
    (2025, 10),
    (2025, 11),
    (2025, 12),
    (2026, 1),
    (2026, 2),
    (2026, 3),
)

JMA_COLUMNS = [
    "date",
    "station_name",
    "prec_no",
    "block_no",
    "local_pressure_avg_hpa",
    "sea_pressure_avg_hpa",
    "precip_total_mm",
    "precip_max_1h_mm",
    "precip_max_10min_mm",
    "temp_avg_c",
    "temp_max_c",
    "temp_min_c",
    "humidity_avg_pct",
    "humidity_min_pct",
    "wind_speed_avg_mps",
    "wind_speed_max_mps",
    "wind_direction_max",
    "gust_speed_max_mps",
    "gust_direction_max",
    "sunshine_hours",
    "snowfall_cm",
    "snow_depth_cm",
    "weather_day",
    "weather_night",
]


class JmaDailyTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.in_target_table = False
        self.in_row = False
        self.in_cell = False
        self.current_row: list[str] = []
        self.current_cell_parts: list[str] = []
        self.rows: list[list[str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "table" and attrs_dict.get("id") == "tablefix1":
            self.in_target_table = True
        if not self.in_target_table:
            return
        if tag == "tr":
            self.in_row = True
            self.current_row = []
        elif tag in {"td", "th"} and self.in_row:
            self.in_cell = True
            self.current_cell_parts = []
        elif tag == "br" and self.in_cell:
            self.current_cell_parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if not self.in_target_table:
            return
        if tag in {"td", "th"} and self.in_cell:
            cell_text = " ".join("".join(self.current_cell_parts).split())
            self.current_row.append(html.unescape(cell_text))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.current_row:
                self.rows.append(self.current_row)
            self.in_row = False
        elif tag == "table":
            self.in_target_table = False

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.current_cell_parts.append(data)


def ensure_dirs() -> None:
    for directory in [EXTERNAL_DIR, RAW_DIR, PROCESSED_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


def build_request(url: str) -> urllib.request.Request:
    return urllib.request.Request(url, headers={"User-Agent": USER_AGENT})


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_url(
    url: str,
    path: Path,
    force: bool,
    timeout_seconds: int = DOWNLOAD_TIMEOUT_SECONDS,
    retries: int = DOWNLOAD_RETRIES,
) -> dict[str, str | int | bool]:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force and path.stat().st_size > 0:
        return {
            "status": "skipped_existing",
            "path": str(path.relative_to(ROOT_DIR)),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }

    temp_path = path.with_suffix(path.suffix + ".tmp")
    last_error = ""
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(
                build_request(url),
                timeout=timeout_seconds,
            ) as response:
                with temp_path.open("wb") as file_obj:
                    shutil.copyfileobj(response, file_obj)
            temp_path.replace(path)
            return {
                "status": "downloaded",
                "path": str(path.relative_to(ROOT_DIR)),
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
                "attempts": attempt,
            }
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = repr(exc)
            if temp_path.exists():
                temp_path.unlink()
            if attempt < retries:
                time.sleep(RETRY_SLEEP_SECONDS * attempt)

    return {
        "status": "failed",
        "path": str(path.relative_to(ROOT_DIR)),
        "bytes": 0,
        "sha256": "",
        "error": last_error,
    }


def clean_jma_value(value: str) -> str:
    value = value.strip()
    if value in {"--", "×", "///", ""}:
        return ""
    return re.sub(r"[\]\)\(]", "", value)


def parse_jma_daily_html(html_text: str, year: int, month: int) -> list[dict[str, str]]:
    parser = JmaDailyTableParser()
    parser.feed(html_text)
    parsed_rows: list[dict[str, str]] = []
    for row in parser.rows:
        if not row or not row[0].isdigit():
            continue
        if len(row) != 21:
            continue
        day = int(row[0])
        values = [clean_jma_value(value) for value in row[1:]]
        parsed_rows.append(
            dict(
                zip(
                    JMA_COLUMNS,
                    [
                        date(year, month, day).isoformat(),
                        "大阪",
                        "62",
                        "47772",
                        *values,
                    ],
                    strict=True,
                )
            )
        )
    return parsed_rows


def download_jma_osaka_daily_weather(force: bool) -> list[dict[str, str | int | bool]]:
    raw_html_dir = RAW_DIR / "jma" / "osaka_daily_html"
    raw_html_dir.mkdir(parents=True, exist_ok=True)
    processed_path = PROCESSED_DIR / "jma" / "osaka_daily_weather_2025-04_2026-03.csv"
    processed_path.parent.mkdir(parents=True, exist_ok=True)

    all_rows: list[dict[str, str]] = []
    results: list[dict[str, str | int | bool]] = []
    for year, month in JMA_OSAKA_MONTHS:
        url = (
            "https://www.data.jma.go.jp/stats/etrn/view/daily_s1.php"
            f"?prec_no=62&block_no=47772&year={year}&month={month:02d}&day=&view=p1"
        )
        raw_path = raw_html_dir / f"jma_osaka_daily_{year}_{month:02d}.html"
        result = download_url(url, raw_path, force=force)
        result.update(
            {
                "dataset_id": f"jma_osaka_daily_html_{year}_{month:02d}",
                "title": f"気象庁 大阪 日別値 HTML {year}-{month:02d}",
                "source": "気象庁",
                "url": url,
                "priority": "A",
                "area": "三重点区域",
                "use_case": "日別天気・気温・降水量を H2O/NANKAI 日度表へ join する",
                "notes": "公式 HTML を raw に保存し、同時に解析済み CSV を生成",
            }
        )
        results.append(result)
        if result["status"] == "failed":
            continue
        html_text = raw_path.read_text(encoding="utf-8", errors="replace")
        all_rows.extend(parse_jma_daily_html(html_text, year, month))

    if all_rows:
        with processed_path.open("w", newline="", encoding="utf-8") as file_obj:
            writer = csv.DictWriter(file_obj, fieldnames=JMA_COLUMNS)
            writer.writeheader()
            writer.writerows(all_rows)
        results.append(
            {
                "dataset_id": "jma_osaka_daily_weather_2025_2026_processed",
                "title": "気象庁 大阪 日別値 整理済みCSV",
                "source": "気象庁",
                "url": "derived from monthly JMA daily_s1 HTML pages",
                "priority": "A",
                "area": "三重点区域",
                "use_case": "date 粒度で内部日度表と直接 join する",
                "notes": "raw HTML から日別テーブルを抽出した解析済みデータ",
                "status": "generated",
                "path": str(processed_path.relative_to(ROOT_DIR)),
                "bytes": processed_path.stat().st_size,
                "sha256": sha256_file(processed_path),
                "row_count": len(all_rows),
            }
        )
    return results


def download_manifest_datasets(force: bool) -> list[dict[str, str | int | bool]]:
    results: list[dict[str, str | int | bool]] = []
    for dataset in DATASETS:
        output_path = RAW_DIR / dataset.relative_path
        if "mapnavi.city.osaka.lg.jp" in dataset.url:
            result = download_url(
                dataset.url,
                output_path,
                force=force,
                timeout_seconds=12,
                retries=1,
            )
        else:
            result = download_url(dataset.url, output_path, force=force)
        result.update(
            {
                "dataset_id": dataset.dataset_id,
                "title": dataset.title,
                "source": dataset.source,
                "url": dataset.url,
                "priority": dataset.priority,
                "area": dataset.area,
                "use_case": dataset.use_case,
                "notes": dataset.notes,
            }
        )
        results.append(result)
    return results


def write_inventory(results: Iterable[dict[str, str | int | bool]]) -> None:
    rows = list(results)
    fields = [
        "dataset_id",
        "title",
        "source",
        "priority",
        "area",
        "status",
        "path",
        "bytes",
        "sha256",
        "row_count",
        "url",
        "use_case",
        "notes",
        "error",
    ]
    with INVENTORY_PATH.open("w", newline="", encoding="utf-8") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_results_json(results: Iterable[dict[str, str | int | bool]], started_at: str) -> None:
    rows = list(results)
    payload = {
        "started_at_utc": started_at,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_dir": str(RAW_DIR.relative_to(ROOT_DIR)),
        "processed_dir": str(PROCESSED_DIR.relative_to(ROOT_DIR)),
        "result_count": len(rows),
        "failed_count": sum(1 for row in rows if row.get("status") == "failed"),
        "results": rows,
    }
    RESULTS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_run_command(force: bool, skip_jma: bool, allow_failures: bool) -> str:
    command = ["uv", "run", "odq2026-download-external"]
    if force:
        command.append("--force")
    if skip_jma:
        command.append("--skip-jma")
    if allow_failures:
        command.append("--allow-failures")
    return " ".join(command)


def write_process_doc(
    results: Iterable[dict[str, str | int | bool]],
    started_at: str,
    force: bool,
    skip_jma: bool,
    allow_failures: bool,
) -> None:
    rows = list(results)
    failed = [row for row in rows if row.get("status") == "failed"]
    total_bytes = sum(int(row.get("bytes") or 0) for row in rows)
    downloaded_count = sum(1 for row in rows if row.get("status") in {"downloaded", "generated"})
    skipped_count = sum(1 for row in rows if row.get("status") == "skipped_existing")

    lines = [
        "# 外部数据下载过程记录",
        "",
        f"执行开始（UTC）：`{started_at}`",
        f"执行结束（UTC）：`{datetime.now(timezone.utc).isoformat()}`",
        "",
        "## 1. 执行命令",
        "",
        "```bash",
        build_run_command(force=force, skip_jma=skip_jma, allow_failures=allow_failures),
        "```",
        "",
        "如需强制重新下载并保留不可达源的失败记录：",
        "",
        "```bash",
        "uv run odq2026-download-external --force --allow-failures",
        "```",
        "",
        "## 2. 保存位置",
        "",
        "- 原始下载文件：`external_data/raw/`",
        "- 解析/整理后的派生文件：`external_data/processed/`",
        "- 下载清单：`external_data/download_inventory.csv`",
        "- 机器可读结果：`external_data/download_results.json`",
        "",
        "说明：`external_data/raw/` 和 `external_data/processed/` 已在 `.gitignore` 中排除，避免把外部大文件提交到 git；下载过程文档和 inventory 可以提交。",
        "",
        "## 3. 本次执行结果",
        "",
        f"- 数据项总数：`{len(rows)}`",
        f"- 新下载/新生成：`{downloaded_count}`",
        f"- 已存在跳过：`{skipped_count}`",
        f"- 失败：`{len(failed)}`",
        f"- 文件总大小：`{total_bytes / 1024 / 1024:.2f} MB`",
        "",
        "## 4. 下载明细",
        "",
        "| 数据ID | 状态 | 大小MB | 保存路径 | 用途 |",
        "|---|---:|---:|---|---|",
    ]
    for row in rows:
        size_mb = int(row.get("bytes") or 0) / 1024 / 1024
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{row.get('dataset_id', '')}`",
                    f"`{row.get('status', '')}`",
                    f"{size_mb:.2f}",
                    f"`{row.get('path', '')}`",
                    str(row.get("use_case", "")).replace("|", "/"),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## 5. 数据整理原则",
            "",
            "- 保留官方原始文件，不直接覆盖或改写。",
            "- 对需要日度 join 的气象数据，额外生成 `external_data/processed/jma/osaka_daily_weather_2025-04_2026-03.csv`。",
            "- e-Stat / BODIK / 大阪市 CSV 中可能混用 `UTF-8 with BOM`、`Shift_JIS`、`CP932`；后续读取时应显式指定编码或让 DuckDB 自动探测。",
            "- 国土数値情報的 GIS 文件暂保留 zip 原包，后续空间分析再按需要解压和转换。",
            "",
        ]
    )
    if failed:
        lines.extend(["## 6. 失败项", ""])
        for row in failed:
            lines.append(f"- `{row.get('dataset_id')}`: `{row.get('error')}`")
        if any("osaka_city_" in str(row.get("dataset_id")) for row in failed):
            lines.extend(
                [
                    "",
                    "补充说明：本轮大阪市 `resource.csv` 目录已下载成功，但 `mapnavi.city.osaka.lg.jp` 的三份点位 CSV 在当前运行环境中连接超时。G 空间信息中心的同名资源页会 302 跳回同一原站，因此未能绕过该连接问题。后续可在本地浏览器或日本网络环境下单独重试这三条 URL。",
                ]
            )
        lines.append("")
    else:
        lines.extend(["## 6. 失败项", "", "- 无。", ""])

    PROCESS_DOC_PATH.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Download ODQ2026 round3 external open datasets.")
    parser.add_argument("--force", action="store_true", help="Re-download files even when they already exist.")
    parser.add_argument(
        "--skip-jma",
        action="store_true",
        help="Skip JMA monthly HTML download and processed daily weather CSV generation.",
    )
    parser.add_argument(
        "--allow-failures",
        action="store_true",
        help="Write failure records but exit successfully.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ensure_dirs()
    started_at = datetime.now(timezone.utc).isoformat()
    results = download_manifest_datasets(force=args.force)
    if not args.skip_jma:
        results.extend(download_jma_osaka_daily_weather(force=args.force))
    write_inventory(results)
    write_results_json(results, started_at)
    write_process_doc(
        results,
        started_at,
        force=args.force,
        skip_jma=args.skip_jma,
        allow_failures=args.allow_failures,
    )
    failed_count = sum(1 for row in results if row.get("status") == "failed")
    print(f"Downloaded/generated/skipped {len(results)} dataset records.")
    print(f"Failed records: {failed_count}")
    print(f"Inventory: {INVENTORY_PATH.relative_to(ROOT_DIR)}")
    print(f"Process doc: {PROCESS_DOC_PATH.relative_to(ROOT_DIR)}")
    if failed_count and not args.allow_failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
