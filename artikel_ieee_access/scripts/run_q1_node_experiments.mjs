import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { performance } from "node:perf_hooks";
import {
  encryptBundle,
  encryptCompactQrBundle,
  decryptBundle,
  exportPayloadFromConfig,
} from "../../../lontar/src/core/syncBundle.js";
import {
  sendProviderChatDetailed,
  sendProviderChatWithFailover,
} from "../../../lontar/src/core/providers.js";

globalThis.window = { location: { protocol: "http:" } };

const OUT_JSON = path.resolve(
  "/Users/zakky/Documents/Zakky/Proyek 2 Lontar/crootagent-dev/laporan/artikel_ieee_access/scripts/q1_exp34_results.json"
);

// Exp 3: Real Local HTTP Fault-Injection Failover (HTTP 429/404) & 32k Context Overflow Recovery
async function runExp3() {
  console.log("[Exp 3] Running real HTTP mock failover & 32k context overflow experiments...");
  let mode = "failover";
  let faultRate = 0.0;
  let reqIndex = 0;

  const server = http.createServer((req, res) => {
    let body = "";
    req.on("data", (c) => (body += c));
    req.on("end", () => {
      reqIndex++;
      if (mode === "overflow32k") {
        // Trigger realistic 32k context overflow if serialized payload > 45000 chars
        if (body.length > 45000) {
          res.writeHead(400, { "Content-Type": "application/json" });
          res.end(
            JSON.stringify({
              error: {
                message:
                  "This model's maximum context length is 32768 tokens. However, your messages resulted in 41200 tokens.",
              },
            })
          );
          return;
        }
        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            choices: [
              {
                message: { content: "Recovered cleanly after 32k context compaction." },
                finish_reason: "stop",
              },
            ],
            usage: { prompt_tokens: 1800, completion_tokens: 18, total_tokens: 1818 },
          })
        );
        return;
      }

      const urlPath = req.url || "";
      const slot = Number((urlPath.match(/\/p(\d+)\//) || [])[1] || 0);
      const hash = ((reqIndex * 37 + slot * 17) % 100) / 100.0;
      const shouldFail = hash < faultRate;
      if (shouldFail) {
        const status = slot % 2 === 0 ? 429 : 404;
        res.writeHead(status, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            error: {
              message:
                status === 429
                  ? "Rate limit exceeded (HTTP 429 quota exhausted)"
                  : "Model not found or decommissioned (HTTP 404)",
            },
          })
        );
        return;
      }

      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          choices: [{ message: { content: `OK from slot ${slot}` }, finish_reason: "stop" }],
          usage: { prompt_tokens: 120, completion_tokens: 12, total_tokens: 132 },
        })
      );
    });
  });

  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();

  const makeConfig = (count = 4) => {
    const custom_providers = {};
    for (let i = 0; i < count; i++) {
      custom_providers[`mock_p${i}`] = {
        name: `mock_p${i}`,
        display_name: `Mock Provider ${i}`,
        base_url: `http://127.0.0.1:${port}/p${i}/v1`,
        api_key: `sk-mock-key-${i}`,
        protocol: "openai",
        model: `mock-model-${i}`,
        models: [`mock-model-${i}`],
        enabled: true,
      };
    }
    return {
      default_provider: "mock_p0",
      default_model: "mock-model-0",
      providers: {},
      custom_providers,
    };
  };

  const failoverRates = [0.0, 0.25, 0.5, 0.75];
  const failoverResults = [];

  for (const rate of failoverRates) {
    mode = "failover";
    faultRate = rate;
    reqIndex = 0;
    const trials = 40;
    let singleSuccess = 0;
    let routerSuccess = 0;
    let failoversTriggered = 0;
    const latencies = [];

    for (let t = 0; t < trials; t++) {
      // Single-provider baseline (no failover)
      const cfgSingle = makeConfig(1);
      try {
        await sendProviderChatDetailed({
          providerId: "mock_p0",
          model: "mock-model-0",
          config: cfgSingle,
          messages: [{ role: "user", content: `Trial ${t}` }],
          mode: "build",
        });
        singleSuccess++;
      } catch {
        // expected failure on injected fault
      }

      // Lontar 4-provider Smart Router with failover
      const cfgMulti = makeConfig(4);
      const t0 = performance.now();
      try {
        const out = await sendProviderChatWithFailover({
          providerId: "mock_p0",
          model: "mock-model-0",
          config: cfgMulti,
          messages: [{ role: "user", content: `Trial ${t}` }],
          mode: "build",
        });
        routerSuccess++;
        if (out.failoverFrom || (out.providerId && out.providerId !== "mock_p0")) {
          failoversTriggered++;
        }
        latencies.push(performance.now() - t0);
      } catch {
        // all 4 failed simultaneously
      }
    }

    const meanLat = latencies.length ? latencies.reduce((a, b) => a + b, 0) / latencies.length : 0;
    failoverResults.push({
      fault_rate_pct: Math.round(rate * 100),
      trials,
      single_provider_tcr_pct: Number(((singleSuccess / trials) * 100).toFixed(1)),
      lontar_router_tcr_pct: Number(((routerSuccess / trials) * 100).toFixed(1)),
      failovers_triggered: failoversTriggered,
      mean_latency_ms: Number(meanLat.toFixed(2)),
    });
  }

  // 32k context-window overflow recovery benchmark (20 trials)
  mode = "overflow32k";
  const cfg32k = makeConfig(1);
  const longHistory = [];
  for (let i = 0; i < 12; i++) {
    longHistory.push({
      role: "user",
      content: `Turn ${i}: ` + "Detailed Rust SQLite FTS5 architecture analysis. ".repeat(110),
    });
    longHistory.push({
      role: "assistant",
      content: `Reply ${i}: ` + "Verified schema migration and failover boundary. ".repeat(110),
    });
  }
  longHistory.push({ role: "user", content: "Summarize the final architecture constraints." });

  let recovered = 0;
  const recoveryLatencies = [];
  const overflowTrials = 20;
  for (let t = 0; t < overflowTrials; t++) {
    const t0 = performance.now();
    try {
      const out = await sendProviderChatDetailed({
        providerId: "mock_p0",
        model: `mock-32k-trial-${t}`,
        config: cfg32k,
        messages: longHistory,
        mode: "build",
      });
      if (out.content && out.content.includes("Recovered cleanly")) {
        recovered++;
        recoveryLatencies.push(performance.now() - t0);
      }
    } catch (e) {
      console.error("32k trial failed:", e.message);
    }
  }

  server.close();
  return {
    failover_matrix: failoverResults,
    overflow_32k: {
      trials: overflowTrials,
      recovered,
      recovery_rate_pct: Number(((recovered / overflowTrials) * 100).toFixed(1)),
      mean_recovery_ms: Number(
        (recoveryLatencies.reduce((a, b) => a + b, 0) / Math.max(1, recoveryLatencies.length)).toFixed(2)
      ),
    },
  };
}

// Exp 4: Cryptographic Sync Scaling (lontar1. vs lontar1z.)
async function runExp4() {
  console.log("[Exp 4] Running PBKDF2 + AES-256-GCM lontar1. vs lontar1z. scaling benchmark...");
  const counts = [1, 2, 4, 6, 8, 12, 16];
  const rows = [];

  for (const k of counts) {
    const custom_providers = {};
    for (let i = 0; i < k; i++) {
      custom_providers[`provider_${i + 1}`] = {
        name: `provider_${i + 1}`,
        base_url: `https://api.provider${i + 1}.example.com/v1`,
        api_key: `sk-live-${String(i + 1).padStart(2, "0")}-a8f9c2e1b4d70931f6a5c8e2d1b0a9f4e7c6`,
        model: `model-v4-${i + 1}`,
      };
    }
    const cfg = {
      default_provider: "provider_1",
      providers: {},
      custom_providers,
      recent_models: [{ provider_id: "provider_1", model_id: "model-v4-1" }],
      synced_models: {},
      hidden_models: [],
    };
    const payload = exportPayloadFromConfig(cfg);
    const rawJsonBytes = Buffer.byteLength(JSON.stringify(payload), "utf8");

    const t0 = performance.now();
    const standard = await encryptBundle(payload, "246810");
    const tStd = performance.now() - t0;

    const t1 = performance.now();
    const compact = await encryptCompactQrBundle(payload, "246810");
    const tCmp = performance.now() - t1;

    const dec = await decryptBundle(compact, "246810");
    const restoredCount = Object.keys(dec.custom_providers || {}).length;
    if (restoredCount !== k) {
      throw new Error(`Round-trip mismatch for k=${k}: got ${restoredCount}`);
    }

    const savings = ((standard.length - compact.length) / standard.length) * 100.0;
    rows.push({
      providers: k,
      raw_json_bytes: rawJsonBytes,
      lontar1_chars: standard.length,
      lontar1z_chars: compact.length,
      reduction_pct: Number(savings.toFixed(1)),
      encrypt_std_ms: Number(tStd.toFixed(1)),
      encrypt_qr_ms: Number(tCmp.toFixed(1)),
      fits_qr_v40_l: compact.length <= 2953,
    });
  }
  return rows;
}

const out = {
  exp3_failover_and_32k: await runExp3(),
  exp4_crypto_scaling: await runExp4(),
};
fs.writeFileSync(OUT_JSON, JSON.stringify(out, null, 2));
console.log(JSON.stringify(out, null, 2));
