// The page doesn't know where the API is: it comes from the address, ?api=http://...
const API_URL = new URLSearchParams(location.search).get("api");
const SERBIA_CENTER = [44.0165, 21.0059];

const status = document.querySelector("#status");

// The map of Serbia, with OpenStreetMap tiles. The markers go into one group, so they are easy to clear.
const map = L.map("map").setView(SERBIA_CENTER, 7);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(map);
const markers = L.layerGroup().addTo(map);

const orNA = (value) => value ?? "N/A";

const popupFor = (charger) => { 
  const popup = document.createElement("div");
  const title = document.createElement("strong");
  title.textContent = orNA(charger.title);
  popup.append(title);

  const verified = { true: "Da", false: "Ne" }[charger.isRecentlyVerified];
  const lines = [
    `Adresa: ${orNA(charger.addressLine1)}`,
    `Grad: ${orNA(charger.townRaw ?? charger.town)}, ${orNA(charger.postcode)}`,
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

const showChargers = ({ count, chargers }) => {
  markers.clearLayers();
  for (const charger of chargers) {
    L.marker([charger.latitude, charger.longitude]).bindPopup(popupFor(charger)).addTo(markers);
  }

  if (chargers.length > 0) {
    map.fitBounds(chargers.map((c) => [c.latitude, c.longitude]), { maxZoom: 14, padding: [40, 40] });
  } else {
    map.setView(SERBIA_CENTER, 7);
  }
  status.textContent = `Prikazano ${count} punjača`;
};

const loadChargers = async (town) => {
  status.textContent = "Učitavanje...";
  const query = town.trim() ? `?${new URLSearchParams({ town })}` : ""
  const response = await fetch(`${API_URL}/chargers${query}`);
  const data = await response.json();
  if (!response.ok) throw new Error(data.message);
  showChargers(data);
};

const search = () => {
  loadChargers(document.querySelector("#town").value).catch((error) => {
    status.textContent = `Greška: ${error.message}. Detalji su u konzoli browsera.`;
  });
}

document.querySelector("#search").addEventListener("submit", (event) => {
  event.preventDefault();
  search()
});

if (API_URL) {
  search()
} else {
  status.textContent = "Dodaj ?api=<URL iz npm run url> na kraj adrese stranice.";
}
