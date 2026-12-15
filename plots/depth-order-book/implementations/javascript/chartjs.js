// anyplot.ai
// depth-order-book: Order Book Depth Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Constants
const SIDE_LABEL = { bid: 'Bids (Buy)', ask: 'Asks (Sell)' };

// Columns: set these to your data's column names
const PRICE = 'Price (USD)'; // role: price
const QUANTITY = 'Volume (BTC)'; // role: quantity
const SIDE = 'Side'; // role: side

// Data: replace this block with your own order book levels, one object per row
// (side is "bid" or "ask"); BTC/USD snapshot, mid price $60,000
const BEST_BID = 59995;
const BEST_ASK = 60005;
const TICK = 10;
const N = 50;

// XORshift LCG — deterministic, seed 42
let seed = 42;
const rng = () => {
  seed ^= seed << 13;
  seed ^= seed >> 17;
  seed ^= seed << 5;
  return (seed >>> 0) / 4294967296;
};

// Quantity grows away from the mid price, with a resting-order wall at two distances
const level = (dist) => {
  const base = 0.25 + (dist / N) * 1.8;
  const wall = dist === 15 || dist === 32 ? 3.0 + rng() * 2.0 : 0;
  return base * (0.6 + rng() * 0.7) + wall;
};

// Bids from the worst (lowest) price up to the best bid, then asks from the best ask outward
const bidRows = Array.from({ length: N }, (_, i) => {
  const dist = N - 1 - i;
  return { [PRICE]: BEST_BID - dist * TICK, [QUANTITY]: level(dist), [SIDE]: 'bid' };
});
const askRows = Array.from({ length: N }, (_, i) => ({ [PRICE]: BEST_ASK + i * TICK, [QUANTITY]: level(i), [SIDE]: 'ask' }));
const data = [...bidRows, ...askRows];

// Plot: reads only data and the constants above
// The side with the lower prices is the bid side (left), the other the ask side
const sides = [...new Set(data.map((d) => d[SIDE]))];
const rowsOf = (side) => data.filter((d) => d[SIDE] === side && d[PRICE] != null && d[QUANTITY] != null);
const minPrice = (rows) => Math.min(...rows.map((d) => d[PRICE]));
const [bidSide, askSide] = sides.sort((a, b) => minPrice(rowsOf(a)) - minPrice(rowsOf(b)));
const bids = rowsOf(bidSide).sort((a, b) => b[PRICE] - a[PRICE]);
const asks = askSide === undefined ? [] : rowsOf(askSide).sort((a, b) => a[PRICE] - b[PRICE]);
const bestBid = bids[0][PRICE];
const bestAsk = asks.length ? asks[0][PRICE] : bestBid;
const mid = (bestBid + bestAsk) / 2;
const spread = bestAsk - bestBid;

// Cumulative quantity per side, accumulated from the best price outward
const cumulate = (rows) => {
  let total = 0;
  return rows.map((d) => ({ x: d[PRICE], y: (total += d[QUANTITY]) }));
};
const bidData = cumulate(bids).reverse(); // ascending price for the step line
const askData = cumulate(asks);

const prices = [...bids, ...asks].map((d) => d[PRICE]);
const lo = Math.min(...prices);
const hi = Math.max(...prices);
const pad = Math.round((hi - lo) * 0.06);

const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

const bgPlugin = {
  id: 'bgPlugin',
  beforeDraw(chart) {
    chart.ctx.save();
    chart.ctx.fillStyle = t.pageBg;
    chart.ctx.fillRect(0, 0, chart.width, chart.height);
    chart.ctx.restore();
  },
};

const midLinePlugin = {
  id: 'midLinePlugin',
  afterDatasetsDraw(chart) {
    const { ctx, scales: { x: xs, y: ys } } = chart;
    const mx = xs.getPixelForValue(mid);

    // Dashed vertical line at mid price
    ctx.save();
    ctx.setLineDash([10, 7]);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(mx, ys.top);
    ctx.lineTo(mx, ys.bottom);
    ctx.stroke();
    ctx.restore();

    // Mid price and spread labels with opaque background to avoid line intersection
    ctx.save();
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const padX = 7;

    ctx.font = 'bold 16px sans-serif';
    const midText = '$' + mid.toLocaleString();
    const midW = ctx.measureText(midText).width;
    const midY = ys.top + 24;
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(mx - midW / 2 - padX, midY - 11, midW + padX * 2, 22);
    ctx.fillStyle = t.ink;
    ctx.fillText(midText, mx, midY);

    ctx.font = '14px sans-serif';
    const spreadText = 'Spread: $' + spread.toFixed(2);
    const spreadW = ctx.measureText(spreadText).width;
    const spreadY = ys.top + 49;
    ctx.fillStyle = t.pageBg;
    ctx.fillRect(mx - spreadW / 2 - padX, spreadY - 10, spreadW + padX * 2, 20);
    ctx.fillStyle = t.inkSoft;
    ctx.fillText(spreadText, mx, spreadY);

    ctx.restore();
  },
};

new Chart(canvas, {
  type: 'line',
  data: {
    datasets: [
      {
        label: SIDE_LABEL[bidSide] ?? bidSide,
        data: bidData,
        stepped: 'after',
        fill: 'origin',
        backgroundColor: 'rgba(0,158,115,0.28)',
        borderColor: t.palette[0],
        borderWidth: 2.5,
        pointRadius: 0,
      },
      {
        label: SIDE_LABEL[askSide] ?? askSide,
        data: askData,
        stepped: 'before',
        fill: 'origin',
        backgroundColor: 'rgba(174,48,48,0.28)',
        borderColor: t.palette[4],
        borderWidth: 2.5,
        pointRadius: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    parsing: false,
    plugins: {
      title: {
        display: true,
        text: 'depth-order-book · javascript · chartjs · anyplot.ai',
        color: t.ink,
        font: { size: 22, weight: '500' },
        padding: { top: 20, bottom: 16 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 24,
          padding: 20,
        },
      },
    },
    scales: {
      x: {
        type: 'linear',
        border: { display: false },
        min: Math.floor((lo - pad) / 100) * 100,
        max: Math.ceil((hi + pad) / 100) * 100,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => '$' + Number(v).toLocaleString(),
          stepSize: 100,
        },
        grid: { color: t.grid },
        title: {
          display: true,
          text: PRICE,
          color: t.ink,
          font: { size: 16 },
          padding: { top: 10 },
        },
      },
      y: {
        beginAtZero: true,
        border: { display: false },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => Number(v).toFixed(1) + ' BTC',
          maxTicksLimit: 8,
        },
        grid: { color: t.grid },
        title: {
          display: true,
          text: 'Cumulative ' + QUANTITY,
          color: t.ink,
          font: { size: 16 },
          padding: { bottom: 10 },
        },
      },
    },
  },
  plugins: [bgPlugin, midLinePlugin],
});
