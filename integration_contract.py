from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProcessingSelection:
    design_number: str
    color_names: str
    barcode: str
    journal_id: str
    base_id: str
    journal_sheet: str
    base_sheet: str
    source_link: str = ""


def build_processing_selection(
    *,
    design_number: str,
    color_names: str,
    barcode: str,
    journal_id: str,
    base_id: str,
    journal_sheet: str,
    base_sheet: str,
    source_link: str = "",
) -> ProcessingSelection:
    values = {
        "номер дизайна": design_number.strip(),
        "названия цветов": color_names.strip(),
        "номер штрихкода": barcode.strip(),
        "таблица-журнал": journal_id.strip(),
        "лист журнала": journal_sheet.strip(),
        "таблица-база": base_id.strip(),
        "лист базы": base_sheet.strip(),
    }
    missing = [label for label, value in values.items() if not value]
    if missing:
        raise ValueError(f"Заполните обязательные поля: {', '.join(missing)}.")
    if journal_id == base_id and journal_sheet == base_sheet:
        raise ValueError("Таблица-журнал и таблица-база (и их листы) не должны полностью совпадать.")
    return ProcessingSelection(
        design_number=values["номер дизайна"],
        color_names=values["названия цветов"],
        barcode=values["номер штрихкода"],
        journal_id=values["таблица-журнал"],
        base_id=values["таблица-база"],
        journal_sheet=values["лист журнала"],
        base_sheet=values["лист базы"],
        source_link=source_link.strip(),
    )