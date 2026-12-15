// anyplot.ai
// line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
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
        doubletA1: -2 * dq - 11 + 3 * C - groundTerm,
    };
    // Every root of each doublet block is its own curve; roots are numbered
    // from the lowest, so ²Eg(2) is the second root of the ²Eg block.
    [
        ["doubletE", doubletE],
        ["doubletT1", doubletT1],
        ["doubletT2", doubletT2],
    ].forEach(([block, roots]) => {
        roots.forEach((root, i) => {
            energies[`${block}${i + 1}`] = root - groundTerm;
        });
    });
    for (const [term, energy] of Object.entries(energies)) {
        data.push({ [TERM]: term, [FIELD]: field, [ENERGY]: energy });
    }
}

// Plot: reads only data and the constants above
// Imprint palette order; spin-allowed = the ⁴A₂g ground term's multiplicity.
// Doublet roots of one symmetry share that symmetry's color and are numbered.
const terms = [
    { key: "quartetA2", symbol: "<sup>4</sup>A<sub>2g</sub>", spinAllowed: true, color: 0 },
    { key: "quartetT2", symbol: "<sup>4</sup>T<sub>2g</sub>", spinAllowed: true, color: 1 },
    { key: "quartetT1F", symbol: "<sup>4</sup>T<sub>1g</sub>(F)", spinAllowed: true, color: 2 },
    { key: "quartetT1P", symbol: "<sup>4</sup>T<sub>1g</sub>(P)", spinAllowed: true, color: 3 },
    { key: "doubletA1", symbol: "<sup>2</sup>A<sub>1g</sub>", spinAllowed: false, color: 7 },
];
[
    ["doubletE", "E<sub>g</sub>", 4],
    ["doubletT1", "T<sub>1g</sub>", 5],
    ["doubletT2", "T<sub>2g</sub>", 6],
].forEach(([key, label, color]) => {
    for (let root = 1; data.some((d) => d[TERM] === `${key}${root}`); root++) {
        terms.push({
            key: `${key}${root}`,
            symbol: `<sup>2</sup>${label}${root > 1 ? `(${root})` : ""}`,
            spinAllowed: false,
            color,
        });
    }
});
const fieldMax = Math.max(...data.map((d) => d[FIELD]));
const energyMax = 90;

const curves = terms
    .map((term) => ({
        term,
        curve: data
            .filter((d) => d[TERM] === term.key && d[ENERGY] <= energyMax)
            .map((d) => [d[FIELD], d[ENERGY]]),
    }))
    .filter(({ curve }) => curve.length > 0);
curves.forEach((c) => (c.end = c.curve[c.curve.length - 1]));
// Spread labels apart: right-edge labels vertically (min gap in E/B units),
// labels of curves that leave through the top horizontally (min gap in Δo/B).
const MIN_GAP_Y = 2.6;
const MIN_GAP_X = 2.9;
const spread = (items, key, gap) => {
    const sorted = items.slice().sort((p, q) => p.end[key] - q.end[key]);
    sorted.forEach((c, i) => {
        c.pos = i === 0 ? c.end[key] : Math.max(c.end[key], sorted[i - 1].pos + gap);
    });
    // pull the packed group back toward the true centre of its curves
    const shift =
        sorted.reduce((sum, c) => sum + (c.pos - c.end[key]), 0) / (sorted.length || 1);
    sorted.forEach((c) => (c.pos -= shift));
};
spread(curves.filter((c) => c.end[0] >= fieldMax), 1, MIN_GAP_Y);
spread(curves.filter((c) => c.end[0] < fieldMax), 0, MIN_GAP_X);

const PX_PER_X = 25; // CSS pixels per Δo/B unit in the plot area
const PX_PER_Y = 11; // CSS pixels per E/B unit

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "line",
        backgroundColor: "transparent",
        animation: false,
        marginTop: 120,
        marginRight: 112, // room for the term labels past the right edge
        spacingBottom: 18,
        style: { fontFamily: "inherit" },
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
        max: Math.ceil(energyMax / 10) * 10,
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
    series: curves.map(({ term, curve, end, pos }) => {
        const leavesTop = end[0] < fieldMax;
        return {
            name: term.symbol,
            color: t.palette[term.color],
            lineWidth: term.spinAllowed ? 4 : 2.2,
            dashStyle: term.spinAllowed ? "Solid" : "ShortDash",
            data: [
                ...curve.slice(0, -1),
                {
                    x: end[0],
                    y: end[1],
                    dataLabels: {
                        enabled: true,
                        useHTML: true,
                        allowOverlap: true,
                        format: "{series.name}",
                        align: leavesTop ? "center" : "left",
                        verticalAlign: leavesTop ? "bottom" : "middle",
                        x: leavesTop ? (pos - end[0]) * PX_PER_X : 12,
                        y: leavesTop ? -4 : -(pos - end[1]) * PX_PER_Y,
                        crop: false,
                        overflow: "allow",
                        style: {
                            color: t.palette[term.color],
                            fontSize: leavesTop ? "15px" : "19px",
                            fontWeight: "600",
                            textOutline: "none",
                        },
                    },
                },
            ],
        };
    }),
});
