from typing import Any
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from functools import lru_cache
from django.conf import settings


def setup_google_sheet(sheet_id, sheet_name):
    client = GoogleSheetClient(sheet_id, sheet_name, settings.GGSHEET_JSON_CONFIG)
    worksheet = client.get_worksheet()
    headers = client.get_worksheet_headers(worksheet)
    return worksheet, headers


class GoogleSheetClient:
    def __init__(self, sheet_id: str, sheet_name: str, credentials_file: Any) -> None:
        self.sheet_id = sheet_id
        self.sheet_name = sheet_name
        self.credentials_file = credentials_file
        self.client = self._authorize()

    def _authorize(self) -> gspread.Client:
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive",
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_dict(
            self.credentials_file, scope
        )
        return gspread.authorize(creds)

    @lru_cache(maxsize=None)
    def get_worksheet(self) -> gspread.Worksheet:
        client = self._authorize()
        spreadsheet = client.open_by_key(self.sheet_id)
        return spreadsheet.worksheet(self.sheet_name)

    def get_worksheet_headers(self, worksheet: gspread.Worksheet) -> dict:
        headers = {}
        sheet_rows = worksheet.get_all_values()
        if sheet_rows:
            for index, header in enumerate(sheet_rows[0]):
                headers[header] = index
        return headers
