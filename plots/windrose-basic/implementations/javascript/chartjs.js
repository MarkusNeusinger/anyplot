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
  { [DIRECTION]: "N", [SPEED]: "0–3 m/s", [FREQUENCY]: 2.5 },
  { [DIRECTION]: "N", [SPEED]: "3–6 m/s", [FREQUENCY]: 2.0 },
  { [DIRECTION]: "N", [SPEED]: "6–9 m/s", [FREQUENCY]: 1.0 },
  { [DIRECTION]: "N", [SPEED]: "9+ m/s", [FREQUENCY]: 0.5 },
  { [DIRECTION]: "NE", [SPEED]: "0–3 m/s", [FREQUENCY]: 2.2 },
  { [DIRECTION]: "NE", [SPEED]: "3–6 m/s", [FREQUENCY]: 1.8 },
  { [DIRECTION]: "NE", [SPEED]: "6–9 m/s", [FREQUENCY]: 0.7 },
  { [DIRECTION]: "NE", [SPEED]: "9+ m/s", [FREQUENCY]: 0.3 },
  { [DIRECTION]: "E", [SPEED]: "0–3 m/s", [FREQUENCY]: 2.2 },
  { [DIRECTION]: "E", [SPEED]: "3–6 m/s", [FREQUENCY]: 1.8 },
  { [DIRECTION]: "E", [SPEED]: "6–9 m/s", [FREQUENCY]: 0.7 },
  { [DIRECTION]: "E", [SPEED]: "9+ m/s", [FREQUENCY]: 0.3 },
  { [DIRECTION]: "SE", [SPEED]: "0–3 m/s", [FREQUENCY]: 2.8 },
  { [DIRECTION]: "SE", [SPEED]: "3–6 m/s", [FREQUENCY]: 2.5 },
  { [DIRECTION]: "SE", [SPEED]: "6–9 m/s", [FREQUENCY]: 1.2 },
  { [DIRECTION]: "SE", [SPEED]: "9+ m/s", [FREQUENCY]: 0.5 },
  { [DIRECTION]: "S", [SPEED]: "0–3 m/s", [FREQUENCY]: 3.5 },
  { [DIRECTION]: "S", [SPEED]: "3–6 m/s", [FREQUENCY]: 3.8 },
  { [DIRECTION]: "S", [SPEED]: "6–9 m/s", [FREQUENCY]: 2.5 },
  { [DIRECTION]: "S", [SPEED]: "9+ m/s", [FREQUENCY]: 1.2 },
  { [DIRECTION]: "SW", [SPEED]: "0–3 m/s", [FREQUENCY]: 5.0 },
  { [DIRECTION]: "SW", [SPEED]: "3–6 m/s", [FREQUENCY]: 8.0 },
  { [DIRECTION]: "SW", [SPEED]: "6–9 m/s", [FREQUENCY]: 7.0 },
  { [DIRECTION]: "SW", [SPEED]: "9+ m/s", [FREQUENCY]: 4.0 },
  { [DIRECTION]: "W", [SPEED]: "0–3 m/s", [FREQUENCY]: 5.0 },
  { [DIRECTION]: "W", [SPEED]: "3–6 m/s", [FREQUENCY]: 8.5 },
  { [DIRECTION]: "W", [SPEED]: "6–9 m/s", [FREQUENCY]: 7.5 },
  { [DIRECTION]: "W", [SPEED]: "9+ m/s", [FREQUENCY]: 4.0 },
  { [DIRECTION]: "NW", [SPEED]: "0–3 m/s", [FREQUENCY]: 4.0 },
  { [DIRECTION]: "NW", [SPEED]: "3–6 m/s", [FREQUENCY]: 6.0 },
  { [DIRECTION]: "NW", [SPEED]: "6–9 m/s", [FREQUENCY]: 4.5 },
  { [DIRECTION]: "NW", [SPEED]: "9+ m/s", [FREQUENCY]: 2.5 },
];

// Plot: reads only data and the constants above
const directions = [...new Set(data.map((d) => d[DIRECTION]))];
const speedBins = [...new Set(data.map((d) => d[SPEED]))];

// Chart.js polarArea draws dataset 0 last (on top). Feeding it the running
// cumulative sum per bin (smallest first, total last) turns the overlapping
// wedges into a stacked ring per direction: each dataset's arc reaches exactly
// its own cumulative frequency, so the band between two rings equals that
// bin's real share.
// Hiding a bin in the legend restacks the rest: the sums then skip hidden bins.
const stackedAt = (bin, isShown) =>
  directions.map((dir) =>
    data
      .filter((d) => d[DIRECTION] === dir && speedBins.indexOf(d[SPEED]) <= bin && isShown(speedBins.indexOf(d[SPEED])))
      .reduce((sum, d) => sum + d[FREQUENCY], 0),
  );
const cumulativeBySpeedBin = speedBins.map((_, bin) => stackedAt(bin, () => true));

// The rings stay fixed whatever is hidden: every 5% up to the longest spoke.
const RING_STEP = 5;
const ringMax = Math.ceil(Math.max(...cumulativeBySpeedBin[speedBins.length - 1]) / RING_STEP) * RING_STEP;
const rings = Array.from({ length: ringMax / RING_STEP }, (_, i) => (i + 1) * RING_STEP);

// Ring labels stand upright just outside their rings on the boundary between
// NE and E (67.5° clockwise from north), where no wedge reaches, on a page backing.
const ringLabels = {
  id: "ringLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales: { r } } = chart;
    const angle = (67.5 - 90) * (Math.PI / 180);
    ctx.save();
    ctx.font = "500 14px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    rings.forEach((v) => {
      const radius = r.getDistanceFromCenterForValue(v) + 17;
      const x = r.xCenter + Math.cos(angle) * radius;
      const y = r.yCenter + Math.sin(angle) * radius;
      const w = ctx.measureText(v + "%").width;
      ctx.fillStyle = t.pageBg;
      ctx.fillRect(x - w / 2 - 4, y - 11, w + 8, 22);
      ctx.fillStyle = t.ink;
      ctx.fillText(v + "%", x, y);
    });
    ctx.restore();
  },
};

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
  plugins: [ringLabels],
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
          chart.data.datasets.forEach((ds, bin) => {
            ds.data = stackedAt(bin, (b) => chart.isDatasetVisible(b));
          });
          chart.update();
        },
      },
      tooltip: {
        callbacks: {
          title: () => "",
          // The datasets hold running sums, so the tooltip reads the bin's own share.
          label: (ctx) => {
            const share = data.find((d) => d[DIRECTION] === directions[ctx.dataIndex] && d[SPEED] === speedBins[ctx.datasetIndex])[FREQUENCY];
            return `${directions[ctx.dataIndex]}, ${speedBins[ctx.datasetIndex]}: ${share.toFixed(1)}%`;
          },
        },
      },
    },
    scales: {
      r: {
        // polarArea wedges start at the scale's angle 0 and run clockwise, so
        // rotate by half a sector and centre the labels: N is then centred on
        // north and each wedge on its compass label.
        startAngle: -22.5,
        min: 0,
        max: ringMax,
        angleLines: { color: t.grid },
        grid: { color: t.grid, circular: true },
        pointLabels: {
          display: true,
          centerPointLabels: true,
          color: t.ink,
          font: { size: 16, weight: "500" },
        },
        // Gridlines every RING_STEP; their labels come from the ringLabels plugin.
        ticks: { display: false, stepSize: RING_STEP },
      },
    },
  },
});
