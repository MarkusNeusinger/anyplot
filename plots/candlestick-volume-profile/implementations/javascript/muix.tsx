// anyplot.ai
// candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
// Library: MUI X Charts | React | Node
// License: @mui/x-charts — MIT (community). Pro/Premium are out of scope.
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: landscape
import { BarPlot } from "@mui/x-charts/BarChart";
import { ChartsClipPath } from "@mui/x-charts/ChartsClipPath";
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";

const t = window.ANYPLOT_TOKENS;
const UP_COLOR = t.palette[0]; // Imprint green: up days (finance semantic)
const DOWN_COLOR = t.palette[4]; // Imprint matte red: down days (finance semantic)
const PROFILE_COLOR = t.palette[2]; // Imprint blue: the volume profile, neither candle color

// Constants
const BIN_COUNT = 30; // equal-height price bins from the lowest low to the highest high
const VALUE_AREA_SHARE = 0.7; // the value area holds about 70 % of the volume
const PRICE_UNIT = "USD"; // unit of the price columns, for the axis title and the POC label
const WICK_SHARE = 0.16; // wick width as a share of the candle body width
const X_TICK_COUNT = 9; // about this many labelled date ticks
const FONT = "Inter, system-ui, sans-serif";
const AXIS_FONT = { tickLabelStyle: { fontSize: 14, fill: t.inkSoft }, labelStyle: { fontSize: 16, fill: t.ink, fontWeight: 500 } };

// Columns: set these to your data's column names
const DATE = "Trading day"; // role: date
const OPEN = "Open (USD)"; // role: open
const HIGH = "High (USD)"; // role: high
const LOW = "Low (USD)"; // role: low
const CLOSE = "Close (USD)"; // role: close
const VOLUME = "Volume (shares)"; // role: volume

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Invented lab-instrument maker: a climb, a long sideways range, a sharp
  // breakout on a contract award, then a calmer range at the new level
  let seed = 20240304;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  const rows = [];
  const day = new Date(Date.UTC(2024, 2, 4));
  let price = 41.2;
  for (let i = 0; i < 84; i += 1) {
    while (day.getUTCDay() === 0 || day.getUTCDay() === 6) day.setUTCDate(day.getUTCDate() + 1);
    let drift = 0;
    let swing = 0.9;
    let baseVolume = 1.3e6;
    if (i < 18) drift = 0.32;
    else if (i < 52) {
      drift = (47.6 - price) * 0.22;
      baseVolume = 1.9e6;
    } else if (i < 56) {
      drift = 2.1;
      swing = 1.8;
      baseVolume = 3.4e6;
    } else {
      drift = (55.4 - price) * 0.18;
      baseVolume = 1.5e6;
    }
    const open = price + (rand() - 0.5) * 0.4;
    const close = open + drift + (rand() - 0.5) * 2 * swing;
    const high = Math.max(open, close) + rand() * swing * 0.8;
    const low = Math.min(open, close) - rand() * swing * 0.8;
    rows.push({
      [DATE]: day.toISOString().slice(0, 10),
      [OPEN]: Math.round(open * 100) / 100,
      [HIGH]: Math.round(high * 100) / 100,
      [LOW]: Math.round(low * 100) / 100,
      [CLOSE]: Math.round(close * 100) / 100,
      [VOLUME]: Math.round(baseVolume * (0.7 + rand() * 0.6) + Math.abs(close - open) * 2.5e5),
    });
    price = close;
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const days = data
  .filter((d) => d[DATE] != null)
  .sort((a, b) => new Date(a[DATE]).getTime() - new Date(b[DATE]).getTime());
const isCandle = (d) => [OPEN, HIGH, LOW, CLOSE].every((c) => d[c] != null);
const isUp = (d) => isCandle(d) && d[CLOSE] >= d[OPEN];
const isDown = (d) => isCandle(d) && d[CLOSE] < d[OPEN];
const ifUp = (d, v) => (isUp(d) ? v : null);
const ifDown = (d, v) => (isDown(d) ? v : null);

// Price bins: equal height from the lowest low to the highest high
const traded = days.filter((d) => d[LOW] != null && d[HIGH] != null);
const lowest = Math.min(...traded.map((d) => d[LOW]));
const highest = Math.max(...traded.map((d) => d[HIGH]));
const binHeight = (highest - lowest) / BIN_COUNT || 1;
const binOf = (p) => Math.min(BIN_COUNT - 1, Math.floor((p - lowest) / binHeight + 1e-9));
const binVolume = Array.from({ length: BIN_COUNT }, () => 0);
traded
  .filter((d) => d[VOLUME] != null)
  .forEach((d) => {
    // A day's volume is spread evenly from its low to its high, split over the bins by overlap
    if (d[HIGH] === d[LOW]) {
      binVolume[binOf(d[LOW])] += d[VOLUME];
      return;
    }
    for (let k = binOf(d[LOW]); k <= binOf(d[HIGH]); k += 1) {
      const overlap = Math.min(d[HIGH], lowest + (k + 1) * binHeight) - Math.max(d[LOW], lowest + k * binHeight);
      if (overlap > 0) binVolume[k] += (d[VOLUME] * overlap) / (d[HIGH] - d[LOW]);
    }
  });
const totalVolume = binVolume.reduce((s, v) => s + v, 0);
const binMid = (k) => lowest + (k + 0.5) * binHeight;

// Point of control: the largest bin; a tie goes to the bin nearer the range's middle, then the lower one
const maxVolume = Math.max(...binVolume);
const rangeMid = (lowest + highest) / 2;
let poc = binVolume.indexOf(maxVolume);
binVolume.forEach((v, k) => {
  if (v === maxVolume && Math.abs(binMid(k) - rangeMid) < Math.abs(binMid(poc) - rangeMid)) poc = k;
});

// Value area: grow from the POC by the larger neighbour until about 70 % of the volume is inside
let vaLow = poc;
let vaHigh = poc;
let inside = binVolume[poc];
while (inside < VALUE_AREA_SHARE * totalVolume && (vaLow > 0 || vaHigh < BIN_COUNT - 1)) {
  const above = vaHigh < BIN_COUNT - 1 ? binVolume[vaHigh + 1] : -1;
  const below = vaLow > 0 ? binVolume[vaLow - 1] : -1;
  const takeAbove = above > below || (above === below && vaHigh + 1 - poc <= poc - (vaLow - 1));
  if (takeAbove) inside += binVolume[++vaHigh];
  else inside += binVolume[--vaLow];
}
const vaShare = (100 * inside) / totalVolume;
const pocPrice = binMid(poc);

// Shared price axis: one empty bin slot of headroom above and below the bins
const priceMin = lowest - binHeight;
const priceMax = highest + binHeight;
const slots = Array.from({ length: BIN_COUNT + 2 }, (_, i) => i - 1); // bin index per slot, -1 and BIN_COUNT are headroom
const slotVolume = (k, keep) => (k >= 0 && k < BIN_COUNT && binVolume[k] > 0 && keep(k) ? binVolume[k] : null);
const inValueArea = (k) => k >= vaLow && k <= vaHigh;

const formatDay = (v) =>
  new Date(v).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
const formatVolume = (v) => (v == null ? "" : `${(v / 1e6).toFixed(1)}M`);
const formatPrice = (v) => v.toFixed(2);
const tickStep = Math.max(1, Math.ceil(days.length / X_TICK_COUNT));
const firstDay = days[0][DATE];
const lastDay = days[days.length - 1][DATE];
const TITLE = "candlestick-volume-profile · javascript · muix · anyplot.ai";
const SUBTITLE = `Daily candles of an invented lab-instrument share, ${formatDay(firstDay)} – ${formatDay(lastDay)} ${lastDay.slice(0, 4)}, with the volume traded at each price in ${BIN_COUNT} bins`;

const TITLE_H = 74;
const LEGEND_H = 46;
const X_AXIS_H = 64;
const MARGIN_TOP = 14;
const SURFACE_SX = {
  "& .MuiChartsAxis-line": { stroke: t.inkSoft },
  "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
  "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
  // Wicks share the body's band, drawn as a thin centered bar
  '& [data-series^="wick"] .MuiBarChart-element': {
    transformBox: "fill-box",
    transformOrigin: "center",
    transform: `scaleX(${WICK_SHARE})`,
  },
};
const LEGEND_SX = { fontSize: 15, color: t.ink, justifyContent: "center" };

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const chartH = height - TITLE_H - LEGEND_H;
  const candleW = Math.round(width * 0.66);
  const profileW = width - candleW;
  const dayKeys = days.map((d) => d[DATE]);
  const priceAxis = { min: priceMin, max: priceMax, tickNumber: 8, valueFormatter: (v) => v.toFixed(0) };
  const candlePart = (id, value, color, extra = {}) => ({
    type: "bar",
    id,
    stack: "candle",
    color,
    data: days.map(value),
    ...extra,
  });

  return (
    <div style={{ width, height, background: t.pageBg, fontFamily: FONT, display: "flex", flexDirection: "column" }}>
      <div style={{ height: TITLE_H, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6 }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{SUBTITLE}</div>
      </div>
      <div style={{ display: "flex", alignItems: "flex-start" }}>
        {/* Candles: one stack per day, from an invisible base at the low through wick, body and wick */}
        <ChartsDataProvider
          width={candleW}
          height={chartH}
          skipAnimation
          margin={{ top: MARGIN_TOP, right: 14, bottom: 0, left: 16 }}
          series={[
            candlePart("base", (d) => (isCandle(d) ? d[LOW] : null), "transparent"),
            candlePart("wickLowUp", (d) => ifUp(d, d[OPEN] - d[LOW]), UP_COLOR),
            candlePart("wickLowDown", (d) => ifDown(d, d[CLOSE] - d[LOW]), DOWN_COLOR),
            candlePart("bodyUp", (d) => ifUp(d, d[CLOSE] - d[OPEN]), UP_COLOR, {
              label: "Up day (close ≥ open)",
              minBarSize: 2,
            }),
            candlePart("bodyDown", (d) => ifDown(d, d[OPEN] - d[CLOSE]), DOWN_COLOR, {
              label: "Down day (close < open)",
              minBarSize: 2,
            }),
            candlePart("wickHighUp", (d) => ifUp(d, d[HIGH] - d[CLOSE]), UP_COLOR),
            candlePart("wickHighDown", (d) => ifDown(d, d[HIGH] - d[OPEN]), DOWN_COLOR),
          ]}
          xAxis={[
            {
              id: "day",
              scaleType: "band",
              data: dayKeys,
              categoryGapRatio: 0.3,
              height: X_AXIS_H,
              label: DATE,
              valueFormatter: formatDay,
              tickInterval: (_v, i) => i % tickStep === 0,
              ...AXIS_FONT,
            },
          ]}
          yAxis={[{ id: "price", position: "left", width: 76, label: `Price (${PRICE_UNIT})`, ...priceAxis, ...AXIS_FONT }]}
        >
          <ChartsWrapper legendPosition={{ vertical: "bottom", horizontal: "center" }} legendDirection="horizontal">
            <ChartsLegend sx={LEGEND_SX} />
            <ChartsSurface sx={SURFACE_SX}>
              <ChartsClipPath id="candle-clip" />
              <ChartsGrid horizontal />
              <ChartsReferenceLine
                y={pocPrice}
                axisId="price"
                lineStyle={{ stroke: t.ink, strokeWidth: 1.5, strokeDasharray: "6 5", opacity: 0.8 }}
              />
              <g clipPath="url(#candle-clip)">
                <BarPlot />
              </g>
              <ChartsXAxis axisId="day" />
              <ChartsYAxis axisId="price" />
            </ChartsSurface>
          </ChartsWrapper>
        </ChartsDataProvider>

        {/* Volume profile: one horizontal bar per price bin on the same price range */}
        <ChartsDataProvider
          width={profileW}
          height={chartH}
          skipAnimation
          margin={{ top: MARGIN_TOP, right: 12, bottom: 0, left: 0 }}
          series={[
            {
              type: "bar",
              id: "poc",
              layout: "horizontal",
              stack: "profile",
              yAxisId: "bins",
              xAxisId: "volume",
              color: PROFILE_COLOR,
              label: "Point of control",
              data: slots.map((k) => slotVolume(k, (b) => b === poc)),
              valueFormatter: formatVolume,
            },
            {
              type: "bar",
              id: "valueArea",
              layout: "horizontal",
              stack: "profile",
              yAxisId: "bins",
              xAxisId: "volume",
              color: `${PROFILE_COLOR}B3`,
              label: `Value area (${vaShare.toFixed(1)} % of volume)`,
              data: slots.map((k) => slotVolume(k, (b) => b !== poc && inValueArea(b))),
              valueFormatter: formatVolume,
            },
            {
              type: "bar",
              id: "outside",
              layout: "horizontal",
              stack: "profile",
              yAxisId: "bins",
              xAxisId: "volume",
              color: `${PROFILE_COLOR}${window.ANYPLOT_THEME === "dark" ? "5C" : "40"}`,
              label: "Outside value area",
              data: slots.map((k) => slotVolume(k, (b) => !inValueArea(b))),
              valueFormatter: formatVolume,
            },
          ]}
          xAxis={[
            {
              id: "volume",
              min: 0,
              max: maxVolume * 1.08,
              tickNumber: 4,
              height: X_AXIS_H,
              label: "Volume at price (shares)",
              valueFormatter: formatVolume,
              ...AXIS_FONT,
            },
          ]}
          yAxis={[
            {
              id: "priceRight",
              position: "right",
              width: 150,
              ...priceAxis,
              tickInterval: [pocPrice],
              valueFormatter: (v) => `POC ${formatPrice(v)} ${PRICE_UNIT}`,
              tickLabelStyle: { fontSize: 15, fill: t.ink, fontWeight: 600 },
              disableLine: true,
            },
            {
              id: "bins",
              scaleType: "band",
              data: slots,
              reverse: true,
              categoryGapRatio: 0.08,
              position: "none",
              valueFormatter: (k) =>
                `${formatPrice(lowest + k * binHeight)}–${formatPrice(lowest + (k + 1) * binHeight)} ${PRICE_UNIT}`,
            },
          ]}
        >
          <ChartsWrapper legendPosition={{ vertical: "bottom", horizontal: "center" }} legendDirection="horizontal">
            <ChartsLegend sx={LEGEND_SX} />
            <ChartsSurface sx={SURFACE_SX}>
              <ChartsGrid vertical />
              <BarPlot />
              <ChartsReferenceLine
                y={pocPrice}
                axisId="priceRight"
                lineStyle={{ stroke: t.ink, strokeWidth: 1.5, strokeDasharray: "6 5", opacity: 0.8 }}
              />
              <ChartsXAxis axisId="volume" />
              <ChartsYAxis axisId="priceRight" />
            </ChartsSurface>
            <ChartsTooltip trigger="item" />
          </ChartsWrapper>
        </ChartsDataProvider>
      </div>
    </div>
  );
}
