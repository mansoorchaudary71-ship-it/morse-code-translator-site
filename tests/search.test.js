const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const { searchEntries } = require("../assets/header.js");
const index = JSON.parse(fs.readFileSync(
  path.join(__dirname, "..", "assets", "search-index.json"), "utf8"));

test("search index covers 9 tools + 8 company pages", () => {
  assert.strictEqual(index.entries.length, 17);
  assert.strictEqual(index.entries.filter(e => e.category === "Tool").length, 9);
});
test("sos finds SOS tool first", () => {
  assert.strictEqual(searchEntries(index.entries, "sos")[0].url, "sos-in-morse-code/");
});
test("alphabet finds chart (synonym)", () => {
  assert.strictEqual(searchEntries(index.entries, "alphabet")[0].url, "morse-code-chart/");
});
test("emergency finds SOS (synonym)", () => {
  assert.strictEqual(searchEntries(index.entries, "emergency")[0].url, "sos-in-morse-code/");
});
test("typo decodr still finds decoder", () => {
  const urls = searchEntries(index.entries, "decodr").map(e => e.url);
  assert.ok(urls.includes("morse-code-decoder/"), urls.join(","));
});
test("empty query lists all 9 tools", () => {
  assert.strictEqual(searchEntries(index.entries, "").length, 9);
});
