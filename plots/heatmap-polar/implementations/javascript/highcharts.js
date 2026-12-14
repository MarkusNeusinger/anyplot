// anyplot.ai
// heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = 'Hour of day'; // role: angular
const DAY = 'Day of week'; // role: radial
const VISITS = 'Visits / hr'; // role: value

// Data: simulated hourly website visits, one record per day and hour.
// Weekdays show the commute bimodal (~9am, ~7pm); weekends shift to a single
// broad, later afternoon peak. A fixed-seed LCG keeps light and dark identical.
let seed = 42;
const data = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].flatMap((day, dayIdx) =>
  Array.from({ length: 24 }, (_, hour) => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    const noise = (seed / 0x7fffffff - 0.5) * 14;
    const base =
      dayIdx < 5
        ? 18 + 85 * Math.exp(-((hour - 9) ** 2) / (2 * 2.2 ** 2)) + 100 * Math.exp(-((hour - 19) ** 2) / (2 * 2.6 ** 2))
        : 30 + 120 * Math.exp(-((hour - 15.5) ** 2) / (2 * 4 ** 2));
    return { [DAY]: day, [HOUR]: hour, [VISITS]: Math.max(4, Math.round(base + noise)) };
  })
);

// Plot: reads only data and the constants above
const DAYS = [...new Set(data.map((d) => d[DAY]))];
const HOURS = [...new Set(data.map((d) => d[HOUR]))];
const values = data.map((d) => d[VISITS]).filter((v) => v != null);
const VAL_MIN = Math.min(...values);
const VAL_MAX = Math.max(...values);

const TITLE_TEXT = 'heatmap-polar · javascript · highcharts · anyplot.ai';
const TITLE_FS = Math.max(Math.round(22 * Math.min(1, 67 / TITLE_TEXT.length)), 14);

// Ring geometry in CSS px: one pie series per day, stepping outward from a hub hole.
const SIZE = window.ANYPLOT_SIZE;
const CHART_MARGIN = [100, 190, 40, 40]; // [top, right, bottom, left]
const plotWidth = SIZE.width - CHART_MARGIN[1] - CHART_MARGIN[3];
const plotHeight = SIZE.height - CHART_MARGIN[0] - CHART_MARGIN[2];
const OUTER_R = Math.min(plotWidth, plotHeight) / 2 - 40; // clearance for hour labels
const INNER_R = OUTER_R * 0.16;
const RING = (OUTER_R - INNER_R) / DAYS.length;
const SECTOR = 360 / HOURS.length;
const hourLabel = (h) => `${h % 12 === 0 ? 12 : h % 12}${h < 12 ? 'am' : 'pm'}`;
// Colorbar geometry: right of the wheel, as tall as the wheel's diameter.
const CY = CHART_MARGIN[0] + plotHeight / 2;
const BAR_LEFT = SIZE.width - 120;
const BAR_W = 24;
const STEPS = 60;
const BAR_TICKS = [0, 1, 2, 3, 4].map((i) => VAL_MIN + ((VAL_MAX - VAL_MIN) * i) / 4);
const HALF_LABEL = 28;
const rad = (deg) => (deg * Math.PI) / 180;

// imprint_seq (fields): piecewise interpolation of the theme's stops by position.
function valueFill(v) {
  const frac = (v - VAL_MIN) / (VAL_MAX - VAL_MIN);
  const stops = t.seqFields;
  let i = 1;
  while (i < stops.length - 1 && frac > stops[i][0]) i++;
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const f = Math.min(Math.max((frac - p0) / (p1 - p0), 0), 1);
  const rgb = (h) => [1, 3, 5].map((s) => parseInt(h.slice(s, s + 2), 16));
  const lo = rgb(c0);
  const hi = rgb(c1);
  return `rgb(${lo.map((c, k) => Math.round(c + (hi[k] - c) * f)).join(',')})`;
}

// Highcharts draws every ring: seven pie series, each 24 equal sectors (y: 1)
// colored by value through the color axis (imprint_seq, fields stops).
const series = DAYS.map((day, i) => {
  const r0 = INNER_R + i * RING;
  const rMid = r0 + RING / 2;
  return {
    type: 'pie',
    name: day,
    size: 2 * (r0 + RING),
    innerSize: 2 * r0,
    center: ['50%', '50%'],
    startAngle: 0,
    colorKey: 'value',
    borderColor: t.pageBg,
    borderWidth: 1,
    dataLabels: { enabled: false },
    data: HOURS.map((hour, k) => {
      const value = data.find((d) => d[DAY] === day && d[HOUR] === hour)?.[VISITS] ?? null;
      // A missing cell stays an empty (page-colored) sector.
      const point = { name: hourLabel(hour), y: 1, value, color: value == null ? t.grid : valueFill(value) };
      // Outside labels sit at the sector's middle angle; shift each back onto its hour spoke.
      const R = OUTER_R + 22;
      const aH = rad(k * SECTOR);
      const aM = rad(k * SECTOR + SECTOR / 2);
      const hourOutside = {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: 'allow',
        distance: 22,
        // Pie labels hug the sector's middle angle and are left/right aligned; recenter on the hour spoke.
        x: R * (Math.sin(aH) - Math.sin(aM)) + (k === 0 ? -HALF_LABEL : k === 12 ? HALF_LABEL : 0),
        y: -R * (Math.cos(aH) - Math.cos(aM)),
        connectorWidth: 0,
        connectorShape: 'straight',
        format: '{point.name}',
        style: { color: t.inkSoft, fontSize: '14px', fontWeight: '400', textOutline: 'none' },
      };
      const outer = i === DAYS.length - 1;
      if (k === 0) {
        // Ring label on the 12am spoke, on a halo so it reads over any cell color.
        const ringLabel = {
          enabled: true,
          distance: -RING / 2,
          x: -rMid * Math.sin((SECTOR / 2) * (Math.PI / 180)),
          format: day,
          style: { color: t.ink, fontSize: '14px', fontWeight: '600', textOutline: 'none' },
          backgroundColor: t.elevatedBg,
          borderRadius: 4,
          padding: 3,
        };
        point.dataLabels = outer ? [ringLabel, hourOutside] : ringLabel;
      } else if (outer && k % 6 === 0) {
        // Hour labels outside the outer ring.
        point.dataLabels = hourOutside;
      }
      return point;
    }),
  };
});

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: 'transparent', animation: false, style: { fontFamily: 'inherit' }, margin: CHART_MARGIN },
  credits: { enabled: false },
  title: { text: TITLE_TEXT, style: { color: t.ink, fontSize: TITLE_FS + 'px', fontWeight: '600' } },
  subtitle: {
    text: `Simulated hourly visits · ${DAYS[0]} (inner ring) to ${DAYS[DAYS.length - 1]} (outer ring)`,
    style: { color: t.inkSoft, fontSize: '14px' },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '14px' },
    formatter: function () {
      return `<b>${this.series.name}</b>, ${this.point.name}<br/>${this.point.value ?? 'no data'} visits`;
    },
  },
  plotOptions: { series: { animation: false, states: { inactive: { enabled: false } } } },
  // Axis 0 is unused by the pies; axis 1 holds the colorbar, a column of stacked, value-colored steps.
  xAxis: [{ visible: false }, { visible: false, left: BAR_LEFT, width: BAR_W, min: -0.5, max: 0.5 }],
  yAxis: [
    { visible: false },
    {
      top: CY - OUTER_R,
      height: 2 * OUTER_R,
      min: 0,
      max: STEPS,
      tickPositions: BAR_TICKS.map((v) => ((v - VAL_MIN) / (VAL_MAX - VAL_MIN)) * STEPS),
      tickLength: 0,
      gridLineWidth: 0,
      lineWidth: 0,
      opposite: true,
      labels: {
        style: { color: t.inkSoft, fontSize: '14px' },
        x: BAR_LEFT + BAR_W + 8 - (SIZE.width - CHART_MARGIN[1]),
        formatter: function () {
          return Math.round(VAL_MIN + (this.value / STEPS) * (VAL_MAX - VAL_MIN));
        },
      },
      title: {
        text: VISITS,
        rotation: 0,
        align: 'high',
        offset: 0,
        x: BAR_LEFT - (SIZE.width - CHART_MARGIN[1]) + 8,
        y: -24,
        style: { color: t.inkSoft, fontSize: '14px', fontWeight: '500' },
      },
    },
  ],
  series: [
    ...series,
    ...Array.from({ length: STEPS }, (_, i) => ({
      type: 'column',
      name: VISITS,
      xAxis: 1,
      yAxis: 1,
      stacking: 'normal',
      stack: 'colorbar',
      pointPadding: 0,
      groupPadding: 0,
      borderWidth: 0,
      enableMouseTracking: false,
      linkedTo: i === 0 ? undefined : ':previous',
      data: [{ x: 0, y: 1, color: valueFill(VAL_MIN + ((i + 0.5) / STEPS) * (VAL_MAX - VAL_MIN)) }],
    })),
  ],
});
