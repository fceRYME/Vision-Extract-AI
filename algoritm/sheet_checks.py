from .logger import log

def get_sheet_id_by_name(service, spreadsheet_id, sheet_name):
    spreadsheet = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    for sheet in spreadsheet.get('sheets', []):
        props = sheet.get('properties', {})
        if props.get('title') == sheet_name:
            return props.get('sheetId')
    return None


def get_or_create_sheet(service, spreadsheet_id, sheet_name="Архив"):
    sheet_id = get_sheet_id_by_name(service, spreadsheet_id, sheet_name)
    if sheet_id is not None:
        return sheet_id

    requests = [
        {
            'addSheet': {
                'properties': {
                    'title': sheet_name
                }
            }
        }
    ]
    response = service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={'requests': requests}
    ).execute()

    new_sheet_id = response['replies'][0]['addSheet']['properties']['sheetId']
    log(f"Лист '{sheet_name}' успешно создан! (ID: {new_sheet_id})")
    return new_sheet_id


def ensure_date_column_exists(service, spreadsheet_id, sheet_name, sheet_id=None):
    if sheet_id is None:
        sheet_id = get_sheet_id_by_name(service, spreadsheet_id, sheet_name)

    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{sheet_name}'!1:1"
    ).execute()
    first_row = result.get('values', [[]])[0] if result.get('values') else []

    header_b = first_row[1] if len(first_row) > 1 else ""

    if header_b.strip().upper() != "ДАТА":
        log(f"Столбец B не содержит 'ДАТА'. Вставляем новый столбец B...")

        requests = [
            {
                "insertDimension": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 1,
                        "endIndex": 2
                    },
                    "inheritFromBefore": False
                }
            }
        ]
        service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={"requests": requests}
        ).execute()

        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"'{sheet_name}'!B1",
            valueInputOption="USER_ENTERED",
            body={"values": [["ДАТА"]]}
        ).execute()
        log("Столбец B 'ДАТА' успешно добавлен.")


def ensure_archive_headers(service, spreadsheet_id, main_sheet_name, archive_sheet_name):
    archive_res = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{archive_sheet_name}'!1:1"
    ).execute()
    archive_headers = archive_res.get('values', [[]])[0] if archive_res.get('values') else []

    if not archive_headers:
        main_res = service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range=f"'{main_sheet_name}'!1:1"
        ).execute()
        main_headers = main_res.get('values', [[]])[0] if main_res.get('values') else []

        if main_headers:
            service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=f"'{archive_sheet_name}'!A1",
                valueInputOption="USER_ENTERED",
                body={"values": [main_headers]}
            ).execute()
            log(f"Заголовки из листа '{main_sheet_name}' скопированы на лист '{archive_sheet_name}'.")


def find_existing_design_row(service, spreadsheet_id, sheet_name, design_num):
    result = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{sheet_name}'!A:Z",
        valueRenderOption="FORMATTED_VALUE"
    ).execute()

    rows = result.get('values', [])
    search_term = str(design_num).strip()

    for idx, row in enumerate(rows):
        row_index = idx + 1
        for cell in row:
            cell_str = str(cell).strip()
            if search_term == cell_str:
                return row_index, row

    return None, None


def get_or_create_filter_view(service, spreadsheet_id, archive_sheet_id, design_num):
    title = f"Дизайн {design_num}"

    spreadsheet = service.spreadsheets().get(
        spreadsheetId=spreadsheet_id,
        fields="sheets(properties,filterViews)"
    ).execute()

    for sheet in spreadsheet.get('sheets', []):
        if sheet.get('properties', {}).get('sheetId') == archive_sheet_id:
            for fv in sheet.get('filterViews', []):
                if fv.get('title') == title:
                    return fv.get('filterViewId')

    requests = [
        {
            "addFilterView": {
                "filter": {
                    "title": title,
                    "range": {
                        "sheetId": archive_sheet_id
                    },
                    "criteria": {
                        "3": {
                            "condition": {
                                "type": "TEXT_EQ",
                                "values": [{"userEnteredValue": str(design_num)}]
                            }
                        }
                    }
                }
            }
        }
    ]

    response = service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={"requests": requests}
    ).execute()

    filter_view_id = response['replies'][0]['addFilterView']['filter']['filterViewId']
    log(f"Создан фильтрованный вид для дизайна {design_num} (fvid: {filter_view_id})")
    return filter_view_id