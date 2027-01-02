// anyplot.ai
// donut-basic: Basic Donut Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DEPARTMENT = "Department";  // role: category
const BUDGET = "Budget (USD)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [DEPARTMENT]: "Engineering", [BUDGET]: 900000 },
  { [DEPARTMENT]: "Marketing", [BUDGET]: 480000 },
  { [DEPARTMENT]: "Operations", [BUDGET]: 420000 },
  { [DEPARTMENT]: "Sales", [BUDGET]: 360000 },
  { [DEPARTMENT]: "Research", [BUDGET]: 240000 },
];

// Plot: reads only data and the constants above
const departments = data.map((d) => d[DEPARTMENT]);
const budgets = data.map((d) => d[BUDGET]);
const total = budgets.reduce((a, b) => a + b, 0);
const share = (i) => ((budgets[i] / total) * 100).toFixed(1) + '%';
const totalLabel = '$' + (total / 1e6).toFixed(1) + 'M';

// --- Center label plugin ----------------------------------------------------
const centerPlugin = {
  id: 'centerLabel',
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const cx = chartArea.left + chartArea.width / 2;
    const cy = chartArea.top + chartArea.height / 2;
    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = 'bold 38px sans-serif';
    ctx.fillStyle = t.ink;
    ctx.fillText(totalLabel, cx, cy - 24);
    ctx.font = '20px sans-serif';
    ctx.fillStyle = t.inkSoft;
    ctx.fillText('Total Budget', cx, cy + 24);
    ctx.restore();
  },
};

// --- Segment percentage label plugin ----------------------------------------
const segmentLabelsPlugin = {
  id: 'segmentLabels',
  afterDraw(chart) {
    const { ctx } = chart;
    const meta = chart.getDatasetMeta(0);
    meta.data.forEach((arc, i) => {
      const midAngle = (arc.startAngle + arc.endAngle) / 2;
      const r = (arc.innerRadius + arc.outerRadius) / 2;
      const x = arc.x + Math.cos(midAngle) * r;
      const y = arc.y + Math.sin(midAngle) * r;
      ctx.save();
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = 'bold 16px sans-serif';
      ctx.strokeStyle = 'rgba(0,0,0,0.3)';
      ctx.lineWidth = 4;
      ctx.lineJoin = 'round';
      ctx.strokeText(share(i), x, y);
      ctx.fillStyle = '#FFFFFF';
      ctx.fillText(share(i), x, y);
      ctx.restore();
    });
  },
};

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// --- Chart ------------------------------------------------------------------
new Chart(canvas, {
  type: 'doughnut',
  plugins: [centerPlugin, segmentLabelsPlugin],
  data: {
    labels: departments,
    datasets: [{
      label: BUDGET,
      data: budgets,
      backgroundColor: departments.map((_, i) => t.palette[i]),
      borderWidth: 3,
      borderColor: t.pageBg,
      hoverOffset: 0,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    cutout: '65%',
    layout: { padding: { top: 10, bottom: 10, left: 20, right: 20 } },
    plugins: {
      title: {
        display: true,
        text: 'donut-basic · javascript · chartjs · anyplot.ai',
        color: t.ink,
        font: { size: 22, weight: 'bold' },
        padding: { top: 16, bottom: 24 },
      },
      legend: {
        position: 'bottom',
        // A click on an entry must not hide a slice: the printed shares and the total always match the drawn arcs
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 16 },
          padding: 24,
          usePointStyle: true,
          generateLabels(chart) {
            return chart.data.labels.map((label, i) => ({
              text: `${label}  (${share(i)})`,
              fillStyle: t.palette[i],
              strokeStyle: t.palette[i],
              fontColor: t.ink,
              hidden: false,
              index: i,
              datasetIndex: 0,
            }));
          },
        },
      },
    },
  },
});
