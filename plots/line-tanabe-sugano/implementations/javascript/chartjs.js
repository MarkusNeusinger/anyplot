// anyplot.ai
// line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FIELD = "Δₒ/B"; // role: delta_over_b
const TERM = "term"; // role: term
const ENERGY = "E/B"; // role: energy_over_b
const SPIN_ALLOWED = "spin_allowed"; // role: spin_allowed

// Data
// d² (V³⁺) in an octahedral field at C/B = 4.42. Term energies come from the
// Tanabe-Sugano matrices for d², in units of B with the Racah A dropped and
// Dq = Δo/10: every cubic term is a 1x1 or 2x2 block that is diagonalised
// exactly, so terms of the same symmetry and multiplicity (the two ³T₁g, the
// ¹Eg/¹T₂g pairs) stay as avoided crossings instead of crossing.
const RACAH_C = 4.42;
const eigenvalues = (upper, lower, coupling) => {
    const mean = (upper + lower) / 2;
    const half = Math.hypot((upper - lower) / 2, coupling);
    return [mean - half, mean + half];
};

// ³T₁g: t₂g²(-5B) and t₂g¹eg¹(+4B) mix through 6B; its lower root is the
// ground term for every field strength, so d² has no high-spin/low-spin
// crossover and the diagram needs no crossover line.
const groundTerm = (dq) => eigenvalues(-5 - 8 * dq, 4 + 2 * dq, 6)[0];

const T = 2 * Math.sqrt(3);
const terms = [
    { label: "³T₁g(F)", spinAllowed: true, energy: groundTerm },
    { label: "³T₂g", spinAllowed: true, energy: (dq) => -8 + 2 * dq },
    { label: "³T₁g(P)", spinAllowed: true, energy: (dq) => eigenvalues(-5 - 8 * dq, 4 + 2 * dq, 6)[1] },
    { label: "³A₂g", spinAllowed: true, energy: (dq) => -8 + 12 * dq },
    {
        label: "¹Eg(D)",
        spinAllowed: false,
        energy: (dq) => eigenvalues(1 + 2 * RACAH_C - 8 * dq, 2 * RACAH_C + 12 * dq, T)[0],
    },
    {
        label: "¹Eg(G)",
        spinAllowed: false,
        energy: (dq) => eigenvalues(1 + 2 * RACAH_C - 8 * dq, 2 * RACAH_C + 12 * dq, T)[1],
    },
    {
        label: "¹T₂g(D)",
        spinAllowed: false,
        energy: (dq) => eigenvalues(1 + 2 * RACAH_C - 8 * dq, 2 * RACAH_C + 2 * dq, T)[0],
    },
    {
        label: "¹T₂g(G)",
        spinAllowed: false,
        energy: (dq) => eigenvalues(1 + 2 * RACAH_C - 8 * dq, 2 * RACAH_C + 2 * dq, T)[1],
    },
    { label: "¹T₁g", spinAllowed: false, energy: (dq) => 4 + 2 * RACAH_C + 2 * dq },
    {
        label: "¹A₁g(G)",
        spinAllowed: false,
        energy: (dq) =>
            eigenvalues(10 + 5 * RACAH_C - 8 * dq, 8 + 4 * RACAH_C + 12 * dq, Math.sqrt(6) * (2 + RACAH_C))[0],
    },
    {
        label: "¹A₁g(S)",
        spinAllowed: false,
        energy: (dq) =>
            eigenvalues(10 + 5 * RACAH_C - 8 * dq, 8 + 4 * RACAH_C + 12 * dq, Math.sqrt(6) * (2 + RACAH_C))[1],
    },
];

// Δo/B from 0 to 40 in 321 steps — dense enough to keep avoided crossings smooth
const fieldStrengths = Array.from({ length: 321 }, (_, i) => i / 8);

const data = terms.flatMap((term) =>
    fieldStrengths.map((fieldStrength) => ({
        [FIELD]: fieldStrength,
        [TERM]: term.label,
        [ENERGY]: term.energy(fieldStrength / 10) - groundTerm(fieldStrength / 10),
        [SPIN_ALLOWED]: term.spinAllowed,
    }))
);

// Plot
// Imprint palette positions in order of appearance; spin-allowed terms (the ones
// sharing the ground term's triplet multiplicity, so the strong absorptions) are
// thick and solid, spin-forbidden singlets thin and dashed.
const termNames = [...new Set(data.map((d) => d[TERM]))];
// the two roots of one symmetry share a colour; the y axis tops out at the highest
// spin-allowed curve, so roots that leave that range end where they cross it
const yMax = Math.ceil(Math.max(...data.filter((d) => d[SPIN_ALLOWED]).map((d) => d[ENERGY])) / 10) * 10;
// the singlet roots "¹Eg(D)" and "¹Eg(G)" share one colour; the triplets keep their own
const colorKey = (name) => (name.startsWith("¹") ? name.replace(/\(.\)$/, "") : name);
const families = [...new Set(termNames.map((name) => colorKey(name)))];
const datasets = termNames.map((name) => {
    const rows = data.filter((d) => d[TERM] === name && d[ENERGY] <= yMax);
    return {
        label: name,
        data: rows.map((d) => ({ x: d[FIELD], y: d[ENERGY] })),
        borderColor: t.palette[families.indexOf(colorKey(name))],
        borderWidth: rows[0][SPIN_ALLOWED] ? 6 : 3,
        borderDash: rows[0][SPIN_ALLOWED] ? [] : [13, 10],
        pointRadius: 0,
        // the flat ground term runs along the x axis — let its full stroke draw
        clip: 8,
    };
});
const xMax = Math.max(...data.map((d) => d[FIELD]));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Term symbols sit at the right end of their own curve instead of in a legend;
// labels are nudged apart vertically where curves converge (¹Eg and ¹T₂g end
// ~0.2 E/B apart). The two curves that leave through the top edge before the
// right edge are labelled above the point where they leave.
const termLabels = {
    id: "termLabels",
    afterDatasetsDraw(chart) {
        const { ctx, chartArea, scales } = chart;
        const all = chart.data.datasets.map((dataset) => {
            const end = dataset.data[dataset.data.length - 1];
            return {
                text: dataset.label,
                color: dataset.borderColor,
                x: scales.x.getPixelForValue(end.x),
                y: scales.y.getPixelForValue(end.y),
                // a curve that leaves through the top edge is labelled where it leaves
                exitsTop: end.x < xMax,
            };
        });
        const labels = all.filter((label) => !label.exitsTop).sort((a, b) => a.y - b.y);
        labels.forEach((label, i) => {
            if (i > 0) label.y = Math.max(label.y, labels[i - 1].y + 28);
        });

        ctx.save();
        ctx.font = "600 20px Helvetica, Arial, sans-serif";
        labels.forEach((label) => {
            ctx.fillStyle = label.color;
            ctx.textAlign = "left";
            ctx.textBaseline = "middle";
            ctx.fillText(label.text, chartArea.right + 14, label.y);
        });
        all.filter((label) => label.exitsTop).forEach((label) => {
            ctx.fillStyle = label.color;
            ctx.textAlign = "center";
            ctx.textBaseline = "bottom";
            ctx.fillText(label.text, label.x, chartArea.top - 8);
        });
        ctx.restore();
    },
};

new Chart(canvas, {
    type: "line",
    data: { datasets },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        layout: { padding: { right: 120, top: 6, bottom: 6, left: 6 } },
        plugins: {
            title: {
                display: true,
                text: "line-tanabe-sugano · javascript · chartjs · anyplot.ai",
                color: t.ink,
                font: { size: 26, weight: "500" },
                padding: { bottom: 4 },
            },
            subtitle: {
                display: true,
                text: "d² (V³⁺) in Oₕ, C/B = 4.42 · solid: spin-allowed triplets · dashed: spin-forbidden singlets",
                color: t.inkSoft,
                font: { size: 18 },
                padding: { bottom: 48 },
            },
            legend: { display: false },
        },
        scales: {
            x: {
                type: "linear",
                min: 0,
                max: xMax,
                title: { display: true, text: `${FIELD} — reduced ligand-field strength`, color: t.ink, font: { size: 19 } },
                ticks: { color: t.inkSoft, font: { size: 16 }, stepSize: 5, padding: 8 },
                grid: { color: t.grid, tickLength: 0 },
                border: { color: t.grid },
            },
            y: {
                min: 0,
                max: yMax,
                title: { display: true, text: `${ENERGY} — term energy above ground term`, color: t.ink, font: { size: 19 } },
                ticks: { color: t.inkSoft, font: { size: 16 }, stepSize: 10, padding: 8 },
                grid: { color: t.grid, tickLength: 0 },
                border: { color: t.grid },
            },
        },
    },
    plugins: [termLabels],
});
