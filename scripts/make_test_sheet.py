"""
Create (or rebuild) a worksheet full of values, formulas and formatting.

Run from the project root:   uv run python scripts/make_test_sheet.py

Use a throwaway spreadsheet: the worksheet called TITLE is deleted and rebuilt
on every run. Positions are (row, column), both 0-based, with the matching A1
range in a comment.
"""
# ===================================
#  IMPORTS
# ===================================
from collections.abc import Mapping

from google_sheets import CredentialsManager, SheetsError, SheetsResourceHolder

# ===================================
#  GERNERAL GLOBAL STUFF + TYPES
# ===================================


SPREADSHEET_ID = "1X02CmmteB83z-D9PQ_3-ChkFM3wvIjWgztQFOvHnT04"  # the long string in the sheet's URL
KEY_FILE = "service_account.json"
TITLE = "Test Data"
SHEET_ID = 91827  

type Req = dict[str, object]
type Color = dict[str, float]
type Area = dict[str, int]

# ===================================
#  COLORS + Builders
# ===================================
def rgb(red: int, green: int, blue: int) -> Color:
    return {"red": red / 255, "green": green / 255, "blue": blue / 255}

BLACK = rgb(0, 0, 0)
WHITE = rgb(255, 255, 255)
DARK = rgb(31, 56, 100)
BLUE = rgb(221, 235, 247)
GRAY = rgb(242, 242, 242)
DARK_GRAY = rgb(110, 110, 110)
GREEN = rgb(198, 239, 206)
YELLOW = rgb(255, 242, 204)
ORANGE = rgb(244, 160, 0)
RED = rgb(192, 0, 0)
LINK_BLUE = rgb(17, 85, 204)

# --------------- BUILDERS -----------------


def area(row: int, col: int, rows: int = 1, cols: int = 1) -> Area:
    """A grid range from a top-left cell (0-based) and a size."""
    return {
        "sheetId": SHEET_ID,
        "startRowIndex": row,
        "endRowIndex": row + rows,
        "startColumnIndex": col,
        "endColumnIndex": col + cols,
    }


def formated_cell(range: Area, **cell_format: object) -> Req:
    """Set only the listed format fields on a range, leaving the others alone."""
    return {
        "repeatCell": {
            "range": range,
            "cell": {"userEnteredFormat": cell_format},
            "fields": f"userEnteredFormat({','.join(cell_format)})",
        }
    }


def box(rng: Area, style: str, color: Color = BLACK, *, inner: bool = False) -> Req:
    line: Req = {"style": style, "color": color}
    request: Req = {"range": rng, "top": line, "bottom": line, "left": line, "right": line}
    if inner:
        request["innerHorizontal"] = line
        request["innerVertical"] = line
    return {"updateBorders": request}


def width(col: int, px: int, cols: int = 1) -> Req:
    return {
        "updateDimensionProperties": {
            "range": {
                "sheetId": SHEET_ID,
                "dimension": "COLUMNS",
                "startIndex": col,
                "endIndex": col + cols,
            },
            "properties": {"pixelSize": px},
            "fields": "pixelSize",
        }
    }


def height(row: int, px: int) -> Req:
    return {
        "updateDimensionProperties": {
            "range": {
                "sheetId": SHEET_ID,
                "dimension": "ROWS",
                "startIndex": row,
                "endIndex": row + 1,
            },
            "properties": {"pixelSize": px},
            "fields": "pixelSize",
        }
    }


def note(row: int, col: int, text: str) -> Req:
    return {
        "updateCells": {
            "range": area(row, col),
            "rows": [{"values": [{"note": text}]}],
            "fields": "note",
        }
    }


def validate(rng: Area, condition: Req, **extra: object) -> Req:
    return {"setDataValidation": {"range": rng, "rule": {"condition": condition, **extra}}}


def conditional(rule: Req) -> Req:
    return {"addConditionalFormatRule": {"rule": rule, "index": 0}}


def number(kind: str, pattern: str) -> Req:
    return {"type": kind, "pattern": pattern}


# ===========================================
#  the cell values (formulas start with "=")
# ===========================================

TABLE: list[list[object]] = [  # A3:F9
    ["Item", "Qty", "Price", "Total", "Date", "In stock"],
    ["Apple", 10, 1.5, "=B4*C4", "2026-11-01", True],
    ["Banana", 25, 0.25, "=B5*C5", "2026-11-05", True],
    ["Cherry", 7, 12.99, "=B6*C6", "2026-11-12", False],
    ["Date", 0, 3.2, "=B7*C7", "2026-11-20", False],
    ["Elderberry", 12, 8, "=B8*C8", "2026-11-29", True],
    ["Total", "=SUM(B4:B8)", "=AVERAGE(C4:C8)", "=SUM(D4:D8)", "=MAX(E4:E8)", "=COUNTIF(F4:F8,TRUE)"],
]

FORMULAS: list[list[object]] = [  # H3:I12
    ["Formula demo", "Result"],
    ["IF", '=IF(B4>5;"many";"few")'],
    ["VLOOKUP", '=VLOOKUP("Cherry";A4:D8;4;FALSE)'],
    ["TEXT and date", '=TEXT(E4;"dddd d mmmm yyyy")'],
    ["Concatenate", '=A4&" and "&A5'],
    ["Error value", "=1/0"],
    ["Hyperlink", '=HYPERLINK("https://developers.google.com/sheets/api";"Sheets API docs")'],
    ["Sparkline", "=SPARKLINE(B4:B8)"],
    ["Today", "=TODAY()"],
    ["Cell reference", "=D9"],
]

BLOCKS: list[tuple[str, list[list[object]]]] = [
    ("A1", [["Formatting and formula test sheet"]]),
    ("A3", TABLE),
    ("H3", FORMULAS),
    ("K3", [["ARRAYFORMULA"], ["=ARRAYFORMULA(B4:B8*2)"]]),  # spills down K4:K8
    ("A15",[
            ["Number formats"],
            ["Currency", 1234.5678],
            ["Percent", 0.256],
            ["Date", "2026-11-29"],
            ["Time", "13:45:30"],
            ["Scientific", 1234.5678],
            ["Custom text", 42],
        ],
    ),
    ("A23",[
            ["Text styles"],
            ["Bold", "Sample"],
            ["Italic", "Sample"],
            ["Underline", "Sample"],
            ["Strikethrough", "Sample"],
            ["Font and size", "Sample"],
            ["Large", "Sample"],
            ["Colour", "Sample"],
            ["Link", "Sample"],
        ],
    ),
    ("A33",[
            ["Alignment and wrapping"],
            ["Right", "text"],
            ["Centered", "text"],
            ["Wrapped", "This is a long piece of text that wraps inside its cell."],
            ["Rotated 45 degrees", "text"],
            ["Padded", "text"],
        ],
    ),
    ("H15",[
            ["Borders"],
            ["Dotted", "border"],
            [""],
            ["Dashed", "border"],
            [""],
            ["Solid", "border"],
            [""],
            ["Solid medium", "border"],
            [""],
            ["Solid thick", "border"],
            [""],
            ["Double", "border"],
        ],
    ),
    ("A40",[
            ["Data validation"],
            ["Dropdown", "Medium"],
            ["Number 0 to 100", 50],
            ["Checkbox", True],
        ],
    ),
    ("A45",[
            ["Banded range"],
            ["Name", "Score", "Grade"],
            ["Ada", 91, "A"],
            ["Linus", 78, "B"],
            ["Grace", 85, "B"],
            ["Alan", 64, "C"],
            ["Edsger", 72, "C"],
        ],
    ),
]


# ===========================================
#           Formatting requests
# ===========================================
def formatting() -> list[Req]:
    row_list: list[Req] = []

    # layout
    row_list += [width(0, 150), width(1, 220), width(2, 110, 3), width(5, 90), width(6, 30)]
    row_list += [width(7, 130), width(8, 260), width(9, 30), width(10, 130)]
    row_list += [height(0, 44), height(34, 40), height(35, 70), height(36, 80), height(37, 50)]
    row_list.append(
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": SHEET_ID,
                    "tabColor": ORANGE,
                    "gridProperties": {"frozenRowCount": 3},
                },
                "fields": "tabColor,gridProperties.frozenRowCount",
            }
        }
    )

    # title bar (merged) and main table
    row_list.append({"mergeCells": {"range": area(0, 0, 1, 6), "mergeType": "MERGE_ALL"}})  # A1:F1
    row_list.append(
        formated_cell(
            area(0, 0, 1, 6),
            backgroundColor=DARK,
            textFormat={"bold": True, "fontSize": 16, "foregroundColor": WHITE},
            horizontalAlignment="CENTER",
            verticalAlignment="MIDDLE",
        )
    )
    row_list.append(
        formated_cell(
            area(2, 0, 1, 6),  # A3:F3
            backgroundColor=BLUE,
            textFormat={"bold": True},
            horizontalAlignment="CENTER",
        )
    )
    row_list.append(formated_cell(area(3, 1, 5, 1), numberFormat=number("NUMBER", "#,##0")))  # B4:B8
    row_list.append(formated_cell(area(3, 2, 6, 2), numberFormat=number("CURRENCY", "$#,##0.00")))  # C4:D9
    row_list.append(formated_cell(area(3, 4, 6, 1), numberFormat=number("DATE", "yyyy-mm-dd")))  # E4:E9
    row_list.append(formated_cell(area(3, 5, 5, 1), horizontalAlignment="CENTER"))  # F4:F8
    row_list.append(formated_cell(area(8, 0, 1, 6), backgroundColor=GRAY, textFormat={"bold": True}))  # A9:F9
    row_list.append(box(area(2, 0, 7, 6), "SOLID", DARK_GRAY, inner=True))  # A3:F9
    row_list.append(validate(area(3, 5, 5, 1), {"type": "BOOLEAN"}))  # F4:F8 checkboxes
    row_list.append({"setBasicFilter": {"filter": {"range": area(2, 0, 6, 6)}}})  # A3:F8
    row_list += [note(2, 3, "Qty times price"), note(7, 8, "This error is intentional")]

    # conditional formatting
    row_list.append(
        conditional(
            {
                "ranges": [area(3, 3, 5, 1)],  # D4:D8
                "booleanRule": {
                    "condition": {"type": "NUMBER_GREATER", "values": [{"userEnteredValue": "50"}]},
                    "format": {"backgroundColor": GREEN, "textFormat": {"bold": True}},
                },
            }
        )
    )
    row_list.append(
        conditional(
            {
                "ranges": [area(3, 1, 5, 1)],  # B4:B8
                "gradientRule": {
                    "minpoint": {"type": "MIN", "color": WHITE},
                    "midpoint": {"type": "PERCENTILE", "value": "50", "color": YELLOW},
                    "maxpoint": {"type": "MAX", "color": ORANGE},
                },
            }
        )
    )
    row_list.append(
        conditional(
            {
                "ranges": [area(3, 0, 5, 6)],  # A4:F8
                "booleanRule": {
                    "condition": {
                        "type": "CUSTOM_FORMULA",
                        "values": [{"userEnteredValue": "=$F4=FALSE"}],
                    },
                    "format": {"textFormat": {"italic": True, "foregroundColor": DARK_GRAY}},
                },
            }
        )
    )

    # formula block and array block
    row_list.append(formated_cell(area(2, 7, 1, 2), backgroundColor=BLUE, textFormat={"bold": True}))  # H3:I3
    row_list.append(box(area(2, 7, 10, 2), "SOLID", DARK_GRAY, inner=True))  # H3:I12
    row_list.append(formated_cell(area(2, 10), backgroundColor=BLUE, textFormat={"bold": True}))  # K3
    row_list.append(box(area(2, 10, 6, 1), "SOLID", DARK_GRAY, inner=True))  # K3:K8

    # section headers
    for row in (14, 22, 32, 39, 44):  # A15, A23, A33, A40, A45
        row_list.append(formated_cell(area(row, 0, 1, 3), backgroundColor=GRAY, textFormat={"bold": True, "fontSize": 12}))
    row_list.append(formated_cell(area(14, 7, 1, 2), backgroundColor=GRAY, textFormat={"bold": True, "fontSize": 12}))  # H15:I15

    # number formats: B16:B21
    kinds = [
        number("CURRENCY", "$#,##0.00"),
        number("PERCENT", "0.00%"),
        number("DATE", "yyyy-mm-dd"),
        number("TIME", "hh:mm:ss"),
        number("SCIENTIFIC", "0.00E+00"),
        number("NUMBER", '"Qty: "0'),
    ]
    for i, kind in enumerate(kinds):
        row_list.append(formated_cell(area(15 + i, 1), numberFormat=kind))

    # text styles: B24:B31
    styles: list[Req] = [
        {"bold": True},
        {"italic": True},
        {"underline": True},
        {"strikethrough": True},
        {"fontFamily": "Courier New", "fontSize": 14},
        {"fontSize": 20},
        {"foregroundColor": RED},
        {"link": {"uri": "https://example.com"}, "foregroundColor": LINK_BLUE, "underline": True},
    ]
    for i, style in enumerate(styles):
        row_list.append(formated_cell(area(23 + i, 1), textFormat=style))

    # alignment, wrapping, rotation, padding: B34:B38
    row_list.append(formated_cell(area(33, 1), horizontalAlignment="RIGHT"))
    row_list.append(formated_cell(area(34, 1), horizontalAlignment="CENTER", verticalAlignment="MIDDLE"))
    row_list.append(formated_cell(area(35, 1), wrapStrategy="WRAP", verticalAlignment="TOP"))
    row_list.append(formated_cell(area(36, 1), textRotation={"angle": 45}))
    row_list.append(formated_cell(area(37, 1), padding={"top": 10, "right": 10, "bottom": 10, "left": 10}))
    row_list.append(box(area(37, 1), "SOLID", DARK_GRAY))

    # border styles: I16, I18, ... I26 (every other row so neighbours do not share edges)
    for i, style in enumerate(("DOTTED", "DASHED", "SOLID", "SOLID_MEDIUM", "SOLID_THICK", "DOUBLE")):
        row_list.append(box(area(15 + 2 * i, 8), style))

    # data validation: B41:B43
    options = [{"userEnteredValue": v} for v in ("Low", "Medium", "High")]
    row_list.append(validate(area(40, 1), {"type": "ONE_OF_LIST", "values": options}, showCustomUi=True, strict=True))
    between = [{"userEnteredValue": "0"}, {"userEnteredValue": "100"}]
    row_list.append(
        validate(
            area(41, 1),
            {"type": "NUMBER_BETWEEN", "values": between},
            inputMessage="Enter a number from 0 to 100",
            strict=True,
        )
    )
    row_list.append(validate(area(42, 1), {"type": "BOOLEAN"}))

    # banded rows: A46:C51
    row_list.append(
        {
            "addBanding": {
                "bandedRange": {
                    "range": area(45, 0, 6, 3),
                    "rowProperties": {
                        "headerColor": DARK,
                        "firstBandColor": WHITE,
                        "secondBandColor": BLUE,
                    },
                }
            }
        }
    )
    row_list.append(formated_cell(area(45, 0, 1, 3), textFormat={"bold": True, "foregroundColor": WHITE}))
    return row_list


# ---- run ---------------------------------------------------------------


def find_sheet_id(meta: Mapping[str, object], title: str) -> int | None:
    sheets = meta.get("sheets")
    if isinstance(sheets, list):
        for sheet in sheets:
            props = sheet.get("properties") if isinstance(sheet, dict) else None
            if isinstance(props, dict) and props.get("title") == title:
                sheet_id = props.get("sheetId")
                if isinstance(sheet_id, int):
                    return sheet_id
    return None


def main() -> None:
    manager = CredentialsManager.from_service_account(KEY_FILE)
    with SheetsResourceHolder(manager.credentials) as holder:
        old = find_sheet_id(holder.spreadsheets_get(SPREADSHEET_ID), TITLE)
        if old is not None:
            holder.batch_update(SPREADSHEET_ID, [{"deleteSheet": {"sheetId": old}}])
            print(f"1. deleted the old {TITLE!r} worksheet")

        holder.batch_update(
            SPREADSHEET_ID,
            [
                {
                    "addSheet": {
                        "properties": {
                            "sheetId": SHEET_ID,
                            "title": TITLE,
                            "gridProperties": {"rowCount": 60, "columnCount": 12},
                        }
                    }
                }
            ],
        )
        print(f"2. added worksheet {TITLE!r}")

        for anchor, rows in BLOCKS:
            holder.values_update(SPREADSHEET_ID, f"'{TITLE}'!{anchor}", rows)
        print(f"3. wrote {len(BLOCKS)} blocks of values and formulas")

        requests = formatting()
        holder.batch_update(SPREADSHEET_ID, requests)
        print(f"4. sent {len(requests)} formatting requests")

    print(f"Open it: https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/edit#gid={SHEET_ID}")


if __name__ == "__main__":
    try:
        main()
    except SheetsError as exc:
        print(f"{type(exc).__name__}: {exc}")