// anyplot.ai
// heatmap-polar: Polar Heatmap for Cyclic Two-Dimensional Data
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Day"; // role: radial
const HOUR = "Hour"; // role: angular
const VISITS = "Visits per hour"; // role: value

// Small fixed-seed LCG — the browser has no seeded RNG.
let seed = 42;
const rand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};

const gaussian = (x, mu, sigma) => Math.exp(-((x - mu) ** 2) / (2 * sigma * sigma));

// Data: hourly e-commerce site traffic, one record per day and hour. Weekends
// skew toward leisure browsing (higher overall, broader afternoon peak);
// weekdays peak after office hours.
const dayWeight = { Mon: 0.75, Tue: 0.8, Wed: 0.85, Thu: 0.95, Fri: 1.2, Sat: 1.6, Sun: 1.35 };
const baseVisits = 2200;
const hourName = (hour) => (hour === 0 ? "12am" : hour < 12 ? `${hour}am` : hour === 12 ? "12pm" : `${hour - 12}pm`);

const data = Object.keys(dayWeight).flatMap((day) => {
  const isWeekend = day === "Sat" || day === "Sun";
  return Array.from({ length: 24 }, (_, hour) => {
    const eveningPeak = gaussian(hour, isWeekend ? 14 : 20, isWeekend ? 4.5 : 3);
    const lunchPeak = gaussian(hour, 12, 2);
    const nightFloor = 0.08;
    const intensity = nightFloor + 0.55 * eveningPeak + 0.3 * lunchPeak;
    const noise = 1 + (rand() - 0.5) * 0.16;
    return { [DAY]: day, [HOUR]: hourName(hour), [VISITS]: Math.round(baseVisits * dayWeight[day] * intensity * noise) };
  });
});

// Plot: reads only data and the constants above
const dayLabels = [...new Set(data.map((d) => d[DAY]))];
const hourLabels = [...new Set(data.map((d) => d[HOUR]))];
const visitsOf = (day, hour) => data.find((d) => d[DAY] === day && d[HOUR] === hour)?.[VISITS] ?? null;

const values = data.map((d) => d[VISITS]).filter((v) => v != null);
const valueMin = Math.min(...values);
const valueMax = Math.max(...values);

// --- Color mapping: imprint_seq fields stops (colored cells fill the plot) ---
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const valueToColor = (value) => rampAt(t.seqFields, (value - valueMin) / (valueMax - valueMin || 1));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Rings -------------------------------------------------------------------
// Chart.js stacks doughnut datasets with dataset[0] as the OUTERMOST ring, so
// the render order is reversed relative to dayLabels — Monday (the spec's
// first radial category) must be the LAST dataset to land innermost.
const renderOrder = [...dayLabels].reverse();
const datasets = renderOrder.map((day) => {
  const colors = hourLabels.map((hour) => valueToColor(visitsOf(day, hour)));
  return {
    label: day,
    data: hourLabels.map(() => 1), // equal angular width per hour — color alone carries the value
    backgroundColor: colors,
    hoverBackgroundColor: colors,
    borderColor: t.pageBg,
    hoverBorderColor: t.pageBg,
    borderWidth: 2,
  };
});

const title = "Hourly Website Traffic · heatmap-polar · javascript · chartjs · anyplot.ai";
// Title fontsize scaled from the 67-char baseline (default 22px): round(22 × 67/74) = 20
const titleFontSize = 20;

// --- Chrome plugin: angular hour ticks, radial day-ring labels, colorbar ----
const radialHeatmapChrome = {
  id: "radialHeatmapChrome",
  afterDraw(chart) {
    const { ctx } = chart;
    const outerArcs = chart.getDatasetMeta(0).data; // outermost ring (Sun)
    if (!outerArcs.length) return;
    const cx = outerArcs[0].x;
    const cy = outerArcs[0].y;
    const outerRadius = outerArcs[0].outerRadius;

    ctx.save();

    // Angular tick labels at the 4 cardinal hours (12am/6am/12pm/6pm)
    ctx.font = "500 15px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.fillStyle = t.inkSoft;
    [0, 0.25, 0.5, 0.75].map((f) => Math.floor(f * hourLabels.length)).forEach((hourIdx) => {
      const arc = outerArcs[hourIdx];
      const mid = (arc.startAngle + arc.endAngle) / 2;
      const lx = cx + (outerRadius + 26) * Math.cos(mid);
      const ly = cy + (outerRadius + 26) * Math.sin(mid);
      ctx.textAlign = Math.cos(mid) > 0.3 ? "left" : Math.cos(mid) < -0.3 ? "right" : "center";
      ctx.textBaseline = Math.sin(mid) > 0.3 ? "top" : Math.sin(mid) < -0.3 ? "bottom" : "middle";
      ctx.fillText(hourLabels[hourIdx], lx, ly);
    });

    // Radial ring labels (day names), placed on a spoke between the 12am and
    // 6am ticks so they never collide with the angular labels above.
    const spokeAngle = -Math.PI / 4;
    ctx.font = "600 15px -apple-system, BlinkMacSystemFont, sans-serif";
    renderOrder.forEach((day, ringIdx) => {
      const arc = chart.getDatasetMeta(ringIdx).data[0];
      const midRadius = (arc.innerRadius + arc.outerRadius) / 2;
      const lx = cx + midRadius * Math.cos(spokeAngle);
      const ly = cy + midRadius * Math.sin(spokeAngle);
      const textWidth = ctx.measureText(day).width;

      ctx.globalAlpha = 0.82;
      ctx.fillStyle = t.elevatedBg;
      ctx.beginPath();
      ctx.roundRect(lx - textWidth / 2 - 8, ly - 11, textWidth + 16, 22, 11);
      ctx.fill();
      ctx.globalAlpha = 1;

      ctx.fillStyle = t.ink;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(day, lx, ly);
    });

    // Colorbar legend (imprint_seq) in the bottom margin reserved by layout.padding
    const barWidth = chart.width * 0.34;
    const barHeight = 22;
    const barX = chart.width / 2 - barWidth / 2;
    const barY = chart.height - 78;
    const gradient = ctx.createLinearGradient(barX, 0, barX + barWidth, 0);
    t.seqFields.forEach(([pos, hex]) => gradient.addColorStop(pos, hex));
    ctx.fillStyle = gradient;
    ctx.fillRect(barX, barY, barWidth, barHeight);
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.strokeRect(barX, barY, barWidth, barHeight);

    ctx.font = "500 14px -apple-system, BlinkMacSystemFont, sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "middle";
    ctx.textAlign = "right";
    ctx.fillText(valueMin.toLocaleString(), barX - 10, barY + barHeight / 2);
    ctx.textAlign = "left";
    ctx.fillText(valueMax.toLocaleString(), barX + barWidth + 10, barY + barHeight / 2);

    // Round ticks (1/2/5 x 10^k steps) so a cell color can be read as a value
    const rough = (valueMax - valueMin) / 5;
    const magnitude = 10 ** Math.floor(Math.log10(rough));
    const step = ([1, 2, 5, 10].find((m) => m * magnitude >= rough) ?? 10) * magnitude;
    ctx.strokeStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    for (let v = Math.ceil(valueMin / step) * step; v <= valueMax; v += step) {
      const tx = barX + barWidth * ((v - valueMin) / (valueMax - valueMin));
      ctx.beginPath();
      ctx.moveTo(tx, barY + barHeight);
      ctx.lineTo(tx, barY + barHeight + 5);
      ctx.stroke();
      ctx.fillText(v.toLocaleString("en-US"), tx, barY + barHeight + 8);
    }

    ctx.textBaseline = "middle";
    ctx.fillText(VISITS, barX + barWidth / 2, barY + barHeight + 44);

    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "doughnut",
  data: { labels: hourLabels, datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    cutout: "8%",
    layout: { padding: { top: 10, bottom: 130 } },
    plugins: {
      legend: { display: false },
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: titleFontSize, weight: "500" },
        // Generous bottom padding keeps the 12am tick label (drawn just
        // outside the outer radius) clear of the title text above it.
        padding: { bottom: 100 },
      },
      tooltip: {
        callbacks: {
          title: (items) => {
            const day = renderOrder[items[0].datasetIndex];
            return `${day} · ${hourLabels[items[0].dataIndex]}`;
          },
          label: (item) => {
            const day = renderOrder[item.datasetIndex];
            const value = visitsOf(day, hourLabels[item.dataIndex]);
            return `${value.toLocaleString()} visits`;
          },
        },
      },
    },
  },
  plugins: [radialHeatmapChrome],
});
