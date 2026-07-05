from __future__ import annotations

import csv
from pathlib import Path

from openpyxl import load_workbook

from .config import DICT_DIR, H2O_DICT_PATH, NANKAI_DICT_PATH


def extract_data_dictionary(workbook_path: Path, sheet_to_dataset: dict[str, str], output_name: str) -> Path:
    workbook = load_workbook(workbook_path, read_only=True, data_only=True)
    output_path = DICT_DIR / output_name
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "dataset_id",
                "sheet_name",
                "column_no",
                "physical_name",
                "logical_name",
                "description_example",
                "pk_flag",
                "not_null_flag",
                "data_type",
                "notes",
            ]
        )
        for sheet_name, dataset_id in sheet_to_dataset.items():
            sheet = workbook[sheet_name]
            rows = sheet.iter_rows(values_only=True)
            start = False
            for row in rows:
                values = ["" if value is None else str(value).strip() for value in row[:10]]
                if not start and values[:8] == ["No.", "物理名", "論理名", "説明・例", "PK", "NOT NULL", "データ型", "備考・処理等"]:
                    start = True
                    continue
                if not start:
                    continue
                if not any(values[:4]):
                    continue
                if not values[0].isdigit():
                    continue
                writer.writerow(
                    [
                        dataset_id,
                        sheet_name,
                        values[0],
                        values[1],
                        values[2],
                        values[3],
                        values[4],
                        values[5],
                        values[6],
                        values[7],
                    ]
                )
    return output_path


def export_dictionaries() -> list[Path]:
    outputs = []
    outputs.append(
        extract_data_dictionary(
            H2O_DICT_PATH,
            {"食品MS": "H2O_FoodMS", "食品TR": "H2O_POS", "百貨店MS": "H2O_HyakkatenMS", "百貨店TR": "H2O_HyakkatenTR"},
            "h2o_data_dictionary.csv",
        )
    )
    outputs.append(
        extract_data_dictionary(
            NANKAI_DICT_PATH,
            {"IC磁気OD": "NANKAI_IC", "QRデジタル": "NANKAI_QR", "Visaタッチ": "NANKAI_VISA"},
            "nankai_data_dictionary.csv",
        )
    )
    combined_path = DICT_DIR / "combined_data_dictionary.csv"
    with combined_path.open("w", encoding="utf-8", newline="") as out_handle:
        writer = csv.writer(out_handle)
        writer.writerow(
            [
                "dataset_id",
                "sheet_name",
                "column_no",
                "physical_name",
                "logical_name",
                "description_example",
                "pk_flag",
                "not_null_flag",
                "data_type",
                "notes",
            ]
        )
        for path in outputs:
            with path.open("r", encoding="utf-8", newline="") as in_handle:
                reader = csv.reader(in_handle)
                next(reader, None)
                writer.writerows(reader)
    outputs.append(combined_path)
    return outputs
