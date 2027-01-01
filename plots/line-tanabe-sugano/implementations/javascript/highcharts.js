// anyplot.ai
// line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TERM = "Term"; // role: term
const FIELD = "Ligand-field strength Δ_o/B"; // role: delta_over_b
const ENERGY = "Term energy E/B"; // role: energy_over_b

// Data: replace this block with your own records, one object per row
// d³ (Cr³⁺) term energies from the Tanabe-Sugano matrices, in units of the
// Racah parameter B (the Racah A, taken as constant, drops out); C/B = 4.5 is
// the usual textbook ratio. Each block is the strong-field matrix over the
// t₂³ / t₂²e / t₂e² / e³ basis states of one symmetry; diagonalizing it keeps
// same-symmetry terms as avoided crossings instead of letting them cross.
// The core Highcharts bundle ships no linear algebra, so a short cyclic-Jacobi
// solver returns the sorted eigenvalues.
const eigenvalues = (matrix) => {
    const n = matrix.length;
    const a = matrix.map((row) => row.slice());

    for (let sweep = 0; sweep < 40; sweep++) {
        let offDiagonal = 0;
        for (let p = 0; p < n; p++) {
            for (let q = p + 1; q < n; q++) offDiagonal += a[p][q] * a[p][q];
        }
        if (offDiagonal < 1e-20) break;

        for (let p = 0; p < n; p++) {
            for (let q = p + 1; q < n; q++) {
                if (a[p][q] === 0) continue;
                const angle = 0.5 * Math.atan2(2 * a[p][q], a[q][q] - a[p][p]);
                const cos = Math.cos(angle);
                const sin = Math.sin(angle);
                for (let k = 0; k < n; k++) {
                    const kp = a[k][p];
                    const kq = a[k][q];
                    a[k][p] = cos * kp - sin * kq;
                    a[k][q] = sin * kp + cos * kq;
                }
                for (let k = 0; k < n; k++) {
                    const pk = a[p][k];
                    const qk = a[q][k];
                    a[p][k] = cos * pk - sin * qk;
                    a[q][k] = sin * pk + cos * qk;
                }
            }
        }
    }
    return a.map((row, i) => row[i]).sort((x, y) => x - y);
};

const C = 4.5;
const SQRT2 = Math.SQRT2;
const SQRT3 = Math.sqrt(3);
const data = [];
for (let field = 0; field <= 40; field += 0.125) {
    const dq = field / 10; // Δ_o/B = 10 Dq/B
    const groundTerm = -12 * dq - 15; // ⁴A₂g(t₂³), the energy zero of the chart

    const quartetT1 = eigenvalues([
        [-2 * dq - 3, 6],
        [6, 8 * dq - 12],
    ]);
    const doubletE = eigenvalues([
        [-12 * dq - 6 + 3 * C, -6 * SQRT2, -3 * SQRT2, 0],
        [-6 * SQRT2, -2 * dq + 8 + 6 * C, 10, SQRT3 * (2 + C)],
        [-3 * SQRT2, 10, -2 * dq - 1 + 3 * C, 2 * SQRT3],
        [0, SQRT3 * (2 + C), 2 * SQRT3, 18 * dq - 8 + 4 * C],
    ]);
    const doubletT1 = eigenvalues([
        [-12 * dq - 6 + 3 * C, -3, 3, 0, -2 * SQRT3],
        [-3, -2 * dq + 3 * C, -3, 3, 3 * SQRT3],
        [3, -3, -2 * dq - 6 + 3 * C, -3, -SQRT3],
        [0, 3, -3, 8 * dq - 6 + 3 * C, 2 * SQRT3],
        [-2 * SQRT3, 3 * SQRT3, -SQRT3, 2 * SQRT3, 8 * dq - 2 + 3 * C],
    ]);
    const doubletT2 = eigenvalues([
        [-12 * dq + 5 * C, -3 * SQRT3, -5 * SQRT3, 4 + 2 * C, 2],
        [-3 * SQRT3, -2 * dq - 6 + 3 * C, 3, -3 * SQRT3, -3 * SQRT3],
        [-5 * SQRT3, 3, -2 * dq + 4 + 3 * C, -SQRT3, SQRT3],
        [4 + 2 * C, -3 * SQRT3, -SQRT3, 8 * dq + 6 + 5 * C, 10],
        [2, -3 * SQRT3, SQRT3, 10, 8 * dq - 2 + 3 * C],
    ]);

    const energies = {
        quartetA2: 0,
        quartetT2: -2 * dq - 15 - groundTerm,
        quartetT1F: quartetT1[0] - groundTerm,
        quartetT1P: quartetT1[1] - groundTerm,
        doubletA2: 37.5 + field, // ²A₂g rises in a straight line, no matrix partner
        doubletA1: -2 * dq - 11 + 3 * C - groundTerm,
    };
    doubletE.forEach((root, i) => (energies[`doubletE${i + 1}`] = root - groundTerm));
    doubletT1.forEach((root, i) => (energies[`doubletT1${i + 1}`] = root - groundTerm));
    doubletT2.forEach((root, i) => (energies[`doubletT2${i + 1}`] = root - groundTerm));
    for (const [term, energy] of Object.entries(energies)) {
        data.push({ [TERM]: term, [FIELD]: field, [ENERGY]: energy });
    }
}

// Plot: reads only data and the constants above
// One Imprint color per symmetry and multiplicity (the two ⁴T₁g share one);
// spin-allowed = the ⁴A₂g ground term's multiplicity.
const sym = (mult, letter, sub) => `<sup>${mult}</sup>${letter}<sub>${sub}g</sub>`;
const terms = [
    { key: "quartetA2", symbol: sym(4, "A", "2"), color: 0, spinAllowed: true },
    { key: "quartetT2", symbol: sym(4, "T", "2"), color: 1, spinAllowed: true },
    { key: "quartetT1F", symbol: sym(4, "T", "1") + "(F)", color: 2, spinAllowed: true },
    { key: "quartetT1P", symbol: sym(4, "T", "1") + "(P)", color: 2, spinAllowed: true },
    ...[1, 2, 3, 4].map((n) => ({ key: `doubletE${n}`, symbol: sym(2, "E", "") + `(${n})`, color: 3 })),
    ...[1, 2, 3, 4, 5].map((n) => ({ key: `doubletT1${n}`, symbol: sym(2, "T", "1") + `(${n})`, color: 4 })),
    ...[1, 2, 3, 4, 5].map((n) => ({ key: `doubletT2${n}`, symbol: sym(2, "T", "2") + `(${n})`, color: 5 })),
    { key: "doubletA1", symbol: sym(2, "A", "1"), color: 6 },
    { key: "doubletA2", symbol: sym(2, "A", "2"), color: 7 },
];
const yTop = 90;
const fieldMax = Math.max(...data.map((d) => d[FIELD]));

// Each curve as points; a curve that leaves the top edge gets its exit point by
// interpolation, otherwise its label stands at the right edge.
const anchors = terms.map((term) => {
    const curve = data.filter((d) => d[TERM] === term.key).map((d) => [d[FIELD], d[ENERGY]]);
    const out = curve.findIndex((p) => p[1] > yTop);
    if (out < 0) return { edge: "right", x: curve[curve.length - 1][0], y: curve[curve.length - 1][1] };
    const [x0, y0] = curve[out - 1];
    const [x1, y1] = curve[out];
    return { edge: "top", x: x0 + ((yTop - y0) / (y1 - y0)) * (x1 - x0), y: yTop };
});

// Push sorted positions apart to at least gap, keeping their mean in place.
const spread = (wanted, gap) => {
    const order = wanted.map((v, i) => i).sort((p, q) => wanted[p] - wanted[q]);
    const placed = order.map((i) => wanted[i]);
    for (let pass = 0; pass < 60; pass++) {
        for (let k = 1; k < placed.length; k++) {
            const short = gap - (placed[k] - placed[k - 1]);
            if (short > 0) {
                placed[k - 1] -= short / 2;
                placed[k] += short / 2;
            }
        }
    }
    const result = [];
    order.forEach((i, k) => (result[i] = placed[k]));
    return result;
};

// Labels and leader lines are drawn once the plot area is laid out.
const placeLabels = (chart) => {
    const { plotLeft, plotTop, plotWidth, plotHeight } = chart;
    const px = (v) => plotLeft + (v / fieldMax) * plotWidth;
    const py = (v) => plotTop + plotHeight - (v / yTop) * plotHeight;
    const styleFor = (term) => ({ color: t.palette[term.color], fontSize: "19px", fontWeight: "600" });

    const right = anchors.map((a, i) => i).filter((i) => anchors[i].edge === "right");
    const rightY = spread(right.map((i) => py(anchors[i].y)), 27);
    right.forEach((i, k) => {
        const term = terms[i];
        const x = plotLeft + plotWidth + 14;
        chart.renderer
            .path(["M", px(anchors[i].x), py(anchors[i].y), "L", x - 3, rightY[k]])
            .attr({ stroke: t.palette[term.color], "stroke-width": 1, opacity: 0.8, zIndex: 3 })
            .add();
        chart.renderer.text(term.symbol, x, rightY[k] + 7, true).css(styleFor(term)).attr({ zIndex: 4 }).add();
    });

    const top = anchors.map((a, i) => i).filter((i) => anchors[i].edge === "top");
    const topX = spread(top.map((i) => px(anchors[i].x)), 78);
    top.forEach((i, k) => {
        const term = terms[i];
        const lead = plotTop - 6;
        chart.renderer
            .path(["M", px(anchors[i].x), plotTop, "L", topX[k], lead])
            .attr({ stroke: t.palette[term.color], "stroke-width": 1, opacity: 0.8, zIndex: 3 })
            .add();
        const label = chart.renderer.text(term.symbol, topX[k], lead - 9, true).css(styleFor(term)).attr({ zIndex: 4 }).add();
        const box = label.getBBox();
        label.attr({ x: topX[k] - box.width / 2 });
    });
};

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "line",
        backgroundColor: "transparent",
        animation: false,
        marginRight: 120, // room for the term labels past the right edge
        marginTop: 130, // room for the labels above the top edge
        spacingBottom: 18,
        style: { fontFamily: "inherit" },
        events: { load() { placeLabels(this); } },
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
        text: "line-tanabe-sugano · javascript · highcharts · anyplot.ai",
        style: { color: t.ink, fontSize: "24px", fontWeight: "600" },
    },
    subtitle: {
        useHTML: true,
        text:
            "d<sup>3</sup> (Cr<sup>3+</sup>), octahedral · C/B = 4.5 · " +
            "solid = spin-allowed, dashed = spin-forbidden",
        style: { color: t.inkSoft, fontSize: "16px" },
    },
    xAxis: {
        min: 0,
        max: fieldMax,
        tickInterval: 5,
        lineColor: t.grid,
        tickColor: t.grid,
        gridLineWidth: 1,
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "15px" } },
        title: {
            useHTML: true,
            text: "Ligand-field strength Δ<sub>o</sub>/B",
            style: { color: t.inkSoft, fontSize: "17px" },
        },
    },
    yAxis: {
        min: 0,
        max: yTop,
        tickInterval: 10,
        lineWidth: 0,
        gridLineColor: t.grid,
        labels: { style: { color: t.inkSoft, fontSize: "15px" } },
        title: {
            text: "Term energy E/B",
            style: { color: t.inkSoft, fontSize: "17px" },
        },
    },
    legend: { enabled: false },
    tooltip: {
        useHTML: true,
        headerFormat: "",
        pointFormat:
            "<b>{series.name}</b><br>Δ<sub>o</sub>/B {point.x:.1f} · E/B {point.y:.1f}",
        backgroundColor: t.elevatedBg,
        borderColor: t.grid,
        style: { color: t.ink, fontSize: "14px" },
    },
    plotOptions: {
        series: {
            animation: false,
            marker: { enabled: false },
            states: { inactive: { opacity: 1 } },
        },
    },
    series: terms.map((term) => ({
        name: term.symbol,
        color: t.palette[term.color],
        lineWidth: term.spinAllowed ? 4 : 2.2,
        dashStyle: term.spinAllowed ? "Solid" : "ShortDash",
        data: data.filter((d) => d[TERM] === term.key).map((d) => [d[FIELD], d[ENERGY]]),
    })),
});
