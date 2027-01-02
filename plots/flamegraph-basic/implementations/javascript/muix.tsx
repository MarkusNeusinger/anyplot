// anyplot.ai
// flamegraph-basic: Flame Graph for Performance Profiling
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
import { BarChart } from "@mui/x-charts/BarChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "flamegraph-basic · javascript · muix · anyplot.ai";
const DEPTH_LABEL = "Depth";
const ROOT_ROLE_LABEL = "root";

// Warm fills with the label ink that reads on each; a frame's colour depends on its place among its siblings, never on its share.
const WARM = [
  { fill: t.amber, ink: "#1A1A17" },
  { fill: t.palette[3], ink: "#1A1A17" },
  { fill: t.palette[4], ink: "#FAF8F1" },
];

const LABEL_FONT_SIZE = 14;
const CHAR_WIDTH_RATIO = 0.58;
const HEADER_H = 84;
const MARGIN = { top: 8, right: 40, bottom: 28, left: 8 };
const ROW_AXIS_W = 118;

// Columns: set these to your data's column names
const STACK = "Stack"; // role: stack
const FUNCTION = "Function"; // role: function
const SAMPLES = "Samples"; // role: value

// Data: replace this block with your own records, e.g. folded stacks from a CPU profiler
const foldedStacks: [string, number][] = [
  ["main;parse_request;read_body;socket_recv", 260],
  ["main;parse_request;read_body;buffer_append", 120],
  ["main;parse_request;read_body;inflate_gzip;inflate_block", 180],
  ["main;parse_request;read_body;inflate_gzip;crc32_update", 60],
  ["main;parse_request;json_decode;scan_tokens;utf8_validate", 140],
  ["main;parse_request;json_decode;scan_tokens;next_token", 220],
  ["main;parse_request;json_decode;build_object;alloc_dict", 110],
  ["main;parse_request;json_decode;build_object;intern_string", 90],
  ["main;parse_request;parse_headers;split_lines", 70],
  ["main;parse_request;parse_headers;normalize_header_name", 50],
  ["main;parse_request;parse_query_string;url_decode", 60],
  ["main;parse_request;parse_query_string;split_params", 40],
  ["main;authenticate_user;verify_jwt;base64_decode", 90],
  ["main;authenticate_user;verify_jwt;rsa_verify;bignum_modexp;mont_mul", 280],
  ["main;authenticate_user;verify_jwt;rsa_verify;bignum_modexp;mont_reduce", 60],
  ["main;authenticate_user;verify_jwt;rsa_verify;sha256_digest", 120],
  ["main;authenticate_user;verify_jwt;check_claims", 40],
  ["main;authenticate_user;load_session;redis_get;socket_send", 60],
  ["main;authenticate_user;load_session;redis_get;socket_recv", 140],
  ["main;authenticate_user;load_session;deserialize_session", 80],
  ["main;authenticate_user;check_permissions;load_role_grants", 70],
  ["main;authenticate_user;check_permissions;match_policy", 50],
  ["main;handle_business_logic;fetch_orders;db_query;pg_send_query", 180],
  ["main;handle_business_logic;fetch_orders;db_query;pg_wait_result;poll_socket;epoll_wait", 820],
  ["main;handle_business_logic;fetch_orders;db_query;pg_wait_result;poll_socket;sys_futex", 80],
  ["main;handle_business_logic;fetch_orders;db_query;pg_wait_result;read_packet", 260],
  ["main;handle_business_logic;fetch_orders;db_query;decode_rows;parse_numeric", 310],
  ["main;handle_business_logic;fetch_orders;db_query;decode_rows;parse_timestamp", 240],
  ["main;handle_business_logic;fetch_orders;db_query;decode_rows;alloc_row", 150],
  ["main;handle_business_logic;fetch_orders;orm_hydrate;map_columns", 260],
  ["main;handle_business_logic;fetch_orders;orm_hydrate;build_relations;lazy_load_customer", 220],
  ["main;handle_business_logic;fetch_orders;orm_hydrate;build_relations;lazy_load_items", 380],
  ["main;handle_business_logic;compute_totals;apply_discounts;match_promo_rules", 420],
  ["main;handle_business_logic;compute_totals;apply_discounts;round_currency", 90],
  ["main;handle_business_logic;compute_totals;calculate_tax;lookup_tax_rate;cache_get", 150],
  ["main;handle_business_logic;compute_totals;calculate_tax;lookup_tax_rate;db_query_tax", 210],
  ["main;handle_business_logic;compute_totals;calculate_tax;multiply_decimal", 130],
  ["main;handle_business_logic;compute_totals;sum_line_items", 260],
  ["main;handle_business_logic;enrich_recommendations;load_user_history", 340],
  ["main;handle_business_logic;enrich_recommendations;score_products;dot_product", 760],
  ["main;handle_business_logic;enrich_recommendations;score_products;sort_candidates", 280],
  ["main;handle_business_logic;enrich_recommendations;filter_in_stock", 160],
  ["main;handle_business_logic;validate_order;check_inventory", 230],
  ["main;handle_business_logic;validate_order;validate_address;regex_match", 170],
  ["main;handle_business_logic;validate_order;validate_address;postal_lookup", 110],
  ["main;write_response;render_template;compile_template", 120],
  ["main;write_response;render_template;render_nodes;escape_html", 320],
  ["main;write_response;render_template;render_nodes;format_currency", 140],
  ["main;write_response;render_template;render_nodes;render_partial;concat_strings", 210],
  ["main;write_response;render_template;render_nodes;render_partial;escape_html", 90],
  ["main;write_response;json_encode;serialize_dict", 380],
  ["main;write_response;json_encode;encode_string", 240],
  ["main;write_response;json_encode;float_to_string", 160],
  ["main;write_response;compress_gzip;deflate_block", 460],
  ["main;write_response;compress_gzip;crc32_update", 70],
  ["main;write_response;socket_write;tcp_send", 180],
  ["main;write_response;socket_write;flush_buffer", 60],
  ["main;gc_collect;mark_objects", 220],
  ["main;gc_collect;sweep_heap", 130],
];
const data: Record<string, string | number>[] = foldedStacks.map(([stack, samples]) => ({
  [STACK]: stack,
  [FUNCTION]: stack.split(";").pop()!,
  [SAMPLES]: samples,
}));

// Plot: reads only data and the constants above
type FrameNode = {
  pathKey: string;
  name: string;
  depth: number;
  samples: number;
  childKeys: string[];
};

const nodeMap = new Map<string, FrameNode>();
const rootKeys: string[] = [];

for (const row of data) {
  const stackStr = String(row[STACK]);
  const leafFn = String(row[FUNCTION]);
  const samples = Number(row[SAMPLES]);
  const parts = stackStr.split(";");
  if (parts.length > 0 && parts[parts.length - 1] !== leafFn) {
    parts[parts.length - 1] = leafFn;
  }
  let prefix = "";
  for (let d = 0; d < parts.length; d++) {
    const fn = parts[d];
    const nextPrefix = d === 0 ? fn : `${prefix};${fn}`;
    if (d === 0 && !rootKeys.includes(nextPrefix)) {
      rootKeys.push(nextPrefix);
    }
    let node = nodeMap.get(nextPrefix);
    if (!node) {
      node = { pathKey: nextPrefix, name: fn, depth: d, samples: 0, childKeys: [] };
      nodeMap.set(nextPrefix, node);
      if (d > 0) {
        const parentNode = nodeMap.get(prefix)!;
        parentNode.childKeys.push(nextPrefix);
      }
    }
    node.samples += samples;
    prefix = nextPrefix;
  }
}

// warmIdx = depth + position among siblings, so neighbours at one depth always take different fills
const rawFrames: { pathKey: string; name: string; depth: number; x0: number; width: number; samples: number; warmIdx: number }[] = [];
const layoutQueue: { key: string; x0: number; sib: number }[] = [];
let rootCursor = 0;
const rootEntries: { key: string; x0: number; sib: number }[] = [];
for (const rKey of rootKeys) {
  rootEntries.push({ key: rKey, x0: rootCursor, sib: rootEntries.length });
  rootCursor += nodeMap.get(rKey)!.samples;
}
for (let i = rootEntries.length - 1; i >= 0; i--) {
  layoutQueue.push(rootEntries[i]);
}

while (layoutQueue.length > 0) {
  const { key, x0, sib } = layoutQueue.pop()!;
  const node = nodeMap.get(key)!;
  rawFrames.push({
    pathKey: node.pathKey,
    name: node.name,
    depth: node.depth,
    x0,
    width: node.samples,
    samples: node.samples,
    warmIdx: node.depth + sib,
  });
  let cursor = x0;
  const childEntries: { key: string; x0: number; sib: number }[] = [];
  for (const cKey of node.childKeys) {
    const child = nodeMap.get(cKey)!;
    childEntries.push({ key: cKey, x0: cursor, sib: childEntries.length });
    cursor += child.samples;
  }
  for (let i = childEntries.length - 1; i >= 0; i--) {
    layoutQueue.push(childEntries[i]);
  }
}

const totalSamples = rootCursor;
const maxDepth = Math.max(...rawFrames.map((f) => f.depth));

const frames = rawFrames.map((f) => {
  const warm = WARM[f.warmIdx % WARM.length];
  return { ...f, pct: (f.samples / totalSamples) * 100, fill: warm.fill, ink: warm.ink };
});

// One stacked horizontal bar series per frame (and one transparent spacer per gap), all in a single stack:
// a band row is a depth, the root row at the bottom, and a series' value is the frame's sample count.
const rowCount = maxDepth + 1;
const series: Record<string, unknown>[] = [];
for (let d = 0; d <= maxDepth; d++) {
  let cursor = 0;
  const row = frames.filter((f) => f.depth === d).sort((a, b) => a.x0 - b.x0);
  for (const f of row) {
    const cells = (value: number) => Array.from({ length: rowCount }, (_, i) => (i === maxDepth - d ? value : null));
    if (f.x0 > cursor) {
      series.push({ type: "bar", id: `gap-${d}-${cursor}`, stack: "flame", data: cells(f.x0 - cursor), color: "transparent" });
    }
    series.push({
      type: "bar",
      id: `frame-${f.pathKey}`,
      label: f.name,
      stack: "flame",
      data: cells(f.width),
      color: f.fill,
      valueFormatter: () => `${f.samples.toLocaleString()} ${SAMPLES} (${f.pct.toFixed(1)}%)`,
      barLabel: (_item: unknown, ctx: { bar: { width: number } }) =>
        ctx.bar.width - 14 >= f.name.length * LABEL_FONT_SIZE * CHAR_WIDTH_RATIO ? f.name : null,
      barLabelPlacement: "center",
    });
    cursor = f.x0 + f.width;
  }
}

// Label ink follows the fill: the default label ink is dark, the red frames take the light one.
const inkRules: Record<string, object> = {};
for (const f of frames) {
  if (f.ink !== WARM[0].ink) {
    inkRules[`& [data-series="frame-${f.pathKey}"] .MuiBarChart-label`] = { fill: f.ink };
  }
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const subtitle = `${totalSamples.toLocaleString()} ${SAMPLES} across ${frames.length} stack frames (${data.length} leaf traces)`;

  return (
    <div style={{ width, height }}>
      <div style={{ height: HEADER_H, textAlign: "center", paddingTop: 22, boxSizing: "border-box" }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft, marginTop: 6 }}>{subtitle}</div>
      </div>
      <BarChart
        width={width}
        height={height - HEADER_H}
        layout="horizontal"
        margin={MARGIN}
        skipAnimation
        hideLegend
        slotProps={{ tooltip: { trigger: "item" } }}
        series={series as never}
        xAxis={[{ scaleType: "linear", min: 0, max: totalSamples, position: "none" }]}
        yAxis={[
          {
            scaleType: "band",
            data: Array.from({ length: rowCount }, (_, i) => maxDepth - i),
            categoryGapRatio: 0.08,
            width: ROW_AXIS_W,
            disableLine: true,
            disableTicks: true,
            valueFormatter: (d: number) => (d === 0 ? `${DEPTH_LABEL} 0 · ${ROOT_ROLE_LABEL}` : `${DEPTH_LABEL} ${d}`),
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        sx={{
          "& .MuiBarChart-element": { stroke: t.pageBg, strokeWidth: 1.5 },
          "& [data-series^='gap-']": { pointerEvents: "none" },
          "& [data-series^='gap-'] .MuiBarChart-element": { stroke: "none" },
          "& .MuiBarChart-label": { fontSize: LABEL_FONT_SIZE, fontWeight: 600, fill: WARM[0].ink },
          ...inkRules,
        }}
      />
    </div>
  );
}

