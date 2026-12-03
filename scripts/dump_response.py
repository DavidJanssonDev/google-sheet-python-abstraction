"""Save Google's responses for the test spreadsheet, for building and testing the parsers.

Run from the project root:   uv run python scripts/dump_response.py
"""

import json
from pathlib import Path

from google_sheets import CredentialsManager, SheetsResourceHolder

SPREADSHEET_ID = "1X02CmmteB83z-D9PQ_3-ChkFM3wvIjWgztQFOvHnT04"  # the long string in the sheet's URL
OUT = Path("scripts/out")

def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manager = CredentialsManager.from_service_account("service_account.json")
    with SheetsResourceHolder(manager.credentials) as holder:
        spreadsheets = holder.resource.spreadsheets()

        meta = spreadsheets.get(spreadsheetId=SPREADSHEET_ID).execute()
        (OUT / "spreadsheet_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

        grid = spreadsheets.get(spreadsheetId=SPREADSHEET_ID, includeGridData=True).execute()
        (OUT / "spreadsheet_grid.json").write_text(json.dumps(grid, indent=2), encoding="utf-8")
    print(f"Saved {OUT / 'spreadsheet_meta.json'} and {OUT / 'spreadsheet_grid.json'}")


if __name__ == "__main__":
    main()