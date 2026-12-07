# Healthcare Dashboard

A Python healthcare data dashboard developed for the CPS4003 assessment.

## Features

- Load and check healthcare records from a CSV file
- Search and filter patient records
- Calculate basic statistics
- Analyse admissions, billing and length of stay
- Display charts
- Export filtered records to CSV

## Requirements

- Python 3.12 or later
- Matplotlib
- Tkinter (included with most Python installations)

## Installation

Install the required packages:

```bash
pip install -r requirements.txt
```

## Run the dashboard

From the project folder, run:

```bash
python src/main.py
```

## Run the tests

From the project folder, run:

```bash
python -m pytest -v
```

## Dataset

The application uses `data/healthcare_dataset.csv` by default. You can also load another CSV file using the dashboard.
