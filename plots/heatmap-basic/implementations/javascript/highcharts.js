// anyplot.ai
// heatmap-basic: Basic Heatmap
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-20
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = 'Hour of day'; // role: x
const DAY = 'Day of week'; // role: y
const VIEWS = 'Page views'; // role: value

// Data: replace this block with your own records, one object per row
// (hourly logins to a B2B analytics dashboard across one week)
const data = (() => {
  const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  // Deterministic LCG — the browser has no seeded RNG.
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  // Two-Gaussian daily curve: a morning peak and a late-afternoon peak,
  // shifted and damped on weekends.
  const gaussian = (x, center, width) => Math.exp(-((x - center) ** 2) / (2 * width * width));
  const rows = [];
  days.forEach((day, i) => {
    const isWeekend = i >= 5;
    for (let hour = 0; hour < 24; hour++) {
      const morning = gaussian(hour, isWeekend ? 11 : 10, 2.2);
      const afternoon = gaussian(hour, isWeekend ? 14 : 16, 3);
      const base = (0.04 + 0.75 * morning + (isWeekend ? 0.3 : 0.65) * afternoon) * (isWeekend ? 0.4 : 1.0);
      rows.push({ [HOUR]: hour, [DAY]: day, [VIEWS]: Math.round(base * 3200 * (0.85 + rand() * 0.3)) });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
// The core Highcharts bundle has no heatmap module, so the grid is drawn
// cell by cell with the SVG renderer.
const days = [...new Set(data.map((d) => d[DAY]))];
const hours = [...new Set(data.map((d) => d[HOUR]))];
const N_ROWS = days.length;
const N_COLS = hours.length;
const hourLabels = hours.map((h) => `${h % 12 || 12}${h % 24 < 12 ? 'am' : 'pm'}`);

const values = data.map((d) => d[VIEWS]).filter((v) => v != null);
const minViews = Math.min(...values);
const maxViews = Math.max(...values);

// imprint_seq (fields): single-polarity data, the theme's [position, hex] stops.
function hexToRgb(hex) {
  return [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];
}
function viewsFill(value) {
  const f = maxViews > minViews ? (value - minViews) / (maxViews - minViews) : 0;
  const hi = Math.max(t.seqFields.findIndex(([pos]) => pos >= f), 1);
  const [p0, c0] = t.seqFields[hi - 1];
  const [p1, c1] = t.seqFields[hi];
  const k = (f - p0) / (p1 - p0);
  const a = hexToRgb(c0);
  const b = hexToRgb(c1);
  return `rgb(${a.map((v, i) => Math.round(v + (b[i] - v) * k)).join(',')})`;
}

// Title (fontsize scaled off the 67-char baseline)
const TITLE_TEXT = 'Dashboard Page Views · heatmap-basic · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// Fixed chart geometry (landscape mount, 1600x900 CSS px): one source for the
// margin, the grid and the hover layer.
const CHART_MARGIN = [130, 210, 100, 100]; // [top, right, bottom, left]
const CELL_W = (window.ANYPLOT_SIZE.width - CHART_MARGIN[1] - CHART_MARGIN[3]) / N_COLS;
const CELL_H = (window.ANYPLOT_SIZE.height - CHART_MARGIN[0] - CHART_MARGIN[2]) / N_ROWS;
const MARKER_RADIUS = Math.max(Math.min(CELL_W, CELL_H) / 2 - 2, 3);

const drawn = [];

function drawAll() {
  const chart = this;
  drawn.forEach((el) => el.destroy());
  drawn.length = 0;
  const r = chart.renderer;
  const cellW = chart.plotWidth / N_COLS;
  const cellH = chart.plotHeight / N_ROWS;
  const text = (str, x, y, align, size, extra = {}, rotation) => {
    const el = r
      .text(str, x, y)
      .attr({ align, zIndex: 2, ...(rotation ? { rotation, rotationOriginX: x, rotationOriginY: y } : {}) })
      .css({ color: t.inkSoft, fontSize: size, ...extra })
      .add();
    drawn.push(el);
  };

  // Grid cells
  data.forEach((d) => {
    const x = chart.plotLeft + hours.indexOf(d[HOUR]) * cellW;
    const y = chart.plotTop + days.indexOf(d[DAY]) * cellH;
    if (d[VIEWS] == null) return;
    drawn.push(
      r
        .rect(x + 0.5, y + 0.5, cellW - 1, cellH - 1, 1)
        .attr({ fill: viewsFill(d[VIEWS]), stroke: 'none', zIndex: 2 })
        .add()
    );
  });

  // Row labels, then every 3rd column label to avoid crowding
  days.forEach((lbl, row) => text(lbl, chart.plotLeft - 14, chart.plotTop + (row + 0.5) * cellH + 5, 'right', '15px'));
  hourLabels.forEach((lbl, col) => {
    if (col % 3 === 0) text(lbl, chart.plotLeft + (col + 0.5) * cellW, chart.plotTop + chart.plotHeight + 24, 'center', '14px');
  });

  // Axis titles
  text(HOUR, chart.plotLeft + chart.plotWidth / 2, chart.plotTop + chart.plotHeight + 62, 'center', '16px');
  text(DAY, chart.plotLeft - 66, chart.plotTop + chart.plotHeight / 2, 'center', '16px', {}, 270);

  // Vertical colorbar in the right margin
  const barLeft = chart.plotLeft + chart.plotWidth + 55;
  const barTop = chart.plotTop + 10;
  const barWidth = 26;
  const barHeight = chart.plotHeight - 20;
  const segments = 50;
  const segH = barHeight / segments;
  for (let i = 0; i < segments; i++) {
    const value = maxViews - ((maxViews - minViews) * i) / (segments - 1);
    drawn.push(
      r
        .rect(barLeft, barTop + i * segH, barWidth, segH + 0.5)
        .attr({ fill: viewsFill(value), zIndex: 2 })
        .add()
    );
  }
  drawn.push(
    r
      .rect(barLeft, barTop, barWidth, barHeight)
      .attr({ fill: 'none', stroke: t.inkSoft, 'stroke-width': 1, zIndex: 2 })
      .add()
  );
  text(Math.round(maxViews).toLocaleString('en-US'), barLeft + barWidth + 10, barTop + 5, 'left', '13px');
  text(Math.round(minViews).toLocaleString('en-US'), barLeft + barWidth + 10, barTop + barHeight + 5, 'left', '13px');
  text(VIEWS, barLeft, barTop - 16, 'left', '14px', { fontWeight: '500' });
}

// Invisible scatter layer aligned to each cell so hovering shows a real
// Highcharts tooltip.
const cellPoints = data
  .filter((d) => d[VIEWS] != null)
  .map((d) => ({
    x: hours.indexOf(d[HOUR]),
    y: days.indexOf(d[DAY]),
    views: d[VIEWS],
    dayLabel: d[DAY],
    hourLabel: hourLabels[hours.indexOf(d[HOUR])],
  }));

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: CHART_MARGIN,
    events: { load: drawAll, redraw: drawAll },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE_TEXT,
    style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' },
  },
  subtitle: {
    text: 'Simulated hourly logins to a B2B analytics dashboard across one week',
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  xAxis: { visible: false, min: -0.5, max: N_COLS - 0.5 },
  yAxis: { visible: false, gridLineWidth: 0, min: -0.5, max: N_ROWS - 0.5, reversed: true, startOnTick: false, endOnTick: false },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '13px' },
    formatter: function () {
      const p = this.point;
      return `<b>${p.dayLabel} ${p.hourLabel}</b><br/>${p.views.toLocaleString('en-US')} ${VIEWS.toLowerCase()}`;
    },
  },
  plotOptions: {
    series: { animation: false },
    scatter: {
      enableMouseTracking: true,
      stickyTracking: false,
      marker: {
        enabled: true,
        symbol: 'circle',
        radius: MARKER_RADIUS,
        fillColor: 'rgba(0,0,0,0.001)',
        lineWidth: 0,
        states: { hover: { enabled: false } },
      },
    },
  },
  series: [{ type: 'scatter', name: VIEWS, data: cellPoints }],
});
