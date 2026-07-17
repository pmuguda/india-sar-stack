(() => {
  "use strict";

  const INDIA_VIEW = { center: [22.5, 79], zoom: 4 };
  const DEMO_AOI = [[12.5, 76.7], [13.4, 77.9]];
  const MISSION_COLORS = {
    "eos-04": "#54d19a",
    "risat-1": "#50c9de",
    nisar: "#e8b24b",
    "risat-2": "#a889e8"
  };
  const MISSION_LABELS = {
    "eos-04": "EOS-04",
    "risat-1": "RISAT-1",
    nisar: "NISAR",
    "risat-2": "RISAT-2"
  };

  const catalog = window.IndiaSarCatalog;
  const map = L.map("map", { zoomControl: true, minZoom: 3 }).setView(INDIA_VIEW.center, INDIA_VIEW.zoom);

  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors"
  }).addTo(map);

  const drawnItems = new L.FeatureGroup().addTo(map);
  const catalogLayer = L.geoJSON([], {
    style: (feature) => ({
      color: MISSION_COLORS[feature.properties.platform] || "#edf1f4",
      fillColor: MISSION_COLORS[feature.properties.platform] || "#edf1f4",
      fillOpacity: 0.13,
      opacity: 0.85,
      weight: 1.5
    }),
    onEachFeature: (feature, layer) => layer.bindPopup(scenePopup(feature))
  }).addTo(map);

  let activeAoi = null;
  let allScenes = [];
  let visibleScenes = [];
  let candidateGroups = [];
  let stackDetailsOpen = false;

  const elements = {
    aoiStatus: document.getElementById("aoi-status"),
    buildStack: document.getElementById("build-stack"),
    candidateCount: document.getElementById("candidate-count"),
    catalogCount: document.getElementById("catalog-count"),
    connectorStatus: document.getElementById("connector-status"),
    latitude: document.getElementById("latitude"),
    longitude: document.getElementById("longitude"),
    resultCount: document.getElementById("result-count"),
    sceneList: document.getElementById("scene-list"),
    sourceStatus: document.getElementById("source-status"),
    stackList: document.getElementById("stack-list"),
    stackMessage: document.getElementById("stack-message"),
    zoom: document.getElementById("zoom")
  };

  const safeFixed = (value) => Number(value).toFixed(4);
  const formatDate = (value) => new Intl.DateTimeFormat("en", {
    year: "numeric", month: "short", day: "2-digit", timeZone: "UTC"
  }).format(new Date(value));
  const missionLabel = (feature) => MISSION_LABELS[feature.properties.platform] || feature.properties.platform;
  const sceneMeta = (feature) => {
    const properties = feature.properties;
    return `${properties["sar:frequency_band"]}-band · ${properties["sar:instrument_mode"]} · ${properties["sar:polarizations"].join("/")} · ${properties["sat:orbit_state"]}`;
  };
  const appendText = (parent, tag, text, className = "") => {
    const child = document.createElement(tag);
    child.textContent = text;
    if (className) child.className = className;
    parent.appendChild(child);
    return child;
  };

  function scenePopup(feature) {
    const wrapper = document.createElement("div");
    wrapper.className = "scene-popup";
    appendText(wrapper, "small", "SYNTHETIC DEMO RECORD", "popup-kicker");
    appendText(wrapper, "strong", feature.id);
    appendText(wrapper, "span", `${missionLabel(feature)} · ${formatDate(feature.properties.datetime)}`);
    appendText(wrapper, "span", sceneMeta(feature));
    appendText(wrapper, "span", `Relative orbit ${feature.properties["sat:relative_orbit"]} · ${feature.properties["sar:product_type"]}`);
    return wrapper;
  }

  const updateMapReadout = () => {
    const center = map.getCenter();
    elements.latitude.textContent = safeFixed(center.lat);
    elements.longitude.textContent = safeFixed(center.lng);
    elements.zoom.textContent = String(map.getZoom());
  };

  const boundsToBbox = (bounds) => [
    bounds.getWest(), bounds.getSouth(), bounds.getEast(), bounds.getNorth()
  ];

  const activeFilters = () => ({
    missions: [...document.querySelectorAll(".mission[aria-pressed='true']")]
      .map((button) => button.dataset.mission),
    band: document.getElementById("band").value,
    polarization: document.getElementById("polarization").value,
    orbit: document.getElementById("orbit").value
  });

  const focusScene = (sceneId) => {
    catalogLayer.eachLayer((layer) => {
      if (layer.feature && layer.feature.id === sceneId) {
        map.fitBounds(layer.getBounds(), { padding: [35, 35], maxZoom: 7 });
        layer.openPopup();
      }
    });
  };

  const renderScenes = () => {
    elements.sceneList.replaceChildren();
    if (visibleScenes.length === 0) {
      appendText(elements.sceneList, "p", "No scenes match the active filters and AOI.", "empty-state");
      return;
    }

    visibleScenes
      .slice()
      .sort((left, right) => String(right.properties.datetime).localeCompare(String(left.properties.datetime)))
      .forEach((feature) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "scene-row";
        button.addEventListener("click", () => focusScene(feature.id));
        const top = document.createElement("span");
        appendText(top, "strong", missionLabel(feature));
        appendText(top, "time", formatDate(feature.properties.datetime));
        button.appendChild(top);
        appendText(button, "small", sceneMeta(feature));
        appendText(button, "code", feature.id);
        elements.sceneList.appendChild(button);
      });
  };

  const renderStacks = () => {
    elements.stackList.replaceChildren();
    candidateGroups.forEach((group) => {
      const section = document.createElement("section");
      section.className = "stack-card";
      const first = group.features[0];
      const heading = document.createElement("div");
      appendText(heading, "strong", group.id);
      appendText(heading, "span", `${group.features.length} scenes · ${group.temporalSpanDays} days`);
      section.appendChild(heading);
      appendText(section, "p", `${missionLabel(first)} · ${sceneMeta(first)}`);
      appendText(section, "small", group.features.map((feature) => formatDate(feature.properties.datetime)).join(" → "));
      elements.stackList.appendChild(section);
    });
    elements.stackList.hidden = !stackDetailsOpen;
  };

  const updateView = () => {
    const aoiBbox = activeAoi ? boundsToBbox(activeAoi.getBounds()) : null;
    visibleScenes = catalog.filterScenes(allScenes, activeFilters(), aoiBbox);
    candidateGroups = catalog.groupCandidateStacks(visibleScenes);
    const candidateCount = candidateGroups.reduce((total, group) => total + group.features.length, 0);

    catalogLayer.clearLayers();
    catalogLayer.addData(visibleScenes);
    elements.resultCount.textContent = String(visibleScenes.length);
    elements.candidateCount.textContent = String(candidateCount);
    elements.catalogCount.textContent = `${allScenes.length} fictional records loaded`;
    elements.connectorStatus.textContent = `DEMO · ${visibleScenes.length}/${allScenes.length} VISIBLE`;
    elements.buildStack.disabled = candidateGroups.length === 0;
    elements.stackMessage.textContent = candidateGroups.length > 0
      ? `${candidateGroups.length} compatible group${candidateGroups.length === 1 ? "" : "s"} found. Orbit, mode, product, polarization, and common footprint agree.`
      : "No compatible group has at least two scenes. Change the filters or AOI.";
    if (candidateGroups.length === 0) stackDetailsOpen = false;
    elements.buildStack.textContent = stackDetailsOpen ? "Hide candidate groups" : "Inspect candidate groups";
    renderScenes();
    renderStacks();
  };

  const updateAoi = (layer) => {
    drawnItems.clearLayers();
    drawnItems.addLayer(layer);
    activeAoi = layer;
    const bounds = layer.getBounds();
    elements.aoiStatus.textContent = `BBOX · ${safeFixed(bounds.getWest())}, ${safeFixed(bounds.getSouth())}, ${safeFixed(bounds.getEast())}, ${safeFixed(bounds.getNorth())}`;
    updateView();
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

  document.getElementById("demo-aoi").addEventListener("click", () => {
    const layer = L.rectangle(DEMO_AOI, { color: "#e8b24b", weight: 2, fillOpacity: 0.1 });
    updateAoi(layer);
    map.fitBounds(layer.getBounds(), { padding: [30, 30] });
  });

  document.getElementById("clear-aoi").addEventListener("click", () => {
    drawnItems.clearLayers();
    activeAoi = null;
    elements.aoiStatus.textContent = "No AOI selected";
    updateView();
  });

  document.querySelectorAll(".mission").forEach((button) => {
    button.addEventListener("click", () => {
      const enabled = button.getAttribute("aria-pressed") !== "true";
      button.setAttribute("aria-pressed", String(enabled));
      button.classList.toggle("active", enabled);
      updateView();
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
    document.getElementById(id).addEventListener("change", updateView);
  });

  elements.buildStack.addEventListener("click", () => {
    stackDetailsOpen = !stackDetailsOpen;
    elements.buildStack.textContent = stackDetailsOpen ? "Hide candidate groups" : "Inspect candidate groups";
    renderStacks();
  });

  const loadCatalog = async () => {
    try {
      const [catalogResponse, sourceResponse] = await Promise.all([
        fetch("data/demo-catalog.json"),
        fetch("data/sources.json")
      ]);
      if (!catalogResponse.ok || !sourceResponse.ok) throw new Error("Catalog files are unavailable");
      const demoCatalog = await catalogResponse.json();
      const registry = await sourceResponse.json();
      if (demoCatalog["india_sar:synthetic"] !== true || !Array.isArray(demoCatalog.features)) {
        throw new Error("Demo catalog is not explicitly synthetic");
      }
      allScenes = demoCatalog.features;
      const planned = registry.sources.filter((source) => source.status !== "enabled").length;
      elements.sourceStatus.textContent = `${planned} official connector records tracked; none enabled in the browser.`;
      updateView();
    } catch (error) {
      elements.connectorStatus.textContent = "DEMO CATALOG · LOAD FAILED";
      elements.catalogCount.textContent = "Catalog unavailable";
      elements.stackMessage.textContent = "Serve this repository over HTTP to load local JSON files.";
      elements.sourceStatus.textContent = "Source registry unavailable.";
      appendText(elements.sceneList, "p", error.message, "empty-state");
    }
  };

  loadCatalog();
})();
