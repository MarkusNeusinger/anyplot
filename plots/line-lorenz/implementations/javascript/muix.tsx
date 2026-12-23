// anyplot.ai
// line-lorenz: Lorenz Curve with Gini Coefficient
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-23
//# anyplot-orientation: square
import { LineChart } from "@mui/x-charts/LineChart";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "line-lorenz · javascript · muix · anyplot.ai";
const EQUALITY = "Line of equality";
const TITLE_H = 72;
const GAP_OPACITY = 0.14;
// Opaque tint of a curve's color over the page, so nested gaps never blend into each other
const tint = (hex: string) =>
  "#" + [0, 1, 2].map((k) => {
    const ch = (c: string) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
    return Math.round(ch(t.pageBg) + (ch(hex) - ch(t.pageBg)) * GAP_OPACITY).toString(16).padStart(2, "0");
  }).join("");
const pct = (v: number | null) => (v == null ? "" : `${Math.round(v * 100)}%`);

// Columns: set these to your data's column names
const GROUP = "Store format"; // role: group
const POP = "Cumulative share of customers, lowest spend first"; // role: population_share
const INCOME = "Cumulative share of revenue"; // role: income_share

// Data: replace this block with your own records, one object per row
// Annual spend of loyalty-card customers in three store formats, sorted from the
// lowest spender up and accumulated into shares. Seeded LCG with log-normal draws.
const data = (() => {
  let state = 7;
  const random = () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return (state + 0.5) / 2147483648;
  };
  const formats = [
    { name: "Neighborhood grocery", customers: 40, sigma: 0.55 },
    { name: "Fashion boutique", customers: 60, sigma: 0.95 },
    { name: "Online marketplace", customers: 80, sigma: 1.4 },
  ];
  return formats.flatMap(({ name, customers, sigma }) => {
    const spend = Array.from({ length: customers }, () => {
      const z = Math.sqrt(-2 * Math.log(random())) * Math.cos(2 * Math.PI * random());
      return 420 * Math.exp(sigma * z);
    }).sort((a, b) => a - b);
    const total = spend.reduce((s, v) => s + v, 0);
    let running = 0;
    const rows = [{ [GROUP]: name, [POP]: 0, [INCOME]: 0 }];
    spend.forEach((v, i) => {
      running += v;
      rows.push({ [GROUP]: name, [POP]: Math.round(((i + 1) / customers) * 1e4) / 1e4, [INCOME]: Math.round((running / total) * 1e4) / 1e4 });
    });
    return rows;
  });
})();

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[GROUP]))];
const curves = groups.map((g, i) => {
  const pts = data
    .filter((d) => d[GROUP] === g && d[POP] != null && d[INCOME] != null)
    .map((d) => [d[POP], d[INCOME]])
    .sort((a, b) => a[0] - b[0]);
  // Gini = 1 − 2 × area under the curve, trapezoidal rule
  const area = pts.slice(1).reduce((s, [x, y], k) => s + (x - pts[k][0]) * (y + pts[k][1]) / 2, 0);
  return { id: `g${i}`, name: g, pts, gini: 1 - 2 * area, color: t.palette[i] };
});

// One shared x grid: every computed share of every group. Each curve is read off its own
// polyline at those shares, which adds only collinear points, so the drawn line is unchanged.
const xs = [...new Set(curves.flatMap((c) => c.pts.map(([x]) => x)))].sort((a, b) => a - b);
const readAt = (pts: number[][], x: number) => {
  if (!pts.length || x < pts[0][0] || x > pts[pts.length - 1][0]) return null;
  const k = Math.max(1, pts.findIndex(([px]) => px >= x));
  const [[x0, y0], [x1, y1]] = [pts[k - 1], pts[k] ?? pts[k - 1]];
  return x1 === x0 ? y1 : y0 + ((y1 - y0) * (x - x0)) / (x1 - x0);
};

// Per group: the curve itself, and the gap up to the diagonal stacked on top of it.
// The most unequal group paints first, so each smaller gap lies on top of the larger ones.
const series = [...curves].sort((a, b) => b.gini - a.gini).flatMap((c) => {
  const ys = xs.map((x) => readAt(c.pts, x));
  const own = new Set(c.pts.map(([x]) => x));
  return [
    {
      id: c.id,
      data: ys,
      label: `${c.name} · Gini ${c.gini.toFixed(2)}`,
      stack: c.id,
      color: c.color,
      showMark: ({ index }: { index: number }) => own.has(xs[index]),
      curve: "linear" as const,
      shape: "circle" as const,
      valueFormatter: pct,
    },
    {
      id: `${c.id}-gap`,
      data: ys.map((y, k) => (y == null ? null : xs[k] - y)),
      stack: c.id,
      area: true,
      curve: "linear" as const,
      color: tint(c.color),
      showMark: false,
      valueFormatter: () => null,
    },
  ];
});

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const yAxisW = 92;
  const xAxisH = 76;
  const top = 18;
  const left = 16;
  const chartH = height - TITLE_H;
  const plotSide = chartH - xAxisH - top - 16;
  const right = width - left - yAxisW - plotSide;

  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, position: "relative" }}>
      <Box sx={{ height: TITLE_H, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <Typography sx={{ color: t.ink, fontSize: "22px", fontWeight: 600 }}>{TITLE}</Typography>
      </Box>
      <LineChart
        width={width}
        height={chartH}
        skipAnimation
        hideLegend
        grid={{ horizontal: true, vertical: true }}
        margin={{ top, right, bottom: 16, left }}
        xAxis={[
          {
            data: xs,
            scaleType: "linear",
            min: 0,
            max: 1,
            tickNumber: 10,
            valueFormatter: pct,
            label: POP,
            height: xAxisH,
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
            labelStyle: { fontSize: 18, fill: t.ink },
          },
        ]}
        yAxis={[
          {
            min: 0,
            max: 1,
            tickNumber: 10,
            valueFormatter: pct,
            label: INCOME,
            width: yAxisW,
            tickLabelStyle: { fontSize: 16, fill: t.inkSoft },
            labelStyle: { fontSize: 18, fill: t.ink },
          },
        ]}
        series={[
          ...series,
          { id: "equality", data: xs, curve: "linear" as const, label: EQUALITY, color: t.ink, showMark: false, valueFormatter: pct },
        ]}
        sx={{
          "& .MuiLineChart-line": { strokeWidth: 3 },
          '& .MuiLineChart-line[data-series$="-gap"]': { display: "none" },
          "& .MuiLineChart-area": { fillOpacity: 1, filter: "none" },
          '& .MuiLineChart-line[data-series="equality"]': { strokeDasharray: "10 7", strokeWidth: 2.5 },
          "& .MuiLineChart-mark": { r: 3.5, strokeWidth: 1.5, fill: t.pageBg },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
          "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
        }}
      />
      <Box
        sx={{
          position: "absolute",
          top: TITLE_H + top + 24,
          left: left + yAxisW + 28,
          px: "18px",
          py: "14px",
          bgcolor: t.elevatedBg,
          border: `1px solid ${t.grid}`,
          borderRadius: "6px",
          display: "flex",
          flexDirection: "column",
          gap: "10px",
        }}
      >
        <Typography sx={{ fontSize: 16, fontWeight: 600, color: t.ink }}>{GROUP}</Typography>
        {curves.map((c) => (
          <Box key={c.id} sx={{ display: "flex", alignItems: "center", gap: "12px" }}>
            <Box sx={{ width: 30, height: 18, position: "relative" }}>
              <Box sx={{ position: "absolute", inset: 0, bgcolor: tint(c.color), borderRadius: "2px" }} />
              <Box sx={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 3, bgcolor: c.color }} />
            </Box>
            <Typography sx={{ fontSize: 16, color: t.ink }}>
              {c.name} · Gini <b>{c.gini.toFixed(2)}</b>
            </Typography>
          </Box>
        ))}
        <Box sx={{ display: "flex", alignItems: "center", gap: "12px" }}>
          <Box sx={{ width: 30, height: 0, borderTop: `2.5px dashed ${t.ink}` }} />
          <Typography sx={{ fontSize: 16, color: t.ink }}>{EQUALITY}</Typography>
        </Box>
      </Box>
    </Box>
  );
}
