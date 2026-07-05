from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EDA_DIR = ROOT / "eda"
OUTPUT_DIR = EDA_DIR / "output"
TABLES_DIR = OUTPUT_DIR / "tables"
DICT_DIR = TABLES_DIR / "dictionaries"
FIGURES_DIR = OUTPUT_DIR / "figures"
DB_PATH = OUTPUT_DIR / "odq2026_eda.duckdb"

H2O_TR_PATH = ROOT / "H2Oリテイリング様" / "大阪公立大学データコンペ_食品スーパー_匿名後.csv"
H2O_MS_PATH = ROOT / "H2Oリテイリング様" / "FoodMS.csv"
H2O_DICT_PATH = ROOT / "H2Oリテイリング様" / "【定義書】大学生コンペデータ抽出_購買履歴.xlsx"
NANKAI_DICT_PATH = ROOT / "NANKAI様" / "【定義書】大学生コンペデータ抽出_NANKAI.xlsx"
NANKAI_IC_GLOB = ROOT / "NANKAI様" / "IC_磁気" / "*.csv"
NANKAI_VISA_GLOB = ROOT / "NANKAI様" / "タッチ決済" / "*.csv"
NANKAI_QR_GLOB = ROOT / "NANKAI様" / "QR" / "*.csv"


def ensure_dirs() -> None:
    for path in (OUTPUT_DIR, TABLES_DIR, DICT_DIR, FIGURES_DIR):
        path.mkdir(parents=True, exist_ok=True)
