#!/usr/bin/env node
// anyplot.ai — does the interactive page of a plot answer?
// =============================================================================
//
// The pipeline judges a plot by its picture, so a page whose hover shows
// "undefined", names no value at all or throws on a legend click looks exactly
// like a good one. This check uses the page the way a visitor does: it opens
// plot-<theme>.html in Chromium, hovers marks and places picked from the
// picture, reads every text that appears, clicks the legend, and reports what
// doesn't work.
// It reads the page and never the code, so one check serves all ten
// interactive libraries (INTERACTIVE_LIBRARIES in core/constants.py).
//
// Usage:
//   node automation/scripts/page_check.mjs <plot.html> --library=<id> [--out=<report.json>] [--limit=<seconds>]
//
// It prints one `page-check (<kind>): <what>` line per finding and a verdict as
// the last line. A line tagged `(advisory)` doesn't count for the verdict.
//
//   script-error  the page throws while it loads, on a hover or on a click
//   not-loaded    a file the page asks for doesn't arrive (advisory for a picture or a map tile)
//   blank         the page shows next to nothing when it is opened on its own
//   silent        no place in the plot answers a hover
//   text          a hover text shows a placeholder, a missing value or a raw number
//   legend        a legend click throws, or a second click doesn't undo the first
//   legend (advisory)  a click on a legend entry changes nothing, or, in D3, a second click doesn't
//                      undo the first: D3 has no legend of its own, so the entry may be a button
//   cut (advisory)     a hover text leaves the window
//
// Exit code: 0 clean, 1 findings, 2 the check could not run.
//
// Chart.js draws its tooltip and its legend into the canvas, and ECharts its
// legend, so those two are read through the library's own objects. Everything
// else is read from the document, frames (Lets-Plot) and shadow roots (Bokeh)
// included.
// =============================================================================

import { existsSync, writeFileSync } from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const LIBRARIES = ["altair", "bokeh", "chartjs", "d3", "echarts", "highcharts", "letsplot", "muix", "plotly", "pygal"];
const LOAD_TIMEOUT_MS = 45000;
const SETTLE_MS = 1200;
const HOVER_MS = 60;
const SLOW_HOVER_MS = 350; // a tooltip that opens with a delay, such as Bokeh's on a busy page
const HOVER_BUDGET_MS = 40000;
const SLOW_HOVER_BUDGET_MS = 25000; // of its own, so a page that is slow to read still gets the patient round
const TIME_LIMIT_S = 110; // for the whole check: a shell command of the generating session ends after 120 s
const MAX_PLACES = 90;
const MIN_PLACES = 30; // a page with fewer different places than this holds no plot
const MAX_MARKS = 30; // of the places, those the document names as marks
const SMALL_MARK_PX = 24;
const MAX_LEGEND_CLICKS = 4;
const DEAD_CLICK_PX = 40; // fewer changed pixels than this: the click did nothing
const STUCK_CLICK_PX = 2000; // redrawn edges and anti-aliasing stay well below this
const MAX_WINDOW = { width: 3400, height: 2600 }; // a Bokeh page is as large as its picture
const BAD_TEXTS = [
  [/\?\?\?/, "a placeholder"],
  [/\bNaN\b/, "NaN"],
  // After a colon, an equals sign or at the start of a text stands a value, so "Weight: undefined kg" is one with its
  // unit. Elsewhere a word that follows makes it prose: "undefined behavior", "null hypothesis", "Infinity Pool".
  [/(^|[:=|]\s*)undefined\b|\bundefined\b(?! [a-z])/, "undefined"],
  [/\[object /, "an object instead of a value"],
  [/(^|[:=|]\s*)null\b(?! (model|hypothesis|distribution|deviance)\b)|[(,]\s*null\b(?! [a-z])/, "null"],
  [/[:=|]\s*[-+]?Infinity\b|(^|[(,]\s*)[-+]?Infinity\b(?! [A-Za-z])/, "Infinity"],
  [/[@%$]\{/, "an unfilled placeholder"],
  [/<\/?(b|br|i|span|div)\b[^>]*>/, "visible markup"],
  [/\d\.\d{7,}/, "a raw number"],
  [/\$\$\d|%%|€€/, "a doubled unit"],
];
const PLAIN_LEGEND_SELECTORS = {
  altair: null, // a Vega legend reacts only when the spec binds a selection to it
  bokeh: null, // a Bokeh legend reacts only with a click policy, and it draws into a canvas
  d3: 'svg [style*="cursor"], svg [cursor="pointer"], button',
  highcharts: "g.highcharts-legend-item",
  letsplot: null, // a Lets-Plot legend never reacts
  muix: '[class*="MuiChartsLegend-series"], [class*="MuiChartsLegend-item"] button',
  plotly: ".legend .traces .legendtoggle",
  pygal: ".legends .legend rect",
};

// Runs in the page. Every visible text with the number of times it shows and its boxes.
function readTexts() {
  const texts = new Map();
  const known = new Map();
  const isShown = (element) => {
    if (!element || element === document.documentElement) return true;
    if (known.has(element)) return known.get(element);
    const style = getComputedStyle(element);
    const root = element.getRootNode();
    const parent = element.parentElement || (root instanceof ShadowRoot ? root.host : null);
    const shown = style.display !== "none" && Number(style.opacity) > 0.05 && isShown(parent);
    known.set(element, shown);
    return shown;
  };
  const add = (text, box) => {
    const entry = texts.get(text) || { count: 0, boxes: [] };
    entry.count += 1;
    entry.boxes.push(box.map(Math.round));
    texts.set(text, entry);
  };
  const walk = (root) => {
    const nodes = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT);
    for (let node = nodes.nextNode(); node; node = nodes.nextNode()) {
      if (node.nodeType === Node.ELEMENT_NODE) {
        if (node.shadowRoot) walk(node.shadowRoot);
        continue;
      }
      const text = node.data.trim();
      const parent = node.parentElement;
      if (!text || !parent || /^(script|style|noscript|title|desc|defs)$/i.test(parent.tagName)) continue;
      if (!isShown(parent) || getComputedStyle(parent).visibility === "hidden") continue;
      const range = document.createRange();
      range.selectNodeContents(node);
      const box = range.getBoundingClientRect();
      if (box.width >= 1 && box.height >= 1) add(text, [box.left, box.top, box.right, box.bottom]);
    }
  };
  walk(document.body);
  for (const chart of Object.values(window.Chart?.instances || {})) {
    const tip = chart.tooltip;
    if (!tip || !tip.opacity || !(tip.body || tip.title)) continue;
    const canvas = chart.canvas.getBoundingClientRect();
    const box = [canvas.left + tip.x, canvas.top + tip.y, canvas.left + tip.x + tip.width, canvas.top + tip.y + tip.height];
    const body = (tip.body || []).flatMap((part) => [...part.before, ...part.lines, ...part.after]);
    // The prefix keeps a tooltip line apart from an axis label with the same words.
    for (const line of [...(tip.title || []), ...body, ...(tip.footer || [])]) if (String(line).trim()) add(`\u0001${line}`, box);
  }
  return [...texts].map(([text, { count, boxes }]) => ({ text, count, boxes }));
}

// Runs in the page. The browser's own tooltip at a place: an SVG <title> or a title attribute.
function readNativeTitle([x, y]) {
  for (let element = document.elementFromPoint(x, y); element && element !== document.body; element = element.parentElement) {
    if (element.matches("button, summary, details")) break; // a control of the page, such as Altair's export menu
    if (element.tagName === "svg") {
      if (element.ownerSVGElement) continue; // one of several charts in a drawing: its title is no answer either
      break; // the title of the whole chart
    }
    const title = [...element.children].find((child) => child.tagName === "title");
    if (title) return title.textContent.trim();
    if (element.getAttribute("title")) return element.getAttribute("title");
  }
  return "";
}

// Runs in the page. The legend entries a visitor can click: { x, y, name, box }.
function readLegend({ library, selector }) {
  const entry = (name, left, top, width, height) => ({
    x: left + width / 2,
    y: top + height / 2,
    name: String(name).trim().slice(0, 40),
    box: [left, top, left + width, top + height],
  });
  if (library === "chartjs") {
    return Object.values(window.Chart?.instances || {}).flatMap((chart) => {
      const options = chart.options.plugins.legend;
      if (!chart.legend || !options || options.display === false || options.onClick === null) return [];
      const canvas = chart.canvas.getBoundingClientRect();
      return (chart.legend.legendHitBoxes || []).map((hit, index) =>
        entry(chart.legend.legendItems[index]?.text || "", canvas.left + hit.left, canvas.top + hit.top, hit.width, hit.height),
      );
    });
  }
  if (library === "echarts") {
    return [...document.querySelectorAll("[_echarts_instance_]")].flatMap((node) => {
      const chart = window.echarts?.getInstanceByDom(node);
      if (!chart || (chart.getOption().legend || []).some((legend) => legend.selectedMode === false)) return [];
      const canvas = node.getBoundingClientRect();
      const entries = new Map();
      for (const shape of chart.getZr().storage.getDisplayList()) {
        for (let owner = shape; owner; owner = owner.parent || owner.__hostTarget) {
          if (owner.__legendDataIndex == null) continue;
          const box = owner.getBoundingRect().clone();
          const transform = owner.getComputedTransform ? owner.getComputedTransform() : owner.transform;
          if (transform) box.applyTransform(transform);
          entries.set(owner.__legendDataIndex, entry(`entry ${owner.__legendDataIndex + 1}`, canvas.left + box.x, canvas.top + box.y, box.width, box.height));
          break;
        }
      }
      return [...entries.values()];
    });
  }
  if (!selector) return [];
  return [...document.querySelectorAll(selector)].flatMap((element) => {
    const box = element.getBoundingClientRect();
    if (box.width <= 1 || box.height <= 1) return [];
    if (["d3", "muix"].includes(library) && element.tagName !== "BUTTON" && getComputedStyle(element).cursor !== "pointer") return [];
    return [entry(element.textContent || element.parentElement.textContent, box.left, box.top, box.width, box.height)];
  });
}

// Runs in the page. The centers of the marks a color can't lead to: shapes with a <title>, which may be transparent,
// and small shapes, which vanish on a line of their own color. Spread over the document, the titled ones first.
function readMarks({ limit, small }) {
  const titled = [];
  const tiny = [];
  for (const shape of document.querySelectorAll("svg :is(circle, ellipse, rect, path, polygon, use, g)")) {
    const hasTitle = [...shape.children].some((child) => child.tagName === "title");
    if (!hasTitle && shape.tagName === "g") continue;
    const box = shape.getBoundingClientRect();
    if (Math.min(box.width, box.height) < 3) continue; // a tick or a gridline
    const isSmall = Math.max(box.width, box.height) <= small;
    if (hasTitle || isSmall) (hasTitle ? titled : tiny).push([box.left + box.width / 2, box.top + box.height / 2]);
  }
  const spread = (centers, count) => centers.filter((_, at) => Math.floor((at * count) / centers.length) !== Math.floor(((at - 1) * count) / centers.length));
  const first = spread(titled, limit);
  return [...first, ...spread(tiny, limit - Math.min(limit, first.length))];
}

// Runs in the helper page. Places to hover, from three sources in turn: the marks the document names, the thickest
// spots of each color, which are the markers on a line, and places far apart for each color, more for the colorful
// ones, since those are the marks. `colors` is the number of the last kind: a page with few of them is empty.
async function pickPlaces({ picture, limit, marks }) {
  const image = new Image();
  image.src = `data:image/png;base64,${picture}`;
  await image.decode();
  const context = new OffscreenCanvas(image.width, image.height).getContext("2d", { willReadFrequently: true });
  context.drawImage(image, 0, 0);
  const pixels = context.getImageData(0, 0, image.width, image.height).data;
  const colorAt = (x, y) => {
    const at = 4 * (y * image.width + x);
    return (pixels[at] >> 5) * 64 + (pixels[at + 1] >> 5) * 8 + (pixels[at + 2] >> 5);
  };
  const groups = new Map();
  for (let y = 6; y < image.height - 6; y += 3) {
    for (let x = 6; x < image.width - 6; x += 3) {
      const key = colorAt(x, y);
      if (!groups.has(key)) groups.set(key, { key, saturation: 0, places: [] });
      const group = groups.get(key);
      const color = pixels.subarray(4 * (y * image.width + x), 4 * (y * image.width + x) + 3);
      group.saturation += Math.max(...color) - Math.min(...color);
      group.places.push([x, y]);
    }
  }
  let seed = 7; // the same picture gives the same places on every run
  const random = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32;
  const pickApart = (places, wanted) => {
    const picked = [];
    while (picked.length < Math.min(wanted, places.length)) {
      let best = null;
      let farthest = -1;
      for (let draw = 0; draw < 12; draw += 1) {
        const place = places[Math.floor(random() * places.length)];
        const nearest = Math.min(1e9, ...picked.map(([x, y]) => (x - place[0]) ** 2 + (y - place[1]) ** 2));
        if (nearest > farthest) [farthest, best] = [nearest, place];
      }
      if (farthest <= 36) break;
      picked.push(best);
    }
    return picked;
  };
  // How much of the 13 x 13 pixels around a place has the color of the group: a marker has more of it than its line.
  const thickness = (key, x, y) => {
    let same = 0;
    for (let down = -6; down <= 6; down += 2) for (let right = -6; right <= 6; right += 2) same += colorAt(x + right, y + down) === key;
    return same;
  };
  const ranked = { colors: [], thick: [] };
  const rank = (into, places, order) => places.forEach((place, turn) => ranked[into].push({ turn, order, place }));
  [...groups.values()]
    .sort((a, b) => b.places.length - a.places.length)
    .forEach(({ key, saturation, places }, order) => {
      const isColorful = saturation / places.length > 30;
      rank("colors", pickApart(places, order === 0 ? 8 : isColorful ? 14 : 7), order);
      if (order === 0) return; // the page itself
      const measured = places.map((place) => ({ place, thick: thickness(key, ...place) }));
      const most = measured.reduce((largest, { thick }) => Math.max(largest, thick), 0);
      const thickest = measured.filter(({ thick }) => thick >= 0.85 * most).map(({ place }) => place);
      rank("thick", pickApart(thickest, isColorful ? 14 : 3), order);
    });
  const inTurn = (list) => list.sort((a, b) => a.turn - b.turn || a.order - b.order).map(({ place }) => place);
  const sources = [marks, inTurn(ranked.thick), inTurn(ranked.colors)];
  const places = new Map();
  for (let turn = 0; places.size < limit && sources.some((source) => turn < source.length); turn += 1) {
    for (const source of sources) if (turn < source.length && places.size < limit) places.set(String(source[turn]), source[turn]);
  }
  return { colors: ranked.colors.length, places: [...places.values()] };
}

// Runs in the helper page. The number of pixels that differ between two pictures, the given boxes left out.
async function countChanges({ before, after, boxes }) {
  const read = async (picture) => {
    const image = new Image();
    image.src = `data:image/png;base64,${picture}`;
    await image.decode();
    const context = new OffscreenCanvas(image.width, image.height).getContext("2d");
    context.drawImage(image, 0, 0);
    return context.getImageData(0, 0, image.width, image.height);
  };
  const [old, now] = [await read(before), await read(after)];
  if (old.width !== now.width || old.height !== now.height) return Infinity;
  let changed = 0;
  for (let at = 0; at < old.data.length; at += 4) {
    const distance = [0, 1, 2].reduce((sum, band) => sum + Math.abs(old.data[at + band] - now.data[at + band]), 0);
    if (distance <= 40) continue;
    const x = (at / 4) % old.width;
    const y = Math.floor(at / 4 / old.width);
    if (!boxes.some(([left, top, right, bottom]) => x >= left - 8 && x <= right + 8 && y >= top - 8 && y <= bottom + 8)) changed += 1;
  }
  return changed;
}

// The frames of the page with their place in the window.
async function framesOf(page) {
  const frames = [];
  for (const frame of page.frames()) {
    const isMain = frame === page.mainFrame();
    const offset = isMain ? { x: 0, y: 0 } : await frame.frameElement().then((element) => element.boundingBox()).catch(() => null);
    if (offset) frames.push({ frame, x: offset.x, y: offset.y });
  }
  return frames;
}

async function allTexts(page) {
  const found = [];
  for (const { frame, x, y } of await framesOf(page)) {
    for (const { text, count, boxes } of await frame.evaluate(readTexts).catch(() => [])) {
      found.push({ text, count, boxes: boxes.map(([left, top, right, bottom]) => [left + x, top + y, right + x, bottom + y]) });
    }
  }
  return found;
}

async function allMarks(page) {
  const window = page.viewportSize();
  const marks = [];
  for (const { frame, x, y } of await framesOf(page)) {
    const centers = await frame.evaluate(readMarks, { limit: MAX_MARKS, small: SMALL_MARK_PX }).catch(() => []);
    marks.push(...centers.map(([left, top]) => [Math.round(left + x), Math.round(top + y)]));
  }
  return marks.filter(([x, y]) => x > 0 && y > 0 && x < window.width && y < window.height).slice(0, MAX_MARKS);
}

async function fitWindow(page) {
  const [width, height] = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.scrollHeight]);
  await page.setViewportSize({
    width: Math.min(MAX_WINDOW.width, Math.max(1000, width)),
    height: Math.min(MAX_WINDOW.height, Math.max(700, height)),
  });
}

async function hoverPlaces(page, places) {
  const before = new Map((await allTexts(page)).map(({ text, count }) => [text, count]));
  const window = page.viewportSize();
  const answers = new Map();
  const tried = new Set();
  let answered = 0;
  let cut = 0;
  const hover = async (place, wait) => {
    tried.add(place);
    await page.mouse.move(...place);
    await page.waitForTimeout(wait);
    const fresh = (await allTexts(page)).filter(({ text, count }) => count > (before.get(text) || 0));
    let answer = fresh.map(({ text }) => text.replace("\u0001", "")).join(" | ");
    if (!answer) {
      const title = await page.evaluate(readNativeTitle, place);
      if (title && !before.has(title)) answer = title;
    }
    if (!answer) return;
    answered += 1;
    if (!answers.has(answer)) answers.set(answer, place);
    const leaves = ([left, top, right, bottom]) => left < -2 || top < -2 || right > window.width + 2 || bottom > window.height + 2;
    if (fresh.some(({ boxes }) => leaves(boxes.at(-1)))) cut += 1;
  };
  const hoverAll = async (some, wait, budget) => {
    const end = Date.now() + budget;
    for (const place of some) if (Date.now() < end) await hover(place, wait);
  };
  await hoverAll(places, HOVER_MS, HOVER_BUDGET_MS);
  if (!answered) await hoverAll(places.slice(0, 40), SLOW_HOVER_MS, SLOW_HOVER_BUDGET_MS);
  return { places: tried.size, answered, cut, answers: [...answers].map(([text, place]) => ({ text, place })) };
}

async function clickLegend(page, helper, library, errors) {
  const entries = await page.evaluate(readLegend, { library, selector: PLAIN_LEGEND_SELECTORS[library] });
  const rest = async () => {
    await page.mouse.move(2, 2);
    await page.waitForTimeout(700);
    return (await page.screenshot()).toString("base64");
  };
  const boxes = entries.map(({ box }) => box);
  const clicks = [];
  let before = await rest();
  for (const { x, y, name } of entries.slice(0, MAX_LEGEND_CLICKS)) {
    const known = errors.length;
    await page.mouse.click(x, y);
    const once = await rest();
    await page.mouse.click(x, y);
    const twice = await rest();
    clicks.push({
      name,
      changed: await helper.evaluate(countChanges, { before, after: once, boxes }),
      left: await helper.evaluate(countChanges, { before, after: twice, boxes }),
      errors: errors.slice(known),
    });
    before = twice;
  }
  return clicks;
}

function findings({ library, errors, missing, blank, hover, legend }) {
  const lines = [];
  const add = (kind, what, advisory = false) => lines.push({ kind, what, advisory });
  for (const error of new Set(errors)) add("script-error", error);
  for (const { url, isPicture } of missing) add("not-loaded", url, isPicture);
  if (blank) add("blank", "the page shows next to nothing when it is opened on its own");
  else if (!hover.answered) add("silent", `none of ${hover.places} places in the plot answers a hover`);
  for (const [pattern, name] of BAD_TEXTS) {
    const hit = hover.answers.find(({ text }) => pattern.test(text));
    if (hit) add("text", `a hover text shows ${name}: "${hit.text.slice(0, 200)}" at ${hit.place.join(",")}`);
  }
  for (const { name, changed, left, errors: thrown } of legend) {
    if (thrown.length) add("legend", `a click on "${name}" throws: ${thrown[0]}`);
    else if (left > STUCK_CLICK_PX) add("legend", `a second click on "${name}" doesn't bring the picture back`, library === "d3");
    else if (changed < DEAD_CLICK_PX) add("legend", `a click on "${name}" changes nothing`, true);
  }
  if (hover.cut) add("cut", `${hover.cut} of ${hover.answered} hover texts leave the window`, true);
  return lines;
}

async function check(browser, file, library) {
  const report = { library, errors: [], missing: [], blank: false, hover: { places: 0, answered: 0, cut: 0, answers: [] }, legend: [] };
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const helper = await browser.newPage();
  page.on("pageerror", (error) => report.errors.push(error.message.slice(0, 200)));
  const miss = (request, status = "") => {
    const url = request.url();
    if (url.includes("favicon") || report.missing.some((known) => known.url.endsWith(url.slice(0, 160)))) return;
    // A map asks for tiles that don't exist at the edge of the covered area, so a missing tile is only a hint.
    const isPicture = request.resourceType() === "image" || /\/\d+\/\d+\/\d+(\.\w+)?([?#]|$)/.test(url);
    report.missing.push({ url: `${status}${url.slice(0, 160)}`, isPicture });
  };
  page.on("requestfailed", (request) => miss(request));
  page.on("response", (response) => {
    if (response.status() >= 400) miss(response.request(), `${response.status()} `);
  });
  await page.goto(pathToFileURL(file).href, { waitUntil: "load", timeout: LOAD_TIMEOUT_MS });
  // Plotly's hint "double-click to isolate" fades out after seconds and would count as a changed picture.
  await page.addStyleTag({ content: ".plotly-notifier { display: none !important }" });
  await page.waitForTimeout(SETTLE_MS);
  await fitWindow(page);
  await page.mouse.move(2, 2);
  await page.waitForTimeout(SETTLE_MS);
  const picture = (await page.screenshot()).toString("base64");
  const { colors, places } = await helper.evaluate(pickPlaces, { picture, limit: MAX_PLACES, marks: await allMarks(page) });
  report.blank = colors < MIN_PLACES;
  if (!report.blank) {
    report.hover = await hoverPlaces(page, places);
    report.legend = await clickLegend(page, helper, library, report.errors);
  }
  return report;
}

async function main() {
  const [file, ...flags] = process.argv.slice(2);
  const flag = (name) => flags.find((text) => text.startsWith(`--${name}=`))?.slice(name.length + 3);
  const library = flag("library");
  if (!file || !LIBRARIES.includes(library)) throw new Error(`usage: page_check.mjs <plot.html> --library=<${LIBRARIES.join("|")}> [--out=<report.json>]`);
  if (!existsSync(file)) throw new Error(`no such page: ${file}`);
  const seconds = Number(flag("limit") || TIME_LIMIT_S);
  const { chromium } = await import("playwright");
  const browser = await chromium.launch();
  let timer;
  // A script that never returns keeps the page from answering, and a mouse move or an evaluate has no timeout of its own.
  const limit = new Promise((_, reject) => {
    timer = setTimeout(() => reject(new Error(`the page took longer than ${seconds} seconds; it may hang on a hover or a click`)), seconds * 1000);
  });
  try {
    const report = await Promise.race([check(browser, path.resolve(file), library), limit]);
    const lines = findings(report);
    for (const { kind, what, advisory } of lines) console.log(`page-check (${kind}): ${what}${advisory ? " (advisory)" : ""}`);
    const counted = lines.filter(({ advisory }) => !advisory).length;
    const { answered, places, answers } = report.hover;
    const hovered = `${answered} of ${places} places answer with ${answers.length} different texts`;
    console.log(`page check: ${counted ? `${counted} to fix` : "clean"} (${hovered}, ${report.legend.length} legend entries clicked)`);
    const example = report.hover.answers[0];
    if (example) console.log(`example: "${example.text.slice(0, 200)}"`);
    const out = flag("out");
    if (out) writeFileSync(out, `${JSON.stringify({ v: 1, ...report, findings: lines })}\n`);
    return counted ? 1 : 0;
  } finally {
    clearTimeout(timer);
    await browser.close();
  }
}

try {
  process.exitCode = await main();
} catch (error) {
  console.error(`page check: not run (${String(error.message).split("\n")[0]})`);
  process.exitCode = 2;
}
