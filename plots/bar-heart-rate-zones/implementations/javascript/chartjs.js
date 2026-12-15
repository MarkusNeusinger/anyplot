// anyplot.ai
// bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === 'dark';

// Zone semantic colors: conventional HR zone palette mapped to Imprint anchors
// Z1=grey(muted anchor), Z2=blue(#4467A3), Z3=green(brand #009E73),
// Z4=ochre(#BD8233), Z5=red(#AE3030)
const ZONE_COLORS = [
  isDark ? '#A8A79F' : '#6B6A63',
  '#4467A3',
  '#009E73',
  '#BD8233',
  '#AE3030',
];

// Columns: set these to your data's column names
const ZONE = 'Heart rate zone'; // role: zone
const MINUTES = 'Time (minutes)'; // role: minutes
const HR_LOW = 'Lower bound (bpm)'; // role: hr_low
const HR_HIGH = 'Upper bound (bpm)'; // role: hr_high

// Data: 60-minute threshold run (tempo session); replace with your own records
const data = [
  { [ZONE]: 'Z1 Recovery', [HR_LOW]: null, [HR_HIGH]: 115, [MINUTES]: 5 },
  { [ZONE]: 'Z2 Endurance', [HR_LOW]: 115, [HR_HIGH]: 135, [MINUTES]: 18 },
  { [ZONE]: 'Z3 Aerobic', [HR_LOW]: 135, [HR_HIGH]: 155, [MINUTES]: 20 },
  { [ZONE]: 'Z4 Threshold', [HR_LOW]: 155, [HR_HIGH]: 170, [MINUTES]: 14 },
  { [ZONE]: 'Z5 Maximum', [HR_LOW]: 170, [HR_HIGH]: null, [MINUTES]: 3 },
];

// Plot: reads only data and the constants above
const bounds = (d) => {
  if (d[HR_LOW] == null) return `< ${d[HR_HIGH]} bpm`;
  if (d[HR_HIGH] == null) return `> ${d[HR_LOW]} bpm`;
  return `${d[HR_LOW]}–${d[HR_HIGH]} bpm`;
};
const labels = data.map((d) => [d[ZONE], bounds(d)]);
const minutes = data.map((d) => d[MINUTES]);
const yMax = Math.ceil(Math.max(...minutes.filter((v) => v != null)) * 1.2 / 5) * 5;

// Mount canvas
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// Plugin: fill canvas background with theme surface color
const bgPlugin = {
  id: 'canvasBg',
  beforeDraw(chart) {
    const ctx = chart.ctx;
    ctx.save();
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(0, 0, chart.width, chart.height);
    ctx.restore();
  },
};

// Plugin: duration labels above each bar
const valueLabelPlugin = {
  id: 'valueLabels',
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const meta = chart.getDatasetMeta(0);
    meta.data.forEach((bar, idx) => {
      const val = minutes[idx];
      ctx.save();
      ctx.fillStyle = t.ink;
      ctx.font = 'bold 16px system-ui, sans-serif';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'bottom';
      ctx.fillText(`${val} min`, bar.x, bar.y - 8);
      ctx.restore();
    });
  },
};

new Chart(canvas, {
  type: 'bar',
  data: {
    labels,
    datasets: [{
      label: MINUTES,
      data: minutes,
      backgroundColor: data.map((_, i) => ZONE_COLORS[i]),
      borderWidth: 0,
      borderRadius: 6,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 40, right: 60, bottom: 20, left: 20 } },
    plugins: {
      title: {
        display: true,
        text: 'bar-heart-rate-zones · javascript · chartjs · anyplot.ai',
        color: t.ink,
        font: { size: 22, weight: 'bold' },
        padding: { top: 16, bottom: 6 },
      },
      subtitle: {
        display: true,
        text: '60-Minute Threshold Run',
        color: t.inkSoft,
        font: { size: 16, style: 'italic' },
        padding: { bottom: 24 },
      },
      legend: { display: false },
      tooltip: { enabled: true },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 13 },
          maxRotation: 0,
        },
        grid: { display: false },
        border: { color: t.grid },
      },
      y: {
        title: {
          display: true,
          text: MINUTES,
          color: t.ink,
          font: { size: 16 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 5,
        },
        grid: { color: t.grid },
        border: { display: false },
        beginAtZero: true,
        max: yMax,
      },
    },
  },
  plugins: [bgPlugin, valueLabelPlugin],
});
