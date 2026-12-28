#!/usr/bin/env node
// 页间书局题包自检：四部分齐全、19 个关键入口、18 条种子勘误、补丁与验收器可定位。
// 用法：node tools/check-package.mjs   退出码 0=通过，1=缺失/计数不符。
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const failures = [];

function exists(rel) {
  return fs.existsSync(path.join(root, rel));
}
function requireFile(rel) {
  if (!exists(rel)) failures.push("missing file: " + rel);
}
function requireDir(rel) {
  if (!exists(rel)) failures.push("missing dir: " + rel);
}
function countFiles(dir, predicate) {
  let count = 0;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      if (entry.name === "node_modules" || entry.name === ".venv" || entry.name === "__pycache__") continue;
      count += countFiles(full, predicate);
    } else if (!predicate || predicate(full)) {
      count += 1;
    }
  }
  return count;
}

const parts = ["task", "workspace/yebooks", "solution", "verifier"];
for (const part of parts) requireDir(part);

const required = [
  "README.md",
  "LICENSE",
  "task/README.md",
  "task/brief.md",
  "task/R1.md",
  "task/R2.md",
  "task/R3.md",
  "task/contract.md",
  "workspace/yebooks/README.md",
  "workspace/yebooks/backend/app/main.py",
  "workspace/yebooks/backend/app/models.py",
  "workspace/yebooks/backend/migrations/versions/0001_initial.py",
  "workspace/yebooks/backend/seed_data/default.json",
  "workspace/yebooks/backend/requirements.txt",
  "workspace/yebooks/backend/requirements-dev.txt",
  "workspace/yebooks/frontend/package.json",
  "workspace/yebooks/frontend/package-lock.json",
  "workspace/yebooks/frontend/src/App.tsx",
  "solution/solution.patch",
  "solution/README.md",
  "verifier/run.py",
  "verifier/package.json",
  "verifier/README.md",
  "verifier/tests/test_r1_errata.py",
  "verifier/tests/test_r2_reprints.py",
  "verifier/tests/test_r3_concurrency.py",
  "verifier/tests/test_volume.py",
  "verifier/ui/legacy.spec.ts",
  "verifier/ui/errata.spec.ts",
  "verifier/ui/workflow.spec.ts",
  "verifier/ui/volume.spec.ts",
  "verifier/fixtures/dataset.py",
  "provenance/AUTHORIZATION.md",
  "provenance/SOURCES.md",
  "provenance/DEPENDENCIES.md",
  "provenance/FILE-SOURCES.csv",
  "verification/README.md",
];
for (const rel of required) requireFile(rel);

let seed = null;
try {
  seed = JSON.parse(fs.readFileSync(path.join(root, "workspace/yebooks/backend/seed_data/default.json"), "utf8"));
} catch (error) {
  failures.push("cannot read seed dataset: " + error.message);
}

let counts = null;
let errataIds = [];
if (seed) {
  counts = {
    books: (seed.books ?? []).length,
    printings: (seed.printings ?? []).length,
    lockedPrintings: (seed.printings ?? []).filter((p) => p.status === "locked").length,
    errata: (seed.errata ?? []).length,
    users: (seed.users ?? []).length,
    categories: (seed.categories ?? []).length,
  };
  errataIds = (seed.errata ?? []).map((e) => e.id);
  const expected = { books: 3, printings: 6, lockedPrintings: 2, errata: 18, users: 4, categories: 3 };
  for (const [key, value] of Object.entries(expected)) {
    if (counts[key] !== value) failures.push(`seed count ${key}=${counts[key]} (expected ${value})`);
  }
  const roles = (seed.users ?? []).map((u) => u.role).sort();
  if (roles.join(",") !== "chief,editor,editor,print_ops") failures.push("seed roles: " + roles.join(","));
  const statuses = { pending: 0, accepted: 0, rejected: 0 };
  for (const item of seed.errata ?? []) statuses[item.status] = (statuses[item.status] ?? 0) + 1;
  if (statuses.pending !== 5 || statuses.accepted !== 10 || statuses.rejected !== 3) failures.push("errata status mix: " + JSON.stringify(statuses));
  const applied = (seed.errata ?? []).filter((e) => e.appliedInPrintingId != null).length;
  if (applied !== 5) failures.push("applied errata count: " + applied);
}

if (exists("solution/solution.patch")) {
  const bytes = fs.statSync(path.join(root, "solution/solution.patch")).size;
  if (bytes < 10000) failures.push("solution.patch suspiciously small: " + bytes);
}

const verifierTests = countFiles(path.join(root, "verifier/tests"), (f) => f.endsWith(".py") && path.basename(f).startsWith("test_"));
const verifierUi = countFiles(path.join(root, "verifier/ui"), (f) => f.endsWith(".spec.ts"));
const workspaceFiles = countFiles(path.join(root, "workspace/yebooks"));
const solutionFiles = countFiles(path.join(root, "solution"));
const verificationFiles = exists("verification") ? countFiles(path.join(root, "verification")) : 0;

console.log("PACKAGE CHECK · 页间书局 印次基线 × 增量勘误（pid 19720）");
console.log("parts: " + parts.join("  "));
console.log("task files: " + countFiles(path.join(root, "task")));
console.log("workspace/yebooks files: " + workspaceFiles);
console.log("solution files: " + solutionFiles);
console.log("verifier pytest modules: " + verifierTests + "  playwright specs: " + verifierUi);
console.log("verification evidence files: " + verificationFiles);
if (counts) {
  console.log("seed counts: " + Object.entries(counts).map(([k, v]) => `${k}=${v}`).join(" "));
  console.log("seed errata (" + errataIds.length + "): " + errataIds.join(","));
}
if (failures.length) {
  console.log("FAILURES (" + failures.length + "):");
  for (const line of failures) console.log("  - " + line);
  process.exitCode = 1;
} else {
  console.log("PACKAGE CHECK PASS");
  process.exitCode = 0;
}

