// anyplot.ai
// flamegraph-basic: Flame Graph for Performance Profiling
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-08
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 110, right: 50, bottom: 78, left: 50 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const FUNCTION = "function"; // role: function
const STACK = "stack"; // role: stack
const VALUE = "value"; // role: value

// Data: synthetic CPU profile of a web service (HTTP handler, background job
// worker, runtime GC). Each row is one observed call path from `main` to a leaf
// frame, with the CPU samples spent in exactly that stack.
const data = [
  ["main;http_handler;parse_request;tokenize_headers", 38],
  ["main;http_handler;parse_request;decode_body;json_parse", 64],
  ["main;http_handler;parse_request;decode_body", 12],
  ["main;http_handler;route_match;regex_compile", 22],
  ["main;http_handler;route_match;regex_exec", 31],
  ["main;http_handler;auth_middleware;verify_jwt;hmac_sha256", 54],
  ["main;http_handler;auth_middleware;verify_jwt", 9],
  ["main;http_handler;auth_middleware;load_session;redis_get", 41],
  ["main;http_handler;dispatch;get_user;db_query;pool_checkout", 18],
  ["main;http_handler;dispatch;get_user;db_query;execute;deserialize_rows", 112],
  ["main;http_handler;dispatch;get_user;db_query;execute", 47],
  ["main;http_handler;dispatch;get_user;render_template;escape_html", 28],
  ["main;http_handler;dispatch;get_user;render_template", 11],
  ["main;http_handler;dispatch;post_order;validate;schema_check", 24],
  ["main;http_handler;dispatch;post_order;db_transaction;pool_checkout", 16],
  ["main;http_handler;dispatch;post_order;db_transaction;execute;deserialize_rows", 76],
  ["main;http_handler;dispatch;post_order;db_transaction;execute", 35],
  ["main;http_handler;dispatch;post_order;publish_event;kafka_send", 22],
  ["main;http_handler;serialize_response;json_encode", 44],
  ["main;http_handler;serialize_response", 8],
  ["main;worker;poll_queue;sqs_receive", 36],
  ["main;worker;process_job;load_payload;decompress;zstd_decode", 29],
  ["main;worker;process_job;load_payload", 8],
  ["main;worker;process_job;aggregate_metrics;groupby;hash_combine", 41],
  ["main;worker;process_job;aggregate_metrics;groupby", 9],
  ["main;worker;process_job;aggregate_metrics;compute_stats", 38],
  ["main;worker;process_job;persist_result;db_query;execute", 27],
  ["main;worker;process_job;persist_result;s3_put", 19],
  ["main;runtime_gc;mark_phase;trace_objects", 48],
  ["main;runtime_gc;mark_phase;rescan_remembered_set", 14],
  ["main;runtime_gc;sweep_phase;free_unreachable", 23],
  ["main;runtime_gc;sweep_phase;compact_arena", 11],
  ["main;http_handler;parse_request;validate_content_type", 14],
  ["main;http_handler;route_match;trie_lookup", 19],
  ["main;http_handler;auth_middleware;rate_limit;redis_incr", 26],
  ["main;http_handler;auth_middleware;rate_limit", 6],
  ["main;http_handler;dispatch;get_user;cache_lookup;redis_get", 21],
  ["main;http_handler;dispatch;get_user;cache_lookup", 5],
  ["main;http_handler;dispatch;list_items;db_query;execute", 33],
  ["main;http_handler;dispatch;list_items;paginate", 13],
  ["main;http_handler;dispatch;list_items;render_template;escape_html", 17],
  ["main;http_handler;serialize_response;gzip_compress", 29],
  ["main;http_handler;access_log;format_line", 12],
  ["main;http_handler;access_log;write_buffer", 9],
  ["main;worker;poll_queue;ack_message", 10],
  ["main;worker;process_job;load_payload;decompress", 7],
  ["main;worker;process_job;aggregate_metrics;compute_stats;percentile", 18],
  ["main;worker;process_job;persist_result;db_query;pool_checkout", 8],
  ["main;worker;process_job;retry_backoff;sleep_wait", 15],
  ["main;worker;heartbeat;http_post", 12],
  ["main;runtime_gc;mark_phase;scan_roots", 20],
  ["main;runtime_gc;sweep_phase;release_pages", 9],
  ["main;runtime_gc;stw_pause", 13],
].map(([stack, value]) => ({ [FUNCTION]: stack.split(";").at(-1), [STACK]: stack, [VALUE]: value }));

// Plot: reads only data and the constants above
// Nested tree from the semicolon-delimited stacks (the root is the first frame).
const stacks = data.filter((d) => d[STACK] != null && d[VALUE] != null);
const treeRoot = { name: String(stacks[0][STACK]).split(";")[0], children: [], value: 0 };
for (const d of stacks) {
  let node = treeRoot;
  for (const part of d[STACK].split(";").slice(1)) {
    let child = node.children.find((c) => c.name === part);
    if (!child) {
      child = { name: part, children: [], value: 0 };
      node.children.push(child);
    }
    node = child;
  }
  node.value += d[VALUE];
}

// d3.hierarchy + .sum: each node's value = self samples + sum of children.
// d3.partition then lays children horizontally inside the parent's range; a
// parent wider than its children leaves a gap that is its own self time.
const rootH = d3.hierarchy(treeRoot)
  .sum((d) => d.value)
  .sort((a, b) => b.value - a.value);

d3.partition().size([iw, 1])(rootH);

const nodes = rootH.descendants();
const maxDepth = d3.max(nodes, (d) => d.depth);
const rowGap = 3;
const rowH = Math.floor(ih / (maxDepth + 1));

// Color by top-level module (the depth-1 ancestor). Modules sorted by total
// samples (desc) so the biggest gets palette[0].
const topModule = (node) => node.ancestors().at(-2).data.name;
const modules = (rootH.children || [])
  .slice()
  .sort((a, b) => b.value - a.value)
  .map((c) => c.data.name);
const colorScale = d3.scaleOrdinal().domain(modules).range(t.palette);

// "main" root bar — outside the categorical pool; use the muted anchor.
const mutedAnchor = theme === "dark" ? "#A8A79F" : "#6B6A63";

// Per-fill text-color choice tuned for the Imprint palette (luminance-based
// alone misclassifies ochre and cyan at the edges).
const TEXT_DARK = "#1A1A17";
const TEXT_LIGHT = "#F0EFE8";
const FILL_TO_TEXT = {
  "#009E73": TEXT_LIGHT, // brand green
  "#C475FD": TEXT_DARK,  // lavender
  "#4467A3": TEXT_LIGHT, // blue
  "#BD8233": TEXT_LIGHT, // ochre
  "#AE3030": TEXT_LIGHT, // matte red
  "#2ABCCD": TEXT_DARK,  // cyan
  "#954477": TEXT_LIGHT, // rose
  "#99B314": TEXT_DARK,  // lime
};
const pickTextColor = (fill) => FILL_TO_TEXT[fill] || TEXT_LIGHT;

// --- SVG mount -------------------------------------------------------------
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Bars ------------------------------------------------------------------
const cell = g.selectAll(".cell").data(nodes).join("g")
  .attr("class", "cell")
  .attr("transform", (d) => {
    const x = d.x0;
    const y = ih - (d.depth + 1) * rowH;
    return `translate(${x},${y})`;
  });

cell.append("rect")
  .attr("width", (d) => Math.max(0, d.x1 - d.x0 - 1))
  .attr("height", rowH - rowGap)
  .attr("fill", (d) => d.depth === 0 ? mutedAnchor : colorScale(topModule(d)))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.8);

// Function-name labels — only rendered when the bar is wide enough to fit at
// least 3 characters at the chosen monospace font; otherwise omitted entirely.
const charW = 8.6;
const padX = 10;
const fontPx = 15;
cell.append("text")
  .attr("x", padX)
  .attr("y", (rowH - rowGap) / 2 + 1)
  .attr("dominant-baseline", "middle")
  .style("font-size", `${fontPx}px`)
  .style("font-family", "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace")
  .style("font-weight", "500")
  .attr("fill", (d) => pickTextColor(d.depth === 0 ? mutedAnchor : colorScale(topModule(d))))
  .text((d) => {
    const w = d.x1 - d.x0;
    const maxChars = Math.floor((w - 2 * padX) / charW);
    if (maxChars < 3) return "";
    const name = d.data.name;
    if (name.length <= maxChars) return name;
    return name.slice(0, maxChars - 1) + "…";
  });

// --- X axis (sample counts) ------------------------------------------------
const totalSamples = rootH.value;
const xScale = d3.scaleLinear().domain([0, totalSamples]).range([0, iw]);
const xAxisG = g.append("g")
  .attr("transform", `translate(0,${ih + 6})`)
  .call(d3.axisBottom(xScale).ticks(10).tickFormat(d3.format(",d")).tickSizeOuter(0));
xAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxisG.selectAll("line").attr("stroke", t.inkSoft);
xAxisG.select(".domain").attr("stroke", t.inkSoft);

svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "15px")
  .text(`Cumulative CPU samples (${d3.format(",d")(totalSamples)} total) — bar width ∝ time in stack`);

// --- Module legend (centered, below title) ---------------------------------
const swatchW = 24, swatchH = 16, swatchGap = 12, itemGap = 56;
// Pre-measure each label so the legend can be centered tightly.
const tmpText = svg.append("text").style("font-size", "16px").style("visibility", "hidden");
const measure = (s) => { tmpText.text(s); return tmpText.node().getComputedTextLength(); };
const itemWidths = modules.map((m) => swatchW + swatchGap + measure(m));
tmpText.remove();
const legendTotalW = itemWidths.reduce((a, b) => a + b, 0) + itemGap * (modules.length - 1);
let cursor = Math.round((width - legendTotalW) / 2);
const legendY = 78;

modules.forEach((m, i) => {
  const grp = svg.append("g").attr("transform", `translate(${cursor},${legendY})`);
  grp.append("rect")
    .attr("x", 0).attr("y", -12)
    .attr("width", swatchW).attr("height", swatchH)
    .attr("fill", colorScale(m));
  grp.append("text")
    .attr("x", swatchW + swatchGap).attr("y", 0)
    .attr("fill", t.inkSoft).style("font-size", "16px")
    .text(m);
  cursor += itemWidths[i] + itemGap;
});

// --- Title -----------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2).attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("flamegraph-basic · javascript · d3 · anyplot.ai");
