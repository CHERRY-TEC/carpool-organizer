"""Print the carpool organizer menu UI (no input needed)."""
import cli

data = cli.load_data()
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
print("\n" + "=" * 62)
print("  RIDETOGETHER - CARPOOL ORGANIZER (TERMINAL)")
print("=" * 62)
for key, label in menu:
    print("  %2s. %s" % (key, label))
print("=" * 62)
print("\nStudents currently saved:", len(data["students"]))
