// anyplot.ai
// map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
// Library: muix 9.17.0 | JavaScript 22.23.4
// Quality: pending | Updated: 2026-11-08
//# anyplot-orientation: square
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";
import { getLuminance } from "@mui/material/styles";
import { useXScale, useYScale, useZColorScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TILE_GAP_SHARE = 0.08; // share of the tile pitch left open between neighbouring tiles
const INK_SWITCH = 0.19; // relative luminance where #1A1A17 and #FAF8F1 reach equal contrast on a tile
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#FAF8F1";

// Columns: set these to your data's column names
const STATE = "State"; // role: region
const SUN = "Sunshine duration (h/yr)"; // role: value
const ROW = "Grid row"; // role: row
const COL = "Grid column"; // role: col

// Data: replace this block with your own records, one object per row
// Approximate annual sunshine hours by German state on a compass tile grid (row 0 = north, col 0 = west).
const data = [
  ["SH", 0, 2, 1800], ["MV", 0, 4, 1880],
  ["HB", 1, 1, 1620], ["HH", 1, 2, 1650], ["BE", 1, 5, 1930],
  ["NI", 2, 2, 1640], ["ST", 2, 4, 1770], ["BB", 2, 5, 1920],
  ["NW", 3, 1, 1560], ["HE", 3, 2, 1640], ["TH", 3, 3, 1700], ["SN", 3, 4, 1810],
  ["SL", 4, 0, 1700], ["RP", 4, 1, 1680], ["BW", 4, 2, 1870], ["BY", 4, 3, 1860],
].map(([state, row, col, sun]) => ({ [STATE]: state, [ROW]: row, [COL]: col, [SUN]: sun }));

// Plot: reads only data and the constants above
const tiles = data.filter((d) => d[ROW] != null && d[COL] != null);
const nCols = Math.max(...tiles.map((d) => d[COL])) + 1;
const nRows = Math.max(...tiles.map((d) => d[ROW])) + 1;
const values = tiles.map((d) => d[SUN]).filter((v) => v != null);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);
const lowest = tiles.find((d) => d[SUN] === minValue);
const highest = tiles.find((d) => d[SUN] === maxValue);

// Continuous ramp: Imprint fields stops as [position, hex], interpolated by the value's share of min..max
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const TITLE = "map-tilegrid · javascript · muix · anyplot.ai";
const SUBTITLE = `${tiles.length} German states, one equal tile each · ${SUN} from ${minValue} (${lowest[STATE]}) to ${maxValue} (${highest[STATE]})`;
const HEADER_H = 80;
const LEGEND_W = 190;
const PAD = 24;

function Tiles() {
  const xScale = useXScale();
  const yScale = useYScale();
  const colorScale = useZColorScale();
  const pitch = xScale(1) - xScale(0);
  const gap = pitch * TILE_GAP_SHARE;
  const size = pitch - gap;
  return (
    <g>
      {tiles.map((d) => {
        const x = xScale(d[COL]) + gap / 2;
        const y = yScale(d[ROW]) + gap / 2;
        const fill = d[SUN] == null ? t.elevatedBg : colorScale(d[SUN]);
        // Fixed ink by the tile's relative luminance, so the label stays legible in both themes
        const ink = d[SUN] == null ? t.inkSoft : getLuminance(fill) > INK_SWITCH ? DARK_INK : LIGHT_INK;
        return (
          <g key={d[STATE]}>
            <title>{`${d[STATE]}: ${d[SUN] == null ? "no data" : `${d[SUN]} h/yr`}`}</title>
            <rect x={x} y={y} width={size} height={size} rx={size * 0.1} fill={fill} />
            <text
              x={x + size / 2}
              y={y + size * 0.42}
              textAnchor="middle"
              dominantBaseline="central"
              fontSize={Math.max(14, size * 0.3)}
              fontWeight={700}
              fill={ink}
            >
              {d[STATE]}
            </text>
            <text x={x + size / 2} y={y + size * 0.75} textAnchor="middle" dominantBaseline="central" fontSize={18} fill={ink}>
              {d[SUN] == null ? "–" : d[SUN]}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const bodyH = height - HEADER_H;
  // One pitch on both axes keeps every tile square; the grid sits centred left of the colour bar
  const pitch = Math.floor(Math.min((width - LEGEND_W - 3 * PAD) / nCols, (bodyH - 2 * PAD) / nRows));
  const gridW = pitch * nCols;
  const gridH = pitch * nRows;
  const left = Math.round((width - LEGEND_W - PAD - gridW) / 2);
  const top = Math.round((bodyH - gridH) / 2);
  const margin = { top, left, right: width - left - gridW, bottom: bodyH - top - gridH };

  return (
    <div style={{ width, height, display: "flex", flexDirection: "column" }}>
      <div style={{ height: HEADER_H, padding: `16px 40px 0 ${left}px`, boxSizing: "border-box" }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink, lineHeight: 1.25 }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft, marginTop: 6 }}>{SUBTITLE}</div>
      </div>
      <div style={{ position: "relative", width, height: bodyH }}>
        <ChartsDataProvider
          width={width}
          height={bodyH}
          margin={margin}
          series={[]}
          skipAnimation
          xAxis={[{ id: "col", scaleType: "linear", min: 0, max: nCols, position: "none" }]}
          yAxis={[{ id: "row", scaleType: "linear", min: 0, max: nRows, reverse: true, position: "none" }]}
          zAxis={[
            {
              id: "sun",
              colorMap: { type: "continuous", min: minValue, max: maxValue, color: (v: number) => rampAt(t.seqFields, v) },
            },
          ]}
        >
          <ChartsSurface>
            <Tiles />
          </ChartsSurface>
          <div
            style={{
              position: "absolute",
              left: left + gridW + 2 * PAD,
              top: top + gridH * 0.15,
              width: LEGEND_W,
              height: gridH * 0.7,
              display: "flex",
              flexDirection: "column",
            }}
          >
            <div style={{ fontSize: 16, fontWeight: 500, color: t.ink, marginBottom: 12 }}>{SUN}</div>
            <ContinuousColorLegend
              axisDirection="z"
              axisId="sun"
              direction="vertical"
              thickness={20}
              minLabel={`${minValue}`}
              maxLabel={`${maxValue}`}
              sx={{ flex: 1, color: t.inkSoft, "& *": { fontSize: 15 } }}
            />
          </div>
        </ChartsDataProvider>
      </div>
    </div>
  );
}
