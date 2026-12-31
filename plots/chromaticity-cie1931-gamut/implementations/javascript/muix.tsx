// anyplot.ai
// chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-31
//# anyplot-orientation: square
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;
const size = window.ANYPLOT_SIZE;

// Constants
const GAMUT = "gamut";
const WHITE_POINT = "white point";
const SAMPLE = "sample";
const LABEL_STEP_NM = 10; // wavelength labels sit on multiples of this step
const LABEL_MIN_GAP = 0.042; // share of the locus height below which a further label would crowd the last one
const FILL_CELLS = 210; // grid cells of the chromaticity fill across the locus height
const XYZ_TO_LINEAR_SRGB = [
  [3.2406, -1.5372, -0.4986],
  [-0.9689, 1.8758, 0.0415],
  [0.0557, -0.204, 1.057],
];
const srgbGamma = (c: number) => (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
const insidePolygon = (px: number, py: number, poly: { x: number; y: number }[]) => {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i, i += 1) {
    const { x: xi, y: yi } = poly[i];
    const { x: xj, y: yj } = poly[j];
    if (yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};
const polygonArea = (poly: { x: number; y: number }[]) =>
  Math.abs(poly.reduce((s, p, i) => s + p.x * poly[(i + 1) % poly.length].y - poly[(i + 1) % poly.length].x * p.y, 0)) / 2;

// Columns: set these to your data's column names
const LAYER = "Layer"; // role: layer
const NAME = "Name"; // role: name
const WAVELENGTH = "Wavelength (nm)"; // role: wavelength_nm
const CIE_X = "CIE x"; // role: x
const CIE_Y = "CIE y"; // role: y

// Data: replace this block with your own records, one object per row
// Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
// Colorimetry (1968), Table 2(a), a public-domain work of the US government
const locusTable = [
  [380, 0.1741, 0.005], [385, 0.174, 0.005], [390, 0.1738, 0.0049], [395, 0.1736, 0.0049],
  [400, 0.1733, 0.0048], [405, 0.173, 0.0048], [410, 0.1726, 0.0048], [415, 0.1721, 0.0048],
  [420, 0.1714, 0.0051], [425, 0.1703, 0.0058], [430, 0.1689, 0.0069], [435, 0.1669, 0.0086],
  [440, 0.1644, 0.0109], [445, 0.1611, 0.0138], [450, 0.1566, 0.0177], [455, 0.151, 0.0227],
  [460, 0.144, 0.0297], [465, 0.1355, 0.0399], [470, 0.1241, 0.0578], [475, 0.1096, 0.0868],
  [480, 0.0913, 0.1327], [485, 0.0687, 0.2007], [490, 0.0454, 0.295], [495, 0.0235, 0.4127],
  [500, 0.0082, 0.5384], [505, 0.0039, 0.6548], [510, 0.0139, 0.7502], [515, 0.0389, 0.812],
  [520, 0.0743, 0.8338], [525, 0.1142, 0.8262], [530, 0.1547, 0.8059], [535, 0.1929, 0.7816],
  [540, 0.2296, 0.7543], [545, 0.2658, 0.7243], [550, 0.3016, 0.6923], [555, 0.3373, 0.6589],
  [560, 0.3731, 0.6245], [565, 0.4087, 0.5896], [570, 0.4441, 0.5547], [575, 0.4788, 0.5202],
  [580, 0.5125, 0.4866], [585, 0.5448, 0.4544], [590, 0.5752, 0.4242], [595, 0.6029, 0.3965],
  [600, 0.627, 0.3725], [605, 0.6482, 0.3514], [610, 0.6658, 0.334], [615, 0.6801, 0.3197],
  [620, 0.6915, 0.3083], [625, 0.7006, 0.2993], [630, 0.7079, 0.292], [635, 0.714, 0.2859],
  [640, 0.719, 0.2809], [645, 0.723, 0.277], [650, 0.726, 0.274], [655, 0.7283, 0.2717],
  [660, 0.73, 0.27], [665, 0.7311, 0.2689], [670, 0.732, 0.268], [675, 0.7327, 0.2673],
  [680, 0.7334, 0.2666], [685, 0.734, 0.266], [690, 0.7344, 0.2656], [695, 0.7346, 0.2654],
  [700, 0.7347, 0.2653],
];
const data = [
  ...locusTable.map(([nm, x, y]) => ({
    [LAYER]: "locus", [NAME]: "Spectral locus", [WAVELENGTH]: nm, [CIE_X]: x, [CIE_Y]: y,
  })),
  { [LAYER]: "gamut", [NAME]: "sRGB", [WAVELENGTH]: null, [CIE_X]: 0.64, [CIE_Y]: 0.33 },
  { [LAYER]: "gamut", [NAME]: "sRGB", [WAVELENGTH]: null, [CIE_X]: 0.3, [CIE_Y]: 0.6 },
  { [LAYER]: "gamut", [NAME]: "sRGB", [WAVELENGTH]: null, [CIE_X]: 0.15, [CIE_Y]: 0.06 },
  { [LAYER]: "gamut", [NAME]: "Rec. 2020", [WAVELENGTH]: null, [CIE_X]: 0.708, [CIE_Y]: 0.292 },
  { [LAYER]: "gamut", [NAME]: "Rec. 2020", [WAVELENGTH]: null, [CIE_X]: 0.17, [CIE_Y]: 0.797 },
  { [LAYER]: "gamut", [NAME]: "Rec. 2020", [WAVELENGTH]: null, [CIE_X]: 0.131, [CIE_Y]: 0.046 },
  { [LAYER]: "white point", [NAME]: "D65", [WAVELENGTH]: null, [CIE_X]: 0.3127, [CIE_Y]: 0.329 },
  // Invented colorimeter readings of museum pigments and gallery lights, not measurements
  { [LAYER]: "sample", [NAME]: "Egyptian blue fragment", [WAVELENGTH]: null, [CIE_X]: 0.225, [CIE_Y]: 0.235 },
  { [LAYER]: "sample", [NAME]: "Red ochre sherd", [WAVELENGTH]: null, [CIE_X]: 0.49, [CIE_Y]: 0.355 },
  { [LAYER]: "sample", [NAME]: "Malachite pigment", [WAVELENGTH]: null, [CIE_X]: 0.265, [CIE_Y]: 0.445 },
  { [LAYER]: "sample", [NAME]: "Verdigris patina", [WAVELENGTH]: null, [CIE_X]: 0.25, [CIE_Y]: 0.3 },
  { [LAYER]: "sample", [NAME]: "Lead-tin yellow", [WAVELENGTH]: null, [CIE_X]: 0.452, [CIE_Y]: 0.47 },
  { [LAYER]: "sample", [NAME]: "Gallery LED 3000 K", [WAVELENGTH]: null, [CIE_X]: 0.437, [CIE_Y]: 0.404 },
];

// Plot: reads only data and the constants above
const pointOf = (d: (typeof data)[number]) => ({ x: Number(d[CIE_X]), y: Number(d[CIE_Y]) });
// the locus rows are the ones that carry a wavelength
const locusRows = data.filter((d) => d[WAVELENGTH] != null && d[CIE_X] != null && d[CIE_Y] != null);
const locus = locusRows.map(pointOf);
const xs = locus.map((p) => p.x);
const ys = locus.map((p) => p.y);
const [xLo, xHi, yLo, yHi] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
const locusArea = polygonArea(locus);
const gamutNames = [...new Set(data.filter((d) => d[LAYER] === GAMUT).map((d) => String(d[NAME])))];
const gamuts = gamutNames.map((name, i) => {
  const corners = data.filter((d) => d[LAYER] === GAMUT && d[NAME] === name).map(pointOf);
  return { name, color: t.palette[i], corners, share: (100 * polygonArea(corners)) / locusArea };
});
const whiteRows = data.filter((d) => d[LAYER] === WHITE_POINT);
const sampleRows = data.filter((d) => d[LAYER] === SAMPLE);

// Wavelength labels: multiples of the step, skipped where they would crowd the previous one
const labelled: { nm: number; x: number; y: number }[] = [];
for (const d of locusRows) {
  const nm = Number(d[WAVELENGTH]);
  const p = pointOf(d);
  const last = labelled[labelled.length - 1];
  if (nm % LABEL_STEP_NM === 0 && (!last || Math.hypot(p.x - last.x, p.y - last.y) >= LABEL_MIN_GAP * (yHi - yLo))) {
    labelled.push({ nm, ...p });
  }
}
const centroid = {
  x: locus.reduce((s, p) => s + p.x, 0) / locus.length,
  y: locus.reduce((s, p) => s + p.y, 0) / locus.length,
};

// Chromaticity fill: each grid point inside the locus as sRGB at a fixed luminance, normalized
const fill: { x: number; y: number; id: number }[] = [];
const fillColors: string[] = [];
const fillStep = (yHi - yLo) / FILL_CELLS;
for (let gx = xLo; gx <= xHi; gx += fillStep) {
  for (let gy = yLo; gy <= yHi; gy += fillStep) {
    if (!insidePolygon(gx, gy, locus)) continue;
    const xyz = [gx / gy, 1, (1 - gx - gy) / gy];
    const linear = XYZ_TO_LINEAR_SRGB.map((row) => Math.max(0, row[0] * xyz[0] + row[1] * xyz[1] + row[2] * xyz[2]));
    const peak = Math.max(...linear);
    const rgb = linear.map((c) => Math.round(255 * srgbGamma(c / peak)));
    fill.push({ x: gx, y: gy, id: fill.length });
    fillColors.push(`rgb(${rgb.join(",")})`);
  }
}

// Equal scale on both axes: the same chromaticity units per pixel horizontally and vertically
const HEADER_H = 96;
const PANEL_W = 270;
const MARGIN = { top: 20, right: 24, bottom: 16, left: 20 };
const X_AXIS_H = 60;
const Y_AXIS_W = 70;
const drawW = size.width - PANEL_W - MARGIN.left - MARGIN.right - Y_AXIS_W;
const drawH = size.height - HEADER_H - MARGIN.top - MARGIN.bottom - X_AXIS_H;
// a little room below zero keeps the wavelength labels at the 380 nm end and the 490-510 nm edge off the axes
const xMin = xLo - 0.095 * (xHi - xLo);
const yMin = yLo - 0.056 * (yHi - yLo);
const unitsPerPx = Math.max((xHi + 0.09 * (xHi - xLo) - xMin) / drawW, (yHi + 0.08 * (yHi - yLo) - yMin) / drawH);
const xMax = xMin + unitsPerPx * drawW;
const yMax = yMin + unitsPerPx * drawH;
// round 1-2-5 tick step from the span, ticks from zero (or the axis start) upwards
const tickStep = (() => {
  const raw = (yMax - yMin) / 12;
  const base = 10 ** Math.floor(Math.log10(raw));
  return [1, 2, 5, 10].map((m) => m * base).find((s) => s >= raw) ?? raw;
})();
const ticksOf = (lo: number, hi: number) => {
  const first = Math.max(0, Math.ceil(lo / tickStep - 1e-9)) * tickStep;
  return Array.from({ length: Math.floor((hi - first) / tickStep + 1e-9) + 1 }, (_, i) => first + i * tickStep);
};
const tickDigits = Math.max(0, -Math.floor(Math.log10(tickStep)));

const fmt = (v: number) => v.toFixed(3);
// the white point sits on near-white fill in both themes, so it is always a dark disc with a light ring
const WHITE_FILL = window.ANYPLOT_THEME === "dark" ? t.pageBg : t.ink;
const WHITE_RING = window.ANYPLOT_THEME === "dark" ? t.ink : t.pageBg;
// Closed outlines as line series in drawing order: halos, gamut triangles, then the locus with its line of purples
const lines = [
  ...gamuts.map((g) => ({ id: `${g.name} halo`, pts: g.corners, color: t.pageBg, width: 8, dash: "none" })),
  ...gamuts.map((g, i) => ({ id: g.name, pts: g.corners, color: g.color, width: 3.5, dash: i === 0 ? "none" : "10 6" })),
  { id: "spectral-locus", pts: locus, color: t.ink, width: 2.5, dash: "none" },
]
  .filter((l) => l.pts.length > 0)
  .map((l) => ({ ...l, pts: [...l.pts, l.pts[0]] }));

const series = [
  {
    type: "scatter" as const,
    id: "fill",
    label: "Chromaticity (approx. sRGB)",
    data: fill,
    markerSize: 3,
    color: t.inkSoft,
    colorGetter: ({ dataIndex }: { dataIndex: number }) => fillColors[dataIndex],
    valueFormatter: (v: { x: number; y: number }) => `x ${fmt(v.x)}, y ${fmt(v.y)}`,
  },
  ...lines.map((l) => ({
    type: "line" as const,
    id: l.id,
    xAxisId: l.id,
    data: l.pts.map((p) => p.y),
    color: l.color,
    curve: "linear" as const,
    showMark: false,
  })),
  {
    type: "scatter" as const,
    id: "white",
    label: WHITE_POINT,
    data: whiteRows.map((d, i) => ({ ...pointOf(d), id: i })),
    markerSize: 9,
    color: WHITE_FILL,
    valueFormatter: (v: { x: number; y: number }, ctx: { dataIndex: number }) =>
      `${whiteRows[ctx.dataIndex][NAME]}: x ${fmt(v.x)}, y ${fmt(v.y)}`,
  },
  {
    type: "scatter" as const,
    id: "samples",
    label: "Sample (invented)",
    data: sampleRows.map((d, i) => ({ ...pointOf(d), id: i })),
    markerSize: 7,
    color: t.palette[2],
    valueFormatter: (v: { x: number; y: number }, ctx: { dataIndex: number }) =>
      `${sampleRows[ctx.dataIndex][NAME]}: x ${fmt(v.x)}, y ${fmt(v.y)}`,
  },
];
const axisBase = { scaleType: "linear" as const, min: xMin, max: xMax };
const xAxes = [
  { ...axisBase, id: "cie-x", label: CIE_X, height: X_AXIS_H, tickInterval: ticksOf(xMin, xMax), valueFormatter: (v: number) => v.toFixed(tickDigits),
    labelStyle: { fontSize: 17, fill: t.ink, fontWeight: 500 }, tickLabelStyle: { fontSize: 14, fill: t.inkSoft } },
  ...lines.map((l) => ({ ...axisBase, id: l.id, data: l.pts.map((p) => p.x), position: "none" as const })),
];

const haloText = { stroke: t.pageBg, strokeWidth: 4, paintOrder: "stroke" as const, strokeLinejoin: "round" as const };

function LocusClip() {
  const xScale = useXScale("cie-x");
  const yScale = useYScale("cie-y");
  return (
    <defs>
      <clipPath id="locus-clip">
        <polygon points={locus.map((p) => `${xScale(p.x)},${yScale(p.y)}`).join(" ")} />
      </clipPath>
    </defs>
  );
}

function Overlay() {
  const xScale = useXScale("cie-x");
  const yScale = useYScale("cie-y");
  const cx = xScale(centroid.x) ?? 0;
  const cy = yScale(centroid.y) ?? 0;
  return (
    <g fontFamily="Inter, system-ui, sans-serif">
      {labelled.map((w) => {
        const px = xScale(w.x) ?? 0;
        const py = yScale(w.y) ?? 0;
        const len = Math.hypot(px - cx, py - cy) || 1;
        const ux = (px - cx) / len;
        const uy = (py - cy) / len;
        return (
          <g key={w.nm}>
            <title>{`${w.nm} nm: x ${fmt(w.x)}, y ${fmt(w.y)}`}</title>
            <line x1={px} y1={py} x2={px + ux * 9} y2={py + uy * 9} stroke={t.ink} strokeWidth={2} />
            <circle cx={px} cy={py} r={3.5} fill={t.ink} />
            <text
              x={px + ux * 24}
              y={py + uy * 24}
              fill={t.inkSoft}
              fontSize={14}
              textAnchor={ux > 0.35 ? "start" : ux < -0.35 ? "end" : "middle"}
              dominantBaseline="middle"
            >
              {w.nm}
            </text>
          </g>
        );
      })}
      {gamuts.map((g) => {
        // name sits below the top corner on the first row where the triangle is wider than the text,
        // centred between the two edges, so neither edge runs through the letters
        const px = g.corners.map((p) => ({ x: xScale(p.x) ?? 0, y: yScale(p.y) ?? 0 }));
        const top = px.reduce((a, b) => (b.y < a.y ? b : a));
        const [ea, eb] = px.filter((p) => p !== top);
        const edgeX = (e: { x: number; y: number }, y: number) => top.x + ((e.x - top.x) * (y - top.y)) / (e.y - top.y);
        const need = g.name.length * 16 * 0.62 + 36; // estimated text width plus clearance on both sides
        let baseline = top.y + 30;
        while (baseline < Math.min(ea.y, eb.y) && Math.abs(edgeX(ea, baseline - 13) - edgeX(eb, baseline - 13)) < need) baseline += 2;
        const midX = (edgeX(ea, baseline - 13) + edgeX(eb, baseline - 13)) / 2;
        return (
          <text key={g.name} x={midX} y={baseline} fill={t.ink} textAnchor="middle"
            fontSize={16} fontWeight={700} {...haloText}>
            {g.name}
          </text>
        );
      })}
      {/* marks on the warm side of the locus centre take their label on the left, towards the middle */}
      {[...whiteRows, ...sampleRows].map((d) => (
        <text key={String(d[NAME])} x={(xScale(Number(d[CIE_X])) ?? 0) + (Number(d[CIE_X]) > centroid.x ? -13 : 13)}
          y={yScale(Number(d[CIE_Y])) ?? 0} textAnchor={Number(d[CIE_X]) > centroid.x ? "end" : "start"}
          fill={t.ink} fontSize={d[LAYER] === WHITE_POINT ? 16 : 14} fontWeight={d[LAYER] === WHITE_POINT ? 700 : 500}
          dominantBaseline="middle" {...haloText}>
          {String(d[NAME])}
        </text>
      ))}
    </g>
  );
}

const TITLE = "chromaticity-cie1931-gamut · javascript · muix · anyplot.ai";
const legendRow = (key: string, glyph: JSX.Element, text: string, sub?: string) => (
  <div key={key} style={{ display: "flex", alignItems: "flex-start", gap: 10 }}>
    <div style={{ width: 30, flexShrink: 0, display: "flex", justifyContent: "center", paddingTop: 4 }}>{glyph}</div>
    <div>
      <div style={{ fontSize: 15, color: t.ink, fontWeight: 600 }}>{text}</div>
      {sub && <div style={{ fontSize: 13, color: t.inkSoft }}>{sub}</div>}
    </div>
  </div>
);

export default function Chart() {
  return (
    <div style={{ width: size.width, height: size.height, background: t.pageBg, fontFamily: "Inter, system-ui, sans-serif" }}>
      <div style={{ height: HEADER_H, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", gap: 8 }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>
          Display gamuts against every visible chromaticity, with museum pigments and gallery lights
        </div>
      </div>
      <div style={{ display: "flex" }}>
        <ChartsContainer
          width={size.width - PANEL_W}
          height={size.height - HEADER_H}
          series={series}
          xAxis={xAxes}
          yAxis={[
            { id: "cie-y", scaleType: "linear", min: yMin, max: yMax, label: CIE_Y, width: Y_AXIS_W,
              tickInterval: ticksOf(yMin, yMax), valueFormatter: (v: number) => v.toFixed(tickDigits),
              labelStyle: { fontSize: 17, fill: t.ink, fontWeight: 500 }, tickLabelStyle: { fontSize: 14, fill: t.inkSoft } },
          ]}
          margin={MARGIN}
          skipAnimation
          sx={{
            "& .MuiChartsAxis-line, & .MuiChartsAxis-tick": { stroke: t.inkSoft },
            "& .MuiChartsGrid-line": { stroke: t.grid },
            "& .MuiLineChart-line": { strokeLinejoin: "round", strokeLinecap: "round" },
            ...Object.fromEntries(
              lines.map((l) => [`& .MuiLineChart-line[data-series="${l.id}"]`, { strokeWidth: l.width, strokeDasharray: l.dash }]),
            ),
            '& [data-series="white"] .MuiScatterChart-marker': { stroke: WHITE_RING, strokeWidth: 3 },
            '& [data-series="samples"] .MuiScatterChart-marker': { stroke: t.pageBg, strokeWidth: 2.5 },
          }}
        >
          <ChartsGrid horizontal vertical />
          <LocusClip />
          <g clipPath="url(#locus-clip)">
            <ScatterPlot renderer="svg-batch" />
          </g>
          <LinePlot />
          <Overlay />
          <ChartsXAxis axisId="cie-x" />
          <ChartsYAxis axisId="cie-y" />
          <ChartsTooltip trigger="item" />
        </ChartsContainer>
        <div style={{ width: PANEL_W, paddingTop: 60, paddingRight: 24, display: "flex", flexDirection: "column", gap: 20 }}>
          {gamuts.map((g, i) =>
            legendRow(
              g.name,
              <svg width={30} height={12}>
                <line x1={2} y1={6} x2={28} y2={6} stroke={g.color} strokeWidth={3.5} strokeDasharray={i === 0 ? undefined : "7 4"} />
              </svg>,
              g.name,
              `covers ${g.share.toFixed(1)} % of the locus area`,
            ),
          )}
          {legendRow(
            "spectral-locus",
            <svg width={30} height={12}><line x1={2} y1={6} x2={28} y2={6} stroke={t.ink} strokeWidth={2.5} /></svg>,
            "Spectral locus (nm)",
            "closed by the line of purples",
          )}
          {legendRow(
            "white",
            <svg width={20} height={20}><circle cx={10} cy={10} r={8} fill={WHITE_FILL} stroke={WHITE_RING} strokeWidth={2} /></svg>,
            whiteRows.map((d) => String(d[NAME])).join(", ") + " white point",
          )}
          {legendRow(
            "samples",
            <svg width={18} height={18}><circle cx={9} cy={9} r={7} fill={t.palette[2]} stroke={t.pageBg} strokeWidth={2} /></svg>,
            "Samples (invented)",
            "illustrative readings, not measurements",
          )}
          <div style={{ fontSize: 13, color: t.inkSoft, lineHeight: 1.5, marginTop: 8 }}>
            Fill: each chromaticity as sRGB at equal luminance, clipped and approximate outside the sRGB triangle.
            <br />
            Locus: NBS Monograph 104 (1968), Table 2(a), CIE 1931 2° observer.
          </div>
        </div>
      </div>
    </div>
  );
}
