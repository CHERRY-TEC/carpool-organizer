// Quick headless sanity check for the grouping engine (no browser needed).
const fs = require("fs");
const vm = require("vm");

const stubEl = () => ({
  addEventListener() {}, value: "", textContent: "", innerHTML: "", checked: false,
  hidden: false, classList: { add() {}, remove() {} }, focus() {}, scrollIntoView() {},
  dataset: {},
});
const sandbox = {
  console,
  document: {
    querySelector: stubEl,
    querySelectorAll: () => [],
    createElement: stubEl,
    body: { appendChild() {} },
  },
  localStorage: { getItem: () => null, setItem() {} },
  navigator: {},
  window: { print() {} },
  confirm: () => true,
  setTimeout,
  clearTimeout,
  Blob: class {},
  URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} },
};
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync("app.js", "utf8"), sandbox);

const sample = [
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

function summary(useCoordinates) {
  vm.runInContext(`
    state.students = ${JSON.stringify(sample.map(([name, area, time, role, seats, lat, lng], i) => ({ id: "s" + i, name, area, time, role, seats, lat, lng })))};
    state.settings.useCoordinates = ${useCoordinates};
  `, sandbox);
  const groups = vm.runInContext("buildGroups()", sandbox);
  const cars = groups.flatMap((g) => g.timeGroups.flatMap((t) => t.cars));
  console.log(`useCoordinates=${useCoordinates}:`, {
    areas: groups.map((g) => g.areas.map((a) => sandbox.titleArea ? sandbox.titleArea(a) : a).join("+")),
    timeGroups: groups.reduce((n, g) => n + g.timeGroups.length, 0),
    cars: cars.length,
    needsDriver: cars.filter((c) => !c.driver).length,
  });
}

summary(false);
summary(true);
