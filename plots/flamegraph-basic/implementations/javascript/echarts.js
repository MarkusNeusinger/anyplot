// anyplot.ai
// flamegraph-basic: Flame Graph for Performance Profiling
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FUNCTION = "function";  // role: function
const STACK = "stack";  // role: stack
const SAMPLES = "samples";  // role: value

// Data: replace this block with your own records, one object per stack frame
const data = [
  { [FUNCTION]: "load_config", [STACK]: "main;load_config", [SAMPLES]: 14 },
  { [FUNCTION]: "read_yaml", [STACK]: "main;load_config;read_yaml", [SAMPLES]: 10 },
  { [FUNCTION]: "merge_env", [STACK]: "main;load_config;merge_env", [SAMPLES]: 6 },
  { [FUNCTION]: "init_database", [STACK]: "main;init_database", [SAMPLES]: 4 },
  { [FUNCTION]: "create_pool", [STACK]: "main;init_database;create_pool", [SAMPLES]: 6 },
  { [FUNCTION]: "open_socket", [STACK]: "main;init_database;create_pool;open_socket", [SAMPLES]: 18 },
  { [FUNCTION]: "auth_handshake", [STACK]: "main;init_database;create_pool;auth_handshake", [SAMPLES]: 14 },
  { [FUNCTION]: "negotiate_tls", [STACK]: "main;init_database;create_pool;negotiate_tls", [SAMPLES]: 12 },
  { [FUNCTION]: "run_migrations", [STACK]: "main;init_database;run_migrations", [SAMPLES]: 4 },
  { [FUNCTION]: "alter_schema", [STACK]: "main;init_database;run_migrations;alter_schema", [SAMPLES]: 22 },
  { [FUNCTION]: "seed_data", [STACK]: "main;init_database;run_migrations;seed_data", [SAMPLES]: 6 },
  { [FUNCTION]: "insert_users", [STACK]: "main;init_database;run_migrations;seed_data;insert_users", [SAMPLES]: 18 },
  { [FUNCTION]: "insert_orders", [STACK]: "main;init_database;run_migrations;seed_data;insert_orders", [SAMPLES]: 24 },
  { [FUNCTION]: "insert_products", [STACK]: "main;init_database;run_migrations;seed_data;insert_products", [SAMPLES]: 16 },
  { [FUNCTION]: "process_requests", [STACK]: "main;process_requests", [SAMPLES]: 8 },
  { [FUNCTION]: "parse_request", [STACK]: "main;process_requests;parse_request", [SAMPLES]: 6 },
  { [FUNCTION]: "decode_json", [STACK]: "main;process_requests;parse_request;decode_json", [SAMPLES]: 20 },
  { [FUNCTION]: "tokenize", [STACK]: "main;process_requests;parse_request;decode_json;tokenize", [SAMPLES]: 12 },
  { [FUNCTION]: "build_ast", [STACK]: "main;process_requests;parse_request;decode_json;build_ast", [SAMPLES]: 14 },
  { [FUNCTION]: "validate_schema", [STACK]: "main;process_requests;parse_request;validate_schema", [SAMPLES]: 16 },
  { [FUNCTION]: "route_handler", [STACK]: "main;process_requests;route_handler", [SAMPLES]: 4 },
  { [FUNCTION]: "query_users", [STACK]: "main;process_requests;route_handler;query_users", [SAMPLES]: 6 },
  { [FUNCTION]: "sql_execute", [STACK]: "main;process_requests;route_handler;query_users;sql_execute", [SAMPLES]: 6 },
  { [FUNCTION]: "plan_query", [STACK]: "main;process_requests;route_handler;query_users;sql_execute;plan_query", [SAMPLES]: 16 },
  { [FUNCTION]: "scan_index", [STACK]: "main;process_requests;route_handler;query_users;sql_execute;scan_index", [SAMPLES]: 30 },
  { [FUNCTION]: "fetch_rows", [STACK]: "main;process_requests;route_handler;query_users;sql_execute;fetch_rows", [SAMPLES]: 22 },
  { [FUNCTION]: "decode_pages", [STACK]: "main;process_requests;route_handler;query_users;sql_execute;decode_pages", [SAMPLES]: 18 },
  { [FUNCTION]: "build_query", [STACK]: "main;process_requests;route_handler;query_users;build_query", [SAMPLES]: 14 },
  { [FUNCTION]: "transform_result", [STACK]: "main;process_requests;route_handler;transform_result", [SAMPLES]: 6 },
  { [FUNCTION]: "map_fields", [STACK]: "main;process_requests;route_handler;transform_result;map_fields", [SAMPLES]: 16 },
  { [FUNCTION]: "lookup_dict", [STACK]: "main;process_requests;route_handler;transform_result;map_fields;lookup_dict", [SAMPLES]: 12 },
  { [FUNCTION]: "format_currency", [STACK]: "main;process_requests;route_handler;transform_result;map_fields;format_currency", [SAMPLES]: 8 },
  { [FUNCTION]: "filter_rows", [STACK]: "main;process_requests;route_handler;transform_result;filter_rows", [SAMPLES]: 12 },
  { [FUNCTION]: "sort_results", [STACK]: "main;process_requests;route_handler;transform_result;sort_results", [SAMPLES]: 14 },
  { [FUNCTION]: "serialize_response", [STACK]: "main;process_requests;route_handler;serialize_response", [SAMPLES]: 6 },
  { [FUNCTION]: "encode_json", [STACK]: "main;process_requests;route_handler;serialize_response;encode_json", [SAMPLES]: 18 },
  { [FUNCTION]: "escape_strings", [STACK]: "main;process_requests;route_handler;serialize_response;encode_json;escape_strings", [SAMPLES]: 10 },
  { [FUNCTION]: "write_buffer", [STACK]: "main;process_requests;route_handler;serialize_response;encode_json;write_buffer", [SAMPLES]: 12 },
  { [FUNCTION]: "log_request", [STACK]: "main;process_requests;log_request", [SAMPLES]: 4 },
  { [FUNCTION]: "format_line", [STACK]: "main;process_requests;log_request;format_line", [SAMPLES]: 8 },
  { [FUNCTION]: "write_log", [STACK]: "main;process_requests;log_request;write_log", [SAMPLES]: 10 },
  { [FUNCTION]: "render_template", [STACK]: "main;render_template", [SAMPLES]: 4 },
  { [FUNCTION]: "compile_template", [STACK]: "main;render_template;compile_template", [SAMPLES]: 14 },
  { [FUNCTION]: "lex_tokens", [STACK]: "main;render_template;compile_template;lex_tokens", [SAMPLES]: 8 },
  { [FUNCTION]: "interpolate_values", [STACK]: "main;render_template;interpolate_values", [SAMPLES]: 4 },
  { [FUNCTION]: "escape_html", [STACK]: "main;render_template;interpolate_values;escape_html", [SAMPLES]: 16 },
  { [FUNCTION]: "resolve_partials", [STACK]: "main;render_template;interpolate_values;resolve_partials", [SAMPLES]: 12 },
  { [FUNCTION]: "send_metrics", [STACK]: "main;send_metrics", [SAMPLES]: 8 },
  { [FUNCTION]: "collect_counters", [STACK]: "main;send_metrics;collect_counters", [SAMPLES]: 8 },
  { [FUNCTION]: "flush_buffer", [STACK]: "main;send_metrics;flush_buffer", [SAMPLES]: 4 },
  { [FUNCTION]: "http_post", [STACK]: "main;send_metrics;flush_buffer;http_post", [SAMPLES]: 16 },
  { [FUNCTION]: "retry_backoff", [STACK]: "main;send_metrics;flush_buffer;retry_backoff", [SAMPLES]: 6 },
  { [FUNCTION]: "network_io", [STACK]: "main;network_io", [SAMPLES]: 4 },
  { [FUNCTION]: "read_socket", [STACK]: "main;network_io;read_socket", [SAMPLES]: 12 },
  { [FUNCTION]: "write_socket", [STACK]: "main;network_io;write_socket", [SAMPLES]: 10 },
  { [FUNCTION]: "dns_lookup", [STACK]: "main;network_io;dns_lookup", [SAMPLES]: 8 },

];

// Plot: reads only data and the constants above
// Fold self samples into every prefix of the stack: a frame's width is its
// own samples plus those of all its callees.
const totals = new Map();
const kids = new Map();
for (const d of data) {
  const parts = d[STACK].split(";");
  for (let i = 1; i <= parts.length; i++) {
    const path = parts.slice(0, i).join(";");
    totals.set(path, (totals.get(path) || 0) + d[SAMPLES]);
    if (i > 1) {
      const parent = parts.slice(0, i - 1).join(";");
      if (!kids.has(parent)) kids.set(parent, new Set());
      kids.get(parent).add(path);
    }
  }
}

// Lay out rectangles: depth = row, [x0, x1] proportional to total samples,
// siblings in alphabetical order and directly adjacent.
const rectangles = [];
const rootPath = data[0][STACK].split(";")[0];
function layout(path, x0, depth) {
  rectangles.push({ name: path.split(";").pop(), x0, x1: x0 + totals.get(path), depth });
  let cx = x0;
  for (const child of [...(kids.get(path) || [])].sort()) {
    layout(child, cx, depth + 1);
    cx += totals.get(child);
  }
}
layout(rootPath, 0, 0);

const totalSamples = totals.get(rootPath);
const maxDepth = Math.max(...rectangles.map((r) => r.depth));
const depths = Array.from({ length: maxDepth + 1 }, (_, i) => i);

// Warm Imprint subset (ochre, matte red, amber) keyed off the function name so
// repeated frames keep their colour; the root takes the first palette colour.
const warmColors = [t.palette[3], t.palette[4], t.amber];
function colorFor(rect) {
  if (rect.depth === 0) return t.palette[0];
  let h = 0;
  for (let i = 0; i < rect.name.length; i++) h = (h * 31 + rect.name.charCodeAt(i)) >>> 0;
  return warmColors[h % warmColors.length];
}

// WCAG relative luminance: label ink follows the fill, never the theme.
function labelInkFor(hex) {
  const channels = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  const lum = 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
  return lum > 0.5 ? "#1A1A17" : "#FAF8F1";
}

// Measured label width, so every bar that fits its name gets one.
const LABEL_FONT = '13px -apple-system, "Segoe UI", Roboto, sans-serif';
const measure = document.createElement("canvas").getContext("2d");
measure.font = LABEL_FONT;

const frames = rectangles.map((r) => {
  const fill = colorFor(r);
  return { value: [r.x0, r.x1, r.depth, r.name, fill, labelInkFor(fill)] };
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "flamegraph-basic · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "normal" },
  },
  grid: { left: 90, right: 50, top: 90, bottom: 80 },
  xAxis: {
    type: "value",
    min: 0,
    max: totalSamples,
    name: "Samples (proportional CPU time)",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "category",
    data: depths,
    name: "Call stack depth",
    nameLocation: "middle",
    nameGap: 50,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  series: [{
    type: "custom",
    encode: { x: [0, 1], y: 2 },
    renderItem: (params, api) => {
      const depth = api.value(2);
      const x0 = api.coord([api.value(0), depth])[0];
      const x1 = api.coord([api.value(1), depth])[0];
      const yMid = api.coord([0, depth])[1];
      const rowHeight = api.size([0, 1])[1];
      const width = Math.max(0, x1 - x0);
      const name = api.value(3);
      // Label only when the name plus its left inset and a safety gap fits.
      const showLabel = width > measure.measureText(String(name)).width + 12 + 8;
      return {
        type: "rect",
        shape: { x: x0, y: yMid - rowHeight / 2, width: Math.max(0, width - 1), height: Math.max(0, rowHeight - 2) },
        style: { fill: api.value(4) },
        textContent: showLabel ? {
          type: "text",
          style: {
            text: name,
            fill: api.value(5),
            font: LABEL_FONT,
            textAlign: "left",
            textVerticalAlign: "middle",
          },
        } : undefined,
        textConfig: showLabel ? { position: "insideLeft", inside: true, distance: 12 } : undefined,
      };
    },
    data: frames,
  }],
});

window.__anyplotReady = true;
