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
        doubletA1: -2 * dq - 11 + 3 * C - groundTerm,
        doubletA2: -2 * dq + 9 + 3 * C - groundTerm,
    };
    doubletE.forEach((root, i) => (energies[`doubletE${i + 1}`] = root - groundTerm));
    doubletT1.forEach((root, i) => (energies[`doubletT1${i + 1}`] = root - groundTerm));
    doubletT2.forEach((root, i) => (energies[`doubletT2${i + 1}`] = root - groundTerm));
    for (const [term, energy] of Object.entries(energies)) {
        data.push({ [TERM]: term, [FIELD]: field, [ENERGY]: energy });
    }
}

// Plot: reads only data and the constants above
// One Imprint color per symmetry and multiplicity (both ⁴T₁g share one);
// spin-allowed = the ⁴A₂g ground term's multiplicity. Roots of one block are
// told apart by the index or parent term in their label.
const ENERGY_LIMIT = 90; // the y axis ends here; higher curves leave the top edge
const LABEL_SIZE = 18;
const LEADER_GAP = 14; // label distance from the frame on the right
const TOP_GAP = 6; // label distance above the frame at the top
const terms = [
    { key: "quartetA2", color: 0, symbol: "<sup>4</sup>A<sub>2g</sub>", spinAllowed: true },
    { key: "quartetT2", color: 1, symbol: "<sup>4</sup>T<sub>2g</sub>", spinAllowed: true },
    { key: "quartetT1F", color: 2, symbol: "<sup>4</sup>T<sub>1g</sub>(F)", spinAllowed: true },
    { key: "quartetT1P", color: 2, symbol: "<sup>4</sup>T<sub>1g</sub>(P)", spinAllowed: true },
    ...[1, 2, 3, 4].map((n) => ({ key: `doubletE${n}`, color: 3, symbol: `<sup>2</sup>E<sub>g</sub>(${n})` })),
    ...[1, 2, 3, 4, 5].map((n) => ({ key: `doubletT1${n}`, color: 4, symbol: `<sup>2</sup>T<sub>1g</sub>(${n})` })),
    ...[1, 2, 3, 4, 5].map((n) => ({ key: `doubletT2${n}`, color: 5, symbol: `<sup>2</sup>T<sub>2g</sub>(${n})` })),
    { key: "doubletA1", color: 6, symbol: "<sup>2</sup>A<sub>1g</sub>" },
    { key: "doubletA2", color: 7, symbol: "<sup>2</sup>A<sub>2g</sub>" },
].map((term) => ({ spinAllowed: false, ...term }));
const fieldMax = Math.max(...data.map((d) => d[FIELD]));

// Each curve runs to the right edge, or to the point where it crosses the top
// edge of the frame; that end point anchors its label.
const curves = terms
    .map((term) => {
        const points = [];
        let exit = "right";
        for (const d of data.filter((row) => row[TERM] === term.key)) {
            if (d[ENERGY] > ENERGY_LIMIT && points.length) {
                const [x0, y0] = points[points.length - 1];
                const cross = x0 + ((d[FIELD] - x0) * (ENERGY_LIMIT - y0)) / (d[ENERGY] - y0);
                points.push([cross, ENERGY_LIMIT]);
                exit = "top";
                break;
            }
            points.push([d[FIELD], d[ENERGY]]);
        }
        return { ...term, points, exit, end: points[points.length - 1] };
    })
    .filter((curve) => curve.points.length > 1);

// Labels stand at the curve ends with a thin leader line, spread apart where
// they crowd: right-edge labels vertically, top-edge labels horizontally.
function placeLabels() {
    const chart = this;
    if (chart.termLabels) chart.termLabels.destroy();
    const layer = chart.renderer.g("term-labels").attr({ zIndex: 7 }).add();
    chart.termLabels = layer;

    const { plotLeft, plotTop, plotWidth, plotHeight } = chart;
    const frameRight = plotLeft + plotWidth;
    const frameBottom = plotTop + plotHeight;
    const items = curves.map((curve) => {
        const text = chart.renderer
            .text(curve.symbol, 0, 0, true)
            .css({ color: t.palette[curve.color], fontSize: `${LABEL_SIZE}px`, fontWeight: "600" })
            .add(layer);
        const box = text.getBBox();
        return {
            curve,
            text,
            width: box.width,
            x: chart.xAxis[0].toPixels(curve.end[0]),
            y: chart.yAxis[0].toPixels(curve.end[1]),
        };
    });

    // Spread centers along one axis so neighbours keep `gap(a, b)` between them.
    const spread = (list, key, gap, low, high) => {
        list.sort((a, b) => a[key] - b[key]);
        list.forEach((item, i) => {
            item.pos = Math.max(item[key], i ? list[i - 1].pos + gap(list[i - 1], item) : low);
        });
        for (let i = list.length - 1; i >= 0; i--) {
            const limit = i === list.length - 1 ? high : list[i + 1].pos - gap(list[i], list[i + 1]);
            list[i].pos = Math.min(list[i].pos, limit);
        }
    };
    const right = items.filter((item) => item.curve.exit === "right");
    const top = items.filter((item) => item.curve.exit === "top");
    const lineHeight = LABEL_SIZE * 1.3;
    spread(right, "y", () => lineHeight, plotTop + lineHeight / 2, frameBottom);
    if (top.length) {
        const gap = (a, b) => (a.width + b.width) / 2 + 10;
        spread(top, "x", gap, plotLeft + top[0].width / 2, chart.chartWidth - 8 - top[top.length - 1].width / 2);
    }

    for (const item of items) {
        const color = t.palette[item.curve.color];
        let anchor; // where the leader line meets the label
        if (item.curve.exit === "right") {
            anchor = [frameRight + LEADER_GAP - 2, item.pos];
            item.text.attr({ x: frameRight + LEADER_GAP, y: item.pos + LABEL_SIZE * 0.1 });
        } else {
            anchor = [item.pos, plotTop - TOP_GAP + 2];
            item.text.attr({ x: item.pos - item.width / 2, y: plotTop - TOP_GAP - LABEL_SIZE * 0.25 });
        }
        chart.renderer
            .path(["M", item.x, item.y, "L", anchor[0], anchor[1]])
            .attr({ stroke: color, "stroke-width": 1.2, opacity: 0.85 })
            .add(layer);
    }
}

Highcharts.chart("container", {
    palette: { colorScheme: t.theme },
    chart: {
        type: "line",
        backgroundColor: "transparent",
        animation: false,
        marginRight: 120, // room for the term labels past the right edge
        marginTop: 120, // title, subtitle and the row of labels above the frame
        spacingBottom: 18,
        style: { fontFamily: "inherit" },
        events: { render: placeLabels },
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
        max: ENERGY_LIMIT,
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
    series: curves.map((curve) => ({
        name: curve.symbol,
        color: t.palette[curve.color],
        lineWidth: curve.spinAllowed ? 4 : 2.2,
        dashStyle: curve.spinAllowed ? "Solid" : "ShortDash",
        data: curve.points,
    })),
});
