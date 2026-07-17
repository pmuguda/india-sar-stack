(() => {
  "use strict";

  const INDIA_VIEW = { center: [22.5, 79], zoom: 4 };
  const map = L.map("map", { zoomControl: true, minZoom: 3 }).setView(INDIA_VIEW.center, INDIA_VIEW.zoom);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors"
  }).addTo(map);

  const drawnItems = new L.FeatureGroup().addTo(map);
  let activeAoi = null;

  const aoiStatus = document.getElementById("aoi-status");
  const stackMessage = document.getElementById("stack-message");
  const latitude = document.getElementById("latitude");
  const longitude = document.getElementById("longitude");
  const zoom = document.getElementById("zoom");

  const safeFixed = (value) => Number(value).toFixed(4);

  const updateMapReadout = () => {
    const center = map.getCenter();
    latitude.textContent = safeFixed(center.lat);
    longitude.textContent = safeFixed(center.lng);
    zoom.textContent = String(map.getZoom());
  };

  const updateAoi = (layer) => {
    drawnItems.clearLayers();
    drawnItems.addLayer(layer);
    activeAoi = layer;
    const bounds = layer.getBounds();
    const west = safeFixed(bounds.getWest());
    const south = safeFixed(bounds.getSouth());
    const east = safeFixed(bounds.getEast());
    const north = safeFixed(bounds.getNorth());
    aoiStatus.textContent = `BBOX · ${west}, ${south}, ${east}, ${north}`;
    stackMessage.textContent = "AOI ready. A live Bhoonidhi connector is required before candidate acquisitions can be calculated.";
  };

  map.on("moveend zoomend", updateMapReadout);
  map.on(L.Draw.Event.CREATED, (event) => updateAoi(event.layer));
  updateMapReadout();

  document.getElementById("draw-rectangle").addEventListener("click", () => {
    new L.Draw.Rectangle(map, { shapeOptions: { color: "#e8b24b", weight: 2, fillOpacity: 0.1 } }).enable();
  });

  document.getElementById("draw-polygon").addEventListener("click", () => {
    new L.Draw.Polygon(map, {
      allowIntersection: false,
      showArea: true,
      shapeOptions: { color: "#e8b24b", weight: 2, fillOpacity: 0.1 }
    }).enable();
  });

  document.getElementById("clear-aoi").addEventListener("click", () => {
    drawnItems.clearLayers();
    activeAoi = null;
    aoiStatus.textContent = "No AOI selected";
    stackMessage.textContent = "Draw an AOI. Live catalog connectors are not configured in Phase 0.";
  });

  document.querySelectorAll(".mission").forEach((button) => {
    button.addEventListener("click", () => {
      const enabled = button.getAttribute("aria-pressed") !== "true";
      button.setAttribute("aria-pressed", String(enabled));
      button.classList.toggle("active", enabled);
    });
  });

  document.querySelectorAll("[data-theme-button]").forEach((button) => {
    button.addEventListener("click", () => {
      const theme = button.dataset.themeButton;
      document.documentElement.dataset.theme = theme;
      document.querySelectorAll("[data-theme-button]").forEach((candidate) => {
        candidate.setAttribute("aria-pressed", String(candidate === button));
      });
    });
  });

  ["band", "polarization", "orbit"].forEach((id) => {
    document.getElementById(id).addEventListener("change", () => {
      if (activeAoi) {
        stackMessage.textContent = "Filters updated. Live catalog connectors remain intentionally disabled in Phase 0.";
      }
    });
  });
})();
