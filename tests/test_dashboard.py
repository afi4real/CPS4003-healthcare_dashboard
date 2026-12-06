# testing dashboard

import os
import sys
import csv
import pytest

# find the project folder and add src folder to path so test import data_loader and analysis
PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_FOLDER, "src"))

import data_loader
import analysis

# headers as csv file
HEADER = ["Name", "Age", "Gender", "Blood Type", "Medical Condition", "Date of Admission", "Doctor",
          "Hospital", "Insurance Provider", "Billing Amount", "Room Number", "Admission Type",
          "Discharge Date", "Medication", "Test Results"]
#path to real data 
REAL_FILE = os.path.join(PROJECT_FOLDER, "data", "healthcare_dataset.csv")

# build a valid data row
def good_row():
    return ["bobby JACKSON", "30", "Male", "B-", "Cancer", "31/01/2024", "Dr X", "Hospital",
            "Aetna", "£1,000.50", "328", "Urgent", "02/02/2024", "Aspirin", "Normal"]

# write a csv file with the given rows
def write_csv(path, rows):
    with open(path, "w", newline="", encoding="cp1252") as file:
        writer = csv.writer(file)
        writer.writerow(HEADER)
        writer.writerows(rows)

# build a fake record with optional changes
def make_record(**changes):
    record = {"name": "Bobby", "age": 30, "gender": "Male", "condition": "Cancer",
              "admission_type": "Urgent", "test_result": "Normal", "year": 2024,
              "stay": 5, "billing": 1000.0, "per_day": 200.0}
    record.update(changes)
    return record


#  test if the money text is converted 
def test_billing_formats():
    assert data_loader.clean_billing("£18,856.28") == 18856.28
    assert data_loader.clean_billing("14238.31781") == 14238.32

# test the money text is invalid and returns None
def test_billing_invalid():
    assert data_loader.clean_billing("-£502.51") is None
    assert data_loader.clean_billing("abc") is None

# test a valid row loads correctly
def test_good_row_loads_and_is_cleaned(tmp_path):
    path = tmp_path / "a.csv"  # trmporary file path for test
    write_csv(path, [good_row()])
    records, skipped = data_loader.load_data(str(path))
    assert skipped == 0
    assert records[0]["name"] == "Bobby Jackson" # title case applied
    assert records[0]["stay"] == 2  
    assert records[0]["per_day"] == 500.25
    assert records[0]["year"] == 2024

# test with row with wrong data
def test_bad_rows_are_skipped(tmp_path):
    bad_age = good_row(); bad_age[1] = "abc"
    bad_date = good_row(); bad_date[5] = "2024-01-31"
    wrong_order = good_row(); wrong_order[12] = "01/01/2024"  # discharge before admission
    missing = good_row(); missing[4] = ""  # empty condition
    path = tmp_path / "b.csv"
    write_csv(path, [good_row(), bad_age, bad_date, wrong_order, missing])
    records, skipped = data_loader.load_data(str(path))
    assert len(records) == 1
    assert skipped == 4

# test that a missing file raises FileNotFoundError
def test_file_not_found():
    with pytest.raises(FileNotFoundError):
        data_loader.load_data("nothing_here.csv")

# test that missing column raises ValueError
def test_missing_column(tmp_path):
    path = tmp_path / "c.csv"
    path.write_text("Name,Age\nBob,30\n")
    with pytest.raises(ValueError):
        data_loader.load_data(str(path))

# test if an empty file raises ValueError
def test_empty_file(tmp_path):
    path = tmp_path / "d.csv"
    path.write_text("")
    with pytest.raises(ValueError):
        data_loader.load_data(str(path))

# test real dataset
@pytest.mark.skipif(not os.path.exists(REAL_FILE), reason="csv not found")
def test_real_file():
    records, skipped = data_loader.load_data(REAL_FILE)
    assert len(records) == 499
    assert skipped == 0

# test lowest, highest and average and median
def test_number_stats():
    records = [make_record(age=20), make_record(age=30), make_record(age=70)]
    stats = analysis.number_stats(records, "age")
    assert stats["Lowest"] == 20
    assert stats["Highest"] == 70
    assert stats["Median"] == 30
    assert stats["Average"] == 40

# test if empty values are ignored in stats
def test_number_stats_ignores_none():
    records = [make_record(billing=100.0), make_record(billing=None), make_record(billing=300.0)]
    assert analysis.number_stats(records, "billing")["Average"] == 200.0

# test if empty list gives empty result
def test_number_stats_empty():
    assert analysis.number_stats([], "age") == {}

# test counting records per value
def test_count_by():
    records = [make_record(year=2020), make_record(year=2021), make_record(year=2020)]
    assert analysis.count_by(records, "year") == {2020: 2, 2021: 1}

# test average for each group
def test_group_average():
    records = [make_record(condition="Cancer", stay=10), make_record(condition="Cancer", stay=20),
               make_record(condition="Asthma", stay=4)]
    assert analysis.group_average(records, "condition", "stay") == {"Asthma": 4, "Cancer": 15}


# test name search
def test_search():
    records = [make_record(name="Bobby Jackson"), make_record(name="Anna Lee")]
    assert len(analysis.search_name(records, "JACK")) == 1
    assert analysis.search_name(records, "zzz") == []
    assert analysis.search_name(records, "  ") == []

# test filtering by condition and admission type
def test_filter():
    records = [make_record(condition="Cancer", admission_type="Urgent"),
               make_record(condition="Cancer", admission_type="Elective"),
               make_record(condition="Asthma", admission_type="Urgent")]
    assert len(analysis.filter_records(records, "All", "All")) == 3
    assert len(analysis.filter_records(records, "Cancer", "All")) == 2
    assert len(analysis.filter_records(records, "Cancer", "Urgent")) == 1
    assert analysis.filter_records(records, "Diabetes", "All") == []


# test outlier detection
def test_outliers():
    records = []
    for i in range(20):
        records.append(make_record(per_day=100.0 + i))
    records.append(make_record(per_day=5000.0))
    outliers, limit = analysis.find_outliers(records)
    assert len(outliers) == 1
    assert outliers[0]["per_day"] == 5000.0

# test outlier detection with no records
def test_outliers_one_record():
    assert analysis.find_outliers([make_record()]) == ([], 0)

# test exporting to produce csv file
def test_export(tmp_path):
    path = tmp_path / "out.csv"
    source = tmp_path / "in.csv"
    write_csv(source, [good_row()])
    records, skipped = data_loader.load_data(str(source))
    data_loader.save_records(records, str(path))
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 1
    assert "Name" not in rows[0]
    assert rows[0]["Admission Date"] == "31/01/2024"

# test that saving a wrong folder raises error
def test_export_bad_folder():
    with pytest.raises(OSError):
        data_loader.save_records([], "/no_such_folder/out.csv")
