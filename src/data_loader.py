# loads and cleans the csv file, and saves results

import csv
from datetime import datetime

REQUIRED = ["Name", "Age", "Gender", "Medical Condition", "Date of Admission",
            "Billing Amount", "Admission Type", "Discharge Date", "Test Results"]

# columns the file must have
def clean_billing(text):
    # formatting billling amounts
    text = text.replace("£", "").replace(",", "").strip()  # remove £ and commas
    try:
        amount = float(text)  # convert to decimal
    except ValueError:
        return None
    if amount < 0:
        return None # skip negative values
    return round(amount, 2)

# check if needed columns are missing or empty
def is_missing(row):
    for column in REQUIRED:
        if row[column] is None or row[column].strip() == "":
            return True  # missing or empty columns
    return False  #all columns are present and not empty

# load csv file and format data
def load_data(filename):
    records = []
    skipped = 0  # count of rows skipped

    # file contains non-ASCII characters, so use encoding cp1252 (Windows-1252)
    with open(filename, "r", newline="", encoding="cp1252") as file:
        reader = csv.DictReader(file)  # read rows as dictionaries
        if reader.fieldnames is None:
            raise ValueError("the file is empty")
        for column in REQUIRED:
            if column not in reader.fieldnames:
                raise ValueError("missing column: " + column)

        for row in reader:
            # skip rows with empty fields
            if is_missing(row):
                skipped += 1
                continue
            # convert ages and dates and skip for invalid values
            try:
                age = int(row["Age"])
                admitted = datetime.strptime(row["Date of Admission"], "%d/%m/%Y")
                discharged = datetime.strptime(row["Discharge Date"], "%d/%m/%Y")
            except ValueError:
                skipped += 1
                continue
            # calculate length of stay and skip for invalid values
            stay = (discharged - admitted).days
            # skip impossible values
            if age < 0 or age > 120 or stay < 0:
                skipped += 1
                continue

            # calculate billing per day
            billing = clean_billing(row["Billing Amount"])
            if billing is None:
                per_day = None
            else:
                per_day = round(billing / max(stay, 1), 2)   # same day stay counts as 1 day
            # create record with formatted values
            record = {
                "name": row["Name"].strip().title(),  # remove spaces and capitalize first letters
                "age": age,
                "gender": row["Gender"].strip().title(),
                "condition": row["Medical Condition"].strip().title(),
                "admission_type": row["Admission Type"].strip().title(),
                "test_result": row["Test Results"].strip().title(),
                "admitted": admitted,
                "discharged": discharged,
                "year": admitted.year,  # years for yearly charts
                "stay": stay,
                "billing": billing,
                "per_day": per_day,
            }
            records.append(record)

    return records, skipped

# save records to csv file
# name of the file is passed as a parameter
def save_records(records, filename):
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        # write header row
        writer.writerow(["Age", "Gender", "Condition", "Admission Type", "Admission Date",
                         "Discharge Date", "Stay (days)", "Billing (GBP)", "Test Result"])
        # write each record as a row
        for r in records:
            writer.writerow([r["age"], r["gender"], r["condition"], r["admission_type"],
                             r["admitted"].strftime("%d/%m/%Y"), r["discharged"].strftime("%d/%m/%Y"),
                             r["stay"], r["billing"], r["test_result"]])
