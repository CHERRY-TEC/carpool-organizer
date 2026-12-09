/* RideTogether — Carpool Organizer (vanilla JS, no dependencies) */

const STORAGE_KEY = "ridetogether-carpool-v1";

const state = {
  students: [],
  settings: { timeWindow: 15, useCoordinates: false, radiusKm: 2 },
  editingId: null,
};

const $ = (sel) => document.querySelector(sel);
const el = {
  form: $("#studentForm"), name: $("#name"), area: $("#area"), time: $("#time"),
  seats: $("#seats"), seatsField: $("#seatsField"), lat: $("#lat"), lng: $("#lng"),
  saveBtn: $("#saveBtn"), cancelBtn: $("#cancelBtn"),
  timeWindow: $("#timeWindow"), useCoords: $("#useCoords"), radiusKm: $("#radiusKm"),
  radiusField: $("#radiusField"), groups: $("#groups"), studentRows: $("#studentRows"),
  studentCount: $("#studentCount"), groupSummary: $("#groupSummary"), toast: $("#toast"),
};

/* -------------------- Persistence -------------------- */
function load() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (saved && Array.isArray(saved.students)) {
      state.students = saved.students;
      Object.assign(state.settings, saved.settings || {});
    }
  } catch (_) { /* ignore corrupt data */ }
}

function save() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({
    students: state.students,
    settings: state.settings,
  }));
}

/* -------------------- Helpers -------------------- */
const uid = () => "s" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const normArea = (v) => String(v).trim().toLowerCase().replace(/\s+/g, " ");
const titleArea = (v) => String(v).trim().replace(/\s+/g, " ");

function parseTime(v) {
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(v || "").trim());
  if (!m) return null;
  const h = +m[1], min = +m[2];
  if (h > 23 || min > 59) return null;
  return h * 60 + min;
}
function formatTime(mins) {
  const m = ((mins % 1440) + 1440) % 1440;
  return String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
}

function haversine(a, b) {
  const R = 6371, rad = Math.PI / 180;
  const dLat = (b.lat - a.lat) * rad, dLng = (b.lng - a.lng) * rad;
  const s = Math.sin(dLat / 2) ** 2 +
    Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(s));
}

let toastTimer;
function toast(msg) {
  el.toast.textContent = msg;
  el.toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.toast.classList.remove("show"), 2400);
}

/* -------------------- Grouping engine -------------------- */
function clusterAreas(students) {
  const byArea = new Map();
  students.forEach((s) => {
    const key = normArea(s.area);
    if (!byArea.has(key)) byArea.set(key, []);
    byArea.get(key).push(s);
  });

  const names = [...byArea.keys()].sort();
  const centroid = (name) => {
    const pts = byArea.get(name).filter((s) => Number.isFinite(s.lat) && Number.isFinite(s.lng));
    if (!pts.length) return null;
    return {
      lat: pts.reduce((a, s) => a + s.lat, 0) / pts.length,
      lng: pts.reduce((a, s) => a + s.lng, 0) / pts.length,
      n: pts.length,
    };
  };

  const clusters = [];
  // Place areas that have coordinates first so nearby ones merge cleanly.
  const ordered = names.filter((n) => centroid(n)).concat(names.filter((n) => !centroid(n)));

  ordered.forEach((name) => {
    const c = centroid(name);
    let target = null;
    if (c && state.settings.useCoordinates) {
      target = clusters.find((cl) => cl.point &&
        haversine(cl.point, c) <= state.settings.radiusKm);
    } else {
      target = clusters.find((cl) => cl.areas.includes(name));
    }
    const members = byArea.get(name);
    if (target) {
      target.areas.push(name);
      target.students.push(...members);
      if (c && target.point) {
        const total = target.point.n + c.n;
        target.point = {
          lat: (target.point.lat * target.point.n + c.lat * c.n) / total,
          lng: (target.point.lng * target.point.n + c.lng * c.n) / total,
          n: total,
        };
      }
    } else {
      clusters.push({ areas: [name], students: [...members], point: c });
    }
  });
  return clusters;
}

function clusterByTime(students) {
  const sorted = [...students].sort((a, b) => parseTime(a.time) - parseTime(b.time));
  const groups = [];
  sorted.forEach((s) => {
    const mins = parseTime(s.time);
    const last = groups[groups.length - 1];
    if (last && mins - last.start <= state.settings.timeWindow) {
      last.students.push(s);
      last.end = Math.max(last.end, mins);
    } else {
      groups.push({ start: mins, end: mins, students: [s] });
    }
  });
  return groups;
}

function assignCars(members) {
  const riders = members.filter((s) => s.role !== "driver");
  const drivers = members.filter((s) => s.role === "driver" && Number(s.seats) >= 1)
    .sort((a, b) => b.seats - a.seats);
  const waiting = [...riders];
  const cars = [];

  drivers.forEach((d) => {
    if (!waiting.length) return;
    cars.push({ driver: d, riders: waiting.splice(0, Math.min(Number(d.seats), waiting.length)) });
  });
  if (waiting.length) cars.push({ driver: null, riders: waiting });
  if (!cars.length && drivers.length) cars.push({ driver: drivers[0], riders: [] });
  return cars;
}

function buildGroups() {
  return clusterAreas(state.students).map((cl) => ({
    areas: cl.areas,
    timeGroups: clusterByTime(cl.students).map((tg) => ({
      ...tg,
      cars: assignCars(tg.students),
    })),
  }));
}

/* -------------------- Rendering -------------------- */
function initials(name) {
  return String(name).trim().split(/\s+/).slice(0, 2).map((p) => p[0]?.toUpperCase() || "").join("");
}

function renderStats(groups) {
  const cars = groups.flatMap((g) => g.timeGroups.flatMap((t) => t.cars));
  $("#statStudents").textContent = state.students.length;
  $("#statDrivers").textContent = state.students.filter((s) => s.role === "driver").length;
  $("#statCars").textContent = cars.length;
  $("#statNeeds").textContent = cars.filter((c) => !c.driver).length;
  $("#studentCount").textContent = state.students.length;

  const areaCount = groups.length;
  const s = state.settings;
  el.groupSummary.textContent = state.students.length
    ? `${areaCount} ${areaCount === 1 ? "area" : "areas"} · ${cars.length} ${cars.length === 1 ? "car" : "cars"} · ${s.timeWindow} min window${s.useCoordinates ? ` · ${s.radiusKm} km radius` : ""}`
    : "Add students to see groups.";
}

function carHtml(car, timeLabel) {
  const needs = !car.driver;
  const seatCount = car.driver ? Number(car.driver.seats) : 0;
  const used = car.riders.length;
  return `
    <div class="car ${needs ? "needs" : ""}">
      <div class="car-head">
        <span class="car-time">${esc(timeLabel)}</span>
        <span class="badge ${needs ? "warn" : "ok"}">${needs ? "Needs driver" : "Ready"}</span>
      </div>
      <div class="driver-row">
        <div class="avatar ${needs ? "none" : ""}">${needs ? "?" : esc(initials(car.driver.name))}</div>
        <div class="driver-info">
          <strong>${needs ? "No driver assigned" : esc(car.driver.name)}</strong>
          <small>${needs ? "One of these riders must drive" : `Driver · ${seatCount} seat${seatCount === 1 ? "" : "s"}`}</small>
        </div>
      </div>
      <div class="riders">
        ${car.riders.length
          ? car.riders.map((r) => `<span class="rider">${esc(r.name)}</span>`).join("")
          : `<span class="rider">No passengers yet</span>`}
      </div>
      <div class="seats-note">${needs ? `${used} rider${used === 1 ? "" : "s"} waiting for a ride` : `${used} / ${seatCount} seats used`}</div>
    </div>`;
}

function renderGroups() {
  const groups = buildGroups();
  renderStats(groups);

  if (!state.students.length) {
    el.groups.innerHTML = `<div class="empty"><strong>No students yet</strong>Add students or load the sample data to see carpool groups.</div>`;
    return;
  }

  el.groups.innerHTML = groups.map((g) => {
    const label = g.areas.map(titleArea).join(" + ");
    const nearby = g.areas.length > 1 ? `${g.areas.length} nearby areas matched` : "1 area";
    const timeGroups = g.timeGroups.map((tg) => {
      const timeLabel = tg.start === tg.end
        ? formatTime(tg.start)
        : `${formatTime(tg.start)} – ${formatTime(tg.end)}`;
      return `
        <div style="margin-bottom:12px">
          <div class="area-meta" style="margin-bottom:6px">${esc(timeLabel)} · ${tg.students.length} student${tg.students.length === 1 ? "" : "s"}</div>
          <div class="car-list">${tg.cars.map((c) => carHtml(c, timeLabel)).join("")}</div>
        </div>`;
    }).join("");
    return `
      <section class="area-block">
        <div class="area-head">
          <div class="area-name"><span class="dot"></span>${esc(label)}</div>
          <span class="area-meta">${esc(nearby)}</span>
        </div>
        ${timeGroups}
      </section>`;
  }).join("");
}

function renderStudents() {
  el.studentRows.innerHTML = state.students.length
    ? state.students.map((s) => `
      <tr>
        <td><strong>${esc(s.name)}</strong></td>
        <td>${esc(titleArea(s.area))}</td>
        <td>${esc(s.time)}</td>
        <td><span class="tag ${s.role}">${s.role}</span></td>
        <td>${s.role === "driver" ? esc(s.seats) : "—"}</td>
        <td>${Number.isFinite(s.lat) && Number.isFinite(s.lng) ? `${s.lat.toFixed(4)}, ${s.lng.toFixed(4)}` : "—"}</td>
        <td>
          <button class="icon-btn" data-edit="${s.id}" title="Edit">Edit</button>
          <button class="icon-btn del" data-del="${s.id}" title="Delete">Delete</button>
        </td>
      </tr>`).join("")
    : `<tr><td colspan="7" style="text-align:center;color:var(--muted);padding:22px">No students added yet.</td></tr>`;
}

function render() {
  renderGroups();
  renderStudents();
}

/* -------------------- Form -------------------- */
function resetForm() {
  state.editingId = null;
  el.form.reset();
  $('input[name="role"][value="rider"]').checked = true;
  el.seatsField.hidden = true;
  el.saveBtn.textContent = "Add student";
  el.cancelBtn.hidden = true;
  [el.name, el.area, el.time].forEach((i) => i.classList.remove("invalid"));
}

el.form.addEventListener("submit", (e) => {
  e.preventDefault();
  [el.name, el.area, el.time].forEach((i) => i.classList.remove("invalid"));

  const name = el.name.value.trim();
  const area = titleArea(el.area.value);
  const time = parseTime(el.time.value);
  const role = document.querySelector('input[name="role"]:checked').value;
  const seats = role === "driver" ? Math.max(1, Math.min(8, Number(el.seats.value) || 1)) : 0;
  const lat = el.lat.value.trim() === "" ? null : Number(el.lat.value);
  const lng = el.lng.value.trim() === "" ? null : Number(el.lng.value);

  if (!name) { el.name.classList.add("invalid"); el.name.focus(); return toast("Enter a name."); }
  if (!area) { el.area.classList.add("invalid"); el.area.focus(); return toast("Enter an area."); }
  if (time === null) { el.time.classList.add("invalid"); el.time.focus(); return toast("Enter a valid pickup time."); }
  if ((lat !== null && !Number.isFinite(lat)) || (lng !== null && !Number.isFinite(lng))) {
    return toast("Coordinates must be valid numbers.");
  }

  if (state.editingId) {
    const s = state.students.find((x) => x.id === state.editingId);
    if (s) Object.assign(s, { name, area, time: formatTime(time), role, seats, lat, lng });
    toast("Student updated.");
  } else {
    state.students.push({ id: uid(), name, area, time: formatTime(time), role, seats, lat, lng });
    toast("Student added.");
  }
  save();
  resetForm();
  render();
});

el.cancelBtn.addEventListener("click", () => { resetForm(); toast("Edit cancelled."); });

document.querySelectorAll('input[name="role"]').forEach((r) => r.addEventListener("change", () => {
  el.seatsField.hidden = document.querySelector('input[name="role"]:checked').value !== "driver";
}));

$("#studentRows").addEventListener("click", (e) => {
  const editId = e.target.dataset.edit, delId = e.target.dataset.del;
  if (editId) {
    const s = state.students.find((x) => x.id === editId);
    if (!s) return;
    state.editingId = editId;
    el.name.value = s.name; el.area.value = s.area; el.time.value = s.time;
    el.seats.value = s.seats || 3;
    el.lat.value = s.lat ?? ""; el.lng.value = s.lng ?? "";
    document.querySelector(`input[name="role"][value="${s.role}"]`).checked = true;
    el.seatsField.hidden = s.role !== "driver";
    el.saveBtn.textContent = "Update student";
    el.cancelBtn.hidden = false;
    el.name.focus();
    el.form.scrollIntoView({ behavior: "smooth", block: "center" });
  }
  if (delId) {
    state.students = state.students.filter((x) => x.id !== delId);
    if (state.editingId === delId) resetForm();
    save(); render(); toast("Student removed.");
  }
});

$("#clearBtn").addEventListener("click", () => {
  if (!state.students.length) return toast("Nothing to clear.");
  if (!confirm("Remove all students? This cannot be undone.")) return;
  state.students = [];
  resetForm(); save(); render(); toast("All students cleared.");
});

/* -------------------- Settings -------------------- */
function syncSettingsUI() {
  el.timeWindow.value = state.settings.timeWindow;
  el.radiusKm.value = state.settings.radiusKm;
  el.useCoords.checked = state.settings.useCoordinates;
  el.radiusField.hidden = !state.settings.useCoordinates;
}

function bindSetting(input, key, parse) {
  input.addEventListener("change", () => {
    const v = parse(input.value);
    if (v === null) { toast("Enter a valid value."); syncSettingsUI(); return; }
    state.settings[key] = v;
    save(); render();
  });
}
const positive = (v, max) => {
  const n = Number(v);
  return Number.isFinite(n) && n > 0 && n <= max ? n : null;
};
bindSetting(el.timeWindow, "timeWindow", (v) => {
  const n = Number(v);
  return Number.isFinite(n) && n >= 0 && n <= 120 ? n : null;
});
bindSetting(el.radiusKm, "radiusKm", (v) => positive(v, 50));
el.useCoords.addEventListener("change", () => {
  state.settings.useCoordinates = el.useCoords.checked;
  el.radiusField.hidden = !el.useCoords.checked;
  save(); render();
});

$("#locateBtn").addEventListener("click", () => {
  if (!navigator.geolocation) return toast("Geolocation is not available in this browser.");
  toast("Finding your location…");
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      el.lat.value = pos.coords.latitude.toFixed(6);
      el.lng.value = pos.coords.longitude.toFixed(6);
      toast("Location filled in.");
    },
    () => toast("Could not get location. Enter coordinates manually."),
    { timeout: 8000 }
  );
});

/* -------------------- Sample data -------------------- */
$("#sampleBtn").addEventListener("click", () => {
  if (state.students.length && !confirm("Replace current students with sample data?")) return;
  const raw = [
    ["Ananya Rao", "Green Valley", "07:45", "driver", 3, 17.3850, 78.4867],
    ["Rahul Verma", "Green Valley Extension", "07:50", "rider", 0, 17.3870, 78.4890],
    ["Meera Iyer", "Green Valley", "08:00", "rider", 0, 17.3855, 78.4871],
    ["Kabir Shah", "Sunshine Colony", "07:55", "driver", 4, 17.4400, 78.3800],
    ["Priya Nair", "Sunshine Colony", "08:05", "rider", 0, 17.4402, 78.3810],
    ["Arjun Das", "Sunshine Colony", "08:10", "rider", 0, 17.4398, 78.3795],
    ["Sneha Kulkarni", "Rose Park", "08:30", "driver", 2, 17.5300, 78.4300],
    ["Vikram Reddy", "Lake View", "08:35", "rider", 0, 17.5315, 78.4320],
    ["Ishita Bose", "Rose Park", "08:45", "rider", 0, 17.5304, 78.4308],
    ["Neel Patil", "Lake View", "09:15", "rider", 0, 17.5318, 78.4325],
    ["Tara Menon", "Hill Crest", "08:40", "rider", 0, null, null],
    ["Dev Malhotra", "Hill Crest", "08:42", "rider", 0, null, null],
  ];
  state.students = raw.map(([name, area, time, role, seats, lat, lng]) =>
    ({ id: uid(), name, area, time, role, seats, lat, lng }));
  resetForm(); save(); render();
  toast("Sample data loaded. Try the ‘Match nearby areas’ toggle.");
});

/* -------------------- CSV -------------------- */
function csvCell(v) {
  const s = String(v ?? "");
  return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}
function toCSV(rows) { return rows.map((r) => r.map(csvCell).join(",")).join("\r\n"); }

function download(filename, text) {
  const blob = new Blob(["\uFEFF" + text], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

$("#exportStudentsBtn").addEventListener("click", () => {
  if (!state.students.length) return toast("No students to export.");
  const rows = [["Name", "Area", "Pickup time", "Role", "Seats", "Latitude", "Longitude"]];
  state.students.forEach((s) => rows.push([
    s.name, titleArea(s.area), s.time, s.role, s.role === "driver" ? s.seats : "",
    s.lat ?? "", s.lng ?? "",
  ]));
  download("carpool-students.csv", toCSV(rows));
  toast("Students exported to CSV.");
});

$("#exportGroupsBtn").addEventListener("click", () => {
  const groups = buildGroups();
  if (!groups.length) return toast("No groups to export.");
  const rows = [["Area(s)", "Pickup window", "Driver", "Seats", "Seats used", "Passengers", "Status"]];
  groups.forEach((g) => g.timeGroups.forEach((tg) => {
    const window = tg.start === tg.end ? formatTime(tg.start) : `${formatTime(tg.start)} – ${formatTime(tg.end)}`;
    tg.cars.forEach((c) => rows.push([
      g.areas.map(titleArea).join(" + "), window, c.driver ? c.driver.name : "",
      c.driver ? c.driver.seats : "", c.riders.length,
      c.riders.map((r) => r.name).join("; "), c.driver ? "Ready" : "Needs driver",
    ]));
  }));
  download("carpool-groups.csv", toCSV(rows));
  toast("Groups exported to CSV.");
});

$("#printBtn").addEventListener("click", () => {
  if (!state.students.length) return toast("Add students before printing.");
  window.print();
});

/* -------------------- Init -------------------- */
load();
syncSettingsUI();
render();
