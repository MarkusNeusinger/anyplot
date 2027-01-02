// anyplot.ai
// stock-event-flags: Stock Chart with Event Flags
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME === "dark" ? "dark" : "light";
const INK_MUTED = THEME === "dark" ? "#A8A79F" : "#6B6A63"; // tertiary text (theme-adaptive, not in token set)

// Constants
const BLACKOUT_TYPE = "earnings"; // the event type that is preceded by a blackout window
const BLACKOUT_LEAD_DAYS = 14; // calendar days before the quarter end at which the blackout window opens
const BLACKOUT_TAIL_ROWS = 2; // trading days after the results at which it closes
const AXIS_STEP = 20; // y-axis bounds snap to this step so the ticks come out evenly spaced
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
// Event type -> display name and Imprint palette position (a type not listed takes the next free position)
const EVENT_TYPES = {
  earnings: { name: "Earnings", position: 1 },
  dividend: { name: "Dividend", position: 2 },
  split: { name: "Stock Split", position: 3 },
  news: { name: "News", position: 5 },
};

// Columns: set these to your data's column names
const DATE = "Trading Date"; // role: date
const CLOSE = "Close Price (USD)"; // role: close
const EVENT_DATE = "Event Date"; // role: event_date
const EVENT_TYPE = "Event Type"; // role: event_type
const EVENT_LABEL = "Event Label"; // role: event_label

// Data: replace this block with your own records, one object per trading day;
// a day with an event also carries its date, type and short label, other days hold null
const data = (() => {
  let state = 42;
  const rand = () => {
    state = (state * 1103515245 + 12345) % 2147483648;
    return state / 2147483648;
  };
  const tradingDays = 220;
  const splitRow = 112;
  const eventsByRow = {
    18: ["earnings", "Q4 Earnings"],
    42: ["dividend", "Div $0.24"],
    70: ["news", "Product Launch"],
    85: ["earnings", "Q1 Earnings"],
    [splitRow]: ["split", "2-for-1 Split"],
    140: ["dividend", "Div $0.12"],
    150: ["earnings", "Q2 Earnings"],
    195: ["news", "Analyst Upgrade"],
  };
  const rows = [];
  const cursor = new Date(Date.UTC(2024, 0, 2));
  let price = 148;
  while (rows.length < tradingDays) {
    const weekday = cursor.getUTCDay();
    if (weekday !== 0 && weekday !== 6) {
      const i = rows.length;
      price = Math.max(24, price + (rand() - 0.5) * 4.4 + 0.06);
      // The 2-for-1 split roughly halves the nominal share price from that day on.
      const close = Number((i >= splitRow ? price * 0.5 : price).toFixed(2));
      const day = cursor.toISOString().slice(0, 10);
      const event = eventsByRow[i];
      rows.push({
        [DATE]: day,
        [CLOSE]: close,
        [EVENT_DATE]: event ? day : null,
        [EVENT_TYPE]: event ? event[0] : null,
        [EVENT_LABEL]: event ? event[1] : null,
      });
    }
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const dayLabel = (iso) => {
  const d = new Date(iso);
  return `${MONTHS[d.getUTCMonth()]} ${d.getUTCDate()}`;
};
const labels = data.map((d) => dayLabel(d[DATE]));
const closes = data.map((d) => d[CLOSE]);
const validCloses = closes.filter((v) => v != null);

// One entry per event, at its row on the date axis and its exact close.
const events = data
  .map((d, row) => ({ row, type: d[EVENT_TYPE], label: d[EVENT_LABEL], close: d[CLOSE] }))
  .filter((e) => e.type != null);

// Type -> color: a known type keeps its palette position, an unknown one takes the next free position.
const typeNames = [...new Set(events.map((e) => e.type))];
const taken = new Set(typeNames.map((k) => EVENT_TYPES[k]?.position).filter((p) => p != null));
let nextFree = 1;
const typeStyle = Object.fromEntries(
  typeNames.map((type) => {
    let position = EVENT_TYPES[type]?.position;
    if (position == null) {
      while (taken.has(nextFree) || nextFree === 0) nextFree += 1;
      position = nextFree;
      taken.add(position);
    }
    return [type, { name: EVENT_TYPES[type]?.name ?? type, color: t.palette[position] }];
  }),
);

// One blackout window per earnings flag: from BLACKOUT_LEAD_DAYS before the last quarter end
// preceding the results to BLACKOUT_TAIL_ROWS trading days after them, cut at the series edges.
const blackouts = events
  .filter((e) => e.type === BLACKOUT_TYPE)
  .map((e) => {
    const day = new Date(data[e.row][DATE]);
    const quarterEnd = Date.UTC(day.getUTCFullYear(), Math.floor(day.getUTCMonth() / 3) * 3, 0);
    const startTime = quarterEnd - BLACKOUT_LEAD_DAYS * 86400000;
    const firstRow = data.findIndex((d) => new Date(d[DATE]).getTime() >= startTime);
    return { start: Math.max(0, firstRow), end: Math.min(data.length - 1, e.row + BLACKOUT_TAIL_ROWS) };
  });

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Axis headroom for flags (reserved space above/below the price line), snapped to round numbers.
const minPrice = Math.min(...validCloses);
const maxPrice = Math.max(...validCloses);
const priceRange = maxPrice - minPrice;
const yMin = Math.floor((minPrice - priceRange * 0.3) / AXIS_STEP) * AXIS_STEP;
const yMax = Math.ceil((maxPrice + priceRange * 0.3) / AXIS_STEP) * AXIS_STEP;

// Sparse series carrying only the event points, at their exact price: an invisible
// dataset so the native Chart.js tooltip can surface event details on hover.
const eventPoints = data.map((d) => (d[EVENT_TYPE] != null ? d[CLOSE] : null));

// Flag text follows its fill: dark ink on light fills, white on dark ones (relative luminance).
const textOn = (hex) => {
  if (typeof hex !== "string" || hex[0] !== "#") return t.ink;
  const [r, g, b] = [1, 3, 5].map((k) => parseInt(hex.slice(k, k + 2), 16) / 255);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.4 ? "#1A1A17" : "#FFFFFF";
};

function drawRoundRect(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}

// Custom plugin: blackout band behind the price, event flags in front of it.
const eventFlagsPlugin = {
  id: "eventFlags",
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.fillStyle = INK_MUTED;
    ctx.globalAlpha = 0.12;
    blackouts.forEach((b) => {
      const xStart = scales.x.getPixelForValue(b.start);
      const xEnd = scales.x.getPixelForValue(b.end);
      ctx.fillRect(xStart, chartArea.top, xEnd - xStart, chartArea.bottom - chartArea.top);
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    events.forEach((event, i) => {
      const style = typeStyle[event.type];
      const xPixel = scales.x.getPixelForValue(event.row);
      const priceY = scales.y.getPixelForValue(event.close);
      const up = i % 2 === 0;
      const far = Math.floor(i / 2) % 2 === 1;

      const flagW = ctx.measureText(event.label).width + 28;
      const flagH = 46;
      const offset = far ? 96 : 24;
      const flagY = up ? chartArea.top + offset : chartArea.bottom - offset - flagH;

      // Dashed connector down to the exact price level for that date.
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = t.inkSoft;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.moveTo(xPixel, up ? flagY + flagH : flagY);
      ctx.lineTo(xPixel, priceY);
      ctx.stroke();
      ctx.setLineDash([]);

      // Anchor dot at the price point.
      ctx.fillStyle = style.color;
      ctx.beginPath();
      ctx.arc(xPixel, priceY, 5, 0, Math.PI * 2);
      ctx.fill();

      // Flag badge with event label.
      ctx.fillStyle = style.color;
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = 2.5;
      drawRoundRect(ctx, xPixel - flagW / 2, flagY, flagW, flagH, 9);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = textOn(style.color);
      ctx.fillText(event.label, xPixel, flagY + flagH / 2);
    });

    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: "Close Price",
        data: closes,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 3,
        pointRadius: 0,
        tension: 0.15,
        fill: false,
      },
      {
        label: "Event Detail",
        data: eventPoints,
        showLine: false,
        pointRadius: 0,
        pointHoverRadius: 9,
        pointHitRadius: 18,
        pointBackgroundColor: "transparent",
        pointBorderColor: "transparent",
      },
    ],
  },
  plugins: [eventFlagsPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 6, bottom: 6, left: 6, right: 18 } },
    plugins: {
      title: {
        display: true,
        text: "stock-event-flags · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      tooltip: {
        callbacks: {
          label: (context) => {
            if (context.dataset.label === "Event Detail") {
              const event = events.find((e) => e.row === context.dataIndex);
              return event ? `${typeStyle[event.type].name}: ${event.label}` : "";
            }
            return `Close: $${context.parsed.y.toFixed(2)}`;
          },
        },
      },
      legend: {
        display: true,
        position: "top",
        onClick: () => {},
        labels: {
          color: t.ink,
          font: { size: 15 },
          usePointStyle: true,
          boxWidth: 12,
          generateLabels: () => [
            { text: "Close Price", fillStyle: t.palette[0], strokeStyle: t.palette[0], fontColor: t.ink, lineWidth: 3, pointStyle: "line" },
            ...typeNames.map((type) => ({
              text: typeStyle[type].name,
              fillStyle: typeStyle[type].color,
              strokeStyle: typeStyle[type].color,
              fontColor: t.ink,
              pointStyle: "rect",
            })),
            ...(blackouts.length
              ? [{ text: "Earnings blackout", fillStyle: INK_MUTED + "40", strokeStyle: INK_MUTED, fontColor: t.ink, lineWidth: 1, pointStyle: "rect" }]
              : []),
          ],
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 }, maxTicksLimit: 10, autoSkip: true },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: yMin,
        max: yMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: AXIS_STEP,
          callback: (value) => `$${value.toFixed(0)}`,
        },
        grid: { color: t.grid },
        title: { display: true, text: CLOSE, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
