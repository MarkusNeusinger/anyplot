// anyplot.ai
// silhouette-basic: Silhouette Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DANCEABILITY = "Danceability (0-100)"; // role: samples
const ENERGY = "Energy (0-100)";
const CLUSTER = "Cluster"; // role: cluster_labels
const SILHOUETTE = "Silhouette coefficient"; // role: silhouette_values

// Data: replace this block with your own records, one object per row
// 144 invented songs by danceability and energy, k-means with k = 3; each
// song's silhouette coefficient is computed from the points and their labels.
const data = (() => {
  const K = 3;
  // No seeded RNG in the browser: a tiny fixed-seed LCG keeps the sample deterministic.
  let seed = 7;
  const nextRandom = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return (seed + 0.5) / 4294967296;
  };
  const nextNormal = () => Math.sqrt(-2 * Math.log(nextRandom())) * Math.cos(2 * Math.PI * nextRandom());
  const clamp = (v) => Math.round(Math.max(0, Math.min(100, v)) * 10) / 10;

  // Three styles of song: tight, medium and loose
  const styles = [
    { count: 52, dance: 82, energy: 86, spread: 5 },
    { count: 50, dance: 44, energy: 76, spread: 9 },
    { count: 42, dance: 52, energy: 40, spread: 17 },
  ];
  const points = [];
  styles.forEach((s) => {
    for (let i = 0; i < s.count; i++) {
      points.push([clamp(s.dance + nextNormal() * s.spread), clamp(s.energy + nextNormal() * s.spread)]);
    }
  });
  const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

  // k-means (Lloyd) from a farthest-first start
  const centers = [points[0]];
  while (centers.length < K) {
    const gap = (p) => Math.min(...centers.map((c) => dist(p, c)));
    centers.push(points.reduce((best, p) => (gap(p) > gap(best) ? p : best)));
  }
  let labels = points.map(() => -1);
  for (let step = 0; step < 100; step++) {
    const next = points.map((p) => centers.reduce((best, c, k) => (dist(p, c) < dist(p, centers[best]) ? k : best), 0));
    if (next.every((l, i) => l === labels[i])) break;
    labels = next;
    centers.forEach((_, k) => {
      const members = points.filter((_, i) => labels[i] === k);
      if (members.length) {
        centers[k] = [members.reduce((s, p) => s + p[0], 0) / members.length, members.reduce((s, p) => s + p[1], 0) / members.length];
      }
    });
  }

  // Silhouette s = (b - a) / max(a, b); a cluster of one scores 0
  const meanDist = (i, k) => {
    const others = points.filter((_, j) => labels[j] === k && j !== i);
    return others.reduce((s, p) => s + dist(points[i], p), 0) / others.length;
  };
  const scores = points.map((_, i) => {
    const own = labels.filter((l) => l === labels[i]).length;
    if (own < 2) return 0;
    const a = meanDist(i, labels[i]);
    const b = Math.min(...[...Array(K).keys()].filter((k) => k !== labels[i] && labels.includes(k)).map((k) => meanDist(i, k)));
    return (b - a) / Math.max(a, b);
  });

  // Number the clusters from the tightest (mean score) to the loosest
  const meanScore = (k) => {
    const s = scores.filter((_, i) => labels[i] === k);
    return s.reduce((x, y) => x + y, 0) / s.length;
  };
  const order = [...Array(K).keys()].sort((p, q) => meanScore(q) - meanScore(p));
  return points.map((p, i) => ({
    [DANCEABILITY]: p[0],
    [ENERGY]: p[1],
    [CLUSTER]: order.indexOf(labels[i]) + 1,
    [SILHOUETTE]: Math.round(scores[i] * 1000) / 1000,
  }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[SILHOUETTE] != null);
const clusterIds = [...new Set(rows.map((d) => d[CLUSTER]))].sort((a, b) => a - b);

// Songs sorted descending within each cluster, one empty slot between clusters
const points = [];
const plotBands = [];
clusterIds.forEach((id, clusterIndex) => {
  const members = rows.filter((d) => d[CLUSTER] === id).sort((a, b) => b[SILHOUETTE] - a[SILHOUETTE]);
  const color = t.palette[clusterIndex % t.palette.length];
  const start = points.length;
  members.forEach((d) => points.push({ y: d[SILHOUETTE], color, cluster: id, dance: d[DANCEABILITY], energy: d[ENERGY] }));
  const clusterAvg = members.reduce((sum, d) => sum + d[SILHOUETTE], 0) / members.length;
  // An uncolored band only anchors the label beside its block
  plotBands.push({
    from: start - 0.5,
    to: points.length - 0.5,
    color: "transparent",
    label: {
      text: `Cluster ${id} · avg ${clusterAvg.toFixed(2)}`,
      align: "right",
      verticalAlign: "bottom",
      x: -10,
      y: -8,
      useHTML: true,
      style: {
        color: t.inkSoft,
        fontSize: "14px",
        background: t.pageBg,
        padding: "2px 6px",
        borderRadius: "3px",
      },
    },
  });
  if (clusterIndex < clusterIds.length - 1) {
    points.push(null);
  }
});

const allScores = rows.map((d) => d[SILHOUETTE]);
const overallAverage = allScores.reduce((sum, v) => sum + v, 0) / allScores.length;
const axisMin = Math.floor(Math.min(...allScores, 0) * 10) / 10 - 0.05;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "bar",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "silhouette-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${rows.length} invented songs by danceability and energy · k-means, k = ${clusterIds.length} · samples sorted by silhouette score within cluster`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    categories: points.map(() => ""),
    labels: { enabled: false },
    lineColor: t.inkSoft,
    tickLength: 0,
    title: { text: "Songs (grouped by cluster)", style: { color: t.inkSoft, fontSize: "16px" } },
    plotBands,
  },
  yAxis: {
    min: axisMin,
    max: 1,
    tickInterval: 0.2,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    title: { text: SILHOUETTE, style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [
      {
        value: 0,
        color: t.grid,
        width: 1,
        zIndex: 4,
      },
      {
        value: overallAverage,
        color: t.ink,
        dashStyle: "Dash",
        width: 2,
        zIndex: 5,
        label: {
          text: `Overall avg ${overallAverage.toFixed(2)}`,
          rotation: 0,
          align: "left",
          verticalAlign: "bottom",
          x: 8,
          y: -24,
          useHTML: true,
          style: {
            color: t.ink,
            fontSize: "14px",
            fontWeight: "600",
            background: t.pageBg,
            padding: "2px 6px",
            borderRadius: "3px",
          },
        },
      },
    ],
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false, pointPadding: 0.05, groupPadding: 0 },
    bar: { borderWidth: 0 },
  },
  tooltip: {
    headerFormat: "",
    pointFormat: `Cluster {point.cluster}<br>${DANCEABILITY}: {point.dance}<br>${ENERGY}: {point.energy}<br>Silhouette score: <b>{point.y:.2f}</b>`,
  },
  series: [
    {
      name: SILHOUETTE,
      data: points,
    },
  ],
});
