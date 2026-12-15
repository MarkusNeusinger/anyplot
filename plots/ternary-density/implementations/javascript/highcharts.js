// anyplot.ai
// ternary-density: Ternary Density Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const TITLE_TEXT = 'ternary-density · javascript · highcharts · anyplot.ai';

// Constants: ternary geometry of the unit triangle (x in [0,1], y in [0, H_UNIT]).
// Vertices: first component on top, second bottom-left, third bottom-right.
const H_UNIT = Math.sqrt(3) / 2;
function baryToXY(fa, fb, fc) {
  return [fc + fa * 0.5, fa * H_UNIT];
}
function xyToBary(x, y) {
  const fa = y / H_UNIT;
  const fc = x - fa * 0.5;
  const fb = 1 - fa - fc;
  return [fa, fb, fc];
}
const INSIDE_EPS = 0.006;
function insideAt(x, y) {
  const [fa, fb, fc] = xyToBary(x, y);
  return fa >= -INSIDE_EPS && fb >= -INSIDE_EPS && fc >= -INSIDE_EPS;
}

// Columns: set these to your data's column names (proportions that sum to 100)
const CLAY = 'Clay (%)'; // role: component_a
const SAND = 'Sand (%)'; // role: component_b
const SILT = 'Silt (%)'; // role: component_c

// Data: simulated soil-texture composition, one object per sediment sample.
// Replace this block with your own records, one object per row.
const data = (() => {
  let state = 7;
  const rand = () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // (fa=clay fraction, fb=sand fraction, fc=silt fraction)
  const clusters = [
    { fa: 0.1, fb: 0.65, fc: 0.25, n: 480, spread: 0.065 }, // sandy loam
    { fa: 0.3, fb: 0.15, fc: 0.55, n: 420, spread: 0.07 }, // silty clay loam
    { fa: 0.6, fb: 0.2, fc: 0.2, n: 380, spread: 0.06 }, // clay
  ];
  const clampMin = 0.01;
  const rows = [];
  clusters.forEach(({ fa, fb, fc, n, spread }) => {
    const [ccx, ccy] = baryToXY(fa, fb, fc);
    for (let i = 0; i < n; i++) {
      let [pa, pb, pc] = xyToBary(ccx + gaussian() * spread, ccy + gaussian() * spread);
      pa = Math.max(pa, clampMin);
      pb = Math.max(pb, clampMin);
      pc = Math.max(pc, clampMin);
      const s = pa + pb + pc;
      rows.push({ [CLAY]: (100 * pa) / s, [SAND]: (100 * pb) / s, [SILT]: (100 * pc) / s });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const SUBTITLE_TEXT = `Simulated soil-texture composition — ${data.length.toLocaleString('en-US')} sediment samples, Gaussian KDE overlay`;
const points = data
  .filter((d) => d[CLAY] != null && d[SAND] != null && d[SILT] != null)
  .map((d) => {
    const total = d[CLAY] + d[SAND] + d[SILT];
    return baryToXY(d[CLAY] / total, d[SAND] / total, d[SILT] / total);
  });

// --- Kernel density estimate over a regular grid covering the triangle -----
const NX = 96;
const dx = 1 / NX;
const NY = Math.ceil(H_UNIT / dx);
const gx = Array.from({ length: NX + 1 }, (_, i) => i * dx);
const gy = Array.from({ length: NY + 1 }, (_, j) => j * dx);

const BANDWIDTH = 0.06;
const TWO_BW2 = 2 * BANDWIDTH * BANDWIDTH;
function kdeAt(x, y) {
  let sum = 0;
  for (let k = 0; k < points.length; k++) {
    const ddx = x - points[k][0];
    const ddy = y - points[k][1];
    sum += Math.exp(-(ddx * ddx + ddy * ddy) / TWO_BW2);
  }
  return sum;
}

const density = [];
let maxDensity = 0;
for (let i = 0; i <= NX; i++) {
  density[i] = [];
  for (let j = 0; j <= NY; j++) {
    const val = kdeAt(gx[i], gy[j]);
    density[i][j] = val;
    if (val > maxDensity) maxDensity = val;
  }
}
const normDensity = density.map((col) => col.map((v) => v / maxDensity));

// --- Filled density cells (any cell touching the triangle; a page-colored mask trims the overshoot) -
// Color interpolates continuously with the cell's average density (rather than
// quantizing into discrete bands) so adjacent cells blend smoothly.
const cells = [];
for (let i = 0; i < NX; i++) {
  for (let j = 0; j < NY; j++) {
    const x0 = gx[i],
      x1 = gx[i + 1],
      y0 = gy[j],
      y1 = gy[j + 1];
    if (!insideAt(x0, y0) && !insideAt(x1, y0) && !insideAt(x0, y1) && !insideAt(x1, y1)) continue;
    const avg = (normDensity[i][j] + normDensity[i + 1][j] + normDensity[i][j + 1] + normDensity[i + 1][j + 1]) / 4;
    cells.push({ x0, y0, x1, y1, avg });
  }
}

// --- Contour lines via marching squares (same technique as contour-basic) --
const CONTOUR_LEVELS = [0.25, 0.5, 0.75];
function contourSegments(level) {
  const segs = [];
  for (let i = 0; i < NX; i++) {
    for (let j = 0; j < NY; j++) {
      const a = normDensity[i][j],
        b = normDensity[i + 1][j],
        c = normDensity[i + 1][j + 1],
        d = normDensity[i][j + 1];
      const code = (a >= level ? 1 : 0) | (b >= level ? 2 : 0) | (c >= level ? 4 : 0) | (d >= level ? 8 : 0);
      if (code === 0 || code === 15) continue;

      function ep(x1, y1, v1, x2, y2, v2) {
        const s = (level - v1) / (v2 - v1);
        return [x1 + s * (x2 - x1), y1 + s * (y2 - y1)];
      }

      const eAB = ep(gx[i], gy[j], a, gx[i + 1], gy[j], b);
      const eBC = ep(gx[i + 1], gy[j], b, gx[i + 1], gy[j + 1], c);
      const eCD = ep(gx[i + 1], gy[j + 1], c, gx[i], gy[j + 1], d);
      const eDA = ep(gx[i], gy[j + 1], d, gx[i], gy[j], a);

      const lookup = {
        1: [[eDA, eAB]],
        14: [[eDA, eAB]],
        2: [[eAB, eBC]],
        13: [[eAB, eBC]],
        3: [[eDA, eBC]],
        12: [[eDA, eBC]],
        4: [[eBC, eCD]],
        11: [[eBC, eCD]],
        6: [[eAB, eCD]],
        9: [[eAB, eCD]],
        7: [[eDA, eCD]],
        8: [[eDA, eCD]],
        5: [
          [eDA, eAB],
          [eBC, eCD],
        ],
        10: [
          [eDA, eCD],
          [eAB, eBC],
        ],
      }[code];

      if (lookup) {
        lookup.forEach((seg) => {
          const midx = (seg[0][0] + seg[1][0]) / 2;
          const midy = (seg[0][1] + seg[1][1]) / 2;
          if (insideAt(midx, midy)) segs.push(seg);
        });
      }
    }
  }
  return segs;
}
const contourSegs = CONTOUR_LEVELS.map((level) => contourSegments(level));

// --- Colors: Imprint imprint_seq, fields stops (density cells fill the plot) -
function hexToRgb(h) {
  return [1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16));
}
function rampColor(v) {
  const stops = t.seqFields;
  const k = Math.max(1, stops.findIndex(([p]) => p >= v));
  const [p0, c0] = stops[v >= stops[stops.length - 1][0] ? stops.length - 2 : k - 1];
  const [p1, c1] = stops[v >= stops[stops.length - 1][0] ? stops.length - 1 : k];
  const f = Math.min(1, Math.max(0, (v - p0) / (p1 - p0)));
  const [r0, g0, b0] = hexToRgb(c0);
  const [r1, g1, b1] = hexToRgb(c1);
  return (
    '#' +
    [r0 + f * (r1 - r0), g0 + f * (g1 - g0), b0 + f * (b1 - b0)]
      .map((x) => Math.round(x).toString(16).padStart(2, '0'))
      .join('')
  );
}

// --- Sparse hover layer (native Highcharts tooltip) — subsample the fine ---
// grid rather than one marker per cell, to keep the interactive layer light.
const HOVER_STRIDE = 4;
const hoverPoints = [];
for (let i = 0; i <= NX; i += HOVER_STRIDE) {
  for (let j = 0; j <= NY; j += HOVER_STRIDE) {
    if (!insideAt(gx[i], gy[j])) continue;
    const norm = normDensity[i][j];
    const [fa, fb, fc] = xyToBary(gx[i], gy[j]);
    hoverPoints.push({ x: gx[i], y: gy[j], clay: fa * 100, sand: fb * 100, silt: fc * 100, density: norm * 100 });
  }
}

// --- Fixed chart geometry (square canvas, harness-guaranteed 1200x1200 CSS) -
const W = window.ANYPLOT_SIZE.width;
const H_PX = window.ANYPLOT_SIZE.height;
const MARGIN_LEFT = 80;
const MARGIN_RIGHT = 185;
const MARGIN_TOP_MIN = 155;
const MARGIN_BOTTOM_MIN = 95;
const PLOT_W = W - MARGIN_LEFT - MARGIN_RIGHT;
const PLOT_H = PLOT_W * H_UNIT;
const V_SLACK = H_PX - MARGIN_TOP_MIN - PLOT_H - MARGIN_BOTTOM_MIN;
const MARGIN_TOP = MARGIN_TOP_MIN + V_SLACK / 2;
const MARGIN_BOTTOM = MARGIN_BOTTOM_MIN + V_SLACK / 2;
const CHART_MARGIN = [MARGIN_TOP, MARGIN_RIGHT, MARGIN_BOTTOM, MARGIN_LEFT];
const HOVER_RADIUS = (dx * PLOT_W * HOVER_STRIDE) / 2 * 0.85;

const drawn = [];
function clearDrawn() {
  drawn.forEach((el) => {
    try {
      el.destroy();
    } catch (_err) {
      // already removed
    }
  });
  drawn.length = 0;
}

function drawTernary() {
  const chart = this;
  clearDrawn();
  const r = chart.renderer;
  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  const toPx = (xu, yu) => [xAxis.toPixels(xu, false), yAxis.toPixels(yu, false)];
  const baryPx = (fa, fb, fc) => toPx(fc + fa * 0.5, fa * H_UNIT);

  // Filled density cells (KDE heatmap overlay, continuous color per cell).
  const cellGroup = r.g('density-cells').add();
  cells.forEach(({ x0, y0, x1, y1, avg }) => {
    const [px0] = toPx(x0, 0);
    const [px1] = toPx(x1, 0);
    const [, py0] = toPx(0, y0);
    const [, py1] = toPx(0, y1);
    r.rect(Math.min(px0, px1), Math.min(py0, py1), Math.abs(px1 - px0), Math.abs(py1 - py0))
      .attr({ fill: rampColor(avg), 'shape-rendering': 'crispEdges', stroke: rampColor(avg), 'stroke-width': 0.6 })
      .add(cellGroup);
  });
  drawn.push(cellGroup);

  // Mask: page color outside the triangle (even-odd hole) trims the cells to its edges.
  const mApex = baryPx(1, 0, 0);
  const mLeft = baryPx(0, 1, 0);
  const mRight = baryPx(0, 0, 1);
  const pad = 30;
  drawn.push(
    r
      .path([
        'M', mLeft[0] - pad, mApex[1] - pad, 'L', mRight[0] + pad, mApex[1] - pad,
        'L', mRight[0] + pad, mLeft[1] + pad, 'L', mLeft[0] - pad, mLeft[1] + pad, 'Z',
        'M', mApex[0], mApex[1], 'L', mLeft[0], mLeft[1], 'L', mRight[0], mRight[1], 'Z',
      ])
      .attr({ fill: t.pageBg, 'fill-rule': 'evenodd' })
      .add()
  );

  // Ternary gridlines (drawn over the opaque density cells with the translucent grid token,
  // so they stay visible where the density is high).
  const gridGroup = r.g('ternary-gridlines').add();
  [0.2, 0.4, 0.6, 0.8].forEach((k) => {
    [
      [baryPx(k, 1 - k, 0), baryPx(k, 0, 1 - k)],
      [baryPx(1 - k, k, 0), baryPx(0, k, 1 - k)],
      [baryPx(1 - k, 0, k), baryPx(0, 1 - k, k)],
    ].forEach(([p1, p2]) => {
      r.path(['M', p1[0], p1[1], 'L', p2[0], p2[1]])
        .attr({ stroke: t.grid, 'stroke-width': 1 })
        .add(gridGroup);
    });
  });
  drawn.push(gridGroup);

  // Contour lines at key density levels.
  const contourGroup = r.g('contour-lines').add();
  CONTOUR_LEVELS.forEach((level, li) => {
    contourSegs[li].forEach(([p1, p2]) => {
      const [x1p, y1p] = toPx(p1[0], p1[1]);
      const [x2p, y2p] = toPx(p2[0], p2[1]);
      // Page-colored halo under an ink line: readable on any fill of the ramp.
      r.path(['M', x1p, y1p, 'L', x2p, y2p])
        .attr({ stroke: t.pageBg, 'stroke-width': 4, opacity: 0.55 })
        .add(contourGroup);
      r.path(['M', x1p, y1p, 'L', x2p, y2p])
        .attr({ stroke: t.ink, 'stroke-width': 1.5 })
        .add(contourGroup);
    });
  });
  drawn.push(contourGroup);

  // Triangle outline, on top so it stays crisp against the density fill.
  const apex = baryPx(1, 0, 0);
  const baseLeft = baryPx(0, 1, 0);
  const baseRight = baryPx(0, 0, 1);
  drawn.push(
    r
      .path(['M', apex[0], apex[1], 'L', baseLeft[0], baseLeft[1], 'L', baseRight[0], baseRight[1], 'Z'])
      .attr({ stroke: t.inkSoft, 'stroke-width': 2.5, fill: 'none' })
      .add()
  );

  // Edge tick labels — each edge scales the component opposite its far vertex.
  [0.2, 0.4, 0.6, 0.8].forEach((k) => {
    const label = `${Math.round(k * 100)}`;
    const leftTick = baryPx(k, 1 - k, 0);
    drawn.push(
      r
        .text(label, leftTick[0] - 10, leftTick[1] + 4)
        .attr({ align: 'right' })
        .css({ color: t.inkSoft, fontSize: '13px' })
        .add()
    );
    const rightTick = baryPx(1 - k, 0, k);
    drawn.push(
      r
        .text(label, rightTick[0] + 10, rightTick[1] + 4)
        .attr({ align: 'left' })
        .css({ color: t.inkSoft, fontSize: '13px' })
        .add()
    );
    const bottomTick = baryPx(0, k, 1 - k);
    drawn.push(
      r
        .text(label, bottomTick[0], bottomTick[1] + 24)
        .attr({ align: 'center' })
        .css({ color: t.inkSoft, fontSize: '13px' })
        .add()
    );
  });

  // Vertex labels.
  drawn.push(
    r
      .text(CLAY, apex[0], apex[1] - 28)
      .attr({ align: 'center' })
      .css({ color: t.ink, fontSize: '17px', fontWeight: '600' })
      .add()
  );
  drawn.push(
    r
      .text(SAND, baseLeft[0], baseLeft[1] + 56)
      .attr({ align: 'center' })
      .css({ color: t.ink, fontSize: '17px', fontWeight: '600' })
      .add()
  );
  drawn.push(
    r
      .text(SILT, baseRight[0], baseRight[1] + 56)
      .attr({ align: 'center' })
      .css({ color: t.ink, fontSize: '17px', fontWeight: '600' })
      .add()
  );

  // Vertical colorbar (core Highcharts has no colorAxis module loaded).
  const barLeft = chart.plotLeft + chart.plotWidth + 60;
  const barTop = chart.plotTop + 20;
  const barWidth = 26;
  const barHeight = chart.plotHeight - 40;
  drawn.push(
    r
      .rect(barLeft, barTop, barWidth, barHeight)
      .attr({
        fill: {
          linearGradient: { x1: 0, y1: 1, x2: 0, y2: 0 },
          stops: t.seqFields,
        },
        stroke: t.inkSoft,
        'stroke-width': 1,
      })
      .add()
  );
  drawn.push(
    r
      .text('Sample', barLeft, barTop - 26)
      .attr({ align: 'left' })
      .css({ color: t.inkSoft, fontSize: '14px', fontWeight: '500' })
      .add()
  );
  drawn.push(
    r
      .text('density', barLeft, barTop - 10)
      .attr({ align: 'left' })
      .css({ color: t.inkSoft, fontSize: '14px', fontWeight: '500' })
      .add()
  );
  drawn.push(
    r
      .text('High', barLeft + barWidth + 10, barTop + 12)
      .attr({ align: 'left' })
      .css({ color: t.inkSoft, fontSize: '13px' })
      .add()
  );
  drawn.push(
    r
      .text('Low', barLeft + barWidth + 10, barTop + barHeight)
      .attr({ align: 'left' })
      .css({ color: t.inkSoft, fontSize: '13px' })
      .add()
  );
}

// --- Chart -------------------------------------------------------------
Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  chart: {
    type: 'scatter',
    backgroundColor: 'transparent',
    animation: false,
    style: { fontFamily: 'inherit' },
    margin: CHART_MARGIN,
    events: { load: drawTernary, redraw: drawTernary },
  },
  credits: { enabled: false },
  title: { text: TITLE_TEXT, style: { color: t.ink, fontSize: '22px', fontWeight: '600' } },
  subtitle: { text: SUBTITLE_TEXT, style: { color: t.inkSoft, fontSize: '14px' } },
  xAxis: { visible: false, min: 0, max: 1, lineWidth: 0, tickWidth: 0, gridLineWidth: 0 },
  yAxis: { visible: false, min: 0, max: H_UNIT, lineWidth: 0, tickWidth: 0, gridLineWidth: 0 },
  legend: { enabled: false },
  tooltip: {
    enabled: true,
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    borderRadius: 6,
    style: { color: t.ink, fontSize: '13px' },
    formatter: function () {
      const p = this.point;
      return `<b>${CLAY} ${p.clay.toFixed(0)} · ${SAND} ${p.sand.toFixed(0)} · ${SILT} ${p.silt.toFixed(0)}</b><br/>Relative density: ${p.density.toFixed(0)}%`;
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
        radius: HOVER_RADIUS,
        fillColor: 'rgba(0,0,0,0.001)',
        lineWidth: 0,
        states: { hover: { enabled: false } },
      },
    },
  },
  series: [{ type: 'scatter', name: 'Composition', data: hoverPoints }],
});
