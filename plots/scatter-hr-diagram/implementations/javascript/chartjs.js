// anyplot.ai
// scatter-hr-diagram: Hertzsprung-Russell Diagram
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Constants
// The spec asks for conventional spectral colors (blue O/B, white A, yellow F/G,
// orange K, red M). Imprint has no white or orange, so each group takes the
// closest Imprint hue: cyan for white, ochre for yellow, the amber anchor for
// orange (a secondary use of the warning anchor, chosen only because no
// orange exists), matte red for red. A semantic exception of the style guide;
// groups outside this map fall back to a palette position.
const SPECTRAL_GROUP = { O: "O/B", B: "O/B", F: "F/G", G: "F/G" };
const GROUP_COLOR = { "O/B": t.palette[2], A: t.palette[5], "F/G": t.palette[3], K: t.amber, M: t.palette[4] };
const SUN_NAME = "Sun";
// Marker radius follows each region's real relative stellar size
const REGION_RADIUS = { "main sequence": 5, "red giants": 11, supergiants: 15, "white dwarfs": 4 };
const DEFAULT_RADIUS = 5;
// Region label offsets in px from the population's centroid; "top" anchors the
// label above the population's highest marker instead
const REGION_LABEL = {
  "main sequence": { dx: 20, dy: -62 },
  "red giants": { top: true },
  supergiants: { dx: -60, dy: 38 },
  "white dwarfs": { dx: 0, dy: 22 },
};
const DEFAULT_LABEL = { dx: 0, dy: -24 };

// Columns: set these to your data's column names
const TEMPERATURE = "Surface temperature (K)"; // role: temperature
const LUMINOSITY = "Luminosity (L☉)"; // role: luminosity
const SPECTRAL_TYPE = "Spectral type"; // role: spectral_type
const STAR_NAME = "Star name"; // role: star_name
const REGION = "Region"; // role: region

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Fixed-seed LCG + Box-Muller keeps the sample reproducible
  let s = 88172645;
  const rng = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  const gaussian = () => {
    const u1 = Math.max(rng(), 1e-6);
    const u2 = rng();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };
  // Spectral type follows from surface temperature
  const spectralType = (tempK) => {
    if (tempK >= 30000) return "O";
    if (tempK >= 10000) return "B";
    if (tempK >= 7500) return "A";
    if (tempK >= 6000) return "F";
    if (tempK >= 5200) return "G";
    if (tempK >= 3700) return "K";
    return "M";
  };
  const star = (temperature, luminosity, region, name = null) => ({
    [TEMPERATURE]: temperature,
    [LUMINOSITY]: luminosity,
    [SPECTRAL_TYPE]: spectralType(temperature),
    [STAR_NAME]: name,
    [REGION]: region,
  });

  const logTSun = Math.log10(5778);
  const mainSequence = Array.from({ length: 140 }, () => {
    const logT = 3.477 + rng() * (4.602 - 3.477);
    return star(10 ** logT, 10 ** (4.0 * (logT - logTSun) + gaussian() * 0.22), "main sequence");
  });
  const redGiants = Array.from({ length: 25 }, () => {
    const logT = 3.477 + rng() * (3.716 - 3.477);
    return star(10 ** logT, 10 ** (1.0 + rng() * 2.0), "red giants");
  });
  const whiteDwarfs = Array.from({ length: 20 }, () => {
    const logT = 3.903 + rng() * (4.602 - 3.903);
    return star(10 ** logT, 10 ** (-4.3 + rng() * 2.6), "white dwarfs");
  });
  const supergiants = Array.from({ length: 15 }, () => {
    const logT = 3.477 + rng() * (4.477 - 3.477);
    return star(10 ** logT, 10 ** (4.0 + rng() * 2.0), "supergiants");
  });
  // Real, notable stars
  const notable = [
    star(9940, 25.4, "main sequence", "Sirius A"),
    star(3042, 0.0017, "main sequence", "Proxima Centauri"),
    star(3500, 126000, "supergiants", "Betelgeuse"),
    star(12100, 120000, "supergiants", "Rigel"),
    star(25000, 0.0025, "white dwarfs", "Sirius B"),
    star(5778, 1, "main sequence", SUN_NAME),
  ];
  return [...mainSequence, ...redGiants, ...whiteDwarfs, ...supergiants, ...notable];
})();

// Plot: reads only data and the constants above
const groupOf = (d) => SPECTRAL_GROUP[d[SPECTRAL_TYPE]] ?? d[SPECTRAL_TYPE];
const radiusOf = (d) => REGION_RADIUS[d[REGION]] ?? DEFAULT_RADIUS;
const sun = data.find((d) => d[STAR_NAME] === SUN_NAME);
const stars = data.filter((d) => d !== sun);
const groups = [...new Set(stars.map(groupOf))];
const temps = data.map((d) => d[TEMPERATURE]);
const regions = [...new Set(data.map((d) => d[REGION]).filter((r) => r != null))];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Region names and notable-star names are drawn in-plot (color is reserved
// for spectral type), after the markers
const labelPlugin = {
  id: "hrLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();

    ctx.font = "italic 15px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    for (const region of regions) {
      const pts = data.filter((d) => d[REGION] === region);
      const pos = REGION_LABEL[region] ?? DEFAULT_LABEL;
      const cx = pts.reduce((sum, p) => sum + p[TEMPERATURE], 0) / pts.length;
      const cy = 10 ** (pts.reduce((sum, p) => sum + Math.log10(p[LUMINOSITY]), 0) / pts.length);
      const px = scales.x.getPixelForValue(cx) + (pos.dx ?? 0);
      let py = scales.y.getPixelForValue(cy) + (pos.dy ?? 0);
      if (pos.top) {
        const peak = Math.max(...pts.map((p) => p[LUMINOSITY]));
        py = scales.y.getPixelForValue(peak) - Math.max(...pts.map(radiusOf)) - 12;
      }
      ctx.fillText(region, px, py);
    }

    // Names sit beside their marker, clear of its radius, toward the plot's middle
    ctx.font = "12px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "middle";
    const midX = (scales.x.left + scales.x.right) / 2;
    for (const d of data.filter((row) => row[STAR_NAME] != null)) {
      const px = scales.x.getPixelForValue(d[TEMPERATURE]);
      const py = scales.y.getPixelForValue(d[LUMINOSITY]);
      const gap = (d === sun ? 18 : radiusOf(d)) + 5;
      const rightHalf = px > midX;
      ctx.textAlign = rightHalf ? "right" : "left";
      ctx.fillText(d[STAR_NAME], px + (rightHalf ? -gap : gap), py);
    }

    ctx.restore();
  },
};

const groupDatasets = groups.map((group, i) => {
  const pts = stars.filter((d) => groupOf(d) === group);
  return {
    label: group,
    data: pts.map((d) => ({ x: d[TEMPERATURE], y: d[LUMINOSITY] })),
    backgroundColor: GROUP_COLOR[group] ?? t.palette[i],
    borderColor: t.pageBg,
    borderWidth: 1,
    radius: pts.map(radiusOf),
  };
});

// The Sun is drawn last-on-top (order < 0): a ring in ink on a page-colored disc
// lifts it out of the dense F/G band, and the star sits inside the ring
const sunDatasets = sun
  ? [
      {
        label: SUN_NAME,
        data: [{ x: sun[TEMPERATURE], y: sun[LUMINOSITY] }],
        // "star" is a stroke-only shape in Chart.js, so it needs a visible borderColor
        backgroundColor: t.ink,
        borderColor: t.ink,
        borderWidth: 3,
        radius: 12,
        pointStyle: "star",
        order: -2,
      },
      {
        label: "Sun halo",
        data: [{ x: sun[TEMPERATURE], y: sun[LUMINOSITY] }],
        backgroundColor: t.pageBg,
        borderColor: t.ink,
        borderWidth: 2,
        radius: 17,
        order: -1,
      },
    ]
  : [];

new Chart(canvas, {
  type: "scatter",
  data: { datasets: [...groupDatasets, ...sunDatasets] },
  plugins: [labelPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "Hertzsprung-Russell Diagram · scatter-hr-diagram · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 18 },
      },
      subtitle: {
        display: true,
        text: "Color = spectral type (O/B blue · A pale cyan · F/G ochre · K amber · M red) — regions labeled in-plot",
        color: t.inkSoft,
        font: { size: 14, style: "italic" },
        padding: { bottom: 8 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item) => item.text !== "Sun halo",
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        reverse: true,
        min: Math.floor((Math.min(...temps) * 0.9) / 1000) * 1000,
        max: Math.ceil((Math.max(...temps) * 1.02) / 5000) * 5000,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => `${value.toLocaleString("en-US")} K`,
        },
        grid: { color: t.grid },
        title: { display: true, text: `${TEMPERATURE} — hot → cool`, color: t.ink, font: { size: 18 } },
      },
      y: {
        type: "logarithmic",
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => Number(value).toLocaleString("en-US", { maximumFractionDigits: 4 }),
        },
        grid: { color: t.grid },
        title: { display: true, text: `${LUMINOSITY}, log scale`, color: t.ink, font: { size: 18 } },
      },
    },
  },
});
