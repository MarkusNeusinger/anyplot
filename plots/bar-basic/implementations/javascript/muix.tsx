// anyplot.ai
// bar-basic: Basic Bar Chart
// Library: muix 9.16.0 | JavaScript 22.23.3
// Quality: pending | Updated: 2026-10-23
import { BarChart } from "@mui/x-charts/BarChart";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COUNTRY = "Country"; // role: category
const CONSUMPTION = "Coffee Consumption (kg per capita/year)"; // role: value

// Data: annual coffee consumption per capita, top consuming countries
const data = [
  { [COUNTRY]: "Finland", [CONSUMPTION]: 12.0 },
  { [COUNTRY]: "Norway", [CONSUMPTION]: 9.9 },
  { [COUNTRY]: "Iceland", [CONSUMPTION]: 9.0 },
  { [COUNTRY]: "Denmark", [CONSUMPTION]: 8.7 },
  { [COUNTRY]: "Netherlands", [CONSUMPTION]: 8.4 },
  { [COUNTRY]: "Sweden", [CONSUMPTION]: 8.2 },
  { [COUNTRY]: "Switzerland", [CONSUMPTION]: 7.9 },
];

// Plot: reads only data and the constants above
const TITLE_HEIGHT = 60;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <Box sx={{ width, height, display: "flex", flexDirection: "column", paddingTop: "20px" }}>
      <Typography
        sx={{ color: t.ink, fontSize: 22, fontWeight: 500, textAlign: "center", lineHeight: 1.2 }}
      >
        bar-basic · javascript · muix · anyplot.ai
      </Typography>
      <BarChart
        width={width}
        height={height - TITLE_HEIGHT}
        colors={[t.palette[0]]}
        skipAnimation
        hideLegend
        xAxis={[
          {
            scaleType: "band",
            data: data.map((d) => d[COUNTRY]),
            label: COUNTRY,
            height: 72,
            tickLabelStyle: { fontSize: 16 },
            labelStyle: { fontSize: 18 },
          },
        ]}
        yAxis={[
          {
            label: CONSUMPTION,
            width: 84,
            // headroom above the tallest bar so its outside value label is not clipped
            domainLimit: (min, max) => ({ min, max: max * 1.08 }),
            tickLabelStyle: { fontSize: 16 },
            labelStyle: { fontSize: 18 },
          },
        ]}
        series={[
          {
            data: data.map((d) => d[CONSUMPTION]),
            label: CONSUMPTION,
            barLabel: (item) => item.value?.toFixed(1),
            barLabelPlacement: "outside",
          },
        ]}
        grid={{ horizontal: true }}
        margin={{ top: 32, right: 32, bottom: 8, left: 16 }}
        sx={{
          "& .MuiBarChart-label": { fontSize: "16px", fontWeight: 500, fill: t.ink },
        }}
      />
    </Box>
  );
}
