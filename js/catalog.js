(function attachCatalog(root, factory) {
  "use strict";

  const api = factory();

  if (typeof module === "object" && module.exports) {
    module.exports = api;
  }

  if (root) {
    root.IndiaSarCatalog = api;
  }
})(typeof globalThis !== "undefined" ? globalThis : this, () => {
  "use strict";

  const STACK_FIELDS = [
    "platform",
    "sar:frequency_band",
    "sar:polarizations",
    "sar:instrument_mode",
    "sar:product_type",
    "sat:orbit_state",
    "sat:relative_orbit"
  ];

  const MISSION_IDS = {
    "eos-04": "eos04",
    "risat-1": "risat1",
    nisar: "nisar",
    "risat-2": "risat2"
  };

  const getProperties = (feature) => feature.properties || {};

  const featureBbox = (feature) => {
    if (!Array.isArray(feature.bbox) || feature.bbox.length < 4) {
      return null;
    }
    return feature.bbox.slice(0, 4).map(Number);
  };

  const bboxIntersects = (left, right) => {
    if (!left || !right) return false;
    return !(
      left[2] < right[0] ||
      left[0] > right[2] ||
      left[3] < right[1] ||
      left[1] > right[3]
    );
  };

  const bboxIntersection = (left, right) => {
    if (!bboxIntersects(left, right)) return null;
    return [
      Math.max(left[0], right[0]),
      Math.max(left[1], right[1]),
      Math.min(left[2], right[2]),
      Math.min(left[3], right[3])
    ];
  };

  const missingStackFields = (feature) => {
    const properties = getProperties(feature);
    return STACK_FIELDS.filter((field) => {
      const value = properties[field];
      return value === undefined || value === null || value === "" ||
        (Array.isArray(value) && value.length === 0);
    });
  };

  const normalizedPolarizations = (feature) => {
    const values = getProperties(feature)["sar:polarizations"] || [];
    return [...values].map(String).sort();
  };

  const compatibilityKey = (feature) => {
    if (missingStackFields(feature).length > 0) return null;
    const properties = getProperties(feature);
    return JSON.stringify([
      feature.collection,
      properties.platform,
      properties["sar:frequency_band"],
      normalizedPolarizations(feature),
      properties["sar:instrument_mode"],
      properties["sar:product_type"],
      properties["sat:orbit_state"],
      properties["sat:relative_orbit"]
    ]);
  };

  const splitByCommonOverlap = (features) => {
    const clusters = [];
    const sorted = [...features].sort((left, right) =>
      String(getProperties(left).datetime).localeCompare(String(getProperties(right).datetime))
    );

    sorted.forEach((feature) => {
      const bbox = featureBbox(feature);
      if (!bbox) return;

      const cluster = clusters.find((candidate) => bboxIntersects(candidate.commonBbox, bbox));
      if (cluster) {
        cluster.features.push(feature);
        cluster.commonBbox = bboxIntersection(cluster.commonBbox, bbox);
      } else {
        clusters.push({ features: [feature], commonBbox: bbox });
      }
    });

    return clusters;
  };

  const temporalSpanDays = (features) => {
    const timestamps = features
      .map((feature) => Date.parse(getProperties(feature).datetime))
      .filter(Number.isFinite)
      .sort((left, right) => left - right);
    if (timestamps.length < 2) return 0;
    return Math.round((timestamps[timestamps.length - 1] - timestamps[0]) / 86400000);
  };

  const groupCandidateStacks = (features) => {
    const buckets = new Map();

    features.forEach((feature) => {
      const key = compatibilityKey(feature);
      if (!key) return;
      const bucket = buckets.get(key) || [];
      bucket.push(feature);
      buckets.set(key, bucket);
    });

    const groups = [];
    buckets.forEach((bucket) => {
      splitByCommonOverlap(bucket)
        .filter((cluster) => cluster.features.length >= 2)
        .forEach((cluster) => groups.push({
          ...cluster,
          temporalSpanDays: temporalSpanDays(cluster.features)
        }));
    });

    return groups
      .sort((left, right) => right.features.length - left.features.length)
      .map((group, index) => ({ ...group, id: `STACK-${String(index + 1).padStart(2, "0")}` }));
  };

  const filterScenes = (features, filters = {}, aoiBbox = null) => {
    const hasMissionFilter = Array.isArray(filters.missions);
    const missions = new Set(filters.missions || []);
    const startTime = filters.dateFrom ? Date.parse(`${filters.dateFrom}T00:00:00Z`) : null;
    const endTime = filters.dateTo ? Date.parse(`${filters.dateTo}T23:59:59.999Z`) : null;

    return features.filter((feature) => {
      const properties = getProperties(feature);
      const mission = MISSION_IDS[String(properties.platform).toLowerCase()] || properties.platform;
      const polarizations = properties["sar:polarizations"] || [];
      const acquisitionTime = Date.parse(properties.datetime);

      if (hasMissionFilter && !missions.has(mission)) return false;
      if (Number.isFinite(startTime) && acquisitionTime < startTime) return false;
      if (Number.isFinite(endTime) && acquisitionTime > endTime) return false;
      if (filters.band && properties["sar:frequency_band"] !== filters.band) return false;
      if (filters.polarization && !polarizations.includes(filters.polarization)) return false;
      if (filters.mode && String(properties["sar:instrument_mode"]).toLowerCase() !== String(filters.mode).toLowerCase()) return false;
      if (filters.orbit && properties["sat:orbit_state"] !== filters.orbit) return false;
      if (filters.look && properties["sar:observation_direction"] !== filters.look) return false;
      if (aoiBbox && !bboxIntersects(featureBbox(feature), aoiBbox)) return false;
      return true;
    });
  };

  return {
    STACK_FIELDS,
    bboxIntersection,
    bboxIntersects,
    compatibilityKey,
    featureBbox,
    filterScenes,
    groupCandidateStacks,
    missingStackFields,
    temporalSpanDays
  };
});
