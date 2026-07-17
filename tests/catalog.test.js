"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const catalog = require("../js/catalog.js");

const fixturePath = path.join(__dirname, "..", "data", "demo-catalog.json");
const features = JSON.parse(fs.readFileSync(fixturePath, "utf8")).features;

assert.equal(catalog.bboxIntersects([0, 0, 2, 2], [1, 1, 3, 3]), true);
assert.equal(catalog.bboxIntersects([0, 0, 1, 1], [2, 2, 3, 3]), false);

const bengaluru = catalog.filterScenes(
  features,
  { missions: ["eos04"], band: "C", polarization: "HH", orbit: "descending" },
  [76.7, 12.5, 77.9, 13.4]
);
assert.equal(bengaluru.length, 3);

const januaryAndFebruary2025 = catalog.filterScenes(features, {
  dateFrom: "2025-01-20",
  dateTo: "2025-02-28"
});
assert.deepEqual(
  januaryAndFebruary2025.map((feature) => feature.id).sort(),
  ["DEMO-E04-BLR-002", "DEMO-E04-BLR-003"]
);

const nisarSweepSar = catalog.filterScenes(features, {
  mode: "sweep-sar",
  orbit: "descending",
  look: "left"
});
assert.equal(nisarSweepSar.length, 3);

const groups = catalog.groupCandidateStacks(features);
assert.deepEqual(groups.map((group) => group.features.length), [3, 3, 2]);
assert.equal(groups.reduce((count, group) => count + group.features.length, 0), 8);
assert.equal(groups.every((group) => group.commonBbox.length === 4), true);

const mismatched = features.find((feature) => feature.id === "DEMO-E04-BLR-MISMATCH");
assert.equal(groups.some((group) => group.features.includes(mismatched)), false);

console.log("catalog logic tests passed");
