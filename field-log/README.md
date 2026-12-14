# Shift log template

A blank template for comparing route plans, one row per route. It holds counts and rough estimates only. Use fictional examples in this repository.

[shift-log-template.csv](shift-log-template.csv) has these columns:

| Column | What goes in it |
| --- | --- |
| `date` | The shift date, as 2027-01-05 |
| `stops_planned` | Stops on the list at the start of the shift |
| `stops_done` | Stops finished |
| `bikes_moved` | Bikes picked up or dropped off |
| `replans` | Times the route was planned again during the shift |
| `rough_minutes_saved` | An estimate in minutes against planning the same route another way. Leave it blank when there is no fair guess. |
| `notes` | Anything that changed the shift, such as a closed road, a full van or a bike that had already gone |

Leave out addresses, bike numbers, station names, colleagues and the operator's name.

On a phone, save the CSV to iCloud Drive or Google Drive and open it in Numbers or Sheets. To summarise a filled-in log:

```sh
python3 summarise.py my-shift-log.csv
```

It prints the number of shifts, the date range and the total, median and range for each number column. Blank cells are skipped. Files saved with semicolons or decimal commas, as Numbers and Excel do in German settings, work too.
