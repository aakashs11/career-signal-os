import http from "node:http";

import { runCouncil } from "../../vendor/llmcouncil/dist/council.js";

const PORT = Number(process.env.COUNCIL_BRIDGE_PORT ?? 8090);

function json(response, statusCode, payload) {
  response.writeHead(statusCode, {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type"
  });
  response.end(JSON.stringify(payload));
}

function buildCouncilDefaults() {
  const hasOpenAI = Boolean(process.env.OPENAI_API_KEY);
  const hasGemini = Boolean(process.env.GEMINI_API_KEY);
  const hasAnthropic = Boolean(process.env.ANTHROPIC_API_KEY);

  if (hasOpenAI && hasGemini && hasAnthropic) {
    return {
      models: [
        { provider: "openai", model: "gpt-5", label: "ModelA" },
        { provider: "gemini", model: "gemini-2.5-pro", label: "ModelB" },
        { provider: "anthropic", model: "claude-sonnet-4-6-20250514", label: "ModelC" }
      ],
      chairman: {
        provider: "anthropic",
        model: "claude-sonnet-4-6-20250514",
        label: "Chairman"
      }
    };
  }

  return {
    models: [
      { provider: "openai", model: "gpt-4.1", label: "ModelA" },
      { provider: "openai", model: "gpt-4.1-mini", label: "ModelB" },
      { provider: "openai", model: "gpt-4o-mini", label: "ModelC" }
    ],
    chairman: { provider: "openai", model: "gpt-4.1", label: "Chairman" }
  };
}

function statusPayload() {
  const defaults = buildCouncilDefaults();
  return {
    ok: true,
    providers: {
      openai: Boolean(process.env.OPENAI_API_KEY),
      gemini: Boolean(process.env.GEMINI_API_KEY),
      anthropic: Boolean(process.env.ANTHROPIC_API_KEY)
    },
    defaults
  };
}

function readJsonBody(request) {
  return new Promise((resolve, reject) => {
    let body = "";
    request.on("data", (chunk) => {
      body += chunk;
    });
    request.on("end", () => {
      try {
        resolve(body ? JSON.parse(body) : {});
      } catch (error) {
        reject(error);
      }
    });
    request.on("error", reject);
  });
}

const server = http.createServer(async (request, response) => {
  if (request.method === "OPTIONS") {
    json(response, 200, { ok: true });
    return;
  }

  if (request.url === "/health" && request.method === "GET") {
    json(response, 200, { ok: true });
    return;
  }

  if (request.url === "/status" && request.method === "GET") {
    json(response, 200, statusPayload());
    return;
  }

  if (request.url === "/deliberate" && request.method === "POST") {
    try {
      const payload = await readJsonBody(request);
      const defaults = buildCouncilDefaults();
      const result = await runCouncil({
        question: payload.question,
        context: payload.context,
        config: {
          protocol: payload.protocol ?? "debate",
          models: payload.models ?? defaults.models,
          chairman: payload.chairman ?? defaults.chairman,
          maxRounds: payload.maxRounds ?? 2,
          anonymize: payload.anonymize ?? true,
          adaptiveStop: payload.adaptiveStop ?? true
        }
      });
      json(response, 200, result);
    } catch (error) {
      json(response, 500, {
        error: error instanceof Error ? error.message : String(error)
      });
    }
    return;
  }

  json(response, 404, { error: "Not found" });
});

server.listen(PORT, () => {
  console.log(`Council bridge listening on http://localhost:${PORT}`);
});
