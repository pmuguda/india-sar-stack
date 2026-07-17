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
  const MISSION_IDS = {
    "eos-04": "eos04",
    "risat-1": "risat1",
    nisar: "nisar",
    "risat-2": "risat2"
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
  let months = [];
  let timelineFrom = 0;
  let timelineTo = 0;
  let orbitFilter = "";
  let lookFilter = "";
  let catalogMode = "demo";

  const elements = {
    aoiStatus: document.getElementById("aoi-status"),
    buildStack: document.getElementById("build-stack"),
    candidateCount: document.getElementById("candidate-count"),
    catalogCount: document.getElementById("catalog-count"),
    connectorStatus: document.getElementById("connector-status"),
    latitude: document.getElementById("latitude"),
    longitude: document.getElementById("longitude"),
    modeSelect: document.getElementById("modeSel"),
    modeValue: document.getElementById("modeVal"),
    resultCount: document.getElementById("result-count"),
    sceneList: document.getElementById("scene-list"),
    sourceStatus: document.getElementById("source-status"),
    stackList: document.getElementById("stack-list"),
    stackMessage: document.getElementById("stack-message"),
    visibleCount: document.getElementById("visCount"),
    zoom: document.getElementById("zoom")
  };

  const safeFixed = (value) => Number(value).toFixed(4);
  const formatDate = (value) => new Intl.DateTimeFormat("en", {
    year: "numeric", month: "short", day: "2-digit", timeZone: "UTC"
  }).format(new Date(value));
  const missionLabel = (feature) => MISSION_LABELS[feature.properties.platform] || feature.properties.platform;
  const sceneMeta = (feature) => {
    const properties = feature.properties;
    const parts = [];
    if (properties["sar:frequency_band"]) parts.push(`${properties["sar:frequency_band"]}-band`);
    if (properties["sar:instrument_mode"]) parts.push(properties["sar:instrument_mode"]);
    if (Array.isArray(properties["sar:polarizations"]) && properties["sar:polarizations"].length) {
      parts.push(properties["sar:polarizations"].join("/"));
    } else if (properties["india_sar:provider_polarization"]) {
      parts.push(`${properties["india_sar:provider_polarization"]} (provider code)`);
    }
    if (properties["sat:orbit_state"]) parts.push(properties["sat:orbit_state"]);
    return parts.join(" · ") || "Metadata incomplete";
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
    appendText(
      wrapper,
      "small",
      feature.properties["india_sar:synthetic"]
        ? "SYNTHETIC DEMO RECORD"
        : "LOCAL BHOONIDHI METADATA · PROVIDER TERMS APPLY",
      "popup-kicker"
    );
    appendText(wrapper, "strong", feature.id);
    appendText(wrapper, "span", `${missionLabel(feature)} · ${formatDate(feature.properties.datetime)}`);
    appendText(wrapper, "span", sceneMeta(feature));
    const relativeOrbit = feature.properties["sat:relative_orbit"];
    const product = feature.properties["sar:product_type"] || "unknown product";
    appendText(
      wrapper,
      "span",
      `${relativeOrbit === undefined ? "Relative orbit unknown" : `Relative orbit ${relativeOrbit}`} · ${product}`
    );
    if (feature.properties["india_sar:attribution"]) {
      appendText(wrapper, "span", `Attribution: ${feature.properties["india_sar:attribution"]}`);
    }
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

  const monthEndDate = (month) => {
    const [year, monthNumber] = month.split("-").map(Number);
    return new Date(Date.UTC(year, monthNumber, 0)).toISOString().slice(0, 10);
  };

  const activeFilters = () => ({
    missions: [...document.querySelectorAll(".mission[aria-pressed='true']")]
      .map((button) => button.dataset.mission),
    dateFrom: months.length ? `${months[timelineFrom]}-01` : "",
    dateTo: months.length ? monthEndDate(months[timelineTo]) : "",
    mode: elements.modeSelect.value,
    band: document.getElementById("band").value,
    polarization: document.getElementById("polarization").value,
    orbit: orbitFilter,
    look: lookFilter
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

  const timelinePercent = (index) => months.length > 1 ? index / (months.length - 1) * 100 : 0;

  const setTimelineRange = (from, to) => {
    timelineFrom = Math.max(0, Math.min(from, to));
    timelineTo = Math.min(months.length - 1, Math.max(from, to));
    const startPercent = timelinePercent(timelineFrom);
    const endPercent = timelinePercent(timelineTo);
    const selection = document.getElementById("sel");
    const fromHandle = document.getElementById("hFrom");
    const toHandle = document.getElementById("hTo");

    selection.style.left = `${startPercent}%`;
    selection.style.width = `${endPercent - startPercent}%`;
    fromHandle.style.left = `${startPercent}%`;
    toHandle.style.left = `${endPercent}%`;
    document.getElementById("gFrom").textContent = months[timelineFrom] || "—";
    document.getElementById("gTo").textContent = months[timelineTo] || "—";
    document.getElementById("rngFrom").textContent = months[timelineFrom] || "—";
    document.getElementById("rngTo").textContent = months[timelineTo] || "—";
    const duration = timelineTo - timelineFrom + 1;
    document.getElementById("rngDur").textContent = `${duration} month${duration === 1 ? "" : "s"}`;
    document.querySelectorAll("#hist .hist-bar").forEach((bar, index) => {
      bar.classList.toggle("out", index < timelineFrom || index > timelineTo);
    });
  };

  const buildTimelineHistogram = (features) => {
    const histogram = document.getElementById("hist");
    histogram.replaceChildren();
    const data = months.map(() => ({ "eos-04": 0, "risat-1": 0, nisar: 0, "risat-2": 0 }));

    features.forEach((feature) => {
      const month = feature.properties.datetime.slice(0, 7);
      const index = months.indexOf(month);
      const platform = feature.properties.platform;
      if (index >= 0 && Object.hasOwn(data[index], platform)) data[index][platform] += 1;
    });

    const totals = data.map((entry) => Object.values(entry).reduce((sum, count) => sum + count, 0));
    const maximum = Math.max(...totals, 1);

    data.forEach((entry, index) => {
      const total = totals[index];
      const bar = document.createElement("div");
      bar.className = "hist-bar";
      bar.style.height = `${total / maximum * 100}%`;
      let offset = 0;

      ["risat-2", "nisar", "risat-1", "eos-04"].forEach((platform) => {
        const height = total ? entry[platform] / total * 100 : 0;
        const segment = document.createElement("div");
        segment.className = "hist-segment";
        segment.style.height = `${height}%`;
        segment.style.bottom = `${offset}%`;
        segment.style.background = MISSION_COLORS[platform];
        segment.style.opacity = "0.8";
        bar.appendChild(segment);
        offset += height;
      });
      histogram.appendChild(bar);
    });
  };

  const buildTimelineAxis = () => {
    const axis = document.getElementById("axis");
    axis.replaceChildren();
    const step = months.length > 120 ? 24 : months.length > 60 ? 12 : months.length > 24 ? 6 : months.length > 12 ? 3 : 1;
    const addTick = (index, left) => {
      const tick = document.createElement("div");
      tick.className = "timeline-tick";
      tick.style.left = left;
      appendText(tick, "span", months[index]);
      axis.appendChild(tick);
    };
    for (let index = 0; index < months.length; index += step) {
      addTick(index, `${timelinePercent(index)}%`);
    }
    addTick(months.length - 1, "100%");
  };

  const initializeTimeline = (features) => {
    const timestamps = features
      .map((feature) => Date.parse(feature.properties.datetime))
      .filter(Number.isFinite);
    if (timestamps.length === 0) return;

    const first = new Date(Math.min(...timestamps));
    const last = new Date(Math.max(...timestamps));
    let year = first.getUTCFullYear();
    let month = first.getUTCMonth() + 1;
    const lastYear = last.getUTCFullYear();
    const lastMonth = last.getUTCMonth() + 1;
    months = [];
    while (year < lastYear || (year === lastYear && month <= lastMonth)) {
      months.push(`${year}-${String(month).padStart(2, "0")}`);
      month += 1;
      if (month > 12) {
        month = 1;
        year += 1;
      }
    }

    timelineFrom = Math.max(0, months.length - 24);
    timelineTo = months.length - 1;
    buildTimelineHistogram(features);
    buildTimelineAxis();
    setTimelineRange(timelineFrom, timelineTo);

    const track = document.getElementById("track");
    const dragHandle = (which) => (event) => {
      event.preventDefault();
      const rectangle = track.getBoundingClientRect();
      const move = (pointerEvent) => {
        const fraction = (pointerEvent.clientX - rectangle.left) / rectangle.width;
        const index = Math.round(Math.max(0, Math.min(1, fraction)) * (months.length - 1));
        if (which === "from") setTimelineRange(Math.min(index, timelineTo), timelineTo);
        else setTimelineRange(timelineFrom, Math.max(index, timelineFrom));
      };
      const finish = () => {
        document.removeEventListener("pointermove", move);
        document.removeEventListener("pointerup", finish);
        updateView();
      };
      document.addEventListener("pointermove", move);
      document.addEventListener("pointerup", finish);
    };

    document.getElementById("hFrom").addEventListener("pointerdown", dragHandle("from"));
    document.getElementById("hTo").addEventListener("pointerdown", dragHandle("to"));
    track.addEventListener("pointerdown", (event) => {
      if (event.target.closest(".timeline-handle")) return;
      const rectangle = track.getBoundingClientRect();
      const fraction = (event.clientX - rectangle.left) / rectangle.width;
      const index = Math.round(Math.max(0, Math.min(1, fraction)) * (months.length - 1));
      if (Math.abs(index - timelineFrom) <= Math.abs(index - timelineTo)) {
        setTimelineRange(Math.min(index, timelineTo), timelineTo);
      } else {
        setTimelineRange(timelineFrom, Math.max(index, timelineFrom));
      }
      updateView();
    });
  };

  const populateModes = (features) => {
    const modes = new Set();
    features.forEach((feature) => {
      const mode = feature.properties["sar:instrument_mode"];
      if (mode) modes.add(mode.toLowerCase());
    });
    [...modes].sort().forEach((mode) => {
      const option = document.createElement("option");
      option.value = mode;
      option.textContent = mode.replaceAll("_", " ");
      elements.modeSelect.appendChild(option);
    });
  };

  const updateView = () => {
    const aoiBbox = activeAoi ? boundsToBbox(activeAoi.getBounds()) : null;
    visibleScenes = catalog.filterScenes(allScenes, activeFilters(), aoiBbox);
    candidateGroups = catalog.groupCandidateStacks(visibleScenes);
    const candidateCount = candidateGroups.reduce((total, group) => total + group.features.length, 0);

    catalogLayer.clearLayers();
    catalogLayer.addData(visibleScenes);
    elements.resultCount.textContent = String(visibleScenes.length);
    elements.visibleCount.textContent = String(visibleScenes.length);
    elements.candidateCount.textContent = String(candidateCount);
    elements.catalogCount.textContent = catalogMode === "local"
      ? `${allScenes.length} normalized local records loaded`
      : `${allScenes.length} fictional records loaded`;
    elements.connectorStatus.textContent = catalogMode === "local"
      ? `LOCAL BHOONIDHI · ${visibleScenes.length}/${allScenes.length} VISIBLE`
      : `DEMO · ${visibleScenes.length}/${allScenes.length} VISIBLE`;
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

  elements.modeSelect.addEventListener("change", (event) => {
    elements.modeValue.textContent = event.target.value ? event.target.value.toUpperCase() : "ALL";
    updateView();
  });

  document.querySelectorAll(".segment-control[data-group]").forEach((segment) => {
    segment.addEventListener("click", (event) => {
      const button = event.target.closest("button");
      if (!button) return;
      segment.querySelectorAll("button").forEach((candidate) => {
        candidate.setAttribute("aria-pressed", String(candidate === button));
      });
      if (segment.dataset.group === "orbit") {
        orbitFilter = button.dataset.v === "all" ? "" : button.dataset.v === "asc" ? "ascending" : "descending";
      }
      if (segment.dataset.group === "look") {
        lookFilter = button.dataset.v === "all" ? "" : button.dataset.v;
      }
      updateView();
    });
  });

  ["band", "polarization"].forEach((id) => {
    document.getElementById(id).addEventListener("change", updateView);
  });

  document.getElementById("resetBtn").addEventListener("click", () => {
    document.querySelectorAll(".mission").forEach((button) => {
      const enabled = button.dataset.mission !== "risat2";
      button.setAttribute("aria-pressed", String(enabled));
      button.classList.toggle("active", enabled);
    });
    if (months.length) setTimelineRange(Math.max(0, months.length - 24), months.length - 1);
    elements.modeSelect.value = "";
    elements.modeValue.textContent = "ALL";
    document.getElementById("band").value = "";
    document.getElementById("polarization").value = "";
    orbitFilter = "";
    lookFilter = "";
    document.querySelectorAll(".segment-control button").forEach((button) => {
      button.setAttribute("aria-pressed", String(button.dataset.v === "all"));
    });
    drawnItems.clearLayers();
    activeAoi = null;
    elements.aoiStatus.textContent = "No AOI selected";
    updateView();
  });

  elements.buildStack.addEventListener("click", () => {
    stackDetailsOpen = !stackDetailsOpen;
    elements.buildStack.textContent = stackDetailsOpen ? "Hide candidate groups" : "Inspect candidate groups";
    renderStacks();
  });

  const loadCatalog = async () => {
    try {
      const localRequested = new URLSearchParams(window.location.search).get("catalog") === "local";
      const catalogUrl = localRequested ? "data/local-catalog.json" : "data/demo-catalog.json";
      const [catalogResponse, sourceResponse] = await Promise.all([
        fetch(catalogUrl),
        fetch("data/sources.json")
      ]);
      if (!catalogResponse.ok || !sourceResponse.ok) throw new Error("Catalog files are unavailable");
      const loadedCatalog = await catalogResponse.json();
      const registry = await sourceResponse.json();
      if (!Array.isArray(loadedCatalog.features)) {
        throw new Error("Selected catalog is not a FeatureCollection");
      }
      if (!localRequested && loadedCatalog["india_sar:synthetic"] !== true) {
        throw new Error("Demo catalog is not explicitly synthetic");
      }
      if (localRequested && loadedCatalog["india_sar:local_only"] !== true) {
        throw new Error("Local catalog is missing its local-only marker");
      }
      catalogMode = localRequested ? "local" : "demo";
      allScenes = loadedCatalog.features;
      populateModes(allScenes);
      initializeTimeline(allScenes);
      const planned = registry.sources.filter((source) => source.status !== "enabled").length;
      elements.sourceStatus.textContent = localRequested
        ? "Private local metadata view; upstream assets are not mirrored."
        : `${planned} official connector records tracked; none enabled in the browser.`;
      updateView();
    } catch (error) {
      elements.connectorStatus.textContent = "CATALOG · LOAD FAILED";
      elements.catalogCount.textContent = "Catalog unavailable";
      elements.stackMessage.textContent = "Pull a local catalog first, or remove ?catalog=local to use the demo.";
      elements.sourceStatus.textContent = "Source registry unavailable.";
      appendText(elements.sceneList, "p", error.message, "empty-state");
    }
  };

  loadCatalog();
})();
