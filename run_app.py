# RideTogether - Carpool Organizer (single file, works in VS Code)
# Run: python run_app.py
#

"""RideTogether - Day Scholar Carpool Organizer (terminal version).

Runs entirely in the terminal with no third-party packages.
Usage:  python cli.py
"""

import csv
import json
import math
import os
import re
import sys

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "carpool_data.json")

DEFAULTS = {
    "students": [],
    "settings": {"time_window": 15, "use_coordinates": False, "radius_km": 2.0},
}

SAMPLE = [
    ("Ananya Rao", "Green Valley", "07:45", "driver", 3, 17.3850, 78.4867),
    ("Rahul Verma", "Green Valley Extension", "07:50", "rider", 0, 17.3870, 78.4890),
    ("Meera Iyer", "Green Valley", "08:00", "rider", 0, 17.3855, 78.4871),
    ("Kabir Shah", "Sunshine Colony", "07:55", "driver", 4, 17.4400, 78.3800),
    ("Priya Nair", "Sunshine Colony", "08:05", "rider", 0, 17.4402, 78.3810),
    ("Arjun Das", "Sunshine Colony", "08:10", "rider", 0, 17.4398, 78.3795),
    ("Sneha Kulkarni", "Rose Park", "08:30", "driver", 2, 17.5300, 78.4300),
    ("Vikram Reddy", "Lake View", "08:35", "rider", 0, 17.5315, 78.4320),
    ("Ishita Bose", "Rose Park", "08:45", "rider", 0, 17.5304, 78.4308),
    ("Neel Patil", "Lake View", "09:15", "rider", 0, 17.5318, 78.4325),
    ("Tara Menon", "Hill Crest", "08:40", "rider", 0, None, None),
    ("Dev Malhotra", "Hill Crest", "08:42", "rider", 0, None, None),
]


# -------------------- Storage --------------------
def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        data.setdefault("students", [])
        settings = dict(DEFAULTS["settings"])
        settings.update(data.get("settings", {}))
        data["settings"] = settings
        return data
    except (OSError, ValueError):
        return json.loads(json.dumps(DEFAULTS))


def save_data(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError as e:
        print("Could not save data: %s" % e)


# -------------------- Helpers --------------------
def parse_time(value):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", str(value).strip())
    if not m:
        return None
    h, minute = int(m.group(1)), int(m.group(2))
    if h > 23 or minute > 59:
        return None
    return h * 60 + minute


def fmt_time(mins):
    mins %= 1440
    return "%02d:%02d" % (mins // 60, mins % 60)


def norm_area(value):
    return " ".join(str(value).strip().lower().split())


def title_area(value):
    return " ".join(str(value).strip().split())


def haversine(a, b):
    radius = 6371.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dlat = math.radians(b[0] - a[0])
    dlng = math.radians(b[1] - a[1])
    h = (math.sin(dlat / 2) ** 2 +
         math.cos(p1) * math.cos(p2) * math.sin(dlng / 2) ** 2)
    return 2 * radius * math.asin(math.sqrt(h))


def ask(prompt, default=""):
    try:
        value = input(prompt)
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        sys.exit(0)
    return value.strip() if value.strip() else default


def ask_int(prompt, default, low, high):
    while True:
        raw = ask(prompt + " [%s]: " % default, str(default))
        try:
            value = int(raw)
        except ValueError:
            print("Please enter a whole number.")
            continue
        if low <= value <= high:
            return value
        print("Enter a number between %s and %s." % (low, high))


def ask_float(prompt, default, low, high):
    while True:
        raw = ask(prompt + " [%s]: " % default, str(default))
        try:
            value = float(raw)
        except ValueError:
            print("Please enter a number.")
            continue
        if low <= value <= high:
            return value
        print("Enter a number between %s and %s." % (low, high))


def ask_time(prompt):
    while True:
        raw = ask(prompt)
        if parse_time(raw) is not None:
            return fmt_time(parse_time(raw))
        print("Use HH:MM (24-hour), e.g. 08:15.")


def ask_optional_coord(label):
    raw = ask("%s (press Enter to skip): " % label)
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError:
        print("Invalid number - skipping this coordinate.")
        return None
    return value


def pause():
    try:
        input("\nPress Enter to continue...")
    except (EOFError, KeyboardInterrupt):
        print()


# -------------------- Grouping engine --------------------
def cluster_areas(students, settings):
    by_area = {}
    for s in students:
        by_area.setdefault(norm_area(s["area"]), []).append(s)

    def centroid(names):
        pts = [s for s in by_area[names]
               if s.get("lat") is not None and s.get("lng") is not None]
        if not pts:
            return None
        return (sum(p["lat"] for p in pts) / len(pts),
                sum(p["lng"] for p in pts) / len(pts), len(pts))

    clusters = []
    names = sorted(by_area)
    ordered = [n for n in names if centroid(n)] + [n for n in names if not centroid(n)]
    for name in ordered:
        point = centroid(name)
        target = None
        if point and settings["use_coordinates"]:
            target = next((c for c in clusters if c["point"] and
                           haversine(c["point"][:2], point[:2]) <= settings["radius_km"]), None)
        else:
            target = next((c for c in clusters if name in c["areas"]), None)

        members = by_area[name]
        if target:
            target["areas"].append(name)
            target["students"].extend(members)
            if point and target["point"]:
                old = target["point"]
                total = old[2] + point[2]
                target["point"] = (
                    (old[0] * old[2] + point[0] * point[2]) / total,
                    (old[1] * old[2] + point[1] * point[2]) / total,
                    total,
                )
        else:
            clusters.append({"areas": [name], "students": list(members), "point": point})
    return clusters


def cluster_by_time(students, window):
    groups = []
    for s in sorted(students, key=lambda x: parse_time(x["time"])):
        mins = parse_time(s["time"])
        if groups and mins - groups[-1]["start"] <= window:
            groups[-1]["students"].append(s)
            groups[-1]["end"] = max(groups[-1]["end"], mins)
        else:
            groups.append({"start": mins, "end": mins, "students": [s]})
    return groups


def assign_cars(members):
    riders = [s for s in members if s["role"] != "driver"]
    drivers = sorted((s for s in members if s["role"] == "driver" and s.get("seats", 0) >= 1),
                     key=lambda s: s["seats"], reverse=True)
    waiting = list(riders)
    cars = []
    for d in drivers:
        if not waiting:
            break
        take = min(int(d["seats"]), len(waiting))
        cars.append({"driver": d, "riders": waiting[:take]})
        waiting = waiting[take:]
    if waiting:
        cars.append({"driver": None, "riders": waiting})
    if not cars and drivers:
        cars.append({"driver": drivers[0], "riders": []})
    return cars


def build_groups(data):
    settings = data["settings"]
    result = []
    for cluster in cluster_areas(data["students"], settings):
        time_groups = []
        for tg in cluster_by_time(cluster["students"], settings["time_window"]):
            tg = dict(tg)
            tg["cars"] = assign_cars(tg["students"])
            time_groups.append(tg)
        result.append({"areas": cluster["areas"], "time_groups": time_groups})
    return result


# -------------------- Display --------------------
def group_lines(groups, settings, plain=False):
    cars = [c for g in groups for t in g["time_groups"] for c in t["cars"]]
    lines = []
    lines.append("=" * 62)
    lines.append("  RIDETOGETHER - CARPOOL PLAN")
    lines.append("=" * 62)
    students = _current_data["students"] if _current_data else []
    lines.append("Students: %d | Drivers: %d | Cars: %d | Need driver: %d" % (
        len(students),
        sum(1 for s in students if s["role"] == "driver"),
        len(cars),
        sum(1 for c in cars if not c["driver"]),
    ))
    lines.append("Window: %d min | Nearby matching: %s%s" % (
        settings["time_window"],
        "ON" if settings["use_coordinates"] else "OFF",
        (" (%.1f km)" % settings["radius_km"]) if settings["use_coordinates"] else "",
    ))
    lines.append("=" * 62)

    if not groups:
        lines.append("No students yet. Add students or load sample data.")
        return lines

    for g in groups:
        label = " + ".join(title_area(a) for a in g["areas"])
        lines.append("")
        lines.append("AREA: %s%s" % (label, "  (nearby areas matched)" if len(g["areas"]) > 1 else ""))
        lines.append("-" * 62)
        for tg in g["time_groups"]:
            window = (fmt_time(tg["start"]) if tg["start"] == tg["end"]
                      else "%s - %s" % (fmt_time(tg["start"]), fmt_time(tg["end"])))
            lines.append("  %s  |  %d student(s)" % (window, len(tg["students"])))
            for i, car in enumerate(tg["cars"], 1):
                status = "READY" if car["driver"] else "NEEDS DRIVER"
                lines.append("    Car %d [%s]" % (i, status))
                if car["driver"]:
                    lines.append("      Driver : %s (%d seats)" %
                                 (car["driver"]["name"], int(car["driver"]["seats"])))
                else:
                    lines.append("      Driver : - (one rider must drive)")
                lines.append("      Riders : %s" %
                             (", ".join(s["name"] for s in car["riders"]) or "none"))
                if car["driver"]:
                    lines.append("      Seats  : %d of %d used" %
                                 (len(car["riders"]), int(car["driver"]["seats"])))
                else:
                    lines.append("      Seats  : %d rider(s) waiting" % len(car["riders"]))
    lines.append("=" * 62)
    return lines


_current_data = None


def print_groups(data):
    global _current_data
    _current_data = data
    groups = build_groups(data)
    for line in group_lines(groups, data["settings"]):
        print(line)


# -------------------- Student management --------------------
def add_student(data):
    name = ask("Name: ")
    if not name:
        print("Name is required.")
        return
    area = ask("Area / locality: ")
    if not area:
        print("Area is required.")
        return
    time = ask_time("Pickup time (HH:MM): ")
    role = ask("Role - driver or rider [rider]: ", "rider").lower()
    if role not in ("driver", "rider"):
        print("Invalid role; using rider.")
        role = "rider"
    seats = ask_int("Seats available (passengers)", 3, 1, 8) if role == "driver" else 0
    lat = ask_optional_coord("Latitude")
    lng = ask_optional_coord("Longitude")
    if (lat is None) != (lng is None):
        print("Both coordinates are needed; both cleared.")
        lat = lng = None
    data["students"].append({
        "id": "%d" % (len(data["students"]) + 1),
        "name": name, "area": area, "time": time,
        "role": role, "seats": seats, "lat": lat, "lng": lng,
    })
    save_data(data)
    print("Added %s." % name)


def list_students(data):
    if not data["students"]:
        print("No students yet.")
        return
    print("\n%-4s %-20s %-24s %-7s %-7s %-6s %s" %
          ("#", "NAME", "AREA", "TIME", "ROLE", "SEATS", "COORDINATES"))
    print("-" * 90)
    for i, s in enumerate(data["students"], 1):
        coords = ("%.4f, %.4f" % (s["lat"], s["lng"])) if (
            s.get("lat") is not None and s.get("lng") is not None) else "-"
        print("%-4d %-20s %-24s %-7s %-7s %-6s %s" % (
            i, s["name"][:20], title_area(s["area"])[:24], s["time"],
            s["role"], s["seats"] if s["role"] == "driver" else "-", coords))


def choose_student(data, prompt):
    if not data["students"]:
        print("No students yet.")
        return None
    list_students(data)
    raw = ask(prompt + " (number, 0 to cancel): ", "0")
    try:
        index = int(raw) - 1
    except ValueError:
        print("Invalid number.")
        return None
    if 0 <= index < len(data["students"]):
        return data["students"][index]
    return None


def edit_student(data):
    s = choose_student(data, "Edit which student")
    if not s:
        return
    print("Leave a field blank to keep its current value.")
    s["name"] = ask("Name [%s]: " % s["name"], s["name"])
    s["area"] = ask("Area [%s]: " % title_area(s["area"]), s["area"])
    time = ask("Pickup time [%s] (HH:MM, blank to keep): " % s["time"])
    if time:
        while parse_time(time) is None:
            print("Use HH:MM (24-hour).")
            time = ask("Pickup time: ")
        s["time"] = fmt_time(parse_time(time))
    role = ask("Role [driver/rider] [%s]: " % s["role"], s["role"]).lower()
    if role in ("driver", "rider"):
        s["role"] = role
    else:
        print("Invalid role; keeping old value.")
    if s["role"] == "driver":
        raw = ask("Seats [%d]: " % s.get("seats", 3), str(s.get("seats", 3)))
        try:
            s["seats"] = max(1, min(8, int(raw)))
        except ValueError:
            pass
    else:
        s["seats"] = 0
    lat = ask("Latitude [%s]: " % (s.get("lat") if s.get("lat") is not None else "none"))
    lng = ask("Longitude [%s]: " % (s.get("lng") if s.get("lng") is not None else "none"))
    if lat:
        try:
            s["lat"] = float(lat)
        except ValueError:
            print("Invalid latitude; keeping old value.")
    if lng:
        try:
            s["lng"] = float(lng)
        except ValueError:
            print("Invalid longitude; keeping old value.")
    save_data(data)
    print("Updated.")


def delete_student(data):
    s = choose_student(data, "Delete which student")
    if not s:
        return
    if ask("Delete %s? (y/n): " % s["name"], "n").lower() != "y":
        print("Cancelled.")
        return
    data["students"].remove(s)
    save_data(data)
    print("Deleted.")


def load_sample(data):
    if data["students"] and ask("Replace all current students? (y/n): ", "n").lower() != "y":
        print("Cancelled.")
        return
    data["students"] = [{
        "id": str(i + 1), "name": n, "area": a, "time": t,
        "role": r, "seats": seats, "lat": lat, "lng": lng,
    } for i, (n, a, t, r, seats, lat, lng) in enumerate(SAMPLE)]
    save_data(data)
    print("Loaded %d sample students. Enable nearby matching in Settings to see the level-up feature." %
          len(SAMPLE))


def clear_all(data):
    if not data["students"]:
        print("Nothing to clear.")
        return
    if ask("Remove all %d students? (y/n): " % len(data["students"]), "n").lower() != "y":
        print("Cancelled.")
        return
    data["students"] = []
    save_data(data)
    print("All students cleared.")


def settings_menu(data):
    s = data["settings"]
    while True:
        print("\n--- Settings ---")
        print("1. Time window (minutes): %d" % s["time_window"])
        print("2. Match nearby areas: %s" % ("ON" if s["use_coordinates"] else "OFF"))
        print("3. Nearby radius (km): %.1f" % s["radius_km"])
        print("4. Back")
        choice = ask("Choose: ", "4")
        if choice == "1":
            s["time_window"] = ask_int("Time window", s["time_window"], 0, 120)
        elif choice == "2":
            s["use_coordinates"] = not s["use_coordinates"]
            print("Nearby matching is now %s." % ("ON" if s["use_coordinates"] else "OFF"))
        elif choice == "3":
            s["radius_km"] = ask_float("Radius in km", s["radius_km"], 0.1, 50)
        elif choice == "4":
            break
        else:
            print("Invalid choice.")
            continue
        save_data(data)


# -------------------- Export --------------------
def csv_path(name):
    return os.path.join(os.path.dirname(DATA_FILE), name)


def write_csv(name, header, rows):
    path = csv_path(name)
    try:
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)
        print("Saved: %s" % path)
    except OSError as e:
        print("Could not write file: %s" % e)


def export_students(data):
    if not data["students"]:
        print("No students to export.")
        return
    rows = []
    for s in data["students"]:
        rows.append([
            s["name"], title_area(s["area"]), s["time"], s["role"],
            s["seats"] if s["role"] == "driver" else "",
            s.get("lat") if s.get("lat") is not None else "",
            s.get("lng") if s.get("lng") is not None else "",
        ])
    write_csv("carpool-students.csv",
              ["Name", "Area", "Pickup time", "Role", "Seats", "Latitude", "Longitude"], rows)


def export_groups(data):
    global _current_data
    _current_data = data
    groups = build_groups(data)
    if not groups:
        print("No groups to export.")
        return
    rows = []
    for g in groups:
        label = " + ".join(title_area(a) for a in g["areas"])
        for tg in g["time_groups"]:
            window = (fmt_time(tg["start"]) if tg["start"] == tg["end"]
                      else "%s - %s" % (fmt_time(tg["start"]), fmt_time(tg["end"])))
            for car in tg["cars"]:
                rows.append([
                    label, window,
                    car["driver"]["name"] if car["driver"] else "",
                    car["driver"]["seats"] if car["driver"] else "",
                    len(car["riders"]),
                    "; ".join(s["name"] for s in car["riders"]),
                    "Ready" if car["driver"] else "Needs driver",
                ])
    write_csv("carpool-groups.csv",
              ["Area(s)", "Pickup window", "Driver", "Seats", "Seats used",
               "Passengers", "Status"], rows)


def save_text_report(data):
    global _current_data
    _current_data = data
    groups = build_groups(data)
    lines = group_lines(groups, data["settings"])
    path = csv_path("carpool-groups.txt")
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print("Saved printable report: %s" % path)
    except OSError as e:
        print("Could not write file: %s" % e)


# -------------------- Main menu --------------------
def main():
    data = load_data()
    menu = [
        ("1", "Add student"),
        ("2", "View all students"),
        ("3", "Edit student"),
        ("4", "Delete student"),
        ("5", "Show / print carpool groups"),
        ("6", "Save printable group report (TXT)"),
        ("7", "Export students to CSV"),
        ("8", "Export groups to CSV"),
        ("9", "Settings"),
        ("10", "Load sample data"),
        ("11", "Clear all students"),
        ("0", "Exit"),
    ]
    actions = {
        "1": lambda: add_student(data),
        "2": lambda: list_students(data),
        "3": lambda: edit_student(data),
        "4": lambda: delete_student(data),
        "5": lambda: print_groups(data),
        "6": lambda: save_text_report(data),
        "7": lambda: export_students(data),
        "8": lambda: export_groups(data),
        "9": lambda: settings_menu(data),
        "10": lambda: load_sample(data),
        "11": lambda: clear_all(data),
    }
    while True:
        print("\n" + "=" * 62)
        print("  RIDETOGETHER - CARPOOL ORGANIZER (TERMINAL)")
        print("=" * 62)
        for key, label in menu:
            print("  %2s. %s" % (key, label))
        print("=" * 62)
        choice = ask("Choose an option: ", "0")
        if choice == "0":
            print("Goodbye. Data saved in %s" % DATA_FILE)
            break
        action = actions.get(choice)
        if action:
            action()
            pause()
        else:
            print("Invalid choice. Try again.")


if __name__ == "__main__":
    main()
