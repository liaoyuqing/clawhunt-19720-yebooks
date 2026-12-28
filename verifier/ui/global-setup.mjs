// Starts a seeded backend and a static frontend server for the UI suite.
// Environment: VERIFY_APP_DIR (app dir), VERIFY_BACKEND_PYTHON, VERIFY_DATASET (default|volume).
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const verifierDir = path.resolve(here, "..");
const appDir = path.resolve(process.env.VERIFY_APP_DIR || path.join(verifierDir, "..", "workspace", "yebooks"));
const backendDir = path.join(appDir, "backend");
const frontendDir = path.join(appDir, "frontend");
const dataset = process.env.VERIFY_DATASET || "default";
const runtimeDir = path.join(verifierDir, ".runtime");
const statePath = path.join(verifierDir, ".ui-state.json");
fs.mkdirSync(runtimeDir, { recursive: true });

function backendPython() {
  if (process.env.VERIFY_BACKEND_PYTHON) return process.env.VERIFY_BACKEND_PYTHON;
  const candidates = [
    path.join(backendDir, ".venv", "Scripts", "python.exe"),
    path.join(backendDir, ".venv", "bin", "python"),
  ];
  for (const candidate of candidates) if (fs.existsSync(candidate)) return candidate;
  return "python";
}

function freePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once("error", reject);
    server.listen(0, "::1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

function wait(ms) { return new Promise((resolve) => setTimeout(resolve, ms)); }

async function waitFor(url, timeoutMs = 45000) {
  const deadline = Date.now() + timeoutMs;
  let lastError = "no attempt";
  while (Date.now() < deadline) {
    try {
      const response = await fetch(url);
      if (response.status < 500) return;
      lastError = "status " + response.status;
    } catch (error) {
      lastError = String(error && error.message ? error.message : error);
    }
    await wait(250);
  }
  throw new Error("timeout waiting for " + url + " (" + lastError + ")");
}

function runSync(command, args, options) {
  const result = spawnSync(command, args, { stdio: "inherit", ...options });
  if (result.status !== 0) throw new Error(command + " " + args.join(" ") + " exited with " + result.status);
}

export default async function globalSetup() {
  const spawnEnv = { ...process.env, YBOOKS_DB_PATH: path.join(runtimeDir, "ui-" + dataset + ".db"), PYTHONUTF8: "1", PYTHONIOENCODING: "utf-8" };
  const python = backendPython();
  if (dataset === "volume") {
    const dataPath = path.join(runtimeDir, "volume-dataset.json");
    runSync(python, [path.join(verifierDir, "fixtures", "make_dataset.py"), "--kind", "volume", "--out", dataPath], { cwd: verifierDir });
    runSync(python, ["-m", "app.seed_cli", "--reset", "--data", dataPath], { cwd: backendDir, env: spawnEnv });
  } else {
    runSync(python, ["-m", "app.seed_cli", "--reset"], { cwd: backendDir, env: spawnEnv });
  }

  const backendPort = await freePort();
  const appPort = await freePort();
  const backendLog = fs.openSync(path.join(runtimeDir, "ui-" + dataset + "-backend.log"), "w");
  const backend = spawn(python, ["-m", "uvicorn", "app.main:app", "--host", "::1", "--port", String(backendPort), "--log-level", "warning"], {
    cwd: backendDir, env: spawnEnv, stdio: ["ignore", backendLog, backendLog],
  });
  const apiUrl = "http://[::1]:" + backendPort;
  try {
    await waitFor(apiUrl + "/api/health");
  } catch (error) {
    try { backend.kill(); } catch {}
    throw error;
  }

  const distDir = path.join(frontendDir, "dist");
  if (!fs.existsSync(path.join(distDir, "index.html"))) {
    try { backend.kill(); } catch {}
    throw new Error("frontend build missing: " + path.join(distDir, "index.html") + " (run npm run build in the app frontend)");
  }
  const serveLog = fs.openSync(path.join(runtimeDir, "ui-" + dataset + "-serve.log"), "w");
  const serve = spawn(process.execPath, [path.join(verifierDir, "serve.mjs"), "--dist", distDir, "--port", String(appPort), "--api", apiUrl], {
    cwd: verifierDir, stdio: ["ignore", serveLog, serveLog],
  });
  const appUrl = "http://[::1]:" + appPort;
  try {
    await waitFor(appUrl + "/login");
  } catch (error) {
    try { serve.kill(); backend.kill(); } catch {}
    throw error;
  }

  fs.writeFileSync(statePath, JSON.stringify({ appUrl, apiUrl, dataset, backendPid: backend.pid, servePid: serve.pid, startedAt: new Date().toISOString() }, null, 2), "utf8");
}

