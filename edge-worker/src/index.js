/**
 * NicheRadar Unified Edge API (Cloudflare Workers Free Tier, <2ms CPU target).
 * Serves precomputed C1-C3 open-data feeds with optional x402 Base USDC gate.
 */

function jsonResponse(body, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "public, max-age=300",
      "Access-Control-Allow-Origin": "*",
      ...extraHeaders,
    },
  });
}

function checkX402Gate(request, env) {
  if (env.X402_ENABLED !== "true" || !env.X402_PAY_TO) return null;
  if (!request.headers.get("X-PAYMENT")) {
    return jsonResponse(
      {
        error: "payment_required",
        protocol: "x402",
        network: env.X402_NETWORK || "base",
        asset: "USDC",
        price_usd: env.X402_PRICE_USD || "0.01",
        pay_to: env.X402_PAY_TO,
      },
      402,
      { "X-Payment-Required": "x402" }
    );
  }
  return null;
}

async function loadJson(baseUrl, relPath) {
  const upstream = await fetch(`${baseUrl}${relPath}`, { cf: { cacheTtl: 600 } });
  if (!upstream.ok) return { error: jsonResponse({ ok: false, error: `Upstream HTTP ${upstream.status}` }, 502) };
  return { data: await upstream.json() };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;
    const base = String(env.BASE_SNAPSHOT_URL || "").replace(/\/+$/, "");

    if (path === "/" || path === "/v1/health") {
      return jsonResponse({
        ok: true,
        service: "nicheradar-api",
        x402_enabled: env.X402_ENABLED === "true",
        routes: ["/v1/health", "/v1/c1/recalls", "/v1/c2/orphans", "/v1/c3/tenders"],
      });
    }

    const gated = checkX402Gate(request, env);
    if (gated) return gated;

    if (path === "/v1/c1/recalls") {
      const { data, error } = await loadJson(base, "/c1/data/recalls_latest.json");
      if (error) return error;
      const agency = url.searchParams.get("agency")?.trim().toUpperCase();
      const sev = url.searchParams.get("severity")?.trim().toLowerCase();
      const q = url.searchParams.get("q")?.trim().toLowerCase();
      let items = Array.isArray(data.recalls) ? data.recalls : [];
      if (agency) items = items.filter((r) => r.agency === agency);
      if (sev) items = items.filter((r) => r.severity === sev);
      if (q) items = items.filter((r) => `${r.title} ${r.company} ${r.hazard}`.toLowerCase().includes(q));
      return jsonResponse({ generated_at: data.generated_at, count: items.length, recalls: items });
    }

    if (path === "/v1/c2/orphans") {
      const { data, error } = await loadJson(base, "/c2/data/orphans_latest.json");
      if (error) return error;
      const status = url.searchParams.get("status")?.trim();
      const minInst = Number(url.searchParams.get("min_installs") || 0);
      let items = Array.isArray(data.plugins) ? data.plugins : [];
      if (status) items = items.filter((p) => p.status === status);
      if (minInst > 0) items = items.filter((p) => (p.active_installs || 0) >= minInst);
      return jsonResponse({ generated_at: data.generated_at, count: items.length, plugins: items });
    }

    if (path === "/v1/c3/tenders") {
      const { data, error } = await loadJson(base, "/c3/data/tenders_latest.json");
      if (error) return error;
      const q = url.searchParams.get("q")?.trim().toLowerCase();
      let items = Array.isArray(data.tech_matches) ? data.tech_matches : [];
      if (q) items = items.filter((t) => `${t.title} ${t.buyer} ${(t.tech_keywords || []).join(" ")}`.toLowerCase().includes(q));
      return jsonResponse({ generated_at: data.generated_at, count: items.length, tech_matches: items });
    }

    return jsonResponse({ ok: false, error: "not_found" }, 404);
  },
};
