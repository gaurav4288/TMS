import csv
import json
from io import TextIOWrapper
from openpyxl import load_workbook


def parse_csv(file):
    decoded = TextIOWrapper(file, encoding="utf-8")
    reader = csv.DictReader(decoded)
    return list(reader)


def parse_json(file):
    return json.load(file)


def parse_excel(file):
    wb = load_workbook(file)
    sheet = wb.active
    headers = [cell.value for cell in sheet[1]]

    users = []
    for row in sheet.iter_rows(min_row=2, values_only=True):
        users.append(dict(zip(headers, row)))
    return users
