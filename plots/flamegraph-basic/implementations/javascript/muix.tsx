// anyplot.ai
// flamegraph-basic: Flame Graph for Performance Profiling
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-24
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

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

const ROW_H_SHARE = 0.92;
const LABEL_FONT_SIZE = 14;
const CHAR_WIDTH_RATIO = 0.58;
const MARGIN = { top: 100, right: 40, bottom: 28, left: 118 };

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

type PositionedFrame = {
  pathKey: string;
  name: string;
  depth: number;
  x0: number;
  width: number;
  samples: number;
  pct: number;
  fill: string;
  labelFill: string;
};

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

const frames: PositionedFrame[] = rawFrames.map((f) => {
  const warm = WARM[f.warmIdx % WARM.length];
  return { ...f, pct: (f.samples / totalSamples) * 100, fill: warm.fill, labelFill: warm.ink };
});

function FlameGraphCanvas() {
  const xs = useXScale();
  const ys = useYScale();

  return (
    <g>
      {/* Flame frames */}
      {frames.map((f) => {
        const xLeft = xs(f.x0);
        const xRight = xs(f.x0 + f.width);
        const yTop = ys(f.depth + ROW_H_SHARE);
        const yBottom = ys(f.depth);
        const w = xRight - xLeft;
        const h = yBottom - yTop;
        const fits = w - 14 >= f.name.length * LABEL_FONT_SIZE * CHAR_WIDTH_RATIO;
        return (
          <g key={f.pathKey}>
            <rect
              x={xLeft}
              y={yTop}
              width={w}
              height={h}
              fill={f.fill}
              stroke={t.pageBg}
              strokeWidth={1.5}
            >
              <title>{`${f.name}: ${f.samples.toLocaleString()} ${SAMPLES} (${f.pct.toFixed(1)}%)`}</title>
            </rect>
            {fits && (
              <text
                x={xLeft + w / 2}
                y={yTop + h / 2}
                textAnchor="middle"
                dominantBaseline="central"
                fontSize={LABEL_FONT_SIZE}
                fontWeight={600}
                fill={f.labelFill}
                pointerEvents="none"
              >
                {f.name}
              </text>
            )}
          </g>
        );
      })}

      {/* Depth row labels */}
      <g fontSize={14} fill={t.inkSoft} textAnchor="end">
        {Array.from({ length: maxDepth + 1 }, (_, d) => (
          <text key={d} x={MARGIN.left - 14} y={ys(d + ROW_H_SHARE / 2)} dominantBaseline="central">
            {d === 0 ? `${DEPTH_LABEL} 0 · ${ROOT_ROLE_LABEL}` : `${DEPTH_LABEL} ${d}`}
          </text>
        ))}
      </g>
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const subtitle = `${totalSamples.toLocaleString()} ${SAMPLES} across ${frames.length} stack frames (${data.length} leaf traces)`;

  return (
    <ChartsContainer
      width={width}
      height={height}
      series={[]}
      margin={MARGIN}
      xAxis={[{ scaleType: "linear", min: 0, max: totalSamples, position: "none" }]}
      yAxis={[{ scaleType: "linear", min: 0, max: maxDepth + 1, position: "none" }]}
      skipAnimation
    >
      <FlameGraphCanvas />
      <text x={width / 2} y={44} textAnchor="middle" fontSize={22} fontWeight={600} fill={t.ink}>
        {TITLE}
      </text>
      <text x={width / 2} y={70} textAnchor="middle" fontSize={15} fill={t.inkSoft}>
        {subtitle}
      </text>
    </ChartsContainer>
  );
}
