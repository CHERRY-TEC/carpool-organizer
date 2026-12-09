# RideTogether — Day Scholar Carpool Organizer

Two versions of the same project live here: a **terminal app** (`cli.py`) and a **browser app** (`index.html`). Both use the same grouping rules and save data locally.

## One-file version

`carpool_organizer.py` is a complete standalone copy of the terminal app. Copy only that file anywhere, open it in VS Code, and run it — it needs no other project files, no install and no internet.

```powershell
python carpool_organizer.py
```

## Run in the terminal (recommended)

```powershell
cd C:\Users\HANMANTH\carpool-organizer
python cli.py
```

No installation or third-party packages are needed — Python 3 is enough. Pick **10** to load sample data, then **5** to print the carpool groups, and **9 > 2** to switch on nearby-area matching.

The terminal app saves to `carpool_data.json` and writes exports next to it:

- `carpool-students.csv` — the roster
- `carpool-groups.csv` — the final car plan
- `carpool-groups.txt` — a printable group report

## Run in the browser

Open `index.html` directly in a browser, or serve it:

```powershell
python -m http.server 8000
```

Then visit `http://localhost:8000`. The `localhost` address is needed for the "Use my current location" button to work.

## Features (both versions)

| Requirement | Where it lives |
| --- | --- |
| Students with area and timing | Add form / menu option 1: name, area, pickup time, driver or rider, seats, optional lat/lng |
| Group by area and time window | Areas are grouped, then pickup times are clustered within a configurable window (default 15 min) |
| Driver and seats | Drivers are picked from each group by largest seat count; riders fill up to the seat limit. Groups with no driver are flagged "Needs driver" |
| Print carpool groups | Terminal: option 5 prints to screen, option 6 saves a TXT report. Browser: **Print groups** button |
| Save to CSV | Terminal: options 7 and 8. Browser: **Students CSV** and **Groups CSV** buttons |
| Level up: real coordinates | Enter lat/lng per student (or geolocate in the browser), enable nearby matching, and choose a radius in km. Haversine distance merges close areas |

## Files

- `cli.py` — terminal app (standard library only)
- `index.html`, `styles.css`, `app.js` — browser app
- `Carpool_Organizer_Presentation_v2.pptx` — hackathon presentation built from the Python Hackathon template (overflow-corrected version)
- `logic-test.cjs` — headless sanity check of the browser grouping engine (`node logic-test.cjs`)

## Notes

- Times are minutes from midnight, so a 15-minute window groups 07:45, 07:50 and 08:00.
- With nearby matching off, grouping uses exact area names (case-insensitive).
- Groups that still need a driver are shown explicitly so the students can resolve them.
