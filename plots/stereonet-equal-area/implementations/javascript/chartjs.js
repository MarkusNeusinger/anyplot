// anyplot.ai
// stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Theme-adaptive chrome (data colours stay constant; only chrome flips)
const PAGE = t.pageBg;
const ELEV = t.elevatedBg;
const INK = t.ink;
const INK_SOFT = t.inkSoft;
const GRID = t.grid;

// Constants: pure formulas and levels of the plot type
const DEG = Math.PI / 180;
const NET_MARGIN = 0.84; // share of the half canvas that the primitive circle takes
const DENSITY_LEVELS = [2, 4, 6, 8]; // Kamb contour levels, in standard deviations
const GN = 161; // density-grid resolution

// Lower-hemisphere equal-area (Schmidt) projection of a line (trend, plunge)
// onto the unit net; north is +y.
const project = (trendDeg, plungeDeg) => {
  const zeta = (90 - plungeDeg) * DEG; // colatitude from the nadir
  const r = Math.SQRT2 * Math.sin(zeta / 2);
  return { x: r * Math.sin(trendDeg * DEG), y: r * Math.cos(trendDeg * DEG) };
};

// Great circle of a plane (dip direction, dip) as projected points.
const planeGreatCircle = (dipDirDeg, dipDeg, n = 360) => {
  const dd = dipDirDeg * DEG;
  const d = dipDeg * DEG;
  const sdir = (dipDirDeg - 90) * DEG; // strike direction
  const u = [Math.sin(sdir), Math.cos(sdir), 0]; // strike line (horizontal)
  const v = [Math.cos(d) * Math.sin(dd), Math.cos(d) * Math.cos(dd), -Math.sin(d)]; // down-dip
  const pts = [];
  for (let i = 0; i <= n; i++) {
    const a = (Math.PI * i) / n;
    const east = Math.cos(a) * u[0] + Math.sin(a) * v[0];
    const north = Math.cos(a) * u[1] + Math.sin(a) * v[1];
    const up = Math.cos(a) * u[2] + Math.sin(a) * v[2];
    pts.push(project((Math.atan2(east, north) / DEG), Math.asin(Math.max(-1, Math.min(1, -up))) / DEG));
  }
  return pts;
};

// Columns: set these to your data's column names
const STRIKE = "Strike (°)"; // role: strike
const DIP = "Dip (°)"; // role: dip
const DIP_DIRECTION = "Dip direction (°)"; // role: dip_direction
const FEATURE = "Feature type"; // role: feature_type

// Data: replace this block with your own measurements, one object per plane
const data = (() => {
  const rows = [];
  // Each cluster mimics a field campaign: a preferred orientation plus scatter.
  let seed = 0x2f6b3c1;
  const rand = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
  const gauss = (mean, sd) => {
    const u1 = Math.max(rand(), 1e-9);
    const u2 = rand();
    return mean + sd * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  const wrap360 = (a) => ((a % 360) + 360) % 360;
  const clusters = [
    { feature: "Bedding", n: 20, dipDir: 118, dip: 24, sdDir: 13, sdDip: 6 },
    { feature: "Joint set", n: 16, dipDir: 207, dip: 79, sdDir: 9, sdDip: 6 },
    { feature: "Fault", n: 12, dipDir: 43, dip: 58, sdDir: 15, sdDip: 8 },
  ];
  clusters.forEach((c) => {
    for (let i = 0; i < c.n; i++) {
      const dipDir = wrap360(gauss(c.dipDir, c.sdDir));
      const dip = Math.max(2, Math.min(88, gauss(c.dip, c.sdDip)));
      rows.push({
        [STRIKE]: Math.round(wrap360(dipDir - 90) * 10) / 10,
        [DIP]: Math.round(dip * 10) / 10,
        [DIP_DIRECTION]: Math.round(dipDir * 10) / 10,
        [FEATURE]: c.feature,
      });
    }
  });
  return rows;
})();

// Plot: reads only data and the constants above
const features = [...new Set(data.map((d) => d[FEATURE]))];
const colorOf = (feature) => t.palette[features.indexOf(feature)] ?? INK_SOFT; // past the palette: neutral
const hexA = (hex, a) => {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
};
// Polylines separated by NaN points, so one dataset draws many curves
const polylines = (curves) => curves.flatMap((c) => [...c, { x: NaN, y: NaN }]);

// Equatorial (Schmidt) reference net, every 10 degrees: meridians are N–S
// striking planes dipping E/W, parallels are small circles about the N–S axis.
const netCurves = [planeGreatCircle(90, 90)];
for (let dip = 10; dip <= 80; dip += 10) {
  netCurves.push(planeGreatCircle(90, dip), planeGreatCircle(270, dip));
}
for (let alpha = 10; alpha <= 170; alpha += 10) {
  const a = alpha * DEG;
  const pts = [];
  for (let i = 0; i <= 360; i++) {
    const b = (Math.PI * i) / 360;
    const east = Math.sin(a) * Math.cos(b);
    const north = Math.cos(a);
    const up = -Math.sin(a) * Math.sin(b);
    pts.push(project(Math.atan2(east, north) / DEG, Math.asin(Math.max(-1, Math.min(1, -up))) / DEG));
  }
  netCurves.push(pts);
}

// Kamb density: poles inside a small counting circle at each net node, in
// standard deviations above a uniform-fabric expectation (Kamb, 1959).
const poleVecs = data.map((d) => {
  const T = (d[DIP_DIRECTION] + 180) * DEG; // the pole is the plane normal
  const P = (90 - d[DIP]) * DEG;
  return [Math.cos(P) * Math.sin(T), Math.cos(P) * Math.cos(T), Math.sin(P)];
});
const N = poleVecs.length;
const KAMB_A = 3 / (N + 3); // counting-circle area fraction (k = 3 sigma)
const COS_RC = 1 - KAMB_A;
const EXPECTED = N * KAMB_A;
const SIGMA = Math.sqrt(N * KAMB_A * (1 - KAMB_A));
const GRID_EXTENT = 1.08; // the grid reaches past the rim; the primitive clips it
const gridPos = Array.from({ length: GN }, (_, k) => -GRID_EXTENT + (2 * GRID_EXTENT * k) / (GN - 1));
const density = new Float64Array(GN * GN);
for (let j = 0; j < GN; j++) {
  for (let i = 0; i < GN; i++) {
    const px = gridPos[i];
    const py = gridPos[j];
    const r = Math.hypot(px, py);
    const zeta = 2 * Math.asin(Math.min(1, Math.min(r, 1) / Math.SQRT2)); // past the rim: the rim value
    const trend = Math.atan2(px, py);
    const node = [Math.sin(zeta) * Math.sin(trend), Math.sin(zeta) * Math.cos(trend), Math.cos(zeta)];
    const count = poleVecs.filter((v) => Math.abs(node[0] * v[0] + node[1] * v[1] + node[2] * v[2]) >= COS_RC).length; // axial data: a pole and its antipode count alike
    density[j * GN + i] = (count - EXPECTED) / SIGMA;
  }
}

// The counts are whole numbers, so the grid is blurred a little to give smooth contours.
for (let pass = 0; pass < 4; pass++) {
  const prev = Float64Array.from(density);
  for (let j = 1; j < GN - 1; j++) {
    for (let i = 1; i < GN - 1; i++) {
      let sum = 0;
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) sum += prev[(j + dj) * GN + i + di];
      density[j * GN + i] = sum / 9;
    }
  }
}

// Marching squares: iso-density segments per level, in net coordinates.
const MS_EDGES = {
  1: [[3, 0]], 2: [[0, 1]], 3: [[3, 1]], 4: [[1, 2]],
  5: [[3, 0], [1, 2]], 6: [[0, 2]], 7: [[3, 2]], 8: [[2, 3]],
  9: [[2, 0]], 10: [[0, 1], [2, 3]], 11: [[2, 1]], 12: [[1, 3]],
  13: [[1, 0]], 14: [[0, 3]],
};
// Point where the level crosses one edge of a grid cell (linear interpolation).
const edgePoint = (level, edge, i, j, v) => {
  const [x0, x1, y0, y1] = [gridPos[i], gridPos[i + 1], gridPos[j], gridPos[j + 1]];
  const [xa, ya, va, xb, yb, vb] = [
    [x0, y0, v[0], x1, y0, v[1]],
    [x1, y0, v[1], x1, y1, v[2]],
    [x1, y1, v[2], x0, y1, v[3]],
    [x0, y1, v[3], x0, y0, v[0]],
  ][edge];
  const f = (level - va) / (vb - va);
  return { x: xa + f * (xb - xa), y: ya + f * (yb - ya) };
};
// Chaikin corner cutting: rounds the stair steps of the counted density.
const smooth = (line) => {
  const out = [line[0]];
  for (let k = 0; k < line.length - 1; k++) {
    const [p, q] = [line[k], line[k + 1]];
    out.push({ x: 0.75 * p.x + 0.25 * q.x, y: 0.75 * p.y + 0.25 * q.y }, { x: 0.25 * p.x + 0.75 * q.x, y: 0.25 * p.y + 0.75 * q.y });
  }
  out.push(line[line.length - 1]);
  return out;
};
// Rounded coordinate key that identifies a shared segment end point.
const pointKey = (p) => `${Math.round(p.x * 1e7)},${Math.round(p.y * 1e7)}`;
// Extend a polyline from one tip through unused segments that share that end point.
const walkChain = (line, forward, segs, ends, used) => {
  for (;;) {
    const tip = forward ? line[line.length - 1] : line[0];
    const next = (ends.get(pointKey(tip)) ?? []).find((k) => !used.has(k));
    if (next === undefined) return;
    used.add(next);
    const [a, b] = segs[next];
    const far = pointKey(a) === pointKey(tip) ? b : a;
    if (forward) line.push(far);
    else line.unshift(far);
  }
};
// Join segments that share an end point into continuous polylines.
const chainSegments = (segs) => {
  const ends = new Map();
  segs.forEach((s, k) => s.forEach((p) => ends.set(pointKey(p), [...(ends.get(pointKey(p)) ?? []), k])));
  const used = new Set();
  const lines = [];
  segs.forEach((s, k) => {
    if (used.has(k)) return;
    used.add(k);
    const line = [s[0], s[1]];
    walkChain(line, true, segs, ends, used);
    walkChain(line, false, segs, ends, used);
    lines.push(line);
  });
  return lines.filter((l) => l.length >= 12).map(smooth).map(smooth);
};
const contourSegments = (level) => {
  const segs = [];
  for (let j = 0; j < GN - 1; j++) {
    for (let i = 0; i < GN - 1; i++) {
      const v = [
        density[j * GN + i],
        density[j * GN + i + 1],
        density[(j + 1) * GN + i + 1],
        density[(j + 1) * GN + i],
      ];
      if (v.some(Number.isNaN)) continue;
      const ci = v.reduce((acc, val, k) => acc | (val > level ? 1 << k : 0), 0);
      (MS_EDGES[ci] || []).forEach(([e1, e2]) => segs.push([edgePoint(level, e1, i, j, v), edgePoint(level, e2, i, j, v)]));
    }
  }
  return chainSegments(segs);
};

const CONTOUR_ALPHA = (idx) => 0.6 + idx * 0.1;
const CONTOUR_WIDTH = (idx) => 2.5 + idx * 0.5;
const lineStyle = { showLine: true, pointRadius: 0, pointHitRadius: 0, tension: 0, fill: false, borderCapStyle: "round", borderJoinStyle: "round" };
const datasets = [
  { ...lineStyle, label: "Equal-area net", data: polylines(netCurves), borderColor: hexA(INK, 0.1), borderWidth: 1, order: 5 },
  ...DENSITY_LEVELS.map((lv, idx) => ({
    ...lineStyle,
    label: `Pole density ${lv}σ`,
    data: polylines(contourSegments(lv)),
    order: 3,
    clipToNet: true,
    borderColor: hexA(INK_SOFT, CONTOUR_ALPHA(idx)),
    borderWidth: CONTOUR_WIDTH(idx),
  })),
  ...features.map((f) => ({
    ...lineStyle,
    label: `${f} great circles`,
    data: polylines(
      data.filter((d) => d[FEATURE] === f).map((d) => planeGreatCircle(d[DIP_DIRECTION], d[DIP])),
    ),
    borderColor: hexA(colorOf(f), 0.9),
    borderWidth: 2.5,
    order: 2,
  })),
  ...features.map((f) => ({
    label: f,
    data: data
      .filter((d) => d[FEATURE] === f)
      .map((d) => ({ ...project(d[DIP_DIRECTION] + 180, 90 - d[DIP]), strike: d[STRIKE], dip: d[DIP] })), // pole to the plane
    backgroundColor: colorOf(f),
    pointBorderColor: PAGE,
    borderWidth: 1.2,
    pointRadius: 5.5,
    pointHoverRadius: 8,
    pointHitRadius: 14, // a generous target for the small poles
    order: 1,
    isPole: true,
  })),
];

// Keep the net round: both scales get the same pixels per unit.
const squareArea = {
  id: "squareArea",
  afterLayout(chart) {
    const a = chart.chartArea;
    const side = Math.min(a.right - a.left, a.bottom - a.top);
    const mx = (a.left + a.right) / 2;
    const my = (a.top + a.bottom) / 2;
    Object.assign(a, { left: mx - side / 2, right: mx + side / 2, top: my - side / 2, bottom: my + side / 2 });
    const { x, y } = chart.scales;
    Object.assign(x, { left: a.left, right: a.right, _startPixel: a.left, _endPixel: a.right, _length: side });
    Object.assign(y, { top: a.top, bottom: a.bottom, _startPixel: a.top, _endPixel: a.bottom, _length: side });
  },
};

// Net card, primitive circle, perimeter ticks and the north arrow
const netChrome = {
  id: "netChrome",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    const R = scales.x.getPixelForValue(1) - cx;
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, R, 0, 2 * Math.PI);
    ctx.fillStyle = ELEV;
    ctx.fill();
    ctx.restore();
  },
  beforeDatasetDraw(chart, args) {
    if (!args.meta._dataset.clipToNet) return;
    const { ctx, scales } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    const R = scales.x.getPixelForValue(1) - cx;
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, R, 0, 2 * Math.PI);
    ctx.clip();
  },
  afterDatasetDraw(chart, args) {
    if (args.meta._dataset.clipToNet) chart.ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    const R = scales.x.getPixelForValue(1) - cx;
    ctx.save();
    ctx.lineCap = "round";
    ctx.beginPath();
    ctx.arc(cx, cy, R, 0, 2 * Math.PI);
    ctx.strokeStyle = INK_SOFT;
    ctx.lineWidth = 2.5;
    ctx.stroke();

    ctx.fillStyle = INK_SOFT;
    ctx.font = '600 18px -apple-system, "Segoe UI", Roboto, sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let az = 0; az < 360; az += 10) {
      const dx = Math.sin(az * DEG);
      const dy = -Math.cos(az * DEG);
      const major = az % 30 === 0;
      const len = major ? 16 : 9;
      ctx.beginPath();
      ctx.moveTo(cx + R * dx, cy + R * dy);
      ctx.lineTo(cx + (R + len) * dx, cy + (R + len) * dy);
      ctx.strokeStyle = INK_SOFT;
      ctx.lineWidth = major ? 2 : 1;
      ctx.stroke();
      if (major && az !== 0) {
        ctx.fillText(String(az).padStart(3, "0"), cx + (R + len + 22) * dx, cy + (R + len + 22) * dy);
      }
    }

    const ny = cy - R - 16;
    ctx.beginPath();
    ctx.moveTo(cx, ny - 13);
    ctx.lineTo(cx - 8, ny + 4);
    ctx.lineTo(cx + 8, ny + 4);
    ctx.closePath();
    ctx.fillStyle = INK;
    ctx.fill();
    ctx.font = '700 22px -apple-system, "Segoe UI", Roboto, sans-serif';
    ctx.fillText("N", cx, ny - 28);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 10 },
    interaction: { mode: "nearest", intersect: true },
    scales: {
      x: { display: false, min: -1 / NET_MARGIN, max: 1 / NET_MARGIN },
      y: { display: false, min: -1 / NET_MARGIN, max: 1 / NET_MARGIN },
    },
    plugins: {
      title: {
        display: true,
        text: "stereonet-equal-area · javascript · chartjs · anyplot.ai",
        color: INK,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 2 },
      },
      subtitle: {
        display: true,
        text: "Lower-hemisphere equal-area net · poles (points) and great circles by feature type",
        color: INK_SOFT,
        font: { size: 16 },
        padding: { bottom: 10 },
      },
      legend: {
        position: "bottom",
        onClick: () => {}, // the legend is a key only: its entries map to several layers
        labels: {
          color: INK,
          font: { size: 18 },
          padding: 16,
          boxWidth: 22,
          boxHeight: 14,
          usePointStyle: true,
          pointStyle: "circle",
          generateLabels: () => [
            ...features.map((f) => ({
              text: f,
              fillStyle: colorOf(f),
              strokeStyle: PAGE,
              lineWidth: 1.2,
              fontColor: INK,
            })),
            ...DENSITY_LEVELS.map((lv, idx) => ({
              text: idx === 0 ? `Pole density ${lv}σ` : `${lv}σ`,
              pointStyle: "line",
              fillStyle: "transparent",
              strokeStyle: hexA(INK_SOFT, CONTOUR_ALPHA(idx)),
              lineWidth: CONTOUR_WIDTH(idx),
              fontColor: INK,
            })),
          ],
        },
      },
      tooltip: {
        filter: (item) => item.dataset.isPole === true,
        displayColors: false,
        backgroundColor: ELEV,
        titleColor: INK,
        bodyColor: INK,
        borderColor: INK_SOFT,
        borderWidth: 1,
        titleFont: { size: 16, weight: "600" },
        callbacks: {
          title: () => "",
          label: (item) => {
            const p = item.raw;
            return `${item.dataset.label}, strike ${Math.round(p.strike) % 360}°, dip ${Math.round(p.dip)}°`;
          },
        },
      },
    },
  },
  plugins: [squareArea, netChrome],
});
