# Every function gets a list of records.

from statistics import mean, median, stdev

# keep recors with condition and admission type
def filter_records(records, condition, admission_type):
    result = []
    for r in records:
        # skip if not matching the condition
        if condition != "All" and r["condition"] != condition:  # "All" means no filter
            continue
        # skip if not matching the admission type
        if admission_type != "All" and r["admission_type"] != admission_type:
            continue
        result.append(r)
    return result

# search records by name
def search_name(records, text):
    text = text.strip().lower()
    found = []
    if text == "":
        return found
    for r in records:
        # skip if not matching the name 
        if text in r["name"].lower():
            found.append(r)
    return found

# calculate lowest, highest, average and median
def number_stats(records, key):
    # works for "age", "stay" and "billing" (None values are ignored)
    values = []
    for r in records:
        if r[key] is not None:  # skip missing values
            values.append(r[key])
    if len(values) == 0:
        return {}  # return empty if no values
    return {"Lowest": min(values), "Highest": max(values),
            "Average": round(mean(values), 2), "Median": median(values)}


def count_by(records, key):
    # count for how many records for each value for patients per condition
    counts = {}
    for r in records:
        # add 1 to count for this value
        counts[r[key]] = counts.get(r[key], 0) + 1
    return dict(sorted(counts.items()))

# calculate average for each group
def group_average(records, group_key, value_key):
    groups = {}
    for r in records:
        if r[value_key] is None:  # skip missing values
            continue
        if r[group_key] not in groups:
            groups[r[group_key]] = []  # create new list for this group
        groups[r[group_key]].append(r[value_key])

    averages = {}
    for group in sorted(groups):
        averages[group] = round(mean(groups[group]), 2)
    return averages

 # count records per day is more than average + 2 standard deviations
def find_outliers(records):
    values = []
    for r in records:
        if r["per_day"] is not None:  # skip none values
            values.append(r["per_day"])
    if len(values) < 2:
        return [], 0
    limit = mean(values) + 2 * stdev(values)  # need at least 2 values to calculate

    outliers = []
    for r in records:
        # record is an outlier if per_day is above the limit
        if r["per_day"] is not None and r["per_day"] > limit:
            outliers.append(r)
    return outliers, round(limit, 2)
