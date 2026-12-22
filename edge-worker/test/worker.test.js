import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";

const BASE_ENV = { BASE_SNAPSHOT_URL: "https://example.test", X402_ENABLED: "false", X402_PAY_TO: "" };
const FIX = {
  "/c1/data/recalls_latest.json": { generated_at: "t", recalls: [{ agency: "US_CPSC", severity: "high", title: "Heater", company: "X", hazard: "Fire" }] },
  "/c2/data/orphans_latest.json": { generated_at: "t", plugins: [{ status: "abandoned_gold", active_installs: 50000 }] },
  "/c3/data/tenders_latest.json": { generated_at: "t", tech_matches: [{ title: "Cloud AI API", buyer: "NHS", tech_keywords: ["cloud", "ai"] }] },
};

const origFetch = globalThis.fetch;
test.beforeEach(() => {
  globalThis.fetch = async (u) => new Response(JSON.stringify(FIX[new URL(u).pathname] ?? {}), { status: 200 });
});
test.after(() => { globalThis.fetch = origFetch; });

test("health and c1/c2/c3 filters", async () => {
  const h = await (await worker.fetch(new Request("https://api.test/v1/health"), BASE_ENV)).json();
  assert.equal(h.service, "nicheradar-api");
  const c1 = await (await worker.fetch(new Request("https://api.test/v1/c1/recalls?severity=high"), BASE_ENV)).json();
  assert.equal(c1.count, 1);
  const c2 = await (await worker.fetch(new Request("https://api.test/v1/c2/orphans?status=abandoned_gold&min_installs=20000"), BASE_ENV)).json();
  assert.equal(c2.count, 1);
  const c3 = await (await worker.fetch(new Request("https://api.test/v1/c3/tenders?q=cloud"), BASE_ENV)).json();
  assert.equal(c3.count, 1);
});

test("x402 gate returns HTTP 402", async () => {
  const r = await worker.fetch(new Request("https://api.test/v1/c1/recalls"), { ...BASE_ENV, X402_ENABLED: "true", X402_PAY_TO: "0x000000000000000000000000000000000000dEaD" });
  assert.equal(r.status, 402);
});
