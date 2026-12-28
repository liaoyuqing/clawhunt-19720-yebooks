// Static file server for the built frontend with SPA fallback and an /api reverse proxy.
import fs from "node:fs";
import http from "node:http";
import path from "node:path";

const args = process.argv.slice(2);
function arg(name, fallback) {
  const index = args.indexOf(name);
  return index >= 0 ? args[index + 1] : fallback;
}

const distDir = path.resolve(arg("--dist"));
const port = Number(arg("--port", "4180"));
const apiTarget = arg("--api", "");
const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".mjs": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ico": "image/x-icon",
  ".woff2": "font/woff2",
};

function proxy(req, res) {
  if (!apiTarget) {
    res.writeHead(502, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ detail: { code: "api_target_missing" } }));
    return;
  }
  (async () => {
    const target = new URL(req.url ?? "/", apiTarget);
    const headers = { ...req.headers };
    delete headers.host;
    headers.host = target.host;
    const proxyReq = http.request(target, { method: req.method, headers }, (proxyRes) => {
      res.writeHead(proxyRes.statusCode ?? 502, proxyRes.headers);
      proxyRes.pipe(res);
    });
    proxyReq.on("error", () => {
      if (!res.headersSent) res.writeHead(502, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ detail: { code: "bad_gateway" } }));
    });
    req.pipe(proxyReq);
  })().catch(() => {
    if (!res.headersSent) res.writeHead(502, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ detail: { code: "bad_gateway" } }));
  });
}

function serveStatic(req, res) {
  const urlPath = decodeURIComponent((req.url ?? "/").split("?")[0]);
  let filePath = path.normalize(path.join(distDir, urlPath));
  if (!filePath.startsWith(distDir)) {
    res.writeHead(403);
    res.end("forbidden");
    return;
  }
  fs.stat(filePath, (err, stat) => {
    if (err || !stat.isFile()) {
      if (path.extname(urlPath)) {
        res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
        res.end("not found");
        return;
      }
      filePath = path.join(distDir, "index.html");
    }
    fs.readFile(filePath, (readErr, data) => {
      if (readErr) {
        res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
        res.end("not found");
        return;
      }
      res.writeHead(200, {
        "Content-Type": MIME[path.extname(filePath)] ?? "application/octet-stream",
        "Cache-Control": "no-store",
      });
      res.end(data);
    });
  });
}

const server = http.createServer((req, res) => {
  if ((req.url ?? "").startsWith("/api/")) {
    proxy(req, res);
    return;
  }
  serveStatic(req, res);
});

server.listen(port, "::1", () => {
  console.log("yebooks static server listening on " + port);
});

