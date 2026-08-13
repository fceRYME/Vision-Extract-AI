import re
from .logger import log

def clean_hyperlink(cell_value):
    if isinstance(cell_value, str) and cell_value.startswith("=HYPERLINK("):
        match = re.search(r'=HYPERLINK\([^;]+;\s*"([^"]+)"\)', cell_value, re.IGNORECASE)
        if not match:
            match = re.search(r'=HYPERLINK\([^,]+,\s*"([^"]+)"\)', cell_value, re.IGNORECASE)
        if match:
            return match.group(1)
    return cell_value


def move_row_to_archive(service, spreadsheet_id, main_sheet_name, main_sheet_id, archive_sheet_name, row_index, row_values):
    cleaned_row = [clean_hyperlink(val) for val in row_values]

    service.spreadsheets().values().append(
        spreadsheetId=spreadsheet_id,
        range=f"'{archive_sheet_name}'!A1",
        valueInputOption='USER_ENTERED',
        body={'values': [cleaned_row]}
    ).execute()
    log(f"Старая запись дизайна перенесена на лист '{archive_sheet_name}'.")

    delete_request = [
        {
            "deleteDimension": {
                "range": {
                    "sheetId": main_sheet_id,
                    "dimension": "ROWS",
                    "startIndex": row_index - 1,  # 0-indexed
                    "endIndex": row_index
                }
            }
        }
    ]
    service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id,
        body={"requests": delete_request}
    ).execute()
    log(f"Строка {row_index} удалена из листа '{main_sheet_name}'.")