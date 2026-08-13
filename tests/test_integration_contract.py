import pytest

from integration_contract import ProcessingSelection, build_processing_selection


def test_build_processing_selection_returns_manual_fields_and_sheet_selection():
    selection = build_processing_selection(
        design_number=" 12043430K ",
        color_names=" C M P109 ",
        barcode=" 4680017929226 ",
        journal_id="journal-1",
        base_id="base-1",
        journal_sheet="Заказы",
        base_sheet="Дизайны",
        source_link=" https://drive.google.com/file/d/image-1/view ",
    )

    assert selection == ProcessingSelection(
        design_number="12043430K",
        color_names="C M P109",
        barcode="4680017929226",
        journal_id="journal-1",
        base_id="base-1",
        journal_sheet="Заказы",
        base_sheet="Дизайны",
        source_link="https://drive.google.com/file/d/image-1/view",
    )


def test_build_processing_selection_rejects_missing_manual_field():
    with pytest.raises(ValueError):
        build_processing_selection(
            design_number="",
            color_names="C M",
            barcode="123",
            journal_id="journal-1",
            base_id="base-1",
            journal_sheet="Заказы",
            base_sheet="Дизайны",
        )


def test_build_processing_selection_rejects_same_tables():
    with pytest.raises(ValueError):
        build_processing_selection(
            design_number="12043430K",
            color_names="C M",
            barcode="123",
            journal_id="same-table",
            base_id="same-table",
            journal_sheet="Лист1",
            base_sheet="Лист1",
        )
