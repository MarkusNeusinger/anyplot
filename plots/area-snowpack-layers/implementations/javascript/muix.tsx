// anyplot.ai
// area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
import { LineChart } from "@mui/x-charts/LineChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const STATION = "Lärchegg Mountain Rescue Base, 1,980 m";
const SURFACE_HOAR = "surface hoar";
// Grain types in the order of the international classification, with their two-letter codes
const GRAIN_ORDER = ["new snow", "rounded grains", "faceted crystals", "depth hoar", SURFACE_HOAR, "melt forms"];
const GRAIN_CODES: Record<string, string> = {
  "new snow": "PP",
  "rounded grains": "RG",
  "faceted crystals": "FC",
  "depth hoar": "DH",
  "surface hoar": "SH",
  "melt forms": "MF",
};
// Imprint palette mapped onto the classification's colour convention (semantic exception)
const GRAIN_COLORS: Record<string, string> = {
  "new snow": t.palette[0],
  "rounded grains": t.palette[3],
  "faceted crystals": t.palette[5],
  "depth hoar": t.palette[2],
  "surface hoar": t.palette[1],
  "melt forms": t.palette[4],
};
const DAY_MS = 24 * 60 * 60 * 1000;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const LAYER = "Layer"; // role: layer
const BOTTOM = "Layer bottom (cm)"; // role: layer_bottom_cm
const TOP = "Layer top (cm)"; // role: layer_top_cm
const GRAIN = "Grain type"; // role: grain_type

// Data: replace this block with your own records, one object per row and date
const data = (() => {
  let seed = 20251101;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const start = Date.UTC(2025, 10, 1);
  const nDays = 212; // 1 Nov 2025 to 31 May 2026
  // Snowfalls: day after 1 Nov and water equivalent in kg/m² (= mm)
  const snowfalls: Record<number, number> = {
    12: 16, 21: 24, 33: 22, 42: 18, 50: 34, 59: 14, 72: 38, 81: 26,
    93: 30, 102: 44, 115: 22, 125: 36, 137: 28, 149: 20, 159: 14, 170: 9,
  };
  const hoarDay = 66; // clear, cold nights grow surface hoar on 6 Jan
  const meltStart = 150;
  const layers: { id: number; mass: number; rho: number; grain: string; born: number }[] = [];
  let nextId = 1;
  const rows: Record<string, string | number>[] = [];
  for (let d = 0; d < nDays; d++) {
    if (snowfalls[d]) {
      const mass = snowfalls[d] * (0.9 + 0.2 * rand());
      layers.push({ id: nextId++, mass, rho: 75 + 25 * rand(), grain: "new snow", born: d });
    }
    if (d === hoarDay && layers.length) {
      layers.push({ id: nextId++, mass: 1.3, rho: 90, grain: SURFACE_HOAR, born: d });
    }
    // Settling: density rises toward its limit, faster under more overburden; mass is kept
    let overburden = 0;
    for (let i = layers.length - 1; i >= 0; i--) {
      const L = layers[i];
      const limit = L.grain === SURFACE_HOAR ? 160 : 420;
      const rate = L.grain === SURFACE_HOAR ? 0.006 : 0.02 + 0.0003 * overburden;
      L.rho += (limit - L.rho) * Math.min(rate, 0.08);
      overburden += L.mass;
    }
    // Spring melt removes mass from the top and wets the snowpack from above
    if (d >= meltStart) {
      let melt = Math.min(32, 1.2 + 0.55 * (d - meltStart)) * (0.6 + 0.8 * rand());
      while (melt > 0 && layers.length) {
        const L = layers[layers.length - 1];
        const take = Math.min(melt, L.mass);
        L.mass -= take;
        melt -= take;
        if (L.mass < 0.05) layers.pop();
      }
    }
    // Metamorphism: grain types change as layers age, by depth and season
    let height = 0;
    const bottoms = layers.map((L) => {
      const b = height;
      height += (L.mass / L.rho) * 100;
      return b;
    });
    const wetDepth = d >= meltStart ? 4 * (d - meltStart) : 0;
    layers.forEach((L, i) => {
      const top = bottoms[i] + (L.mass / L.rho) * 100;
      const age = d - L.born;
      if (d >= meltStart && height - top < wetDepth && age > 1) L.grain = "melt forms";
      else if (L.grain === "new snow" && age >= 5) L.grain = "rounded grains";
      if (d < 95 && height < 75 && bottoms[i] < 30 && L.grain === "rounded grains" && age > 10) L.grain = "faceted crystals";
      if (L.grain === "faceted crystals" && bottoms[i] < 12 && age > 35) L.grain = "depth hoar";
    });
    // A daily profile: edges stacked from the ground, no gaps
    if (layers.length) {
      const date = new Date(start + d * DAY_MS).toISOString().slice(0, 10);
      let tenths = 0; // edges in whole millimetres, from thicknesses rounded once each
      for (const L of layers) {
        const bottom = tenths / 10;
        tenths += Math.round(L.mass / L.rho * 1000);
        rows.push({ [DATE]: date, [LAYER]: L.id, [BOTTOM]: bottom, [TOP]: tenths / 10, [GRAIN]: L.grain });
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => [DATE, LAYER, BOTTOM, TOP, GRAIN].every((k) => d[k] != null));
const dates = [...new Set(rows.map((d) => d[DATE]))].sort();
const times = dates.map((s) => new Date(s).getTime());
const gaps = times.slice(1).map((v, i) => v - times[i]).sort((a, b) => a - b);
const step = gaps.length ? gaps[Math.floor(gaps.length / 2)] : DAY_MS;
// One empty profile before the first and after the last date, so the stack rises and ends on a vertical edge
// (points in the middle of each date's step, so the pointer reads the date that is drawn under it)
const xTimes = [times[0] - step, ...times, times[times.length - 1] + step].map((v) => v + step / 2);
const layerIds = [...new Set(rows.map((d) => d[LAYER]))].sort((a, b) => a - b);
const grainRank = (g) => (GRAIN_ORDER.includes(g) ? GRAIN_ORDER.indexOf(g) : GRAIN_ORDER.length);
const grains = [...new Set(rows.map((d) => d[GRAIN]))].sort((a, b) => grainRank(a) - grainRank(b));
const grainColor = (g) => GRAIN_COLORS[g] ?? t.palette[grains.indexOf(g) % t.palette.length];
const grainLabel = (g) => {
  const name = g.charAt(0).toUpperCase() + g.slice(1);
  return GRAIN_CODES[g] ? `${name} (${GRAIN_CODES[g]})` : name;
};
const cell = new Map(rows.map((d) => [`${d[LAYER]}|${d[DATE]}`, d]));
const heights = xTimes.map((_, i) =>
  i === 0 || i > dates.length ? 0 : Math.max(...rows.filter((d) => d[DATE] === dates[i - 1]).map((d) => d[TOP])),
);
const maxHeight = Math.max(...heights);

// One stacked step-area per layer and grain type: on each date only the layer's current grain type is non-zero
const labelled = new Set();
const layerSeries = layerIds.flatMap((id) =>
  grains
    .filter((g) => rows.some((d) => d[LAYER] === id && d[GRAIN] === g))
    .map((g) => {
      const first = !labelled.has(g);
      labelled.add(g);
      return {
        id: `layer-${id}-${grains.indexOf(g)}`,
        stack: "snowpack",
        area: true,
        curve: "step",
        showMark: false,
        color: grainColor(g),
        labelMarkType: "square",
        label: (location) => (location === "legend" && !first ? undefined : grainLabel(g)),
        disableHighlight: true,
        data: xTimes.map((_, i) => {
          const r = i === 0 || i > dates.length ? undefined : cell.get(`${id}|${dates[i - 1]}`);
          return r && r[GRAIN] === g ? r[TOP] - r[BOTTOM] : 0;
        }),
        valueFormatter: (v) => (v ? `layer ${id}: ${v.toFixed(1)} cm` : null),
      };
    }),
);

// The buried surface hoar layer to label: the one seen on the most dates
const hoarRows = rows.filter((d) => d[GRAIN] === SURFACE_HOAR);
const hoarId = hoarRows.length
  ? [...new Set(hoarRows.map((d) => d[LAYER]))].sort(
      (a, b) => hoarRows.filter((d) => d[LAYER] === b).length - hoarRows.filter((d) => d[LAYER] === a).length,
    )[0]
  : null;
const hoarDates = hoarRows.filter((d) => d[LAYER] === hoarId).map((d) => d[DATE]).sort();
const burial = hoarDates.find((s) => rows.some((d) => d[DATE] === s && d[LAYER] > hoarId));
const fmtDay = (s) => {
  const dt = new Date(s);
  return `${dt.getUTCDate()} ${dt.toLocaleString("en-GB", { month: "short", timeZone: "UTC" })}`;
};

function HoarLabel() {
  const xScale = useXScale();
  const yScale = useYScale();
  if (hoarId == null) return null;
  const after = hoarDates.filter((s) => !burial || s >= burial);
  // a date near a third of the way, as far as possible from a step up of the snow height
  const third = Math.floor(after.length * 0.35);
  const rises = dates.filter((s, i) => i > 0 && heights[i + 1] > heights[i]);
  const clearance = (s) => Math.min(Infinity, ...rises.map((q) => Math.abs(new Date(s).getTime() - new Date(q).getTime())));
  const target = after.slice(Math.max(0, third - 7), third + 8).reduce((a, b) => (clearance(b) > clearance(a) ? b : a));
  const r = cell.get(`${hoarId}|${target}`);
  const x = xScale(new Date(target).getTime() + step / 2);
  const yBand = yScale((r[BOTTOM] + r[TOP]) / 2);
  const near = xTimes.map((v, i) => (Math.abs(xScale(v) - x) < 120 ? heights[i] : 0));
  const ySurface = yScale(Math.max(...near)) + 20;
  const yText = ySurface - 46;
  return (
    <g>
      <line x1={x} x2={x} y1={yText + 8} y2={yBand} stroke={t.ink} strokeWidth={1.6} />
      <circle cx={x} cy={yBand} r={3.5} fill={t.ink} stroke={t.pageBg} strokeWidth={1} />
      <text x={x} y={yText} textAnchor="middle" fontSize={16} fontWeight={600} fill={t.ink}>
        {burial ? `Surface hoar, buried ${fmtDay(burial)}` : "Surface hoar"}
      </text>
    </g>
  );
}

// One continuous faint line wherever two layers of one grain type lie on each other
const seams = [];
for (const id of layerIds) {
  let run = null;
  dates.forEach((s) => {
    const r = cell.get(`${id}|${s}`);
    const above = r && rows.some((d) => d[DATE] === s && d[LAYER] > id && d[BOTTOM] === r[TOP] && d[GRAIN] === r[GRAIN]);
    if (!above) { run = null; return; }
    if (!run || run.grain !== r[GRAIN]) seams.push((run = { key: `${id}-${s}`, grain: r[GRAIN], points: [] }));
    run.points.push([new Date(s).getTime(), r[TOP]]);
  });
}

function LayerSeams() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g fill="none" pointerEvents="none">
      {seams.map((q) => {
        const d = q.points.map(([x, y], i) => `${i ? "L" : "M"}${xScale(x)},${yScale(y)}H${xScale(x + step) - (i === q.points.length - 1 ? 1.4 : 0)}`).join("");
        return (
          <g key={q.key}>
            <path d={d} stroke={grainColor(q.grain)} strokeWidth={1.4} />
            <path d={d} stroke={t.pageBg} strokeOpacity={0.5} strokeWidth={0.8} />
          </g>
        );
      })}
    </g>
  );
}

const first = new Date(times[0]);
const last = new Date(xTimes[xTimes.length - 1]);
const axisMin = Date.UTC(first.getUTCFullYear(), first.getUTCMonth(), 1);
const axisMax = Date.UTC(last.getUTCFullYear(), last.getUTCMonth() + 1, 1);
const monthTicks = [];
for (let m = new Date(axisMin); m.getTime() <= axisMax; m = new Date(Date.UTC(m.getUTCFullYear(), m.getUTCMonth() + 1, 1))) {
  monthTicks.push(m);
}
const winter = `Winter ${first.getUTCFullYear()}/${String(last.getUTCFullYear()).slice(-2)}`;
const TITLE = `${STATION} · ${winter} · area-snowpack-layers · javascript · muix · anyplot.ai`;
const titleSize = Math.max(15, Math.round(22 * Math.min(1, 67 / TITLE.length)));
const TITLE_H = 52;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  return (
    <div style={{ width, height, display: "flex", flexDirection: "column", fontFamily: "Roboto, Helvetica, Arial, sans-serif" }}>
      <div style={{ height: TITLE_H, padding: "18px 0 0 0", boxSizing: "border-box", textAlign: "center", fontSize: titleSize, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </div>
      <LineChart
        width={width}
        height={height - TITLE_H - 48}
        skipAnimation
        margin={{ top: 16, right: 48, bottom: 8, left: 24 }}
        xAxis={[
          {
            scaleType: "utc",
            data: xTimes.map((v) => new Date(v)),
            min: new Date(axisMin),
            max: new Date(axisMax),
            tickInterval: monthTicks,
            valueFormatter: (v, ctx) =>
              ctx.location === "tick"
                ? v.toLocaleString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" })
                : v.toISOString().slice(0, 10),
            label: DATE,
            height: 70,
            labelStyle: { fontSize: 17, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            disableTicks: true,
          },
        ]}
        yAxis={[
          {
            min: 0,
            max: maxHeight * 1.2,
            label: "Height above ground (cm)",
            width: 80,
            labelStyle: { fontSize: 17, fill: t.ink },
            tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
            disableTicks: true,
          },
        ]}
        series={[
          ...layerSeries,
          {
            id: "snow-height",
            curve: "step",
            showMark: false,
            color: t.ink,
            label: "Snow height",
            data: heights,
            valueFormatter: (v) => (v ? `${v.toFixed(1)} cm` : null),
          },
        ]}
        grid={{ horizontal: true }}
        slotProps={{
          legend: { direction: "horizontal", position: { vertical: "bottom", horizontal: "center" }, sx: { fontSize: 16, color: t.ink } },
        }}
        sx={{
          '& .MuiLineChart-line[data-series^="layer-"]': { display: "none" },
          '& .MuiLineChart-line[data-series="snow-height"]': { strokeWidth: 2.6 },
          '& .MuiLineChart-area:not([data-highlighted])': { filter: "none" },
          "& .MuiChartsGrid-line": { stroke: t.grid },
          "& .MuiChartsAxis-line": { stroke: t.inkSoft },
        }}
      >
        <LayerSeams />
        <HoarLabel />
      </LineChart>
    </div>
  );
}
