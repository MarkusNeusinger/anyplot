#!/usr/bin/env node
// Blank-page sample probe for agents.anyplot.code.profiles.javascript.smoke.
//
// Reuses `buildHtml` from `automation/js-render/render.mjs` without modifying the
// render harness: loads the library's UMD bundle (or bundles `muix.tsx` with
// esbuild), sets `window.ANYPLOT_THEME`, `window.ANYPLOT_TOKENS`, and
// `window.ANYPLOT_SIZE` identically to a `light` render, runs the sliced head and
// `// Data` block in headless Chromium, and validates `data` in the page before
// CDP serialization can coerce `Date`, `NaN`, `Infinity`, or `undefined`.
//
// Exit codes:
//   0 — valid sample table written to `outPath` (`status: "pass"`)
//   1 — snippet compile/runtime error or invalid `data` (`status: "fail"`)
//   2 — runner/environment failure (missing bundle, Chromium launch failure, usage)

import { existsSync } from "node:fs";
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { build as esbuild } from "esbuild";
import { chromium } from "playwright";

import { buildHtml } from "../../../../../automation/js-render/render.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..", "..", "..", "..");
const NODE_MODULES = process.env.ANYPLOT_NODE_MODULES || path.join(REPO_ROOT, "node_modules");
const BUILD_ROOT = process.env.ANYPLOT_NODE_MODULES ? path.dirname(path.resolve(NODE_MODULES)) : REPO_ROOT;

const DEVICE_SCALE_FACTOR = 2;
const ORIENTATIONS = {
  landscape: { cssWidth: 1600, cssHeight: 900 },
  square: { cssWidth: 1200, cssHeight: 1200 },
};

const IMPRINT_PALETTE = [
  "#009E73",
  "#C475FD",
  "#4467A3",
  "#BD8233",
  "#AE3030",
  "#2ABCCD",
  "#954477",
  "#99B314",
];

function themeTokens(theme) {
  const light = theme !== "dark";
  const ink = light ? "#1A1A17" : "#F0EFE8";
  const pageBg = light ? "#FAF8F1" : "#1A1A17";
  return {
    theme: light ? "light" : "dark",
    pageBg,
    elevatedBg: light ? "#FFFDF6" : "#242420",
    ink,
    inkSoft: light ? "#4A4A44" : "#B8B7B0",
    grid: light ? "rgba(26,26,23,0.15)" : "rgba(240,239,232,0.15)",
    palette: IMPRINT_PALETTE,
    amber: "#DDCC77",
    seq: ["#009E73", "#4467A3"],
    div: ["#AE3030", pageBg, "#4467A3"],
    seqFields: light
      ? [[0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1, "#351E45"]]
      : [[0, "#404C02"], [0.487, "#009E73"], [1, "#CDD9FF"]],
    seqMarks: light
      ? [[0, "#009E73"], [0.687, "#024582"], [1, "#351E45"]]
      : [[0, "#6F7E20"], [0.21, "#009E73"], [1, "#CDD9FF"]],
    divFields: [[0, "#AE3030"], [0.5, pageBg], [1, "#4467A3"]],
    divMarks: [[0, "#AE3030"], [0.5, light ? "#6B6A63" : "#686762"], [1, "#4467A3"]],
  };
}

const BUNDLES = {
  chartjs: { global: "Chart", dist: "chart.js/dist/chart.umd.js" },
  d3: { global: "d3", dist: "d3/dist/d3.min.js" },
  echarts: { global: "echarts", dist: "echarts/dist/echarts.min.js" },
  highcharts: { global: "Highcharts", dist: "highcharts/highcharts.js" },
  muix: { framework: "react" },
};

const SNIPPET_URL = "anyplot-probe-snippet.js";
const BUNDLE_URL = "anyplot-probe-bundle.js";
// `buildHtml` prepends `\ntry {\n` before `snippetSource` and `\n` before `bundleSource`.
const SNIPPET_LINE_OFFSET = 2;
const BUNDLE_LINE_OFFSET = 1;

const VLQ_DIGITS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

function vlqSegment(segment) {
  const values = [];
  let value = 0;
  let shift = 0;
  for (const char of segment) {
    const digit = VLQ_DIGITS.indexOf(char);
    if (digit < 0) return null;
    value += (digit & 31) << shift;
    if (digit & 32) {
      shift += 5;
    } else {
      values.push(value & 1 ? -(value >>> 1) : value >>> 1);
      value = 0;
      shift = 0;
    }
  }
  return values;
}

function mappedLine(map, line, column, sourcePath) {
  let source = 0;
  let sourceLine = 0;
  let found = null;
  const lines = String(map.mappings || "").split(";");
  for (let index = 0; index < Math.min(line, lines.length); index += 1) {
    let generated = 0;
    for (const segment of lines[index].split(",")) {
      const values = segment ? vlqSegment(segment) : null;
      if (!values || !values.length) continue;
      generated += values[0];
      if (values.length >= 4) {
        source += values[1];
        sourceLine += values[2];
      }
      if (index === line - 1 && generated <= column - 1) {
        found = values.length >= 4 ? { source, sourceLine } : null;
      }
    }
  }
  if (found === null) return null;
  const named = map.sources?.[found.source];
  return named && path.resolve(BUILD_ROOT, named) === path.resolve(sourcePath) ? found.sourceLine + 1 : null;
}

function extractStackLine(stack, { map, scriptPath, plotLine }) {
  const frameRe = /\(?([^\s()]+):(\d+):(\d+)\)?\s*$/;
  for (const raw of String(stack || "").split("\n").slice(1)) {
    const trimmed = raw.trim();
    if (!trimmed.startsWith("at ")) continue;
    const match = frameRe.exec(trimmed);
    if (!match) continue;
    const [, file, lineText, colText] = match;
    const line = Number(lineText);
    const col = Number(colText);
    if (map === null && file === SNIPPET_URL && line > SNIPPET_LINE_OFFSET) {
      const candidate = line - SNIPPET_LINE_OFFSET;
      if (candidate >= 1 && candidate < plotLine) return candidate;
    }
    if (map !== null && file === BUNDLE_URL && line > BUNDLE_LINE_OFFSET) {
      const mapped = mappedLine(map, line - BUNDLE_LINE_OFFSET, col, scriptPath);
      if (mapped !== null && mapped >= 1 && mapped < plotLine) return mapped;
    }
  }
  return null;
}

function formatRuntimeError(pageError, inPageError) {
  const raw = pageError
    ? `${pageError.name || "Error"}: ${pageError.message || String(pageError)}`
    : String(inPageError || "Error: sample probe failed").split("\n", 1)[0];
  return raw.replace(/^SyntaxError: Failed to execute 'write' on 'Document': /, "SyntaxError: ").trim();
}

async function writeOutcome(outPath, payload, exitCode) {
  await writeFile(outPath, JSON.stringify(payload) + "\n", "utf-8");
  process.exit(exitCode);
}

function runnerError(message) {
  console.error(message);
  process.exit(2);
}

// Executed inside Chromium via `page.evaluate`: validates `window.__anyplotProbe`
// before CDP serializes anything back to Node.
function evaluateSample() {
  function isPlainObject(value) {
    if (value === null || typeof value !== "object" || Array.isArray(value)) return false;
    if (Object.prototype.toString.call(value) !== "[object Object]") return false;
    const proto = Object.getPrototypeOf(value);
    return proto === null || proto === Object.prototype;
  }

  function isIsoDate(text) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return false;
    const y = Number(text.slice(0, 4));
    const m = Number(text.slice(5, 7));
    const d = Number(text.slice(8, 10));
    if (y < 1 || m < 1 || m > 12 || d < 1 || d > 31) return false;
    const dt = new Date(0);
    dt.setUTCFullYear(y, m - 1, d);
    return dt.getUTCFullYear() === y && dt.getUTCMonth() === m - 1 && dt.getUTCDate() === d;
  }

  function isIsoUtcTimestamp(text) {
    const match = /^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})(?::(\d{2})(?:\.\d{1,9})?)?Z$/.exec(text);
    if (!match) return false;
    if (!isIsoDate(match[1])) return false;
    const hh = Number(match[2]);
    const mm = Number(match[3]);
    const ss = match[4] === undefined ? 0 : Number(match[4]);
    return hh <= 23 && mm <= 59 && ss <= 59;
  }

  const probe = window.__anyplotProbe;
  if (!probe || typeof probe !== "object") {
    return { status: "fail", error: "smoke_run: the Data block binds no data", line: null };
  }
  if (!probe.ok) {
    const msg = probe.unbound ? "smoke_run: the Data block binds no data" : String(probe.error || "smoke_run: sample probe failed");
    return { status: "fail", error: msg, line: null };
  }

  const data = probe.value;
  if (data === undefined) {
    return { status: "fail", error: "smoke_run: the Data block binds no data", line: null };
  }
  if (!Array.isArray(data)) {
    return { status: "fail", error: "smoke_run: data is not an Array of row objects", line: null };
  }
  if (data.length === 0) {
    return { status: "fail", error: "smoke_run: data has 0 rows", line: null };
  }

  for (let r = 0; r < data.length; r += 1) {
    if (!isPlainObject(data[r])) {
      return { status: "fail", error: `smoke_run: data[${r}] is not a plain object`, line: null };
    }
  }

  const columns = Object.keys(data[0]);
  if (columns.length === 0) {
    return { status: "fail", error: "smoke_run: data rows have no columns", line: null };
  }
  for (const col of columns) {
    if (col === "") {
      return { status: "fail", error: "smoke_run: data has an empty column name", line: null };
    }
  }
  const colSet = new Set(columns);
  for (let r = 0; r < data.length; r += 1) {
    const row = data[r];
    for (const col of columns) {
      if (!Object.prototype.hasOwnProperty.call(row, col)) {
        return { status: "fail", error: `smoke_run: data[${r}] is missing key ${JSON.stringify(col)}`, line: null };
      }
    }
    for (const key of Object.keys(row)) {
      if (!colSet.has(key)) {
        return {
          status: "fail",
          error: `smoke_run: data[0] is missing key ${JSON.stringify(key)} (present in data[${r}])`,
          line: null,
        };
      }
    }
  }

  const schema = [];
  const colValues = [];
  for (const col of columns) {
    let baseKind = null;
    let nullable = false;
    const values = new Array(data.length);
    const nonNullStrings = [];

    for (let r = 0; r < data.length; r += 1) {
      const val = data[r][col];
      if (val === null) {
        nullable = true;
        values[r] = null;
        continue;
      }
      if (val === undefined) {
        return {
          status: "fail",
          error: `smoke_run: data[${r}][${JSON.stringify(col)}] is undefined (use null for missing values)`,
          line: null,
        };
      }
      if (val instanceof Date || Object.prototype.toString.call(val) === "[object Date]") {
        return {
          status: "fail",
          error: `smoke_run: data[${r}][${JSON.stringify(col)}] is a Date object (dates must be ISO strings)`,
          line: null,
        };
      }
      const kind = typeof val;
      if (kind === "number") {
        if (!Number.isFinite(val)) {
          return {
            status: "fail",
            error: `smoke_run: data[${r}][${JSON.stringify(col)}] is ${String(val)} (non-finite number)`,
            line: null,
          };
        }
        if (baseKind !== null && baseKind !== "number") {
          return {
            status: "fail",
            error: `smoke_run: column ${JSON.stringify(col)} mixes ${baseKind} and number`,
            line: null,
          };
        }
        baseKind = "number";
        values[r] = Object.is(val, -0) ? 0 : val;
      } else if (kind === "boolean") {
        if (baseKind !== null && baseKind !== "boolean") {
          return {
            status: "fail",
            error: `smoke_run: column ${JSON.stringify(col)} mixes ${baseKind} and boolean`,
            line: null,
          };
        }
        baseKind = "boolean";
        values[r] = val;
      } else if (kind === "string") {
        if (val === "") {
          return {
            status: "fail",
            error: `smoke_run: data[${r}][${JSON.stringify(col)}] is "" (absent values must be null, never "")`,
            line: null,
          };
        }
        if (baseKind !== null && baseKind !== "string") {
          return {
            status: "fail",
            error: `smoke_run: column ${JSON.stringify(col)} mixes ${baseKind} and string`,
            line: null,
          };
        }
        baseKind = "string";
        values[r] = val;
        nonNullStrings.push(val);
      } else {
        return {
          status: "fail",
          error: `smoke_run: data[${r}][${JSON.stringify(col)}] is not a scalar value (${kind})`,
          line: null,
        };
      }
    }

    let resolvedKind;
    if (baseKind === null) {
      resolvedKind = "null";
    } else if (baseKind === "string") {
      if (nonNullStrings.every(isIsoDate)) {
        resolvedKind = "date";
      } else if (nonNullStrings.every(isIsoUtcTimestamp)) {
        resolvedKind = "datetime";
      } else {
        resolvedKind = "string";
      }
    } else {
      resolvedKind = baseKind;
    }

    schema.push({ name: col, kind: resolvedKind, nullable });
    colValues.push(values);
  }

  const rows = new Array(data.length);
  for (let r = 0; r < data.length; r += 1) {
    const tuple = new Array(columns.length);
    for (let c = 0; c < columns.length; c += 1) {
      tuple[c] = colValues[c][r];
    }
    rows[r] = tuple;
  }

  return { status: "pass", schema, rows };
}

async function main() {
  const [scriptArg, outArg, plotLineArg, orientationArg] = process.argv.slice(2);
  if (!scriptArg || !outArg || !plotLineArg) {
    runnerError("usage: node probe.mjs <script> <out.json> <plot_line> [landscape|square]");
  }
  const scriptPath = path.resolve(process.cwd(), scriptArg);
  const outPath = path.resolve(process.cwd(), outArg);
  const plotLine = Number(plotLineArg);
  if (!existsSync(scriptPath)) {
    runnerError(`probe: script file not found: ${scriptPath}`);
  }
  if (!Number.isInteger(plotLine) || plotLine < 1) {
    runnerError(`probe: invalid plot_line: ${plotLineArg}`);
  }

  const library = path.basename(scriptPath).replace(/\.(js|mjs|cjs|ts|tsx)$/i, "");
  const bundleInfo = BUNDLES[library];
  if (!bundleInfo) {
    runnerError(`probe: unknown JavaScript library "${library}"`);
  }

  const theme = process.env.ANYPLOT_THEME === "dark" ? "dark" : "light";
  const tokens = themeTokens(theme);
  const orientation = orientationArg === "square" ? "square" : "landscape";
  const css = ORIENTATIONS[orientation];

  let html;
  let sourceMap = null;
  if (bundleInfo.framework === "react") {
    let result;
    try {
      result = await esbuild({
        entryPoints: [scriptPath],
        bundle: true,
        write: false,
        outfile: path.join(BUILD_ROOT, "anyplot-probe-bundle.js"),
        sourcemap: "external",
        format: "iife",
        platform: "browser",
        target: "es2020",
        jsx: "automatic",
        minify: true,
        legalComments: "none",
        logLevel: "silent",
        absWorkingDir: BUILD_ROOT,
        nodePaths: [NODE_MODULES],
        define: { "process.env.NODE_ENV": '"production"' },
        banner: { js: "globalThis.process=globalThis.process||{env:{NODE_ENV:'production'}};" },
      });
    } catch (err) {
      const first = Array.isArray(err?.errors) ? err.errors[0] : null;
      const loc = first?.location;
      const inSnippet = loc && path.resolve(BUILD_ROOT, loc.file) === path.resolve(scriptPath);
      const line = inSnippet && loc.line >= 1 && loc.line < plotLine ? loc.line : null;
      const error = first ? `SyntaxError: ${first.text}` : String(err?.message || err);
      await writeOutcome(outPath, { status: "fail", error, line }, 1);
      return;
    }
    const jsFile = result.outputFiles.find((file) => file.path.endsWith(".js"));
    const mapFile = result.outputFiles.find((file) => file.path.endsWith(".map"));
    sourceMap = JSON.parse(mapFile.text);
    html = buildHtml({
      tokens,
      bundleSource: `${jsFile.text}\n//# sourceURL=${BUNDLE_URL}`,
      snippetSource: "",
      css,
      library,
    });
  } else {
    const bundlePath = path.join(NODE_MODULES, bundleInfo.dist);
    if (!existsSync(bundlePath)) {
      runnerError(`probe: bundle missing: ${bundlePath}`);
    }
    const [bundleSource, rawSnippet] = await Promise.all([
      readFile(bundlePath, "utf-8"),
      readFile(scriptPath, "utf-8"),
    ]);
    html = buildHtml({
      tokens,
      bundleSource,
      snippetSource: `${rawSnippet}\n//# sourceURL=${SNIPPET_URL}`,
      css,
      library,
    });
  }

  let browser;
  try {
    browser = await chromium.launch({ args: ["--no-sandbox", "--force-color-profile=srgb"] });
  } catch (err) {
    runnerError(`probe: cannot launch Chromium: ${err?.message || err}`);
  }

  try {
    const page = await browser.newPage({
      viewport: { width: css.cssWidth, height: css.cssHeight },
      deviceScaleFactor: DEVICE_SCALE_FACTOR,
    });
    await page.emulateMedia({ reducedMotion: "reduce", colorScheme: theme });

    let pageError = null;
    page.on("pageerror", (err) => {
      if (pageError === null) pageError = err;
    });

    await page.setContent(html, { waitUntil: "load" });
    const inPageError = await page.evaluate(() => window.__anyplotError);
    if (pageError || inPageError) {
      const stack = pageError?.stack || String(inPageError || "");
      const line = extractStackLine(stack, { map: sourceMap, scriptPath, plotLine });
      const error = formatRuntimeError(pageError, inPageError);
      await writeOutcome(outPath, { status: "fail", error, line }, 1);
      return;
    }

    const evaluated = await page.evaluate(evaluateSample);
    const code = evaluated?.status === "pass" ? 0 : 1;
    await writeOutcome(outPath, evaluated, code);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  runnerError(`probe: unexpected runner failure: ${err?.stack || err}`);
});
