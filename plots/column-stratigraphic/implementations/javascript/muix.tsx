// anyplot.ai
// column-stratigraphic: Stratigraphic Column with Lithology Patterns
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

import { BarChart } from "@mui/x-charts/BarChart";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Constants
const TITLE = "column-stratigraphic · javascript · muix · anyplot.ai";
const FONT =
  '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif';
const PATTERN_TYPES = ["stipple", "dash", "brick", "rhomb", "silt", "clasts"] as const;
const LITHOLOGY_PATTERN_MAP: Record<string, (typeof PATTERN_TYPES)[number]> = {
  Sandstone: "stipple",
  Shale: "dash",
  Limestone: "brick",
  Dolomite: "rhomb",
  Siltstone: "silt",
  Conglomerate: "clasts",
};

const MARGIN = { top: 110, right: 840, bottom: 40, left: 300 };
const AXIS_WIDTH = 76;
const TICK_COUNT = 7;
const LEGEND_STEP = 46;
const WAVY_SAMPLES = 48;

// Columns: set these to your data's column names
const TOP = "Top depth (m)"; // role: top
const BOTTOM = "Bottom depth (m)"; // role: bottom
const LITHOLOGY = "Lithology"; // role: lithology
const FORMATION = "Formation"; // role: formation
const STAGE_AGE = "Stage age"; // role: age
const PERIOD = "Geological period"; // role: extra
const PERIOD_SPAN = "Period span"; // role: extra
const UNCONFORMITY = "Unconformity"; // role: extra

// Data: replace this block with your own records
const data = [
  {
    [TOP]: 0,
    [BOTTOM]: 180,
    [LITHOLOGY]: "Sandstone",
    [FORMATION]: "Wheelrut Fm",
    [STAGE_AGE]: "Maastrichtian",
    [PERIOD]: "Cretaceous",
    [PERIOD_SPAN]: "145–66 Ma",
    [UNCONFORMITY]: false,
  },
  {
    [TOP]: 180,
    [BOTTOM]: 380,
    [LITHOLOGY]: "Shale",
    [FORMATION]: "Otterback Shale",
    [STAGE_AGE]: "Campanian",
    [PERIOD]: "Cretaceous",
    [PERIOD_SPAN]: "145–66 Ma",
    [UNCONFORMITY]: false,
  },
  {
    [TOP]: 380,
    [BOTTOM]: 560,
    [LITHOLOGY]: "Sandstone",
    [FORMATION]: "Long Kettle Fm",
    [STAGE_AGE]: "Campanian",
    [PERIOD]: "Cretaceous",
    [PERIOD_SPAN]: "145–66 Ma",
    [UNCONFORMITY]: false,
  },
  {
    [TOP]: 560,
    [BOTTOM]: 700,
    [LITHOLOGY]: "Limestone",
    [FORMATION]: "Barrowdell Group",
    [STAGE_AGE]: "Mississippian",
    [PERIOD]: "Carboniferous",
    [PERIOD_SPAN]: "359–299 Ma",
    [UNCONFORMITY]: true,
  },
  {
    [TOP]: 700,
    [BOTTOM]: 850,
    [LITHOLOGY]: "Dolomite",
    [FORMATION]: "Stoneferry Fm",
    [STAGE_AGE]: "Famennian",
    [PERIOD]: "Devonian",
    [PERIOD_SPAN]: "419–359 Ma",
    [UNCONFORMITY]: false,
  },
  {
    [TOP]: 850,
    [BOTTOM]: 980,
    [LITHOLOGY]: "Shale",
    [FORMATION]: "Inkwell Fm",
    [STAGE_AGE]: "Frasnian",
    [PERIOD]: "Devonian",
    [PERIOD_SPAN]: "419–359 Ma",
    [UNCONFORMITY]: false,
  },
  {
    [TOP]: 980,
    [BOTTOM]: 1230,
    [LITHOLOGY]: "Limestone",
    [FORMATION]: "Lacework Reef",
    [STAGE_AGE]: "Frasnian",
    [PERIOD]: "Devonian",
    [PERIOD_SPAN]: "419–359 Ma",
    [UNCONFORMITY]: false,
  },
  {
    [TOP]: 1230,
    [BOTTOM]: 1400,
    [LITHOLOGY]: "Shale",
    [FORMATION]: "Marshlight Gp",
    [STAGE_AGE]: "Givetian",
    [PERIOD]: "Devonian",
    [PERIOD_SPAN]: "419–359 Ma",
    [UNCONFORMITY]: false,
  },
  {
    [TOP]: 1400,
    [BOTTOM]: 1500,
    [LITHOLOGY]: "Conglomerate",
    [FORMATION]: "Basal Clastics",
    [STAGE_AGE]: "Cambrian",
    [PERIOD]: "Cambrian",
    [PERIOD_SPAN]: "539–485 Ma",
    [UNCONFORMITY]: true,
  },
];

// Plot: reads only data and the constants above
const DEPTH_UNIT = TOP.match(/\(([^)]+)\)/)?.[1] ?? "";
const depthUnitSuffix = DEPTH_UNIT ? ` ${DEPTH_UNIT}` : "";
const DEPTH_AXIS_TITLE = TOP.replace(/^Top\s+/i, "").replace(/^d/, "D");

// Rows with a missing depth cannot be drawn as a block
const rows = data.filter((d) => d[TOP] != null && d[BOTTOM] != null);
const minDepth = Math.min(...rows.map((d) => Number(d[TOP])));
const maxDepth = Math.max(...rows.map((d) => Number(d[BOTTOM])));

const LITHO_NAMES = Array.from(new Set(rows.map((d) => String(d[LITHOLOGY]))));
const LITHO_COLORS = Object.fromEntries(
  LITHO_NAMES.map((name, idx) => [name, t.palette[idx % t.palette.length]]),
);
const LITHO_IDS = Object.fromEntries(
  LITHO_NAMES.map((name, idx) => [name, `lith-${idx}`]),
);

const usedPatterns = new Set<string>(
  LITHO_NAMES.map((name) => LITHOLOGY_PATTERN_MAP[name]).filter(Boolean),
);
const unusedPatterns = PATTERN_TYPES.filter((p) => !usedPatterns.has(p));
let unusedIdx = 0;
const LITHO_PATTERNS: Record<string, (typeof PATTERN_TYPES)[number]> = {};
for (const name of LITHO_NAMES) {
  const mapped = LITHOLOGY_PATTERN_MAP[name];
  if (mapped) {
    LITHO_PATTERNS[name] = mapped;
  } else {
    // Past the last free pattern, patterns are reused instead of failing
    const pool = unusedPatterns.length ? unusedPatterns : PATTERN_TYPES;
    LITHO_PATTERNS[name] = pool[unusedIdx++ % pool.length];
  }
}

const LAYERS = rows.map((d, i) => {
  const top = Number(d[TOP]);
  const bottom = Number(d[BOTTOM]);
  const litho = String(d[LITHOLOGY]);
  return {
    id: `layer-${i}`,
    top,
    bottom,
    thickness: bottom - top,
    litho,
    patternId: LITHO_IDS[litho],
    formation: String(d[FORMATION]),
    age: String(d[STAGE_AGE]),
    period: String(d[PERIOD]),
    periodSpan: String(d[PERIOD_SPAN]),
    unconf: Boolean(d[UNCONFORMITY]),
  };
});

const PERIODS: { name: string; age: string; top: number; bottom: number }[] = [];
for (const layer of LAYERS) {
  const prev = PERIODS[PERIODS.length - 1];
  if (prev && prev.name === layer.period) {
    prev.bottom = layer.bottom;
  } else {
    PERIODS.push({
      name: layer.period,
      age: layer.periodSpan,
      top: layer.top,
      bottom: layer.bottom,
    });
  }
}

const SUBTITLE = `${LAYERS.length} stratigraphic units (${minDepth}–${maxDepth}${depthUnitSuffix}) · ${LITHO_NAMES.length} lithology types across ${PERIODS.length} periods`;
const WAVY_STEPS = Array.from({ length: WAVY_SAMPLES + 1 }, (_, i) => i / WAVY_SAMPLES);

// Each layer series is filled with its lithology's pattern instead of a flat color
const patternFills: Record<string, { fill: string; stroke: string; strokeWidth: number }> = {};
for (const L of LAYERS) {
  patternFills[`& [data-series="${L.id}"] .MuiBarChart-element`] = {
    fill: `url(#${L.patternId})`,
    stroke: t.ink,
    strokeWidth: 1.5,
  };
}

const PATTERN_DEFS = (
  <defs>
      {LITHO_NAMES.map((name) => {
        const color = LITHO_COLORS[name];
        const pid = LITHO_IDS[name];
        const patType = LITHO_PATTERNS[name];
        if (patType === "stipple") {
          return (
            <pattern key={pid} id={pid} patternUnits="userSpaceOnUse" width={24} height={24}>
              <rect width={24} height={24} fill={color} fillOpacity={0.26} />
              {[
                [5, 5],
                [17, 9],
                [9, 17],
                [20, 20],
                [13, 13],
              ].map(([x, y], i) => (
                <circle key={i} cx={x} cy={y} r={2.1} fill={color} />
              ))}
            </pattern>
          );
        }
        if (patType === "dash") {
          return (
            <pattern key={pid} id={pid} patternUnits="userSpaceOnUse" width={24} height={16}>
              <rect width={24} height={16} fill={color} fillOpacity={0.26} />
              {[4, 9, 14].map((y, i) => (
                <line key={i} x1={0} y1={y} x2={24} y2={y} stroke={color} strokeWidth={1.7} />
              ))}
            </pattern>
          );
        }
        if (patType === "brick") {
          return (
            <pattern key={pid} id={pid} patternUnits="userSpaceOnUse" width={28} height={18}>
              <rect width={28} height={18} fill={color} fillOpacity={0.26} />
              <g stroke={color} strokeWidth={1.7}>
                <line x1={0} y1={0} x2={28} y2={0} />
                <line x1={0} y1={9} x2={28} y2={9} />
                <line x1={0} y1={18} x2={28} y2={18} />
                <line x1={14} y1={0} x2={14} y2={9} />
                <line x1={0} y1={9} x2={0} y2={18} />
                <line x1={28} y1={9} x2={28} y2={18} />
              </g>
            </pattern>
          );
        }
        if (patType === "rhomb") {
          return (
            <pattern key={pid} id={pid} patternUnits="userSpaceOnUse" width={20} height={20}>
              <rect width={20} height={20} fill={color} fillOpacity={0.26} />
              <g stroke={color} strokeWidth={1.6}>
                <line x1={0} y1={0} x2={20} y2={20} />
                <line x1={0} y1={20} x2={20} y2={0} />
                <line x1={-10} y1={10} x2={10} y2={-10} />
                <line x1={10} y1={30} x2={30} y2={10} />
              </g>
            </pattern>
          );
        }
        if (patType === "silt") {
          return (
            <pattern key={pid} id={pid} patternUnits="userSpaceOnUse" width={26} height={26}>
              <rect width={26} height={26} fill={color} fillOpacity={0.26} />
              <g stroke={color} strokeWidth={1.8} strokeLinecap="round">
                <line x1={3} y1={6} x2={10} y2={6} />
                <line x1={15} y1={12} x2={22} y2={12} />
                <line x1={6} y1={19} x2={13} y2={19} />
                <line x1={18} y1={23} x2={25} y2={23} />
              </g>
            </pattern>
          );
        }
        return (
          <pattern key={pid} id={pid} patternUnits="userSpaceOnUse" width={32} height={32}>
            <rect width={32} height={32} fill={color} fillOpacity={0.26} />
            <g fill="none" stroke={color} strokeWidth={1.8}>
              <circle cx={9} cy={9} r={5.5} />
              <circle cx={24} cy={13} r={6.5} />
              <circle cx={15} cy={25} r={5} />
              <circle cx={30} cy={29} r={4} />
            </g>
          </pattern>
        );
      })}
  </defs>
);

// Annotations around the bars MUI X draws: period brackets, formation labels,
// wavy unconformities, legend and title. Positions come from the chart's own scales.
function Annotations() {
  const area = useDrawingArea();
  const xs = useXScale() as any;
  const ys = useYScale() as any;

  const xL = xs("Column");
  const xR = xL + xs.bandwidth();
  const colW = xR - xL;
  const bx = area.left - AXIS_WIDTH - 34;
  const xText = xR + 56;
  const legX = xR + 330;
  const swW = 86;
  const swH = 34;
  const legTop = ys(minDepth) + 20;

  const wavy = (x0: number, w: number, y: number, amp: number, cycles: number) =>
    WAVY_STEPS.map((frac, k) => {
      const px = x0 + w * frac;
      const py = y + amp * Math.sin(frac * cycles * 2 * Math.PI);
      return `${k === 0 ? "M" : "L"}${px.toFixed(1)} ${py.toFixed(1)}`;
    }).join(" ");

  const contactY = (i: number) => legTop + (LITHO_NAMES.length + 1.3 + i) * LEGEND_STEP;

  return (
    <g fontFamily={FONT}>
      {PATTERN_DEFS}

      {/* Unconformities as wavy contacts */}
      {LAYERS.map((L, i) =>
        L.unconf && L.top !== minDepth ? (
          <path
            key={`u-${i}`}
            d={wavy(xL, colW, ys(L.top), 4.5, 5)}
            fill="none"
            stroke={t.ink}
            strokeWidth={3}
            strokeLinecap="round"
          />
        ) : null,
      )}

      {/* Geological periods */}
      {PERIODS.map((p, i) => {
        const yTop = ys(p.top);
        const yBot = ys(p.bottom);
        const yMid = (yTop + yBot) / 2;
        return (
          <g key={`p-${i}`}>
            <line x1={bx} y1={yTop + 1} x2={bx} y2={yBot - 1} stroke={t.inkSoft} strokeWidth={1.8} />
            <line x1={bx} y1={yTop + 1} x2={bx - 10} y2={yTop + 1} stroke={t.inkSoft} strokeWidth={1.8} />
            <line x1={bx} y1={yBot - 1} x2={bx - 10} y2={yBot - 1} stroke={t.inkSoft} strokeWidth={1.8} />
            <text x={bx - 16} y={yMid - 10} textAnchor="end" dominantBaseline="middle" fontSize={16} fontWeight={600} fill={t.ink}>
              {p.name}
            </text>
            <text x={bx - 16} y={yMid + 11} textAnchor="end" dominantBaseline="middle" fontSize={14} fill={t.inkSoft}>
              {p.age}
            </text>
          </g>
        );
      })}

      {/* Formation labels */}
      {LAYERS.map((L, i) => {
        const yMid = (ys(L.top) + ys(L.bottom)) / 2;
        return (
          <g key={`fm-${i}`}>
            <line x1={xR} y1={yMid} x2={xText - 8} y2={yMid} stroke={t.inkSoft} strokeOpacity={0.6} strokeWidth={1.5} />
            <text x={xText} y={yMid - 10} dominantBaseline="middle" fontSize={16} fontWeight={600} fill={t.ink}>
              {L.formation}
            </text>
            <text x={xText} y={yMid + 11} dominantBaseline="middle" fontSize={14} fill={t.inkSoft}>
              {`${L.age} · ${L.thickness}${depthUnitSuffix}`}
            </text>
          </g>
        );
      })}

      {/* Legend */}
      <text x={legX} y={legTop - 34} fontSize={18} fontWeight={700} fill={t.ink}>
        {LITHOLOGY}
      </text>
      {LITHO_NAMES.map((name, i) => {
        const y = legTop + i * LEGEND_STEP;
        return (
          <g key={`leg-${name}`}>
            <rect x={legX} y={y - swH / 2} width={swW} height={swH} fill={`url(#${LITHO_IDS[name]})`} stroke={t.ink} strokeWidth={1.2} />
            <text x={legX + swW + 14} y={y} dominantBaseline="middle" fontSize={15} fill={t.inkSoft}>
              {name}
            </text>
          </g>
        );
      })}
      <text x={legX} y={contactY(-0.7)} fontSize={16} fontWeight={700} fill={t.ink}>
        Contacts
      </text>
      <line x1={legX} y1={contactY(0)} x2={legX + swW} y2={contactY(0)} stroke={t.ink} strokeWidth={2} />
      <text x={legX + swW + 14} y={contactY(0)} dominantBaseline="middle" fontSize={15} fill={t.inkSoft}>
        Conformable
      </text>
      <path d={wavy(legX, swW, contactY(1), 3.5, 2.5)} fill="none" stroke={t.ink} strokeWidth={2.4} />
      <text x={legX + swW + 14} y={contactY(1)} dominantBaseline="middle" fontSize={15} fill={t.inkSoft}>
        Unconformity (hiatus)
      </text>

      {/* Title block */}
      <text x={24} y={46} fontSize={22} fontWeight={600} fill={t.ink}>
        {TITLE}
      </text>
      <text x={24} y={76} fontSize={15} fill={t.inkSoft}>
        {SUBTITLE}
      </text>
    </g>
  );
}

export default function Chart() {
  return (
    <BarChart
      width={SIZE.width}
      height={SIZE.height}
      margin={MARGIN}
      colors={t.palette}
      skipAnimation
      hideLegend
      xAxis={[
        {
          scaleType: "band",
          data: ["Column"],
          position: "none",
          categoryGapRatio: 0,
        },
      ]}
      yAxis={[
        {
          scaleType: "linear",
          min: minDepth,
          max: maxDepth,
          reverse: true,
          position: "left",
          width: AXIS_WIDTH,
          label: DEPTH_AXIS_TITLE,
          tickNumber: TICK_COUNT,
          tickLabelStyle: { fontSize: 14 },
          labelStyle: { fontSize: 15, fontWeight: 600 },
        },
      ]}
      series={LAYERS.map((L) => ({
        id: L.id,
        label: L.formation,
        data: [L.thickness],
        stack: "column",
        color: LITHO_COLORS[L.litho],
        valueFormatter: () =>
          `${L.litho}, ${L.age}, ${L.top}–${L.bottom}${depthUnitSuffix}, thickness ${L.thickness}${depthUnitSuffix}`,
      }))}
      slotProps={{ tooltip: { trigger: "item" } }}
      sx={patternFills}
    >
      <Annotations />
    </BarChart>
  );
}
