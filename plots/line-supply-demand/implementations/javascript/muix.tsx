// anyplot.ai
// line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
import { LineChart } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const QTY_UNIT = "thousand permits"; // unit of the quantity axis, for the equilibrium labels
const PRICE_UNIT = "per permit"; // unit of the price axis after the dollar sign
const SURPLUS_UNIT = "thousand per month"; // thousand permits per month × dollars per permit

// Columns: set these to your data's column names
const CURVE = "Curve"; // role: curve
const QUANTITY = "Quantity (thousand monthly permits)"; // role: quantity
const PRICE = "Price (dollars per permit per month)"; // role: price

// Data: replace this block with your own records, one object per row
// Downtown residential parking permits; a new municipal garage lowers the cost of offering spaces
const data = (() => {
  const curves: [string, (q: number) => number][] = [
    ["Demand", (q) => 240 - 4 * q],
    ["Supply", (q) => 30 + 3 * q],
    ["Supply with new city garage", (q) => 9 + 3 * q],
  ];
  return curves.flatMap(([name, price]) =>
    Array.from({ length: 101 }, (_, i) => ({ [CURVE]: name, [QUANTITY]: i / 2, [PRICE]: price(i / 2) })),
  );
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[CURVE] != null && d[QUANTITY] != null && d[PRICE] != null);
const names = [...new Set(rows.map((d) => d[CURVE]))];
const pointsOf = (name: string) =>
  rows.filter((d) => d[CURVE] === name).map((d) => [Number(d[QUANTITY]), Number(d[PRICE])]).sort((a, b) => a[0] - b[0]);
const curves = names.map((name) => {
  const pts = pointsOf(name);
  return { name, pts, falling: pts[pts.length - 1][1] < pts[0][1] };
});
const demand = curves.slice(0, 2).find((c) => c.falling) ?? curves[0];
const supply = curves.slice(0, 2).find((c) => c !== demand) ?? curves[1];
const shifted = curves[2];
const partner = shifted ? (shifted.falling ? supply : demand) : undefined;

// linear interpolation of a curve at quantity q
const at = (pts: number[][], q: number) => {
  const i = Math.max(1, pts.findIndex((p) => p[0] >= q));
  const [[q0, p0], [q1, p1]] = [pts[i - 1], pts[i] ?? pts[i - 1]];
  return q1 === q0 ? p0 : p0 + ((p1 - p0) * (q - q0)) / (q1 - q0);
};
// first crossing of two curves on their shared quantities, interpolated between rows
const crossing = (a: number[][], b?: number[][]) => {
  if (!b) return undefined;
  const qs = a.map((p) => p[0]);
  const gap = qs.map((q) => at(a, q) - at(b, q));
  const i = gap.findIndex((g, k) => k > 0 && Math.sign(g) !== Math.sign(gap[k - 1]));
  if (i < 1) return undefined; // the drawn curves do not meet
  const f = gap[i - 1] / (gap[i - 1] - gap[i]);
  const q = qs[i - 1] + f * (qs[i] - qs[i - 1]);
  return { q, p: at(a, q) };
};
// area between a curve and the price line from quantity 0 to qe (trapezoidal rule)
const surplus = (pts: number[][], pe: number, qe: number) => {
  const qs = [...pts.map((p) => p[0]).filter((q) => q < qe), qe];
  return qs.slice(1).reduce((s, q, k) => s + ((Math.abs(at(pts, q) - pe) + Math.abs(at(pts, qs[k]) - pe)) / 2) * (q - qs[k]), 0);
};

const eq = crossing(demand.pts, supply?.pts);
const eq2 = shifted && partner ? crossing(shifted.pts, partner.pts) : undefined;
const consumer = eq ? surplus(demand.pts, eq.p, eq.q) : 0;
const producer = eq && supply ? surplus(supply.pts, eq.p, eq.q) : 0;

const sig = (v: number) => Number(v.toPrecision(3)).toLocaleString("en-US");
const xs = [...new Set([...demand.pts.map((p) => p[0]), ...(eq ? [eq.q] : []), ...(eq2 ? [eq2.q] : [])])].sort((a, b) => a - b);
const markAt = (pt: { q: number } | undefined, p: number) => xs.map((q) => (pt && Math.abs(q - pt.q) < 1e-9 ? p : null));
const silent = () => null;

// demand and its shift take the first Imprint colour, supply and its shift the second
const colorOf = (c: { name: string; falling: boolean }) =>
  c === demand ? t.palette[0] : c === supply ? t.palette[1] : c.falling ? t.palette[0] : t.palette[1];
const areaSeries =
  eq && supply
    ? [
        { id: "cs-base", stack: "cs", data: xs.map((q) => (q <= eq.q + 1e-9 ? eq.p : null)), color: "transparent", valueFormatter: silent },
        { id: "cs", stack: "cs", area: true, data: xs.map((q) => (q <= eq.q + 1e-9 ? at(demand.pts, q) - eq.p : null)), color: colorOf(demand), valueFormatter: silent },
        { id: "ps-base", stack: "ps", data: xs.map((q) => (q <= eq.q + 1e-9 ? at(supply.pts, q) : null)), color: "transparent", valueFormatter: silent },
        { id: "ps", stack: "ps", area: true, data: xs.map((q) => (q <= eq.q + 1e-9 ? eq.p - at(supply.pts, q) : null)), color: colorOf(supply), valueFormatter: silent },
        { id: "eq", label: "Equilibrium", data: markAt(eq, eq.p), color: t.ink, showMark: true, shape: "circle", valueFormatter: (v: number | null) => (v == null ? null : `$${sig(v)}`) },
      ]
    : [];
const series = [
  ...areaSeries,
  ...curves.map((c, k) => ({
    id: `curve-${k}`,
    label: c.name,
    data: xs.map((q) => at(c.pts, q)),
    color: colorOf(c),
    valueFormatter: (v: number) => `$${sig(v)}`,
  })),
  ...(eq2
    ? [{ id: "eq2", label: "New equilibrium", data: markAt(eq2, eq2.p), color: t.ink, showMark: true, shape: "circle", valueFormatter: (v: number | null) => (v == null ? null : `$${sig(v)}`) }]
    : []),
].map((s) => ({ curve: "linear", connectNulls: false, showMark: false, ...s }));

const yMax = Math.max(...curves.flatMap((c) => c.pts.map((p) => p[1])));
const TITLE = "Downtown Parking Permits · line-supply-demand · javascript · muix · anyplot.ai";
const TITLE_SIZE = Math.round(26 * Math.min(1, 67 / TITLE.length));
const SUBTITLE = eq2
  ? `Monthly residential permits: a new municipal garage moves the supply curve down and the market to a lower price`
  : `Monthly residential permits: where the market price forms and who gains from the trade`;
const HEADER_H = 84;
const FONT = { fontFamily: "inherit" };

// Guides, labels and surplus names drawn on the chart's own scales
function Annotations() {
  const x = useXScale() as (v: number) => number;
  const y = useYScale() as (v: number) => number;
  const guide = { stroke: t.ink, strokeWidth: 1.6, strokeDasharray: "7 6" };
  return (
    <g style={FONT}>
      {eq && supply && (
        <g>
          <line x1={x(eq.q)} y1={y(eq.p)} x2={x(eq.q)} y2={y(0)} {...guide} />
          <line x1={x(eq.q)} y1={y(eq.p)} x2={x(0)} y2={y(eq.p)} {...guide} />
          <line x1={x(eq.q)} y1={y(eq.p) - 10} x2={x(eq.q)} y2={y(eq.p + (yMax - eq.p) * 0.42) + 30} stroke={t.inkSoft} strokeWidth={1.2} />
          <text x={x(eq.q)} y={y(eq.p + (yMax - eq.p) * 0.42) - 4} textAnchor="middle" fill={t.ink} fontSize={18} fontWeight={600}>
            Equilibrium
          </text>
          <text x={x(eq.q)} y={y(eq.p + (yMax - eq.p) * 0.42) + 19} textAnchor="middle" fill={t.inkSoft} fontSize={16}>
            {`${sig(eq.q)} ${QTY_UNIT} at $${sig(eq.p)} ${PRICE_UNIT}`}
          </text>
          <text x={x(eq.q / 3)} y={y((demand.pts[0][1] + 2 * eq.p) / 3) - 4} textAnchor="middle" fill={t.ink} fontSize={18} fontWeight={600}>
            Consumer surplus
          </text>
          <text x={x(eq.q / 3)} y={y((demand.pts[0][1] + 2 * eq.p) / 3) + 19} textAnchor="middle" fill={t.ink} fontSize={16}>
            {`$${sig(consumer)} ${SURPLUS_UNIT}`}
          </text>
          <text x={x(eq.q / 3)} y={y((supply.pts[0][1] + 2 * eq.p) / 3) - 4} textAnchor="middle" fill={t.ink} fontSize={18} fontWeight={600}>
            Producer surplus
          </text>
          <text x={x(eq.q / 3)} y={y((supply.pts[0][1] + 2 * eq.p) / 3) + 19} textAnchor="middle" fill={t.ink} fontSize={16}>
            {`$${sig(producer)} ${SURPLUS_UNIT}`}
          </text>
        </g>
      )}
      {eq2 && (
        <g>
          <line x1={x(eq2.q)} y1={y(eq2.p)} x2={x(eq2.q)} y2={y(0)} {...guide} strokeOpacity={0.45} />
          <line x1={x(eq2.q)} y1={y(eq2.p)} x2={x(0)} y2={y(eq2.p)} {...guide} strokeOpacity={0.45} />
          <line x1={x(eq2.q) + 9} y1={y(eq2.p)} x2={x(eq2.q) + 104} y2={y(eq2.p)} stroke={t.inkSoft} strokeWidth={1.2} />
          <text x={x(eq2.q) + 112} y={y(eq2.p) - 6} fill={t.ink} fontSize={17} fontWeight={600}>
            New equilibrium
          </text>
          <text x={x(eq2.q) + 112} y={y(eq2.p) + 16} fill={t.inkSoft} fontSize={16}>
            {`${sig(eq2.q)} ${QTY_UNIT} at $${sig(eq2.p)} ${PRICE_UNIT}`}
          </text>
        </g>
      )}
      {curves.map((c) => {
        const [q, p] = c.pts[c.pts.length - 1];
        return (
          <text key={c.name} x={x(q) + 12} y={y(p) + 6} fill={colorOf(c)} fontSize={18} fontWeight={600}>
            {c.name}
          </text>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: HEADER_H, px: "48px", pt: "18px", boxSizing: "border-box" }}>
        <Typography sx={{ color: t.ink, fontSize: `${TITLE_SIZE}px`, fontWeight: 600, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ color: t.inkSoft, fontSize: "17px", lineHeight: 1.6 }}>{SUBTITLE}</Typography>
      </Box>
      <LineChart
        width={width}
        height={height - HEADER_H}
        skipAnimation
        hideLegend
        series={series}
        xAxis={[
          {
            data: xs,
            scaleType: "linear",
            min: 0,
            max: xs[xs.length - 1],
            label: QUANTITY,
            height: 72,
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
            labelStyle: { fontSize: 18, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            min: 0,
            max: yMax * 1.04,
            label: PRICE,
            width: 90,
            valueFormatter: (v: number) => `$${v}`,
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
            labelStyle: { fontSize: 18, fill: t.ink },
          },
        ]}
        grid={{ horizontal: true }}
        margin={{ top: 16, right: 290, bottom: 12, left: 28 }}
        sx={{
          '& .MuiLineChart-line[data-series="cs-base"], & .MuiLineChart-line[data-series="cs"], & .MuiLineChart-line[data-series="ps-base"], & .MuiLineChart-line[data-series="ps"]': { display: "none" },
          "& .MuiLineChart-line": { strokeWidth: 3.5 },
          "& .MuiLineChart-area": { filter: "none", fillOpacity: 0.24 },
          '& .MuiLineChart-line[data-series="curve-2"]': { strokeDasharray: "12 8", strokeOpacity: 0.8 },
          '& .MuiLineChart-line[data-series="eq"], & .MuiLineChart-line[data-series="eq2"]': { display: "none" },
          "& .MuiLineChart-mark": { r: 8, strokeWidth: 2.5, fill: t.ink, stroke: t.pageBg },
          "& .MuiChartsGrid-line": { stroke: t.grid },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
        }}
      >
        <Annotations />
      </LineChart>
    </Box>
  );
}
