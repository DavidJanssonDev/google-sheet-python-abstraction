"""Simple live check: login -> holder -> read, write, read back, clear."""

from typing import Any, cast

from google_sheets import CredentialsManager, SheetsError, SheetsResourceHolder

SPREADSHEET_ID = "1X02CmmteB83z-D9PQ_3-ChkFM3wvIjWgztQFOvHnT04"  # the long string in the sheet's URL
KEY_FILE = "service_account.json"
CELL = "Z1"  # scratch cell on the first worksheet, cleared at the end


def main() -> None:
    manager = CredentialsManager.from_service_account(KEY_FILE)
    manager.ensure_valid()
    print("1. credentials OK")

    with SheetsResourceHolder(manager.credentials) as holder:
         meta = cast(dict[str, Any], holder.spreadsheets_get(SPREADSHEET_ID))
        title = meta["properties"]["title"]
        first = meta["sheets"][0]["properties"]["title"]
        print(f"2. read spreadsheet: {title!r}, first worksheet: {first!r}")

        rng = f"'{first}'!{CELL}"
        holder.values_update(SPREADSHEET_ID, rng, [["holder OK"]])
        print(f"3. wrote to {rng}")

        got = cast(dict[str, Any], holder.values_get(SPREADSHEET_ID, rng))
        value = got["values"][0][0]
        print(f"4. read back: {value!r}")
        assert value == "holder OK"

        holder.values_clear(SPREADSHEET_ID, rng)
        print("5. cleared. All steps passed.")


if __name__ == "__main__":
    try:
        main()
    except SheetsError as exc:
        print(f"{type(exc).__name__}: {exc}")