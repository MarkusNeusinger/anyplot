// anyplot.ai
// line-reaction-coordinate: Reaction Coordinate Energy Diagram
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-24

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COORDINATE = "Reaction Coordinate";  // role: reaction_coordinate
const ENERGY = "Potential Energy (kJ/mol)";  // role: energy

// Data: replace this block with your own records, one object per row
// Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol,
// joined by two smoothstep segments
const data = Array.from({ length: 101 }, (_, i) => {
    const s = i <= 40 ? i / 40 : (i - 40) / 60;
    const smooth = 3 * s * s - 2 * s * s * s;
    const energy = i <= 40 ? 50 + 70 * smooth : 120 - 100 * smooth;
    return { [COORDINATE]: i, [ENERGY]: parseFloat(energy.toFixed(3)) };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[ENERGY] != null);
const energies = rows.map((d) => d[ENERGY]);
const reactant = rows[0][ENERGY];
const product = rows[rows.length - 1][ENERGY];
const peak = Math.max(...energies);
const peakX = rows[energies.indexOf(peak)][COORDINATE];
const xMin = rows[0][COORDINATE];
const xMax = rows[rows.length - 1][COORDINATE];
const activation = peak - reactant;
const enthalpy = product - reactant;
const kj = (v) => `${v < 0 ? "−" : ""}${Math.abs(Math.round(v * 10) / 10)} kJ/mol`;

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "areaspline",
        backgroundColor: "transparent",
        animation: false,
        style: { fontFamily: "inherit" },
        margin: [70, 60, 80, 80],
        plotBorderWidth: 0,
        events: {
            load: function () {
                const renderer = this.renderer;
                const xA = this.xAxis[0];
                const yA = this.yAxis[0];

                const yReactant = yA.toPixels(reactant);
                const yPeak = yA.toPixels(peak);
                const yProduct = yA.toPixels(product);

                // Horizontal positions as shares of the plot width
                const xLeft = xA.left + 0.02 * xA.len;
                const xTS = xA.toPixels(peakX);
                const xRight = xA.left + 0.88 * xA.len;
                const eaX = xA.left + 0.13 * xA.len;
                const dhX = xA.left + 0.74 * xA.len;

                const lw = 1.5;
                const head = 6;

                // Double-headed arrows: Ea (reactant level to peak) and ΔH (reactant level to product level)
                const arrows = [
                    { x: eaX, from: yReactant, to: yPeak, text: `Ea = ${kj(activation)}` },
                    { x: dhX, from: yReactant, to: yProduct, text: `ΔH = ${kj(enthalpy)}` }
                ];
                arrows.forEach((a) => {
                    const dir = Math.sign(a.to - a.from) || 1;
                    renderer.path(["M", a.x, a.from, "L", a.x, a.to])
                        .attr({ stroke: t.ink, "stroke-width": lw })
                        .add();
                    [[a.from, -dir], [a.to, dir]].forEach(([y, d]) => {
                        renderer.path(["M", a.x - head, y - d * head * 1.5, "L", a.x, y, "L", a.x + head, y - d * head * 1.5])
                            .attr({ stroke: t.ink, "stroke-width": lw, fill: "none" })
                            .add();
                    });
                    renderer.text(a.text, a.x + 9, (a.from + a.to) / 2 + 5)
                        .css({ color: t.ink, fontSize: "13px", fontFamily: "inherit" })
                        .add();
                });

                // Direct labels: bold name, energy value below it
                const labels = [
                    { name: "Reactants", value: reactant, x: xLeft, y: yReactant + 24 },
                    { name: "Transition State", value: peak, x: xTS + 8, y: yPeak - 22 },
                    { name: "Products", value: product, x: xRight + 5, y: yProduct + 24 }
                ];
                labels.forEach((l) => {
                    renderer.text(l.name, l.x, l.y)
                        .css({ color: t.ink, fontSize: "14px", fontWeight: "600", fontFamily: "inherit" })
                        .add();
                    renderer.text(kj(l.value), l.x, l.y + 14)
                        .css({ color: t.inkSoft, fontSize: "13px", fontFamily: "inherit" })
                        .add();
                });
            }
        }
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "line-reaction-coordinate · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "22px", fontWeight: "600" }
    },
    xAxis: {
        title: { text: COORDINATE, style: { color: t.inkSoft, fontSize: "16px" } },
        lineColor: t.inkSoft,
        tickLength: 0,
        tickPositions: [],
        min: xMin,
        max: xMax,
        labels: { enabled: false }
    },
    yAxis: {
        title: { text: ENERGY, style: { color: t.inkSoft, fontSize: "16px" } },
        gridLineColor: t.grid,
        lineColor: t.inkSoft,
        labels: { style: { color: t.inkSoft, fontSize: "14px" } },
        min: 0,
        max: peak * 1.2,
        endOnTick: false,
        plotLines: [reactant, product].map((v) => ({
            value: v,
            color: t.inkSoft,
            dashStyle: "ShortDash",
            width: 1.5,
            zIndex: 3
        }))
    },
    legend: { enabled: false },
    tooltip: { enabled: false },
    plotOptions: {
        series: {
            animation: false,
            lineWidth: 3,
            marker: { enabled: false }
        }
    },
    series: [{
        name: ENERGY,
        data: rows.map((d) => [d[COORDINATE], d[ENERGY]]),
        color: t.palette[0],
        fillColor: "rgba(0,158,115,0.10)",
        threshold: null
    }]
});
