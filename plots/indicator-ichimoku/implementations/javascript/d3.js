// anyplot.ai
// indicator-ichimoku: Ichimoku Cloud Technical Indicator Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-05

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 188, bottom: 58, left: 80 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Imprint palette — semantic color choices for financial data
const BULL   = "#009E73";  // Imprint pos 1, bullish / up candles
const BEAR   = "#AE3030";  // Imprint semantic red, bearish / down candles
const TENKAN = "#C475FD";  // Imprint pos 2, Tenkan-sen (conversion line)
const KIJUN  = "#4467A3";  // Imprint pos 3, Kijun-sen (base line)
const CHIKOU = "#BD8233";  // Imprint pos 4, Chikou Span (lagging)

// Constants: the standard Ichimoku parameters
const TENKAN_N = 9, KIJUN_N = 26, SPAN_B_N = 52, SHIFT = 26;
const TICKER = "NVTX";
const WEEKEND = [0, 6];  // getUTCDay() values of Sunday and Saturday

// Columns: set these to your data's column names
const DATE = "Trading Date (business days)";  // role: date
const OPEN = "Open ($)";  // role: open
const HIGH = "High ($)";  // role: high
const LOW = "Low ($)";  // role: low
const CLOSE = "Close ($)";  // role: close

// Data: replace this block with your own records, one object per row
const data = (() => {
    // Deterministic LCG — no seeded RNG in the browser
    let seed = 42;
    const lcg = () => {
        seed = (seed * 1664525 + 1013904223) >>> 0;
        return seed / 0x100000000;
    };
    const rows = [];
    let price = 140;
    let drift = 0;
    let day = Date.UTC(2023, 9, 20);  // business days (Mon-Fri) from here
    for (let i = 0; i < 252; i++) {
        drift = drift * 0.93 + (lcg() - 0.5) * 1.3;
        price = Math.max(85, price + drift + (lcg() - 0.5) * 3);
        const spread = 1 + lcg() * 3.5;
        const o = price;
        const h = o + lcg() * spread;
        const l = o - lcg() * spread;
        const c = l + lcg() * (h - l);
        rows.push({
            [DATE]: new Date(day).toISOString().slice(0, 10),
            [OPEN]: o, [HIGH]: h, [LOW]: l, [CLOSE]: c,
        });
        do { day += 864e5; } while (WEEKEND.includes(new Date(day).getUTCDay()));
    }
    return rows;
})();

// Plot: reads only data and the constants above
const rows = data.map((d, i) => ({
    i, date: new Date(d[DATE]), o: d[OPEN], h: d[HIGH], l: d[LOW], c: d[CLOSE],
}));
const n = rows.length;
const candles = rows.filter(r => [r.o, r.h, r.l, r.c].every(v => v != null && isFinite(v)));

// Midpoint of the highest high and lowest low over a window ending at row i
function mid(i, win) {
    if (i < win - 1) return null;
    const w = rows.slice(i - win + 1, i + 1);
    const hi = d3.max(w, r => r.h), lo = d3.min(w, r => r.l);
    return hi == null || lo == null ? null : (hi + lo) / 2;
}

const tenkanLine = rows.map((r, i) => ({ i, v: mid(i, TENKAN_N) }));
const kijunLine = rows.map((r, i) => ({ i, v: mid(i, KIJUN_N) }));
const spanBRaw = rows.map((r, i) => mid(i, SPAN_B_N));

// Senkou Span A and B: plotted SHIFT periods into the future
const cloudPts = rows
    .map((r, i) => {
        const tk = tenkanLine[i].v, kj = kijunLine[i].v, b = spanBRaw[i];
        return tk == null || kj == null || b == null ? null : { i: i + SHIFT, a: (tk + kj) / 2, b };
    })
    .filter(Boolean);

// Chikou Span: current close shifted SHIFT periods into the past
const chikou = rows.slice(SHIFT)
    .map((r, k) => ({ i: k, v: r.c }))
    .filter(p => p.v != null && isFinite(p.v));

// Trading calendar: the data's dates, extended by SHIFT business days for the cloud's future stretch
const dates = rows.map(r => r.date);
for (let k = 0; k < SHIFT; k++) {
    let d = new Date(dates[dates.length - 1].getTime() + 864e5);
    while (WEEKEND.includes(d.getUTCDay())) d = new Date(d.getTime() + 864e5);
    dates.push(d);
}
const fmtDate = d3.utcFormat("%b %d, %Y");

// Scales — x covers the data range plus the future cloud periods
const X_TOTAL = n + SHIFT;
const x = d3.scaleLinear().domain([0, X_TOTAL]).range([0, iw]);
const xMid = i => x(i + 0.5);
const candleW = Math.max(1.5, (x(1) - x(0)) * 0.72);

const allY = [
    ...candles.flatMap(d => [d.h, d.l]),
    ...cloudPts.flatMap(d => [d.a, d.b]),
    ...tenkanLine.map(d => d.v),
    ...kijunLine.map(d => d.v),
    ...chikou.map(d => d.v),
];
const yLo = d3.min(allY), yHi = d3.max(allY);
const y = d3.scaleLinear()
    .domain([yLo - (yHi - yLo) * 0.04, yHi + (yHi - yLo) * 0.04])
    .range([ih, 0])
    .nice();

// SVG root
const svg = d3.select("#container")
    .append("svg").attr("width", width).attr("height", height);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Clip path keeps candles and indicator lines within the chart area
svg.append("defs").append("clipPath").attr("id", "chartClip")
    .append("rect").attr("width", iw).attr("height", ih + 1);

// Y gridlines (subtle)
y.ticks(6).forEach(v => {
    g.append("line")
        .attr("x1", 0).attr("x2", iw)
        .attr("y1", y(v)).attr("y2", y(v))
        .attr("stroke", t.grid).attr("stroke-width", 1);
});

// Cloud — segment into bullish (Span A > B) and bearish (Span B > A) regions
const bullSegs = [], bearSegs = [];
if (cloudPts.length > 0) {
    let seg = [cloudPts[0]];
    let wasBull = cloudPts[0].a >= cloudPts[0].b;
    for (let i = 1; i < cloudPts.length; i++) {
        const pt = cloudPts[i];
        const isBull = pt.a >= pt.b;
        if (isBull !== wasBull) {
            const prev = cloudPts[i - 1];
            const tCross = (prev.a - prev.b) / ((prev.a - prev.b) - (pt.a - pt.b));
            const cv = prev.a + tCross * (pt.a - prev.a);
            seg.push({ i: prev.i + tCross, a: cv, b: cv });
            (wasBull ? bullSegs : bearSegs).push(seg);
            seg = [{ i: prev.i + tCross, a: cv, b: cv }, pt];
            wasBull = isBull;
        } else {
            seg.push(pt);
        }
    }
    (wasBull ? bullSegs : bearSegs).push(seg);
}

const areaGen = d3.area().x(d => xMid(d.i)).y0(d => y(d.a)).y1(d => y(d.b));

for (const seg of bullSegs) {
    g.append("path").datum(seg).attr("d", areaGen)
        .attr("fill", BULL).attr("fill-opacity", 0.22).attr("stroke", "none");
}
for (const seg of bearSegs) {
    g.append("path").datum(seg).attr("d", areaGen)
        .attr("fill", BEAR).attr("fill-opacity", 0.22).attr("stroke", "none");
}

// Span A and Span B boundary lines (dashed, inside cloud)
const lineGen = d3.line().defined(d => d.v != null && isFinite(d.v)).x(d => xMid(d.i)).y(d => y(d.v));

g.append("path")
    .datum(cloudPts.map(d => ({ i: d.i, v: d.a })))
    .attr("d", lineGen).attr("fill", "none")
    .attr("stroke", BULL).attr("stroke-width", 1.5)
    .attr("stroke-opacity", 0.65).attr("stroke-dasharray", "5,3");

g.append("path")
    .datum(cloudPts.map(d => ({ i: d.i, v: d.b })))
    .attr("d", lineGen).attr("fill", "none")
    .attr("stroke", BEAR).attr("stroke-width", 1.5)
    .attr("stroke-opacity", 0.65).attr("stroke-dasharray", "5,3");

// Chikou Span — close price shifted back
g.append("path")
    .datum(chikou).attr("d", lineGen).attr("fill", "none")
    .attr("stroke", CHIKOU).attr("stroke-width", 1.5).attr("stroke-opacity", 0.85);

// Candlesticks (clipped to chart area)
const candleG = g.append("g").attr("clip-path", "url(#chartClip)");

candleG.selectAll("line.wick").data(candles).join("line")
    .attr("x1", d => xMid(d.i)).attr("x2", d => xMid(d.i))
    .attr("y1", d => y(d.h)).attr("y2", d => y(d.l))
    .attr("stroke", d => d.c >= d.o ? BULL : BEAR)
    .attr("stroke-width", 1);

candleG.selectAll("rect.body").data(candles).join("rect")
    .attr("x", d => xMid(d.i) - candleW / 2)
    .attr("width", candleW)
    .attr("y", d => y(Math.max(d.o, d.c)))
    .attr("height", d => Math.max(1, Math.abs(y(d.o) - y(d.c))))
    .attr("fill", d => d.c >= d.o ? BULL : BEAR);

// Tenkan-sen and Kijun-sen
g.append("path")
    .datum(tenkanLine).attr("d", lineGen).attr("fill", "none")
    .attr("stroke", TENKAN).attr("stroke-width", 1.5);

g.append("path")
    .datum(kijunLine).attr("d", lineGen).attr("fill", "none")
    .attr("stroke", KIJUN).attr("stroke-width", 2);

// Dashed vertical line marking the forecast boundary
const futureX = x(n);
g.append("line")
    .attr("x1", futureX).attr("x2", futureX)
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.inkSoft).attr("stroke-dasharray", "4,4")
    .attr("stroke-width", 1).attr("stroke-opacity", 0.4);

g.append("text")
    .attr("x", futureX + 5).attr("y", 16)
    .attr("fill", t.inkSoft).style("font-size", "12px").style("font-style", "italic")
    .text("Forecast →");

// Axes
const tickStep = Math.max(1, Math.ceil(X_TOTAL / 10));
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`).call(
    d3.axisBottom(x).tickValues(d3.range(0, X_TOTAL, tickStep)).tickFormat(d => fmtDate(dates[d]))
);
xAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxisG.selectAll("line").attr("stroke", t.grid);
xAxisG.select(".domain").attr("stroke", t.inkSoft);

const yAxisG = g.append("g").call(
    d3.axisLeft(y).ticks(6).tickFormat(d => `$${d.toFixed(0)}`)
);
yAxisG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
yAxisG.selectAll("line").attr("stroke", t.grid);
yAxisG.select(".domain").attr("stroke", t.inkSoft);

// Axis labels
g.append("text")
    .attr("x", iw / 2).attr("y", ih + 48)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft).style("font-size", "15px")
    .text(DATE);

g.append("text")
    .attr("transform", `translate(${-margin.left + 18},${ih / 2}) rotate(-90)`)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft).style("font-size", "15px")
    .text(`${TICKER} share price ($)`);

// Legend
const legendItems = [
    { type: "rect", color: BULL,   label: "Bullish Candle",  alpha: 1 },
    { type: "rect", color: BEAR,   label: "Bearish Candle",  alpha: 1 },
    { type: "line", color: TENKAN, label: `Tenkan-sen (${TENKAN_N})`, w: 1.5, alpha: 1,    dash: null },
    { type: "line", color: KIJUN,  label: `Kijun-sen (${KIJUN_N})`,   w: 2,   alpha: 1,    dash: null },
    { type: "line", color: CHIKOU, label: "Chikou Span",      w: 1.5, alpha: 0.85, dash: null },
    { type: "line", color: BULL,   label: "Span A",           w: 1.5, alpha: 0.65, dash: "5,3" },
    { type: "line", color: BEAR,   label: "Span B",           w: 1.5, alpha: 0.65, dash: "5,3" },
    { type: "fill", color: BULL,   label: "Bullish Cloud",   alpha: 0.22 },
    { type: "fill", color: BEAR,   label: "Bearish Cloud",   alpha: 0.22 },
];

const lg = g.append("g").attr("transform", `translate(${iw + 14}, 8)`);
const LSP = 23;

legendItems.forEach((item, i) => {
    const ly = i * LSP;
    if (item.type === "line") {
        const ln = lg.append("line")
            .attr("x1", 0).attr("x2", 22).attr("y1", ly).attr("y2", ly)
            .attr("stroke", item.color).attr("stroke-width", item.w || 1.5)
            .attr("stroke-opacity", item.alpha || 1);
        if (item.dash) ln.attr("stroke-dasharray", item.dash);
    } else {
        lg.append("rect")
            .attr("x", 0).attr("y", ly - 6)
            .attr("width", 22).attr("height", 12)
            .attr("fill", item.color)
            .attr("fill-opacity", item.alpha);
    }
    lg.append("text")
        .attr("x", 28).attr("y", ly + 5)
        .attr("fill", t.inkSoft).style("font-size", "14px")
        .text(item.label);
});

// Title
svg.append("text")
    .attr("x", margin.left + iw / 2).attr("y", 50)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "22px").style("font-weight", "600")
    .text("indicator-ichimoku · javascript · d3 · anyplot.ai");
