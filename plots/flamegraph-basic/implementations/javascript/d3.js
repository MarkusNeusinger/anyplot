// anyplot.ai
// flamegraph-basic: Flame Graph for Performance Profiling
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 76, right: 50, bottom: 78, left: 50 };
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
// d3.stratify().path() builds the tree from the semicolon-delimited stacks and
// implies the frames that have no row of their own; .sum adds each frame's self
// samples to its callees, and d3.partition then lays children horizontally
// inside the parent's range, so a parent wider than its children leaves a gap
// that is its own self time.
const stacks = data.filter((d) => d[STACK] != null && d[VALUE] != null);
const rootH = d3.stratify()
  .path((d) => "/" + d[STACK].split(";").join("/"))(stacks)
  .sum((d) => (d ? d[VALUE] : 0))
  .sort((a, b) => b.value - a.value);
const nameOf = (node) => node.id.split("/").at(-1);

d3.partition().size([iw, 1])(rootH);

const nodes = rootH.descendants();
const maxDepth = d3.max(nodes, (d) => d.depth);
const rowGap = 3;
const rowH = Math.floor(ih / (maxDepth + 1));

// Warm house colors taken in turn along each row (left to right), so two
// neighbors in a row never share a color.
const TEXT_DARK = "#1A1A17";
const TEXT_LIGHT = "#F0EFE8";
const WARM = [
  { fill: "#DDCC77", text: TEXT_DARK }, // amber
  { fill: "#BD8233", text: TEXT_DARK }, // ochre
  { fill: "#AE3030", text: TEXT_LIGHT }, // matte red
];
const warmOf = new Map();
d3.group(nodes, (d) => d.depth).forEach((row) => {
  row.sort((a, b) => a.x0 - b.x0).forEach((d, i) => warmOf.set(d, WARM[i % WARM.length]));
});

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
  .attr("fill", (d) => warmOf.get(d).fill)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 0.8)
  .append("title")
  .text((d) => `${nameOf(d)}: ${d3.format(",d")(d.value)} samples (${d3.format(".1%")(d.value / rootH.value)} of total)`);

// Function-name labels — only rendered when the bar is wide enough to fit at
// least 4 characters of the name at the chosen monospace font (a shortened name
// keeps its ellipsis); otherwise omitted entirely.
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
  .attr("fill", (d) => warmOf.get(d).text)
  .text((d) => {
    const w = d.x1 - d.x0;
    const maxChars = Math.floor((w - 2 * padX) / charW);
    const name = nameOf(d);
    if (name.length <= maxChars) return name;
    if (maxChars < 5) return "";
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

// --- Title -----------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2).attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "22px").style("font-weight", "600")
  .text("flamegraph-basic · javascript · d3 · anyplot.ai");
