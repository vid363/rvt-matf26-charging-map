// The page doesn't know where the API is: it comes from the address, ?api=http://...
const API_URL = new URLSearchParams(location.search).get("api");
const SERBIA_CENTER = [44.0165, 21.0059];
const MAX_ZOOM = 18;
// Enough for every zoom level, see showMarkers.
const GEOHASH_BITS = 2 * MAX_ZOOM + 3;

const status = document.querySelector("#status");
const filterToggle = document.querySelector("#filter-toggle");
const filterMenu = document.querySelector("#filter-menu");
const filterForm = document.querySelector("#filter-form");
const syncButton = document.querySelector("#sync");

// The applied filters, as API parameters. Changing the menu does nothing until "Primeni".
let filters = {};

// The chargers on the map, each with its geohash.
let shown = [];

// The map of Serbia, with OpenStreetMap tiles. The markers go into one group, so they are easy to clear.
const map = L.map("map").setView(SERBIA_CENTER, 7);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
  maxZoom: MAX_ZOOM,
}).addTo(map);
const markers = L.layerGroup().addTo(map);

const orNA = (value) => value ?? "N/A";

const popupFor = (charger) => { 
  const popup = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = orNA(charger.title);
  popup.append(title);

  const verified = { true: "Da", false: "Ne" }[charger.isRecentlyVerified];
  // nearestTown: OCM has no town for this charger, so the sync found the closest one.
  const town = charger.nearestTown ? `${charger.nearestTown} (najbliži)` : (charger.townRaw ?? charger.town);
  const lines = [
    `Adresa: ${orNA(charger.addressLine1)}`,
    `Grad: ${orNA(town)}, ${orNA(charger.postcode)}`,
    `Broj priključaka: ${orNA(charger.numberOfPoints)}`,
    `Verifikovan: ${orNA(verified)}`,
    `ID: ${charger.chargerId}`,
  ];
  for (const line of lines) {
    const row = document.createElement("div");
    row.textContent = line;
    popup.append(row);
  }
  return popup;
};

// Halves the world GEOHASH_BITS times, longitude and latitude in turn: "1" is the upper half, "0" the lower.
// Two places with the same first N bits are in the same cell.
const geohash = (latitude, longitude) => {
  const axes = [
    { value: longitude, min: -180, max: 180 },
    { value: latitude, min: -90, max: 90 },
  ];
  let bits = "";
  for (let i = 0; i < GEOHASH_BITS; i++) {
    const axis = axes[i % 2];
    const middle = (axis.min + axis.max) / 2;
    if (axis.value >= middle) {
      bits += "1";
      axis.min = middle;
    } else {
      bits += "0";
      axis.max = middle;
    }
  }
  return bits;
};

// One round marker with the number of chargers. A click zooms in until they fill the map, which splits them.
const clusterFor = (chargers) => {
  const bounds = L.latLngBounds(chargers.map((c) => [c.latitude, c.longitude]));
  const average = (key) => chargers.reduce((sum, c) => sum + c[key], 0) / chargers.length;
  const icon = L.divIcon({ className: "cluster", html: `${chargers.length}`, iconSize: [36, 36] });
  return L.marker([average("latitude"), average("longitude")], { icon, title: `Broj punjača: ${chargers.length}` })
    .on("click", () => map.fitBounds(bounds, { maxZoom: MAX_ZOOM, padding: [40, 40] }));
};

const showMarkers = () => {
  // Each zoom level doubles the map in both directions, so 2 more bits keep a cell about 64 px wide.
  // At the last level nothing is grouped, so that every charger can be opened.
  const zoom = map.getZoom();
  const bits = 2 * zoom + 3;
  const cells = new Map();
  for (const charger of shown) {
    const cell = zoom < MAX_ZOOM ? charger.geohash.slice(0, bits) : charger.chargerId;
    cells.set(cell, [...(cells.get(cell) ?? []), charger]);
  }

  markers.clearLayers();
  for (const chargers of cells.values()) {
    const [first] = chargers;
    const marker = chargers.length > 1
      ? clusterFor(chargers)
      : L.marker([first.latitude, first.longitude]).bindPopup(popupFor(first));
    marker.addTo(markers);
  }
};

map.on("zoomend", showMarkers);

const showChargers = ({ count, chargers }) => {
  shown = chargers.map((c) => ({ ...c, geohash: geohash(c.latitude, c.longitude) }));

  if (chargers.length > 0) {
    map.fitBounds(chargers.map((c) => [c.latitude, c.longitude]), { maxZoom: 14, padding: [40, 40] });
  } else {
    map.setView(SERBIA_CENTER, 7);
  }
  showMarkers();
  status.textContent = `Prikazano ${count} punjača`;
};

const loadChargers = async (town, filters) => {
  status.textContent = "Učitavanje...";
  const params = new URLSearchParams(filters)
  if (town.trim()) params.set("town", town)
  const response = await fetch(`${API_URL}/chargers?${params}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.message);
  showChargers(data);
};

const showError = (error) => {
  status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
};

const search = () => {
  loadChargers(document.querySelector("#town").value, filters).catch(showError);
};

document.querySelector("#search").addEventListener("submit", (event) => {
  event.preventDefault();
  search()
});

const setMenuOpen = (open) => {
  filterMenu.hidden = !open;
  filterToggle.setAttribute("aria-expanded", open);
};

const applyFilters = (newFilters) => {
  filters = newFilters;
  const active = Object.keys(filters).length;
  filterToggle.textContent = active ? `Filteri (${active})` : "Filteri";
  setMenuOpen(false);
  if (API_URL) search();
};

filterToggle.addEventListener("click", () => setMenuOpen(filterMenu.hidden));

filterForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const minPoints = document.querySelector("#min-points").value;
  applyFilters({
    ...(document.querySelector("#verified").checked && { verified: "true" }),
    ...(minPoints && { minPoints }),
  });
});

// type="reset" empties the fields by itself.
filterForm.addEventListener("reset", () => applyFilters({}));

// Downloads the newest data from OCM into the table, then shows the same search again.
syncButton.addEventListener("click", async () => {
  syncButton.disabled = true;
  status.textContent = "Osvežavanje podataka...";
  try {
    const response = await fetch(`${API_URL}/chargers/sync`, { method: "POST" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.message);
    await loadChargers(document.querySelector("#town").value, filters);
  } catch (error) {
    showError(error);
  } finally {
    syncButton.disabled = false;
  }
});

if (API_URL) {
  search()
} else {
  syncButton.disabled = true;
  status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
}
