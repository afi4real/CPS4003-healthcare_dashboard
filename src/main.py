# Healthcare Dashboard (CPS4003)

import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import matplotlib.pyplot as plt
import data_loader
import analysis

PROJECT_FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_FILE = os.path.join(PROJECT_FOLDER, "data", "healthcare_dataset.csv")

# share across GUI functions
all_records = []
records = []
skipped_rows = 0


# formating UK currency
def money(amount):
    return f"£{amount:,.2f}"

# outputs in text area
def show(text):
    output.delete("1.0", tk.END)
    output.insert(tk.END, text)

# check for filtered data and warns if not exists
def in_data():
    if not records:
        messagebox.showwarning("No data", "Load the file or change the filter first.")
        return False
    return True

# shows if filter is applied or not
def filter_label():
    condition = condition_box.get()
    admission_type = type_box.get()
    if condition == "All" and admission_type == "All":
        return ""
    return f"({condition}, {admission_type})"

# a titled section of values to the report lines
def add_section(lines, title, values, show_money=False):
    lines.append(title)
    for name, value in values.items():
        if show_money:
            value = money(value)
        lines.append(f"   {name:<20}{value}")
    lines.append("")


# load csv, reset filter and refresh UI controls
def load_file(path):
    global all_records, records, skipped_rows
    try:
        all_records, skipped_rows = data_loader.load_data(path)
    except (FileNotFoundError, OSError, ValueError) as error:
        # shows error message
        messagebox.showerror("Could not load file", str(error))
        return

    records = all_records[:]  # star twith all record
    file_label.config(text=os.path.basename(path))  # shows filename
    # fill filter dropdowns with values from the data
    condition_box.config(values=["All"] + list(analysis.count_by(records, "condition")))
    type_box.config(values=["All"] + list(analysis.count_by(records, "admission_type")))
    condition_box.set("All")
    type_box.set("All")
    status.config(text=f"Showing {len(records)} records")
    show_info()  # display dataset

# open a file dialog
def choose_file():
    
    path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv")])
    # load until user cancels
    if path:
        load_file(path)

# apply filter
def apply_filter():
    global records
    records = analysis.filter_records(all_records, condition_box.get(), type_box.get())
    status.config(text=f"Showing {len(records)} of {len(all_records)} records")
    show("Filter applied. Choose an analysis, chart or export option.")

# reset dropdowns and reapply filters
def reset_filter():
    condition_box.set("All")
    type_box.set("All")
    apply_filter()


# show dataset
def show_info():
    if not all_records:
        messagebox.showwarning("No data", "Please load the CSV file first.")
        return

    dates = [r["admitted"] for r in all_records]  # list of admission dates
    invalid_billing = sum(1 for r in all_records if r["billing"] is None)
    lines = [
        "DATASET INFO", "",
        f"Records loaded: {len(all_records)}",
        f"Rows skipped (missing or invalid data): {skipped_rows}",
        f"Records with invalid billing: {invalid_billing}",
        # show earliest and latest admission dates in dd/mm/yyyy format
        f"Admissions from {min(dates):%d/%m/%Y} to {max(dates):%d/%m/%Y}", "",
        "Data types after loading:",
        "   age = int, billing = float, admission/discharge date = date",
        "   name, gender, condition, admission type, test result = text"
    ]
    show("\n".join(lines))

# shows overall summary
def show_summary():
    if not in_data():
        return
    lines = [f"SUMMARY {filter_label()}", "", f"Number of records: {len(records)}", ""]
    add_section(lines, "Age statistics", analysis.number_stats(records, "age"))
    add_section(lines, "Patients per condition", analysis.count_by(records, "condition"))
    add_section(lines, "Patients per admission type", analysis.count_by(records, "admission_type"))
    add_section(lines, "Patients per gender", analysis.count_by(records, "gender"))

    # show test results
    lines.append("Test results")
    for name, count in analysis.count_by(records, "test_result").items():
        percentage = count / len(records) * 100
        lines.append(f"   {name:<20}{count} ({percentage:.1f}%)")
    show("\n".join(lines))

# show length of stay analysis
def show_stay():
    if not in_data():
        return
    lines = [f"LENGTH OF STAY (days) {filter_label()}", ""]
    add_section(lines, "Stay statistics", analysis.number_stats(records, "stay"))
    add_section(lines, "Average stay by condition", analysis.group_average(records, "condition", "stay"))
    add_section(lines, "Average stay by admission type", analysis.group_average(records, "admission_type", "stay"))
    show("\n".join(lines))

# show billing data
def show_billing():
    if not in_data():
        return
    lines = [f"BILLING {filter_label()}", ""]
    add_section(lines, "Billing statistics", analysis.number_stats(records, "billing"), True)
    add_section(lines, "Average billing by condition", analysis.group_average(records, "condition", "billing"), True)
    add_section(lines, "Average billing by admission type", analysis.group_average(records, "admission_type", "billing"), True)
    add_section(lines, "Average billing per day by condition", analysis.group_average(records, "condition", "per_day"), True)
    add_section(lines, "Average billing per day by admission type", analysis.group_average(records, "admission_type", "per_day"), True)
    show("\n".join(lines))

# show admission count per year, broken down by admission type
def show_admissions():
    if not in_data():
        return
    lines = [f"ADMISSIONS PER YEAR {filter_label()}", ""]
    add_section(lines, "All admissions", analysis.count_by(records, "year"))
    # repeat per year breakdown for each admission type
    for kind in analysis.count_by(records, "admission_type"):
        selected = analysis.filter_records(records, "All", kind)
        add_section(lines, f"{kind} admissions", analysis.count_by(selected, "year"))
    lines.append("Note: the first and last year are not full years.")
    show("\n".join(lines))

# flag recors with billing per day exceeds + 2 standard deviations
def show_outliers():
    if not in_data():
        return
    outliers, limit = analysis.find_outliers(records)
    lines = [
        f"OUTLIERS {filter_label()}", "",
        f"Rule: billing per day is above {money(limit)} (average + 2 standard deviations)",
        f"{len(outliers)} records flagged out of {len(records)}", ""
    ]
    for record in outliers:
        # fixed columns for condition, admission type, stay and billing
        lines.append(
            f"{record['condition']:<14}{record['admission_type']:<11}"
            f"{record['stay']} day(s)  {money(record['billing'])}"
        )
    lines.append("\nThese are unusual values in the data, not medical conclusions.")
    show("\n".join(lines))

# search by name and show 15 reasults
def search():
    name = search_entry.get().strip()
    if not name:
        messagebox.showwarning("Search", "Please type a name to search for.")
        return

    found = analysis.search_name(all_records, name)
    lines = [f"{len(found)} patient(s) found", ""]
    for record in found[:15]:  # limits to 15 results
        # format billings and handles none values
        billing = money(record["billing"]) if record["billing"] is not None else "N/A"
        lines.extend([
            f"{record['name']}, age {record['age']}, {record['gender']}",
            f"   {record['condition']}, {record['admission_type']}, stay {record['stay']} days",
            f"   Billing: {billing}, test result: {record['test_result']}", ""
        ])
    if len(found) > 15:
        lines.append("Only the first 15 results are shown.")
    show("\n".join(lines))


# draw chart 
def bar_chart(values, title, x_label, y_label):
    plt.figure(figsize=(8, 5))
    plt.bar(list(values.keys()), list(values.values()))
    plt.title(f"{title} {filter_label()}")
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.xticks(rotation=30)  # rotate labels
    plt.tight_layout()  # prevent from cutting off labels
    plt.show()

# chart for patients per condition
def chart_conditions():
    if in_data():
        bar_chart(analysis.count_by(records, "condition"), "Patients per Condition", "Condition", "Number of patients")

# histogram of patient ages
def chart_age():
    if in_data():
        ages = [r["age"] for r in records]
        plt.figure(figsize=(8, 5))
        plt.hist(ages, bins=10, edgecolor="black")
        plt.title(f"Age of Patients {filter_label()}")
        plt.xlabel("Age (years)")
        plt.ylabel("Number of patients")
        plt.tight_layout()
        plt.show()

# chart of admissions per year
def chart_admissions():
    if in_data():
        years = analysis.count_by(records, "year")
        plt.figure(figsize=(8, 5))
        plt.plot(list(years.keys()), list(years.values()), marker="o")
        plt.title(f"Admissions per Year {filter_label()}")
        plt.xlabel("Year (first and last years may be incomplete)")
        plt.ylabel("Number of admissions")
        plt.tight_layout()
        plt.show()

# chart of average billing per condition
def chart_billing():
    if in_data():
        values = analysis.group_average(records, "condition", "billing")
        bar_chart(values, "Average Billing per Condition", "Condition", "Average billing (GBP)")

# chart of average stay per condition
def chart_stay():
    if in_data():
        values = analysis.group_average(records, "condition", "stay")
        bar_chart(values, "Average Stay per Condition", "Condition", "Average stay (days)")


# export filtered data to csv
def export_data():
    if not in_data():
        return
    path = filedialog.asksaveasfilename(
        defaultextension=".csv", filetypes=[("CSV files", "*.csv")]
    )
    if not path:  # user cancelled
        return
    try:
        data_loader.save_records(records, path)
    except OSError as error:
        messagebox.showerror("Error", f"Could not save the file: {error}")
        return
    messagebox.showinfo("Saved", f"{len(records)} records saved (names left out for privacy).")


# build the GUI

window = tk.Tk()
window.title("Healthcare Dashboard")
window.geometry("900x650")

# top bar section with file load button and label
top = tk.Frame(window)
top.pack(pady=5)
tk.Button(top, text="Load CSV file", command=choose_file).pack(side="left", padx=5)
file_label = tk.Label(top, text="No file loaded")
file_label.pack(side="left")

# filter section with condition and admission type dropdowns
filter_frame = tk.LabelFrame(window, text="Filter")
filter_frame.pack(fill="x", padx=10, pady=3)
tk.Label(filter_frame, text="Condition:").pack(side="left", padx=5)
condition_box = ttk.Combobox(filter_frame, values=["All"], state="readonly", width=14)
condition_box.set("All")
condition_box.pack(side="left")
tk.Label(filter_frame, text="Admission type:").pack(side="left", padx=5)
type_box = ttk.Combobox(filter_frame, values=["All"], state="readonly", width=12)
type_box.set("All")
type_box.pack(side="left")
tk.Button(filter_frame, text="Apply", command=apply_filter).pack(side="left", padx=5)
tk.Button(filter_frame, text="Reset", command=reset_filter).pack(side="left")
status = tk.Label(filter_frame, text="")  # shows record
status.pack(side="right", padx=10)

# search section with entry and button
search_frame = tk.LabelFrame(window, text="Search patient by name")
search_frame.pack(fill="x", padx=10, pady=3)
search_entry = tk.Entry(search_frame, width=25)
search_entry.pack(side="left", padx=5, pady=3)
tk.Button(search_frame, text="Search", command=search).pack(side="left")

# analysis section with buttons for different analyses
analysis_frame = tk.LabelFrame(window, text="Analysis")
analysis_frame.pack(fill="x", padx=10, pady=3)
for title, command in [
    ("Dataset info", show_info), ("Summary", show_summary),
    ("Length of stay", show_stay), ("Billing", show_billing),
    ("Admissions", show_admissions), ("Outliers", show_outliers)
]:
    tk.Button(analysis_frame, text=title, command=command).pack(side="left", padx=3, pady=3)

# chart section with buttons for different charts
chart_frame = tk.LabelFrame(window, text="Charts")
chart_frame.pack(fill="x", padx=10, pady=3)
for title, command in [
    ("Conditions", chart_conditions), ("Age", chart_age),
    ("Admissions", chart_admissions), ("Billing", chart_billing),
    ("Length of stay", chart_stay)
]:
    tk.Button(chart_frame, text=title, command=command).pack(side="left", padx=3, pady=3)
tk.Button(chart_frame, text="Export filtered data", command=export_data).pack(side="right", padx=10)

# output section with readable text area
output = scrolledtext.ScrolledText(window, font=("Courier", 10))
output.pack(fill="both", expand=True, padx=10, pady=5)

# load file if exists or show message to load file
if os.path.exists(DEFAULT_FILE):
    load_file(DEFAULT_FILE)
else:
    show("Click 'Load CSV file' and choose healthcare_dataset.csv")

# start the GUI event loop
window.mainloop()
