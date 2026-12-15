// anyplot.ai
// windrose-basic: Wind Rose Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Wind direction";  // role: direction
const SPEED = "Wind speed";  // role: speed
const FREQUENCY = "Frequency of observations (%)";  // role: frequency

// Data: one year of hourly wind observations from a coastal weather station,
// pre-aggregated into 8 compass sectors x 4 speed classes. Values are % of all
// observations and sum to 100 (prevailing westerly/south-westerly wind with a
// secondary north-westerly lobe from post-frontal outflow).
const data = [
  { [DIRECTION]: "N", [SPEED]: "0–5 m/s", [FREQUENCY]: 2.5 },
  { [DIRECTION]: "N", [SPEED]: "5–10 m/s", [FREQUENCY]: 2.0 },
  { [DIRECTION]: "N", [SPEED]: "10–15 m/s", [FREQUENCY]: 1.0 },
  { [DIRECTION]: "N", [SPEED]: "15+ m/s", [FREQUENCY]: 0.5 },
  { [DIRECTION]: "NE", [SPEED]: "0–5 m/s", [FREQUENCY]: 2.2 },
  { [DIRECTION]: "NE", [SPEED]: "5–10 m/s", [FREQUENCY]: 1.8 },
  { [DIRECTION]: "NE", [SPEED]: "10–15 m/s", [FREQUENCY]: 0.7 },
  { [DIRECTION]: "NE", [SPEED]: "15+ m/s", [FREQUENCY]: 0.3 },
  { [DIRECTION]: "E", [SPEED]: "0–5 m/s", [FREQUENCY]: 2.2 },
  { [DIRECTION]: "E", [SPEED]: "5–10 m/s", [FREQUENCY]: 1.8 },
  { [DIRECTION]: "E", [SPEED]: "10–15 m/s", [FREQUENCY]: 0.7 },
  { [DIRECTION]: "E", [SPEED]: "15+ m/s", [FREQUENCY]: 0.3 },
  { [DIRECTION]: "SE", [SPEED]: "0–5 m/s", [FREQUENCY]: 2.8 },
  { [DIRECTION]: "SE", [SPEED]: "5–10 m/s", [FREQUENCY]: 2.5 },
  { [DIRECTION]: "SE", [SPEED]: "10–15 m/s", [FREQUENCY]: 1.2 },
  { [DIRECTION]: "SE", [SPEED]: "15+ m/s", [FREQUENCY]: 0.5 },
  { [DIRECTION]: "S", [SPEED]: "0–5 m/s", [FREQUENCY]: 3.5 },
  { [DIRECTION]: "S", [SPEED]: "5–10 m/s", [FREQUENCY]: 3.8 },
  { [DIRECTION]: "S", [SPEED]: "10–15 m/s", [FREQUENCY]: 2.5 },
  { [DIRECTION]: "S", [SPEED]: "15+ m/s", [FREQUENCY]: 1.2 },
  { [DIRECTION]: "SW", [SPEED]: "0–5 m/s", [FREQUENCY]: 5.0 },
  { [DIRECTION]: "SW", [SPEED]: "5–10 m/s", [FREQUENCY]: 8.0 },
  { [DIRECTION]: "SW", [SPEED]: "10–15 m/s", [FREQUENCY]: 7.0 },
  { [DIRECTION]: "SW", [SPEED]: "15+ m/s", [FREQUENCY]: 4.0 },
  { [DIRECTION]: "W", [SPEED]: "0–5 m/s", [FREQUENCY]: 5.0 },
  { [DIRECTION]: "W", [SPEED]: "5–10 m/s", [FREQUENCY]: 8.5 },
  { [DIRECTION]: "W", [SPEED]: "10–15 m/s", [FREQUENCY]: 7.5 },
  { [DIRECTION]: "W", [SPEED]: "15+ m/s", [FREQUENCY]: 4.0 },
  { [DIRECTION]: "NW", [SPEED]: "0–5 m/s", [FREQUENCY]: 4.0 },
  { [DIRECTION]: "NW", [SPEED]: "5–10 m/s", [FREQUENCY]: 6.0 },
  { [DIRECTION]: "NW", [SPEED]: "10–15 m/s", [FREQUENCY]: 4.5 },
  { [DIRECTION]: "NW", [SPEED]: "15+ m/s", [FREQUENCY]: 2.5 },
];

// Plot: reads only data and the constants above
const directions = [...new Set(data.map((d) => d[DIRECTION]))];
const speedBins = [...new Set(data.map((d) => d[SPEED]))];

// Chart.js polarArea draws dataset 0 last (on top). Feeding it the running
// cumulative sum per bin (smallest first, total last) turns the overlapping
// wedges into a stacked ring per direction: each dataset's arc reaches exactly
// its own cumulative frequency, so the band between two rings equals that
// bin's real share.
const cumulativeBySpeedBin = speedBins.map((_, bin) =>
  directions.map((dir) =>
    data
      .filter((d) => d[DIRECTION] === dir && speedBins.indexOf(d[SPEED]) <= bin)
      .reduce((sum, d) => sum + d[FREQUENCY], 0),
  ),
);

// The speed bins are ordered, so they take evenly spaced steps of the Imprint
// sequential marks ramp, calm to strong, instead of categorical colors.
const rampAt = (stops, v) => {
  const i = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (v - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const binColors = speedBins.map((_, bin) => rampAt(t.seqMarks, bin / (speedBins.length - 1)));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "polarArea",
  data: {
    labels: directions,
    datasets: speedBins.map((_, bin) => ({
      data: cumulativeBySpeedBin[bin],
      backgroundColor: binColors[bin],
      borderColor: t.pageBg,
      borderWidth: 2,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "windrose-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
      },
      subtitle: {
        display: true,
        text: FREQUENCY,
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 16 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          boxWidth: 20,
          boxHeight: 14,
          // Default polarArea legend lists one entry per direction, all colored
          // from dataset 0 — not useful here. Build one entry per speed bin instead.
          generateLabels: (chart) =>
            speedBins.map((label, bin) => ({
              text: label,
              fillStyle: binColors[bin],
              strokeStyle: binColors[bin],
              fontColor: t.inkSoft,
              index: bin,
              hidden: !chart.isDatasetVisible(bin),
            })),
        },
        onClick: (evt, item, legend) => {
          const chart = legend.chart;
          chart.setDatasetVisibility(
            item.index,
            !chart.isDatasetVisible(item.index),
          );
          chart.update();
        },
      },
    },
    scales: {
      r: {
        // polarArea wedges start at the scale's angle 0 and run clockwise, so
        // rotate by half a sector and centre the labels: N is then centred on
        // north and each wedge on its compass label.
        startAngle: -22.5,
        beginAtZero: true,
        angleLines: { color: t.grid },
        grid: { color: t.grid, circular: true },
        pointLabels: {
          display: true,
          centerPointLabels: true,
          color: t.ink,
          font: { size: 16, weight: "500" },
        },
        ticks: {
          color: t.ink,
          // z > 0 draws tick labels after the datasets (see Chart.js core.scale
          // _layers()) — without it the opaque wedges paint over the numbers
          // wherever a wedge's radius exceeds a gridline.
          z: 1,
          showLabelBackdrop: true,
          backdropColor: t.elevatedBg,
          backdropPadding: 4,
          font: { size: 13 },
          callback: (value) => value + "%",
        },
      },
    },
  },
});
