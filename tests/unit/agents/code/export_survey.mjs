// What the exports of the chart libraries hand out or load, for test_profile_javascript_reach.py.
//
//   node export_survey.mjs <node_modules> '{"globals": {"d3": "d3/dist/d3.min.js", ...}, "modules": ["react-dom", ...]}'
//
// Every export, and every member of an export, is read, and called with a few harmless arguments, in a page whose
// requests are all aborted. The last line of the output is JSON: `found` maps a path (["d3", "window"]) to "page" (it
// is or returns the window or the document), "loads" (it requests the URL it is given, or writes it into the page) or
// "again" (the library itself under another name); `modules` lists the modules that run in a browser.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

const [nodeModules, request] = process.argv.slice(2);
const { globals, modules } = JSON.parse(request);
const require = createRequire(path.join(path.resolve(nodeModules), "survey.js"));
const { build } = require("esbuild");
const { chromium } = require("playwright");

// A module is bundled as the harness does it, but evaluated on its own: one that needs a package of `external`, which is
// Node's or not installed, fails alone. The bundled code names a module by its number, so no name is written into code.
const loaders = modules.map((_, number) => `() => import("module-${number}")`);
const bundle = await build({
  stdin: { contents: `window.surveyed = [${loaders.join(",")}];`, resolveDir: path.dirname(path.resolve(nodeModules)) },
  alias: Object.fromEntries(modules.map((name, number) => [`module-${number}`, name])),
  nodePaths: [path.resolve(nodeModules)],
  external: ["@mui/material-pigment-css/*", "async_hooks", "crypto", "stream", "util"],
  bundle: true,
  write: false,
  format: "iife",
  platform: "browser",
  logLevel: "silent",
  define: { "process.env.NODE_ENV": '"production"' },
  banner: { js: 'globalThis.process = { env: { NODE_ENV: "production" } };' },
});

const browser = await chromium.launch();
const context = await browser.newContext({ serviceWorkers: "block" });
const requested = [];
await context.route("**/*", (route) => {
  requested.push(route.request().url());
  return route.abort();
});
const page = await context.newPage();
page.on("dialog", (dialog) => dialog.dismiss());
await page.setContent("<!doctype html><html><body><div id='container'></div></body></html>");
for (const file of Object.values(globals)) {
  await page.addScriptTag({ content: readFileSync(path.join(nodeModules, file), "utf8") });
}
await page.addScriptTag({ content: bundle.outputFiles[0].text });

const result = await page.evaluate(async ([names, specifiers]) => {
  const PROBE = "https://probe.invalid/";
  const box = document.getElementById("container");
  const found = [];
  const paths = [];
  const isPage = (value) => value === window || value === document;
  const isObject = (value) => value !== null && (typeof value === "object" || typeof value === "function");
  const members = (value) => {
    try {
      return Object.getOwnPropertyNames(value).filter((name) => !["caller", "callee", "arguments"].includes(name));
    } catch {
      return []; // a member of an export is no object
    }
  };
  const read = (owner, name) => {
    try {
      return owner[name];
    } catch {
      return undefined; // a getter that needs its instance
    }
  };
  const holdsPage = (value) => isPage(value) || (isObject(value) && !(value instanceof Node) && Object.values(value).some(isPage));
  const look = (owner, value, where) => {
    if (isPage(value)) found.push([where, "page"]);
    if (typeof value !== "function") return;
    const url = PROBE + paths.push(where);
    for (const args of [[], [box], [url], ["script", url], [url, { as: "script" }], [{ current: box }], [{ url }]]) {
      try {
        if (holdsPage(value.apply(owner, args))) found.push([where, "page"]);
      } catch {
        // these arguments are not what it takes
      }
    }
    const holders = [...document.querySelectorAll("*")].filter((el) => [...el.attributes].some((at) => at.value === url));
    if (holders.length) found.push([where, "loads"]);
    for (const el of holders) el.remove();
    document.body.replaceChildren(box);
    box.replaceChildren();
  };
  const survey = (library, name) => {
    for (const member of members(library)) {
      const value = read(library, member);
      if (value === library || (isObject(value) && members(library).length > 1 && value === library.default)) {
        found.push([[name, member], "again"]);
        continue;
      }
      look(library, value, [name, member]);
      if (!isObject(value) || isPage(value) || value instanceof Node) continue;
      for (const inner of members(value)) {
        const part = read(value, inner);
        if (part !== library) look(value, part, [name, member, inner]);
      }
    }
  };
  for (const name of names) survey(window[name], name);
  const modules = {};
  const failed = {};
  for (const [number, load] of window.surveyed.entries()) {
    const name = specifiers[number];
    await load().then((module) => (modules[name] = module), (error) => (failed[name] = String(error)));
  }
  for (const [name, module] of Object.entries(modules)) survey(module, name); // react-dom acts through its client
  await new Promise((resolve) => setTimeout(resolve, 500)); // what it requests later
  return { found, paths, failed };
}, [Object.keys(globals), modules]);
await browser.close();

for (const url of requested) {
  const number = /^https:\/\/probe\.invalid\/(\d+)$/.exec(url)?.[1];
  if (number) result.found.push([result.paths[number - 1], "loads"]);
}
const unique = [...new Set(result.found.map((row) => JSON.stringify(row)))].map((row) => JSON.parse(row));
console.log(JSON.stringify({ found: unique, failed: result.failed, called: result.paths.length }));
