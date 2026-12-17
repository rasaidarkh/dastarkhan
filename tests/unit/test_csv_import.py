import pandas as pd
import pytest

from dastarkhan.adapters.csv_import import ImportProblems, read_rows
from dastarkhan.schemas import GuestRow

HEADER = "guest_id,attending,companions,language,kin_group,age_group\n"


def problems(tmp_path, text):
    file = tmp_path / "guests.csv"
    file.write_text(text, encoding="utf-8")
    with pytest.raises(ImportProblems) as error:
        read_rows(file, GuestRow)
    return error.value.problems


def test_errors_name_row_and_column(tmp_path):
    rows = ["G1,yes,0,kk,friends,", "G2,yes,9,kk,xyz,", "G3,yes,,kk,other,", "G4,no,,,other,"]
    found = problems(tmp_path, HEADER + "\n".join(rows))
    assert found[0].startswith("guests.csv, row 3, column companions: ")
    assert found[1].startswith(
        "guests.csv, row 3, column kin_group: 'xyz' is not allowed; allowed values: 'ozhurty'"
    )
    assert found[2] == "guests.csv, row 4, companions is required when attending is 'yes'"
    assert found[3] == "guests.csv, row 5, column language: a value is required"
    assert len(found) == 4


def test_unknown_column_is_reported(tmp_path):
    found = problems(tmp_path, "guest_id,attending,language,kin_group,kin\nG1,no,kk,other,x\n")
    assert found == ["guests.csv, row 2, column kin: unknown column"]


def test_excel_and_dash_variants(tmp_path):
    file = tmp_path / "guests.xlsx"
    row = ["G1", "yes", "0", "kk", "friends", "18–35"]
    pd.DataFrame([row], columns=HEADER.strip().split(",")).to_excel(file, index=False)
    assert read_rows(file, GuestRow)[0].age_group == "18-35"
