import pytest

from google_sheets import ModelFactories, UnexpectedResponseError

factories = ModelFactories()


def test_parses_the_real_response(meta: dict[str, object]) -> None:
    info = factories.spreadsheet.parse(meta)

    assert info.spreadsheet_id == "TEST_SPREADSHEET_ID"
    assert info.title == "TESTING_SHEET"
    assert info.locale == "sv_SE"
    assert info.time_zone == "Europe/Stockholm"
    assert info.url is not None
    assert info.url.endswith("TEST_SPREADSHEET_ID/edit")
    assert [w.title for w in info.worksheets] == ["Blad1", "Test Data"]


def test_missing_spreadsheet_id_fails() -> None:
    with pytest.raises(UnexpectedResponseError, match="spreadsheetId: required field is missing"):
        factories.spreadsheet.parse({"properties": {"title": "x"}})


def test_wrong_title_type_fails_with_its_path() -> None:
    with pytest.raises(UnexpectedResponseError, match=r"properties\.title: expected str, got int"):
        factories.spreadsheet.parse({"spreadsheetId": "a", "properties": {"title": 5}})


def test_no_sheets_key_means_no_worksheets() -> None:
    info = factories.spreadsheet.parse({"spreadsheetId": "a", "properties": {"title": "x"}})
    assert info.worksheets == ()
    assert info.url is None


def test_a_bad_worksheet_is_reported_with_its_position() -> None:
    data = {
        "spreadsheetId": "a",
        "properties": {"title": "x"},
        "sheets": [
            {"properties": {"sheetId": 0, "title": "A", "index": 0}},
            {"properties": {"sheetId": 1, "index": 1}},
        ],
    }
    with pytest.raises(
        UnexpectedResponseError, match=r"sheets\[1\]\.properties\.title: required field is missing"
    ):
        factories.spreadsheet.parse(data)