// anyplot.ai
// radar-basic: Basic Radar Chart
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: 88/100 | Updated: 2026-12-26
//# anyplot-orientation: square

import { RadarChart, RadarAxis, RadarSeriesArea, RadarSeriesMarks } from "@mui/x-charts/RadarChart";

const t = window.ANYPLOT_TOKENS;

// Constants
const SCALE_MIN = 1; // the centre: worst possible mean rating
const SCALE_MAX = 5; // the outer ring: best possible mean rating
const RINGS = SCALE_MAX - SCALE_MIN; // rings at 2, 3, 4 and 5
const TITLE_H = 48;
const SUBTITLE_H = 28;
const LEGEND_H = 48;

// Columns: set these to your data's column names
const ATTRIBUTE = "Attribute"; // role: category
const YEARS = ["2022", "2026"]; // role: value

// Data: replace this block with your own records, one object per row
// Cycling survey in the invented town of Alvera: mean rating per aspect, 1 (bad) to 5 (good)
const data = [
  { [ATTRIBUTE]: "Safety", [YEARS[0]]: 2.3, [YEARS[1]]: 3.6 },
  { [ATTRIBUTE]: "Path width", [YEARS[0]]: 1.9, [YEARS[1]]: 3.4 },
  { [ATTRIBUTE]: "Surface", [YEARS[0]]: 3.1, [YEARS[1]]: 3.3 },
  { [ATTRIBUTE]: "Bike parking", [YEARS[0]]: 2.6, [YEARS[1]]: 4.1 },
  { [ATTRIBUTE]: "Signs", [YEARS[0]]: 3.2, [YEARS[1]]: 3.5 },
  { [ATTRIBUTE]: "Snow clearing", [YEARS[0]]: 1.6, [YEARS[1]]: 2.0 },
];

// Plot: reads only data and the constants above
// A polygon cannot cross a missing rating, so an attribute without one for every series is left out
const complete = data.filter((d) => YEARS.every((year) => d[year] != null));
const attributes = [...new Set(complete.map((d) => d[ATTRIBUTE]))];
const series = YEARS.map((year, i) => ({
  id: `year-${i}`,
  label: year,
  data: attributes.map((a) => complete.find((d) => d[ATTRIBUTE] === a)[year]),
  fillArea: true,
}));

const TITLE = "radar-basic · javascript · muix · anyplot.ai";
const SUBTITLE = `Cycling survey in Alvera: mean rating from ${SCALE_MIN} (bad, at the center) to ${SCALE_MAX} (good)`;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <div style={{ width, height, display: "flex", flexDirection: "column" }}>
      <div style={{ height: TITLE_H, display: "flex", alignItems: "flex-end", justifyContent: "center", fontSize: 22, fontWeight: 600, color: t.ink }}>
        {TITLE}
      </div>
      <div style={{ height: SUBTITLE_H, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 15, color: t.inkSoft }}>
        {SUBTITLE}
      </div>
      <RadarChart
        width={width}
        height={height - TITLE_H - SUBTITLE_H - LEGEND_H}
        skipAnimation
        colors={t.palette}
        margin={{ top: 64, right: 120, bottom: 64, left: 120 }}
        radar={{ metrics: attributes.map((name) => ({ name, min: SCALE_MIN, max: SCALE_MAX })), labelGap: 22 }}
        divisions={RINGS}
        shape="sharp"
        stripeColor={null}
        series={series}
        slotProps={{
          legend: {
            direction: "horizontal",
            position: { vertical: "bottom", horizontal: "center" },
            sx: { fontSize: 16, color: t.ink },
          },
        }}
        sx={{
          "& .MuiRadarChart-gridRadial, & .MuiRadarChart-gridDivider": { stroke: t.grid, strokeOpacity: 1, strokeWidth: 1.5 },
          // The chart's own areas carry only the fills; the outlines are drawn in a second pass
          // above every fill, so no series' fill tints another series' outline
          "& .MuiRadarChart-seriesArea": { fillOpacity: 0.25, strokeWidth: 0 },
          "& .MuiRadarChart-seriesMark": { r: 6, stroke: t.pageBg, strokeWidth: 2 },
          "& .MuiRadarChart-axisLine": { stroke: "none" },
          "& .MuiRadarChart-axisLabel": { fontSize: 15, fill: t.inkSoft, transform: "translateX(8px)" },
          // The metric labels carry an inline 12 px caption style, which only an !important rule outranks
          "& .MuiChartsSvgLayer-root > text": { fontSize: "18px !important", fontWeight: "600 !important" },
        }}
      >
        <RadarSeriesArea className="radar-outline" fill="none" strokeWidth={3} strokeLinejoin="round" />
        <RadarSeriesMarks />
        <RadarAxis metric={attributes[0]} divisions={RINGS} labelOrientation="horizontal" textAnchor="start" />
      </RadarChart>
    </div>
  );
}
