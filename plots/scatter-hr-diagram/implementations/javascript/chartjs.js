// anyplot.ai
// scatter-hr-diagram: Hertzsprung-Russell Diagram
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Constants
// Spectral colours follow the spec's convention (blue O/B, white A, yellow F/G,
// orange K, red M). Imprint has no literal white or orange, so each group takes
// its closest Imprint analogue: cyan for "white", the amber anchor for yellow
// and ochre for orange (documented semantic exception, style guide
// "Domain conventions"). Order is the spectral sequence, hot to cool.
const SPECTRAL_GROUPS = [
  { label: "O/B", types: ["O", "B"], color: t.palette[2] },
  { label: "A", types: ["A"], color: t.palette[5] },
  { label: "F/G", types: ["F", "G"], color: t.amber, outlined: true },
  { label: "K", types: ["K"], color: t.palette[3] },
  { label: "M", types: ["M"], color: t.palette[4] },
];
const SUN_NAME = "Sun";
const T_SUN = 5778; // K
const T_STEP = 5000; // K between x ticks

// Columns: set these to your data's column names
const TEMP = "Surface temperature (K)"; // role: temperature
const LUM = "Luminosity (L☉)"; // role: luminosity
const TYPE = "Spectral type"; // role: spectral_type
const NAME = "Star name"; // role: star_name
const REGION = "Region"; // role: region

// Data: replace this block with your own records, one object per star
const data = (() => {
  let s = 88172645;
  const rng = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rng(), 1e-6);
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * rng());
  };
  const spectralType = (k) =>
    k >= 30000 ? "O" : k >= 10000 ? "B" : k >= 7500 ? "A" : k >= 6000 ? "F" : k >= 5200 ? "G" : k >= 3700 ? "K" : "M";
  const star = (temp, lum, region, name = null) => ({
    [TEMP]: temp,
    [LUM]: lum,
    [TYPE]: spectralType(temp),
    [NAME]: name,
    [REGION]: region,
  });
  const population = (n, region, draw) =>
    Array.from({ length: n }, () => {
      const [logT, logL] = draw();
      return star(10 ** logT, 10 ** logL, region);
    });
  const logTSun = Math.log10(5778);

  // Main sequence: piecewise straight in log T / log L through
  // (35,000 K, 100,000 L☉), (10,000 K, 40 L☉), (5,772 K, 1 L☉), (3,000 K, 0.003 L☉).
  const msAnchors = [
    [Math.log10(3000), Math.log10(0.003)],
    [Math.log10(5772), 0],
    [Math.log10(10000), Math.log10(40)],
    [Math.log10(35000), 5],
  ];
  const msLogL = (logT) => {
    const above = msAnchors.findIndex((a) => a[0] > logT);
    const i = above < 0 ? msAnchors.length - 2 : Math.max(0, above - 1);
    const [x0, y0] = msAnchors[i];
    const [x1, y1] = msAnchors[i + 1];
    return y0 + ((logT - x0) / (x1 - x0)) * (y1 - y0);
  };
  const mainSequence = population(140, "main sequence", () => {
    const logT = Math.log10(3000) + rng() * (Math.log10(38000) - Math.log10(3000));
    return [logT, msLogL(logT) + gaussian() * 0.18];
  });
  const redGiants = population(25, "red giants", () => [3.477 + rng() * (3.716 - 3.477), 1.0 + rng() * 2.0]);
  // White dwarfs: a narrow band through (20,000 K, 0.02 L☉) and (10,000 K, 0.0015 L☉)
  const whiteDwarfs = population(20, "white dwarfs", () => {
    const logT = 4.0 + rng() * (Math.log10(26000) - 4.0);
    const logL = Math.log10(0.02) + ((logT - Math.log10(20000)) / Math.log10(0.5)) * (Math.log10(0.0015 / 0.02));
    return [logT, logL + gaussian() * 0.12];
  });
  const supergiants = population(15, "supergiants", () => [3.477 + rng() * (4.477 - 3.477), 4.0 + rng() * 2.0]);

  // Real, notable stars at their catalogued values
  const notable = [
    star(9940, 25.4, "main sequence", "Sirius A"),
    star(3042, 0.0017, "main sequence", "Proxima Centauri"),
    star(3500, 126000, "supergiants", "Betelgeuse"),
    star(12100, 120000, "supergiants", "Rigel"),
    star(25369, 0.0245, "white dwarfs", "Sirius B"),
    star(5778, 1, "main sequence", "Sun"),
  ];
  return [...mainSequence, ...redGiants, ...whiteDwarfs, ...supergiants, ...notable];
})();

// Plot: reads only data and the constants above
const temps = data.map((d) => d[TEMP]);
const lums = data.map((d) => d[LUM]);
const xMin = Math.floor(Math.min(...temps) / 1000) * 1000 - 1000;
const xMax = xMin + Math.ceil((Math.max(...temps) - xMin) / T_STEP) * T_STEP;
const Y_PAD = 0.35; // decades of headroom so no star sits on the frame
const yMin = 10 ** (Math.floor(Math.log10(Math.min(...lums))) - Y_PAD);
const yMax = 10 ** (Math.ceil(Math.log10(Math.max(...lums))) + Y_PAD);

// Marker radius (px) grows linearly with log10 of the stellar radius,
// R ∝ √L / T² (Stefan–Boltzmann), over the range the data spans; no clamping
const logRadius = (d) => Math.log10(Math.sqrt(d[LUM]) * (T_SUN / d[TEMP]) ** 2);
const logRs = data.map(logRadius);
const logRMin = Math.min(...logRs);
const logRMax = Math.max(...logRs);
const R_MIN_PX = 3;
const R_MAX_PX = 17;
const radiusOf = (d) => R_MIN_PX + ((logRadius(d) - logRMin) / (logRMax - logRMin)) * (R_MAX_PX - R_MIN_PX);
const SUN_RADIUS_PX = 13; // enlarged: the Sun's own size would be about 9 px
const lumText = (v) => `${v.toLocaleString("en-US", { minimumSignificantDigits: 2, maximumSignificantDigits: 3 })} L☉`;
// F/G stars get a thin dark outline on the light page
const outlineOf = (group) => (group.outlined && window.ANYPLOT_THEME === "light" ? t.ink : t.pageBg);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Labels are placed by search: the nearest spot to the anchor where the text
// box touches no marker and no earlier label.
const labelPlugin = {
  id: "hrLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea: area } = chart;
    const px = (d) => [scales.x.getPixelForValue(d[TEMP]), scales.y.getPixelForValue(d[LUM])];
    const markers = data.map((d) => ({ d, p: px(d), r: (d[NAME] === SUN_NAME ? SUN_RADIUS_PX + 2 : radiusOf(d)) + 2 }));
    const boxes = [];
    const hitsMarker = (b) =>
      markers.some(({ p, r }) => {
        const nx = Math.max(b.x, Math.min(p[0], b.x + b.w));
        const ny = Math.max(b.y, Math.min(p[1], b.y + b.h));
        return (p[0] - nx) ** 2 + (p[1] - ny) ** 2 < r * r;
      });
    const hitsBox = (b) => boxes.some((o) => b.x < o.x + o.w && o.x < b.x + b.w && b.y < o.y + o.h && o.y < b.y + b.h);
    const inside = (b) => b.x >= area.left + 4 && b.y >= area.top + 4 && b.x + b.w <= area.right - 4 && b.y + b.h <= area.bottom - 4;
    const place = (text, ax, ay, startDist, maxDist, size) => {
      ctx.font = size;
      const w = ctx.measureText(text).width + 8;
      const h = parseInt(size.match(/(\d+)px/)[1], 10) + 6;
      for (let dist = startDist; dist <= maxDist; dist += 6) {
        for (let k = 0; k < 24; k++) {
          const a = (k / 24) * 2 * Math.PI;
          const cx = ax + Math.cos(a) * (dist + (w / 2) * Math.abs(Math.cos(a)));
          const cy = ay + Math.sin(a) * (dist + (h / 2) * Math.abs(Math.sin(a)));
          const b = { x: cx - w / 2, y: cy - h / 2, w, h };
          if (inside(b) && !hitsMarker(b) && !hitsBox(b)) {
            boxes.push(b);
            return { cx, cy, dist };
          }
        }
      }
      return { cx: ax, cy: ay, dist: 0 };
    };

    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    // Notable star names, beside their markers
    for (const { d, p, r } of markers.filter((m) => m.d[NAME] != null)) {
      const pos = place(d[NAME], p[0], p[1], r + 4, 140, "13px sans-serif");
      if (pos.dist > r + 22) {
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(p[0], p[1]);
        ctx.lineTo(pos.cx, pos.cy);
        ctx.stroke();
      }
      ctx.font = "13px sans-serif";
      ctx.fillStyle = t.ink;
      ctx.fillText(d[NAME], pos.cx, pos.cy);
    }

    // Region labels, placed beside the centroid of their own population
    for (const region of [...new Set(data.map((d) => d[REGION]))]) {
      const pts = data.filter((d) => d[REGION] === region);
      const cx = pts.reduce((sum, d) => sum + d[TEMP], 0) / pts.length;
      const cy = 10 ** (pts.reduce((sum, d) => sum + Math.log10(d[LUM]), 0) / pts.length);
      const pos = place(region, scales.x.getPixelForValue(cx), scales.y.getPixelForValue(cy), 0, 260, "italic 17px sans-serif");
      ctx.font = "italic 17px sans-serif";
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(region, pos.cx, pos.cy);
    }
    ctx.restore();
  },
};

new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...SPECTRAL_GROUPS.map((group) => {
        const pts = data.filter((d) => group.types.includes(d[TYPE]) && d[NAME] !== SUN_NAME);
        return {
          label: group.label,
          data: pts.map((d) => ({ x: d[TEMP], y: d[LUM], star: d })),
          backgroundColor: group.color,
          borderColor: outlineOf(group),
          borderWidth: 1,
          radius: pts.map(radiusOf),
          hoverRadius: pts.map(radiusOf),
        };
      }),
      {
        // The Sun: an ink disc with a page-colored halo, so it separates from the neighbors
        label: SUN_NAME,
        order: -1,
        data: data.filter((d) => d[NAME] === SUN_NAME).map((d) => ({ x: d[TEMP], y: d[LUM], star: d })),
        backgroundColor: t.ink,
        borderColor: t.pageBg,
        borderWidth: 4,
        radius: SUN_RADIUS_PX,
        hoverRadius: SUN_RADIUS_PX,
      },
    ],
  },
  plugins: [labelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { right: 36 } },
    plugins: {
      title: {
        display: true,
        text: "Hertzsprung-Russell Diagram · scatter-hr-diagram · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Color = spectral type (O/B blue · A pale cyan · F/G yellow · K orange · M red); marker size grows with the logarithm of the stellar radius, not to scale; Sun enlarged",
        color: t.inkSoft,
        font: { size: 15, style: "italic" },
        padding: { bottom: 8 },
      },
      tooltip: {
        callbacks: {
          title: (items) => items[0].raw.star[NAME] ?? `${items[0].raw.star[REGION]} star`,
          label: (item) => {
            const s = item.raw.star;
            return [`${Math.round(s[TEMP]).toLocaleString("en-US")} K`, lumText(s[LUM])];
          },
        },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, sort: (a, b) => a.datasetIndex - b.datasetIndex },
      },
    },
    scales: {
      x: {
        type: "linear",
        reverse: true,
        min: xMin,
        max: xMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: T_STEP,
          callback: (value) => `${value.toLocaleString("en-US")} K`,
        },
        grid: { color: t.grid },
        title: { display: true, text: "Surface Temperature (K) — hot → cool", color: t.ink, font: { size: 18 } },
        afterBuildTicks: (axis) => {
          axis.ticks = [];
          for (let v = xMin; v <= xMax; v += T_STEP) axis.ticks.push({ value: v });
        },
      },
      y: {
        type: "logarithmic",
        min: yMin,
        max: yMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => (Number.isInteger(Math.log10(value)) ? Number(value).toLocaleString("en-US", { maximumFractionDigits: 4 }) : ""),
        },
        grid: { color: t.grid },
        title: { display: true, text: "Luminosity (L☉, log scale)", color: t.ink, font: { size: 18 } },
      },
    },
  },
});
