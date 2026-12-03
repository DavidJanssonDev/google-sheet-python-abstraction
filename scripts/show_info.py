from google_sheets import CredentialsManager, ModelFactories, SheetsResourceHolder

SPREADSHEET_ID = "PASTE_YOUR_SPREADSHEET_ID"

manager = CredentialsManager.from_service_account("service_account.json")
with SheetsResourceHolder(manager.credentials) as holder:
    info = ModelFactories().spreadsheet.parse(holder.spreadsheets_get(SPREADSHEET_ID))

print(f"{info.title} ({info.locale}, {info.time_zone})")
for sheet in info.worksheets:
    size = f"{sheet.grid.row_count}x{sheet.grid.column_count}" if sheet.grid else "no grid"
    tab = sheet.tab_color.hex if sheet.tab_color else "-"
    print(f"  [{sheet.index}] {sheet.title!r} id={sheet.sheet_id} {size} tab={tab}")