#!/usr/bin/env python3
"""Summarise a filled-in shift log: count, total and median for each number column.

    python3 summarise.py my-shift-log.csv

Works with comma- or semicolon-separated files (Numbers and Excel use semicolons
in German settings) and with decimal commas. Blank cells are skipped, so a shift
with no guess for time saved still counts for the other columns.
"""
import csv
import sys
from statistics import median

COLUMNS = ('date', 'stops_planned', 'stops_done', 'bikes_moved', 'replans', 'rough_minutes_saved', 'notes')
NUMBERS = COLUMNS[1:6]


def plural(n, word):
    return f'{n:g} {word}' if n == 1 else f'{n:g} {word}s'


def number(row, col, line):
    cell = (row.get(col) or '').strip().replace(',', '.')
    if not cell:
        return None
    try:
        return float(cell)
    except ValueError:
        raise SystemExit(f'Line {line}, column {col}: "{row[col]}" is not a number. Use digits only, or leave it blank.')


def read(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        text = f.read()
    first = text.splitlines()[0] if text.strip() else ''
    delimiter = ';' if first.count(';') > first.count(',') else ','
    reader = csv.DictReader(text.splitlines(), delimiter=delimiter)
    missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
    if missing:
        raise SystemExit(f'Missing columns: {", ".join(missing)}. Start from shift-log-template.csv.')
    rows = []
    for line, row in enumerate(reader, start=2):
        if (row.get('date') or '').strip():
            rows.append({'date': row['date'].strip(), **{c: number(row, c, line) for c in NUMBERS}})
    return rows


def main(path):
    rows = read(path)
    dates = sorted(r['date'] for r in rows)
    print(plural(len(rows), 'shift') + ' logged' + (f', {dates[0]} to {dates[-1]}' if dates else ''))
    for col in NUMBERS:
        values = [r[col] for r in rows if r[col] is not None]
        if values:
            print(f'{col}: {plural(len(values), "shift")}, total {sum(values):g}, median {median(values):g}, '
                  f'range {min(values):g} to {max(values):g}')
        else:
            print(f'{col}: no entries')
    done = [r['stops_done'] / r['stops_planned'] for r in rows
            if r['stops_done'] is not None and r['stops_planned']]
    if done:
        print(f'stops done / planned, median per shift: {median(done):.0%}')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
