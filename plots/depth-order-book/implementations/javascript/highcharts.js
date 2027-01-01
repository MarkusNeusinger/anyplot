// anyplot.ai
// depth-order-book: Order Book Depth Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const PRICE = "Price (USD)"; // role: price
const QUANTITY = "Resting quantity (BTC)"; // role: quantity
const SIDE = "Side"; // role: side

// Seeded LCG for deterministic in-browser randomness
let lcgSeed = 42;
function lcgRand() {
    lcgSeed = (lcgSeed * 1664525 + 1013904223) & 0xffffffff;
    return (lcgSeed >>> 0) / 0x100000000;
}

// One order-book side: 50 levels of $5 outward from the best price, with three large resting walls
function levels(side, best, direction, walls, wallBase) {
    return Array.from({ length: 50 }, (_, i) => {
        const wall = walls.includes(i) ? wallBase + lcgRand() * 2.0 : 0;
        return {
            [PRICE]: best + direction * i * 5,
            [QUANTITY]: 0.4 + i * 0.06 + lcgRand() * 0.9 + wall,
            [SIDE]: side,
        };
    });
}

// Data: BTC/USD order book snapshot near $60,000, one row per price level
const data = [...levels("bid", 59997, -1, [8, 22, 40], 3.8), ...levels("ask", 60003, 1, [10, 24, 37], 3.4)];

// Plot: cumulative quantity per side, accumulated from the best price outward
function cumulative(side, direction) {
    const rows = data.filter((d) => d[SIDE] === side).sort((a, b) => direction * (a[PRICE] - b[PRICE]));
    let total = 0;
    return rows.map((d) => [d[PRICE], (total += d[QUANTITY])]);
}
const sides = [...new Set(data.map((d) => d[SIDE]))];
const meanPrice = (side) => {
    const rows = data.filter((d) => d[SIDE] === side);
    return rows.reduce((sum, d) => sum + d[PRICE], 0) / rows.length;
};
// The side priced lower is the bid side, the other the ask side
const [bidSide, askSide] = sides.sort((a, b) => meanPrice(a) - meanPrice(b));
const bidData = cumulative(bidSide, -1).reverse();
const askData = askSide === undefined ? [] : cumulative(askSide, 1);

const bestBid = bidData.length ? bidData[bidData.length - 1][0] : askData[0][0];
const bestAsk = askData.length ? askData[0][0] : bestBid;
const midPrice = (bestBid + bestAsk) / 2;
const spread = bestAsk - bestBid;
const usd = (v) => "$" + v.toLocaleString("en-US");

const titleText = "depth-order-book · javascript · highcharts · anyplot.ai";

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "area",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        marginRight: 70
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: titleText,
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
    },
    subtitle: {
        text: "BTC/USD · Mid: " + usd(midPrice) + " · Spread: " + usd(spread),
        style: { color: t.inkSoft, fontSize: "14px" }
    },
    xAxis: {
        title: {
            text: PRICE,
            style: { color: t.inkSoft, fontSize: "16px" }
        },
        lineColor: t.inkSoft,
        tickColor: t.inkSoft,
        gridLineColor: t.grid,
        gridLineWidth: 1,
        labels: {
            style: { color: t.inkSoft, fontSize: "14px" },
            formatter: function () {
                return usd(this.value);
            }
        },
        plotLines: [{
            value: midPrice,
            color: t.inkSoft,
            dashStyle: "ShortDash",
            width: 1.5,
            label: {
                text: "Mid " + usd(midPrice),
                style: { color: t.inkSoft, fontSize: "12px" },
                rotation: 0,
                align: "left",
                x: 8,
                y: 30
            }
        }]
    },
    yAxis: {
        title: {
            text: "Cumulative BTC Volume",
            style: { color: t.inkSoft, fontSize: "16px" }
        },
        gridLineColor: t.grid,
        gridLineWidth: 1,
        lineColor: t.inkSoft,
        min: 0,
        labels: {
            style: { color: t.inkSoft, fontSize: "14px" }
        }
    },
    legend: {
        enabled: true,
        itemStyle: { color: t.inkSoft, fontSize: "14px" },
        itemHoverStyle: { color: t.ink }
    },
    tooltip: {
        formatter: function () {
            return (
                "<b>" + this.series.name + "</b><br/>" +
                PRICE + ": " + usd(Math.round(this.x * 100) / 100) + "<br/>" +
                "Cumulative quantity: " + (Math.round(this.y * 100) / 100).toLocaleString("en-US") + " BTC"
            );
        }
    },
    plotOptions: {
        series: { animation: false },
        area: {
            step: "left",
            lineWidth: 2,
            marker: { enabled: false }
        }
    },
    series: [
        {
            name: "Bids (Buy)",
            data: bidData,
            step: "right",
            color: t.palette[0],
            fillColor: {
                linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
                stops: [
                    [0, "rgba(0,158,115,0.42)"],
                    [1, "rgba(0,158,115,0.06)"]
                ]
            }
        },
        {
            name: "Asks (Sell)",
            data: askData,
            color: "#AE3030",
            fillColor: {
                linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
                stops: [
                    [0, "rgba(174,48,48,0.42)"],
                    [1, "rgba(174,48,48,0.06)"]
                ]
            }
        }
    ]
});
