// anyplot.ai
// bifurcation-basic: Bifurcation Diagram for Dynamical Systems
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-17

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 90, right: 60, bottom: 85, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants: the period-doubling points the spec asks to label
const BIFURCATIONS = [3.0, 3.449, 3.544];

// Columns: set these to your data's column names
const PARAMETER = "Growth Rate Parameter r"; // role: parameter
const STATE = "Population x"; // role: state

// Data: replace this block with your own records, one object per row
const data = [];
const numR = 1500;
const transient = 200;
const plotIter = 100;
for (let i = 0; i <= numR; i++) {
  const r = 2.5 + (4.0 - 2.5) * i / numR;
  let x = 0.5;
  for (let j = 0; j < transient; j++) x = r * x * (1 - x);
  for (let j = 0; j < plotIter; j++) {
    x = r * x * (1 - x);
    data.push({ [PARAMETER]: r, [STATE]: x });
  }
}

// Plot: reads only data and the constants above
const container = document.getElementById('container');
container.style.position = 'relative';
container.style.overflow = 'hidden';

// Canvas for the dense point cloud (2x DPR to match the harness screenshot scale)
const DPR = 2;
const canvas = document.createElement('canvas');
canvas.width = width * DPR;
canvas.height = height * DPR;
canvas.style.width = width + 'px';
canvas.style.height = height + 'px';
canvas.style.position = 'absolute';
canvas.style.top = '0';
canvas.style.left = '0';
container.appendChild(canvas);

const ctx = canvas.getContext('2d');
ctx.scale(DPR, DPR);
ctx.fillStyle = t.pageBg;
ctx.fillRect(0, 0, width, height);

// Scales: domains come from the data
const rows = data.filter((d) => d[PARAMETER] != null && d[STATE] != null);
const xScale = d3.scaleLinear()
  .domain(d3.extent(rows, (d) => d[PARAMETER]))
  .range([margin.left, margin.left + iw]);
const yScale = d3.scaleLinear()
  .domain(d3.extent(rows, (d) => d[STATE])).nice()
  .range([margin.top + ih, margin.top]);

// Horizontal gridlines first, so they sit behind the points
const yTicks = yScale.ticks(5);
ctx.strokeStyle = t.grid;
ctx.lineWidth = 1;
yTicks.forEach((v) => {
  const cy = yScale(v);
  ctx.beginPath();
  ctx.moveTo(margin.left, cy);
  ctx.lineTo(margin.left + iw, cy);
  ctx.stroke();
});

// Clip to the chart area, then draw one 1px translucent dot per row
ctx.save();
ctx.beginPath();
ctx.rect(margin.left, margin.top, iw, ih);
ctx.clip();
ctx.globalAlpha = 0.38;
ctx.fillStyle = t.palette[0]; // Imprint brand green, first series
rows.forEach((d) => {
  ctx.fillRect(xScale(d[PARAMETER]) - 0.5, yScale(d[STATE]) - 0.5, 1, 1);
});
ctx.restore();

// SVG overlay: axes, labels, bifurcation markers, title
const svg = d3.select('#container').append('svg')
  .attr('width', width)
  .attr('height', height)
  .style('position', 'absolute')
  .style('top', '0')
  .style('left', '0');

const xAxisG = svg.append('g')
  .attr('transform', `translate(0,${margin.top + ih})`)
  .call(d3.axisBottom(xScale).ticks(7).tickFormat(d3.format('.1f')));
const yAxisG = svg.append('g')
  .attr('transform', `translate(${margin.left},0)`)
  .call(d3.axisLeft(yScale).ticks(5).tickFormat(d3.format('.1f')));
for (const ax of [xAxisG, yAxisG]) {
  ax.selectAll('text')
    .attr('fill', t.inkSoft)
    .style('font-size', '14px')
    .style('font-family', 'system-ui, sans-serif');
  ax.selectAll('.tick line').attr('stroke', t.inkSoft);
  ax.select('.domain').attr('stroke', t.inkSoft);
}

// Bifurcation point markers: dashed verticals with labels above the chart
const [rLow, rHigh] = xScale.domain();
BIFURCATIONS.filter((r) => r >= rLow && r <= rHigh).forEach((r) => {
  const cx = xScale(r);

  svg.append('line')
    .attr('x1', cx).attr('x2', cx)
    .attr('y1', margin.top).attr('y2', margin.top + ih)
    .attr('stroke', t.inkSoft)
    .attr('stroke-width', 1)
    .attr('stroke-dasharray', '5,5')
    .attr('opacity', 0.55);

  svg.append('text')
    .attr('x', cx)
    .attr('y', margin.top - 14)
    .attr('text-anchor', 'middle')
    .attr('fill', t.inkSoft)
    .style('font-size', '12px')
    .style('font-family', 'system-ui, sans-serif')
    .text(`r ≈ ${Number.isInteger(r) ? r.toFixed(1) : r}`);
});

// Axis labels
svg.append('text')
  .attr('x', margin.left + iw / 2)
  .attr('y', margin.top + ih + 58)
  .attr('text-anchor', 'middle')
  .attr('fill', t.ink)
  .style('font-size', '16px')
  .style('font-family', 'system-ui, sans-serif')
  .text(PARAMETER);

svg.append('text')
  .attr('transform', `translate(${margin.left - 65},${margin.top + ih / 2}) rotate(-90)`)
  .attr('text-anchor', 'middle')
  .attr('fill', t.ink)
  .style('font-size', '16px')
  .style('font-family', 'system-ui, sans-serif')
  .text(STATE);

// Title
svg.append('text')
  .attr('x', width / 2)
  .attr('y', 48)
  .attr('text-anchor', 'middle')
  .attr('fill', t.ink)
  .style('font-size', '22px')
  .style('font-weight', '600')
  .style('font-family', 'system-ui, sans-serif')
  .text('bifurcation-basic · javascript · d3 · anyplot.ai');
