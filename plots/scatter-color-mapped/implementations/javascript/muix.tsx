// anyplot.ai
// scatter-color-mapped: Color-Mapped Scatter Plot
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-23

import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { ScatterChart } from "@mui/x-charts/ScatterChart";
import { ContinuousColorLegend } from "@mui/x-charts/ChartsLegend";

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const X = "Longitude (°E)"; // role: x
const Y = "Latitude (°N)"; // role: y
const COLOR = "Sea-surface temperature (°C)"; // role: color

// Data: replace this block with your own records, one object per row
// Ocean buoy network: sea-surface temperature sampled across an open North
// Atlantic survey box. A warm-core eddy near (30°W, 36°N) fades outward.
const data = (() => {
  let seed = 42;
  const nextRandom = () => {
    seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };

  const stationCount = 160;
  const rows: { [X]: number; [Y]: number; [COLOR]: number }[] = [];
  for (let i = 0; i < stationCount; i += 1) {
    const longitude = -40 + nextRandom() * 20;
    const latitude = 25 + nextRandom() * 25;
    const distanceFromCore = Math.hypot(longitude + 30, latitude - 36);
    const temperature = 23 - 0.42 * distanceFromCore + (nextRandom() - 0.5) * 2.4;
    rows.push({
      [X]: Number(longitude.toFixed(2)),
      [Y]: Number(latitude.toFixed(2)),
      [COLOR]: Number(temperature.toFixed(2)),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const buoys = data.map((row, i) => ({
  id: i,
  x: row[X],
  y: row[Y],
  z: row[COLOR],
}));

const temperatures = buoys.map((buoy) => buoy.z);
const tempMin = Math.floor(Math.min(...temperatures) * 10) / 10;
const tempMax = Math.ceil(Math.max(...temperatures) * 10) / 10;
const legendLabel = ({ value }: { value: number | Date }) => `${Number(value).toFixed(1)}°C`;

const MARKER_ALPHA_HEX = "E0"; // ~0.88 opacity

// Imprint marks ramp: [position, hex] stops, interpolated by the value's share of min..max
const rampAt = (stops: [number, string][], v: number) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c: string, k: number) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return (
    "#" +
    [0, 1, 2]
      .map((k) =>
        Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f)
          .toString(16)
          .padStart(2, "0"),
      )
      .join("") +
    MARKER_ALPHA_HEX
  );
};

const TITLE = "scatter-color-mapped · javascript · muix · anyplot.ai";

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const titleHeight = 64;

  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Typography
        sx={{
          color: t.ink,
          fontSize: 22,
          fontWeight: 600,
          textAlign: "center",
          lineHeight: 1.2,
          pt: "18px",
          height: titleHeight,
          fontFamily: "inherit",
        }}
      >
        {TITLE}
      </Typography>
      <Box sx={{ flex: 1, display: "flex", alignItems: "center", pr: "32px" }}>
        <ScatterChart
          width={width - 140}
          height={height - titleHeight}
          skipAnimation
          disableHitArea
          grid={{ horizontal: true, vertical: true }}
          margin={{ top: 24, right: 24, bottom: 24, left: 40 }}
          xAxis={[
            {
              id: "longitude",
              height: 68,
              label: X,
              labelStyle: { fontSize: 18, fill: t.ink },
              tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
              valueFormatter: (value: number) => `${value}°`,
            },
          ]}
          yAxis={[
            {
              id: "latitude",
              width: 84,
              label: Y,
              labelStyle: { fontSize: 18, fill: t.ink },
              tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
              valueFormatter: (value: number) => `${value}°`,
            },
          ]}
          zAxis={[
            {
              id: "temperature",
              min: tempMin,
              max: tempMax,
              valueFormatter: (v: number) => `${Number(v).toFixed(1)}°C`,
              colorMap: {
                type: "continuous",
                min: tempMin,
                max: tempMax,
                color: (v: number) => rampAt(t.seqMarks, v),
              },
            },
          ]}
          series={[
            {
              id: "buoys",
              label: "Ocean buoys",
              data: buoys,
              markerSize: 9,
              zAxisId: "temperature",
              color: t.palette[0],
            },
          ]}
          slots={{ legend: ContinuousColorLegend }}
          slotProps={{
            legend: {
              axisId: "temperature",
              axisDirection: "z",
              direction: "vertical",
              position: { vertical: "middle", horizontal: "end" },
              thickness: 18,
              minLabel: legendLabel,
              maxLabel: legendLabel,
              sx: {
                height: "65%",
                color: t.inkSoft,
                fontSize: 15,
                fontFamily: "inherit",
              },
            } as any,
          }}
          sx={{
            "& .MuiChartsGrid-line": { stroke: t.grid, strokeWidth: 1 },
            "& .MuiChartsAxis-line": { stroke: t.inkSoft },
            "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          }}
        />
        <Typography
          sx={{
            writingMode: "vertical-rl",
            transform: "rotate(180deg)",
            color: t.ink,
            fontSize: 16,
            fontWeight: 500,
            ml: "8px",
            fontFamily: "inherit",
          }}
        >
          {COLOR}
        </Typography>
      </Box>
    </Box>
  );
}
