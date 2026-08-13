from .archive_service import move_row_to_archive
from .file_access import extract_google_id, get_file_content
from .new_entry import add_row_to_sheet, cells_in_insert
from .read_file import parse_file, process_colors
from .sheet_checks import (
    ensure_archive_headers,
    ensure_date_column_exists,
    find_existing_design_row,
    get_or_create_filter_view,
    get_or_create_sheet,
    get_sheet_id_by_name,
)
from .sheet_file import find_value_in_sheet
from .logger import log


def build_design_link(file_id):
    return f"https://drive.google.com/file/d/{file_id}/view"


def content_design_by_id(service, file_id):
    content = get_file_content(service, file_id)
    designNum, barcode, colors_raw = parse_file(content)
    result_colors = process_colors(colors_raw)
    link_des = build_design_link(file_id)

    log(f"Дизайн: {designNum}")
    log(f"Баркод: {barcode}")
    log(f"Цвета: {result_colors}")

    return designNum, barcode, result_colors, link_des


def content_design_from_fields(design_num, barcode, colors_raw, source_link=""):
    design_num = str(design_num).strip()
    barcode = str(barcode).strip()
    colors_raw = str(colors_raw).strip()
    if not design_num or not barcode or not colors_raw:
        raise ValueError("Номер дизайна, штрихкод и цвета должны быть заполнены.")
    result_colors = process_colors(colors_raw)
    log(f"Дизайн: {design_num}")
    log(f"Баркод: {barcode}")
    log(f"Цвета: {result_colors}")
    return design_num, barcode, result_colors, str(source_link).strip()


def content_design(service):
    url_file = input('Ссылка на файл дизайна ')
    file_id = extract_google_id(url_file)
    if not file_id:
        raise ValueError("ID файла дизайна не найден в ссылке.")

    designNum, barcode, result_colors, _ = content_design_by_id(service, file_id)
    return designNum, barcode, result_colors, url_file


def content_one_tab_by_id(service, sheet_id, design_num, sheet_name):
    sheet_range = f"'{sheet_name}'!A:R"
    return find_value_in_sheet(service, sheet_id, sheet_range, design_num)


def content_one_tab(service, design_num):
    url_file_sheet = input('Ссылка на 1 таблицу ')
    sheet_id = extract_google_id(url_file_sheet)
    if not sheet_id:
        raise ValueError("ID первой таблицы не найден в ссылке.")
    sheet_name = input('Введите название листа первой таблицы (например, Лист1): ')
    return content_one_tab_by_id(service, sheet_id, design_num, sheet_name)


def content_second_tab_by_ids(
    sheets_service,
    drive_service,
    file_id,
    journal_id,
    base_id,
    journal_sheet,
    base_sheet,
    archive_sheet="Архив"
):
    designNum, barcode, colors, link_des = content_design_by_id(drive_service, file_id)
    return write_design_to_sheets(
        sheets_service,
        designNum,
        barcode,
        colors,
        link_des,
        journal_id,
        base_id,
        journal_sheet,
        base_sheet,
        archive_sheet,
    )


def content_second_tab_from_fields(
    sheets_service,
    design_num,
    barcode,
    colors_raw,
    journal_id,
    base_id,
    journal_sheet,
    base_sheet,
    source_link="",
    archive_sheet="Архив",
):
    designNum, barcode, colors, link_des = content_design_from_fields(
        design_num, barcode, colors_raw, source_link
    )
    return write_design_to_sheets(
        sheets_service,
        designNum,
        barcode,
        colors,
        link_des,
        journal_id,
        base_id,
        journal_sheet,
        base_sheet,
        archive_sheet,
    )


def write_design_to_sheets(
    sheets_service,
    designNum,
    barcode,
    colors,
    link_des,
    journal_id,
    base_id,
    journal_sheet,
    base_sheet,
    archive_sheet="Архив",
):
    info = content_one_tab_by_id(sheets_service, journal_id, designNum, journal_sheet)
    if info is None:
        raise ValueError(f"Дизайн {designNum} не найден в таблице-журнале.")

    info['E'] = designNum

    archive_sheet_id = get_or_create_sheet(sheets_service, base_id, archive_sheet)

    main_sheet_id = get_sheet_id_by_name(sheets_service, base_id, base_sheet)

    ensure_date_column_exists(sheets_service, base_id, base_sheet, main_sheet_id)

    ensure_archive_headers(sheets_service, base_id, base_sheet, archive_sheet)

    filter_view_id = get_or_create_filter_view(sheets_service, base_id, archive_sheet_id, designNum)

    row_idx, row_vals = find_existing_design_row(sheets_service, base_id, base_sheet, designNum)
    if row_idx is not None:
        log(f"Дизайн {designNum} уже существует в строке {row_idx}. Переносим старую запись в Архив...")
        move_row_to_archive(
            sheets_service,
            base_id,
            base_sheet,
            main_sheet_id,
            archive_sheet,
            row_idx,
            row_vals
        )

    row_list = cells_in_insert(info, barcode, colors, link_des, archive_sheet_id, filter_view_id)
    return add_row_to_sheet(sheets_service, base_id, row_list, base_sheet)


def content_second_tab(sheets_service, drive_service):
    designNum, barcode, colors, link_des = content_design(drive_service)
    info = content_one_tab(sheets_service, designNum)
    if info is None:
        raise ValueError(f"Дизайн {designNum} не найден в таблице-журнале.")
    info['E'] = designNum

    url_file_sheet2 = input('Ссылка на 2 таблицу ')
    sheet_id = extract_google_id(url_file_sheet2)
    if not sheet_id:
        raise ValueError("ID второй таблицы не найден в ссылке.")
    sheet_name2 = input('Введите название листа второй таблицы (например, Лист1): ')

    archive_sheet_name = "Архив"

    archive_sheet_id = get_or_create_sheet(sheets_service, sheet_id, archive_sheet_name)

    main_sheet_id = get_sheet_id_by_name(sheets_service, sheet_id, sheet_name2)

    ensure_date_column_exists(sheets_service, sheet_id, sheet_name2, main_sheet_id)

    ensure_archive_headers(sheets_service, sheet_id, sheet_name2, archive_sheet_name)

    filter_view_id = get_or_create_filter_view(sheets_service, sheet_id, archive_sheet_id, designNum)

    row_idx, row_vals = find_existing_design_row(sheets_service, sheet_id, sheet_name2, designNum)
    if row_idx is not None:
        log(f"Дизайн {designNum} уже существует в строке {row_idx}. Переносим старую запись в Архив...")
        move_row_to_archive(
            sheets_service,
            sheet_id,
            sheet_name2,
            main_sheet_id,
            archive_sheet_name,
            row_idx,
            row_vals
        )

    row_list = cells_in_insert(info, barcode, colors, link_des, archive_sheet_id, filter_view_id)
    return add_row_to_sheet(sheets_service, sheet_id, row_list, sheet_name2)