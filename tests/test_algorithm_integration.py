from types import SimpleNamespace

import pytest

import core_processor
from algoritm import run_scripts


def test_content_design_from_fields_normalizes_values_and_colors():
    design_num, barcode, colors, link = run_scripts.content_design_from_fields(
        " 12043430K ",
        " 4680017929226 ",
        "C, M; P109",
        " https://drive.google.com/file/d/image-1/view ",
    )

    assert design_num == "12043430K"
    assert barcode == "4680017929226"
    assert colors == {"C": "C", "M": "M", "P109": "P109", "Y": "", "K": ""}
    assert link == "https://drive.google.com/file/d/image-1/view"


def test_content_second_tab_from_fields_passes_manual_values_to_writer(monkeypatch):
    calls = {}

    def fake_writer(*args):
        calls["args"] = args
        return {"updates": {"updatedRange": "Дизайны!A2:L2"}}

    monkeypatch.setattr(run_scripts, "write_design_to_sheets", fake_writer)
    sheets = object()
    result = run_scripts.content_second_tab_from_fields(
        sheets,
        "12043430K",
        "4680017929226",
        "C M",
        "journal-id",
        "base-id",
        "Заказы",
        "Дизайны",
        "https://drive.google.com/file/d/image-1/view",
    )

    assert result["updates"]["updatedRange"] == "Дизайны!A2:L2"
    assert calls["args"][:5] == (
        sheets,
        "12043430K",
        "4680017929226",
        {"C": "C", "M": "M", "Y": "", "K": ""},
        "https://drive.google.com/file/d/image-1/view",
    )
    assert calls["args"][5:9] == ("journal-id", "base-id", "Заказы", "Дизайны")


def test_manual_fields_are_required():
    with pytest.raises(ValueError, match="должны быть заполнены"):
        run_scripts.content_design_from_fields("", "123", "C")


def test_write_design_raises_when_design_not_found(monkeypatch):
    monkeypatch.setattr(run_scripts, "content_one_tab_by_id", lambda *args: None)
    with pytest.raises(ValueError, match="не найден"):
        run_scripts.write_design_to_sheets(
            object(),
            "12043430K",
            "4680017929226",
            {"C": "C", "M": "", "Y": "", "K": ""},
            "",
            "journal-id",
            "base-id",
            "Заказы",
            "Дизайны",
        )


def test_core_processor_returns_gui_message(monkeypatch):
    monkeypatch.setattr(
        core_processor,
        "build_google_services",
        lambda: SimpleNamespace(sheets="sheets", drive="drive"),
    )
    monkeypatch.setattr(
        core_processor,
        "content_second_tab_from_fields",
        lambda *args: {"updates": {"updatedRange": "Дизайны!A5:L5"}},
    )

    message = core_processor.run_full_processing(
        "12043430K",
        "4680017929226",
        "C M",
        "journal-id",
        "base-id",
        "Заказы",
        "Дизайны",
    )
    assert message == "Строка добавлена в таблицу-базу: Дизайны!A5:L5"


def test_core_processor_uses_supplied_services_without_reauth(monkeypatch):
    services = SimpleNamespace(sheets="existing-sheets", drive="existing-drive")
    calls = {}

    def fail_build_google_services():
        raise AssertionError("build_google_services should not be called")

    def fake_content_second_tab_from_fields(*args):
        calls["args"] = args
        return {"updates": {"updatedRange": "Дизайны!A7:L7"}}

    monkeypatch.setattr(core_processor, "build_google_services", fail_build_google_services)
    monkeypatch.setattr(
        core_processor,
        "content_second_tab_from_fields",
        fake_content_second_tab_from_fields,
    )

    message = core_processor.run_full_processing(
        "12043430K",
        "4680017929226",
        "C M",
        "journal-id",
        "base-id",
        "Заказы",
        "Дизайны",
        "",
        services,
    )

    assert calls["args"] == (
        "existing-sheets",
        "12043430K",
        "4680017929226",
        "C M",
        "journal-id",
        "base-id",
        "Заказы",
        "Дизайны",
        "",
    )
    assert message == "Строка добавлена в таблицу-базу: Дизайны!A7:L7"
