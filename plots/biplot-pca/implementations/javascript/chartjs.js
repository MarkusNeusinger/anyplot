// anyplot.ai
// biplot-pca: PCA Biplot with Scores and Loading Vectors
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FEATURES = ["Temperature", "Pressure", "Humidity", "FlowRate", "Vibration", "ToolWear"]; // role: feature_
const LINE = "Production line"; // role: labels

// Data: process-monitoring measurements across three production lines.
// Each observation is generated from a 2D latent process state (per-line
// offset + shared noise), so the six correlated measurements carry a real
// low-rank structure for PCA to recover. Replace this block with your own
// records, one object per observation.
const data = (() => {
    const records = [];
    const lcg = (seed) => {
        let s = seed >>> 0;
        return () => {
            s = (Math.imul(1664525, s) + 1013904223) >>> 0;
            return s / 4294967296;
        };
    };
    const rand = lcg(42);
    const randn = () => {
        const u1 = Math.max(rand(), 1e-9);
        const u2 = rand();
        return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    };
    const lineNames = ["Line A", "Line B", "Line C"];
    const latentOffsets = [
        [-2.1, 1.1],
        [2.0, 1.0],
        [0.0, -2.2],
    ];
    // [weight on latent1, weight on latent2] per feature
    const weights = [
        [1.0, 0.2],
        [0.9, -0.3],
        [-0.8, 0.4],
        [0.3, 1.0],
        [-0.2, 0.9],
        [0.6, 0.6],
    ];
    const noiseSigma = 0.6;
    const nPerLine = 30;
    lineNames.forEach((name, g) => {
        const [m1, m2] = latentOffsets[g];
        for (let k = 0; k < nPerLine; k++) {
            const latent1 = m1 + randn();
            const latent2 = m2 + randn();
            const record = { [LINE]: name };
            weights.forEach(([a, b], j) => {
                record[FEATURES[j]] = a * latent1 + b * latent2 + noiseSigma * randn();
            });
            records.push(record);
        }
    });
    return records;
})();

// Plot: reads only data and the constants above
// Complete observations only: a row with a missing measurement has no PCA score.
const rows = data.filter((d) => FEATURES.every((f) => d[f] != null && Number.isFinite(d[f])));
const lines = [...new Set(rows.map((d) => d[LINE]))];
const groupIndex = rows.map((d) => lines.indexOf(d[LINE]));
const X = rows.map((d) => FEATURES.map((f) => d[f]));
const n = X.length;
const p = FEATURES.length;

// --- Standardize columns (mean 0, sd 1) -> correlation-based PCA -----------
const means = FEATURES.map((_, j) => X.reduce((s, row) => s + row[j], 0) / n);
const sds = FEATURES.map((_, j) =>
    Math.sqrt(X.reduce((s, row) => s + (row[j] - means[j]) ** 2, 0) / (n - 1)) || 1
);
const Xs = X.map((row) => row.map((v, j) => (v - means[j]) / sds[j]));

// --- Correlation matrix (p x p) ---------------------------------------------
const corr = Array.from({ length: p }, (_, i) =>
    Array.from({ length: p }, (_, j) => Xs.reduce((s, row) => s + row[i] * row[j], 0) / (n - 1))
);

// --- Jacobi eigenvalue algorithm for symmetric matrices ---------------------
const jacobiEigen = (matrix, size) => {
    const a = matrix.map((row) => row.slice());
    const v = Array.from({ length: size }, (_, i) =>
        Array.from({ length: size }, (_, j) => (i === j ? 1 : 0))
    );
    for (let sweep = 0; sweep < 100; sweep++) {
        let offDiag = 0;
        for (let i = 0; i < size; i++) {
            for (let j = i + 1; j < size; j++) offDiag += a[i][j] * a[i][j];
        }
        if (offDiag < 1e-12) break;
        for (let pi = 0; pi < size - 1; pi++) {
            for (let qi = pi + 1; qi < size; qi++) {
                if (Math.abs(a[pi][qi]) < 1e-14) continue;
                const theta = (a[qi][qi] - a[pi][pi]) / (2 * a[pi][qi]);
                const sign = theta >= 0 ? 1 : -1;
                const tVal = sign / (Math.abs(theta) + Math.sqrt(theta * theta + 1));
                const c = 1 / Math.sqrt(tVal * tVal + 1);
                const s = tVal * c;
                const app = a[pi][pi];
                const aqq = a[qi][qi];
                const apq = a[pi][qi];
                a[pi][pi] = c * c * app - 2 * s * c * apq + s * s * aqq;
                a[qi][qi] = s * s * app + 2 * s * c * apq + c * c * aqq;
                a[pi][qi] = 0;
                a[qi][pi] = 0;
                for (let i = 0; i < size; i++) {
                    if (i === pi || i === qi) continue;
                    const aip = a[i][pi];
                    const aiq = a[i][qi];
                    a[i][pi] = c * aip - s * aiq;
                    a[pi][i] = a[i][pi];
                    a[i][qi] = s * aip + c * aiq;
                    a[qi][i] = a[i][qi];
                }
                for (let i = 0; i < size; i++) {
                    const vip = v[i][pi];
                    const viq = v[i][qi];
                    v[i][pi] = c * vip - s * viq;
                    v[i][qi] = s * vip + c * viq;
                }
            }
        }
    }
    return { values: Array.from({ length: size }, (_, i) => a[i][i]), vectors: v };
};

const { values: eigVals, vectors: eigVecs } = jacobiEigen(corr, p);
const order = eigVals.map((_, i) => i).sort((i, j) => eigVals[j] - eigVals[i]);
const [pc1, pc2] = order;
const totalVar = eigVals.reduce((s, v) => s + v, 0);
const varExplained1 = (eigVals[pc1] / totalVar) * 100;
const varExplained2 = (eigVals[pc2] / totalVar) * 100;

// --- Scores: project standardized data onto the top two eigenvectors -------
const scores = Xs.map((row) => [
    row.reduce((s, v, j) => s + v * eigVecs[j][pc1], 0),
    row.reduce((s, v, j) => s + v * eigVecs[j][pc2], 0),
]);

// --- Correlation loadings: eigenvector scaled by sqrt(eigenvalue) ----------
// Each loading lies within the unit circle, representing the correlation
// between the original variable and the principal component.
const loadingsRaw = FEATURES.map((_, j) => [
    eigVecs[j][pc1] * Math.sqrt(eigVals[pc1]),
    eigVecs[j][pc2] * Math.sqrt(eigVals[pc2]),
]);

// Scale loadings so arrow tips reach a comparable magnitude to the score
// cloud, per the spec's "scale loadings appropriately" guidance.
const scoreRadius = Math.max(...scores.map(([x, y]) => Math.sqrt(x * x + y * y)));
const loadingRadius = Math.max(...loadingsRaw.map(([x, y]) => Math.sqrt(x * x + y * y)));
const loadingScale = 2.55;
const loadings = loadingsRaw.map(([x, y]) => [x * loadingScale, y * loadingScale]);

// --- Title (fontsize scaled to length, baseline 67 chars -> 27px) ----------
// Short titles get the full baseline size so they still fill a healthy share
// of the plot width; only titles longer than the 67-char baseline shrink.
const titleText = "biplot-pca · javascript · chartjs · anyplot.ai";
const titleFontSize = titleText.length > 67 ? Math.round((27 * 67) / titleText.length) : 27;

// --- Data storytelling: highlight the most influential loading -------------
// The variable with the largest correlation-loading magnitude drives PC1/PC2
// the most; rendering it in full ink (vs. the muted ink-soft of the rest)
// draws the eye straight to the biplot's key insight.
const loadingMagnitudes = loadingsRaw.map(([x, y]) => Math.sqrt(x * x + y * y));
const dominantLoading = loadingMagnitudes.indexOf(Math.max(...loadingMagnitudes));

// --- Plugins -----------------------------------------------------------------
// Background fill + L-shaped spine frame, combined into one draw plugin
// since both are simple chrome strokes with no shared state.
const chromePlugin = {
    id: "chrome",
    beforeDraw({ ctx, width, height }) {
        ctx.save();
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(0, 0, width, height);
        ctx.restore();
    },
    afterDatasetsDraw({ ctx, chartArea: { top, right, bottom, left } }) {
        ctx.save();
        ctx.strokeStyle = t.inkSoft;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(left, top);
        ctx.lineTo(left, bottom);
        ctx.moveTo(left, bottom);
        ctx.lineTo(right, bottom);
        ctx.stroke();
        ctx.restore();
    },
};

// Equal units on both axes: one PC1 unit is as long as one PC2 unit, so the
// plot area is made square by padding its longer side, once, after layout.
const squarePlugin = {
    id: "square",
    afterLayout(chart) {
        const { left, right, top, bottom } = chart.chartArea;
        const w = right - left;
        const h = bottom - top;
        if (chart.squared || Math.abs(w - h) < 1) return;
        chart.squared = true;
        const d = Math.abs(w - h) / 2;
        const pad = chart.options.layout.padding;
        if (w > h) {
            pad.left += d;
            pad.right += d;
        } else {
            pad.top += d;
            pad.bottom += d;
        }
        chart.update("none");
    },
};

// Unit circle (scaled) as a reference for correlation-loading magnitude.
const unitCirclePlugin = {
    id: "unitCircle",
    afterDatasetsDraw({ ctx, scales: { x: xs, y: ys } }) {
        const cx = xs.getPixelForValue(0);
        const cy = ys.getPixelForValue(0);
        const radius = Math.abs(xs.getPixelForValue(loadingScale) - cx);
        ctx.save();
        ctx.strokeStyle = t.inkSoft;
        ctx.setLineDash([10, 8]);
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.arc(cx, cy, radius, 0, Math.PI * 2);
        ctx.stroke();
        ctx.restore();
    },
};

// Loading arrows + variable labels, drawn from the origin outward. The
// dominant loading (largest correlation magnitude) renders in full ink with
// a heavier stroke and bolder label so the eye lands on the variable that
// drives the components the most, before scanning the rest — a chrome-only
// emphasis that doesn't reuse a data (group) color.
const circleRadius = (xs) => Math.abs(xs.getPixelForValue(loadingScale) - xs.getPixelForValue(0));
const loadingArrowPlugin = {
    id: "loadingArrows",
    afterDatasetsDraw({ ctx, scales: { x: xs, y: ys } }) {
        const originX = xs.getPixelForValue(0);
        const originY = ys.getPixelForValue(0);
        ctx.save();
        loadings.forEach(([lx, ly], i) => {
            const isDominant = i === dominantLoading;
            const arrowColor = isDominant ? t.ink : t.inkSoft;
            const tipX = xs.getPixelForValue(lx);
            const tipY = ys.getPixelForValue(ly);
            const angle = Math.atan2(tipY - originY, tipX - originX);
            const headLen = 12;

            ctx.strokeStyle = arrowColor;
            ctx.fillStyle = arrowColor;
            ctx.lineWidth = isDominant ? 3 : 2;

            ctx.beginPath();
            ctx.moveTo(originX, originY);
            ctx.lineTo(tipX, tipY);
            ctx.stroke();

            ctx.beginPath();
            ctx.moveTo(tipX, tipY);
            ctx.lineTo(
                tipX - headLen * Math.cos(angle - Math.PI / 7),
                tipY - headLen * Math.sin(angle - Math.PI / 7)
            );
            ctx.lineTo(
                tipX - headLen * Math.cos(angle + Math.PI / 7),
                tipY - headLen * Math.sin(angle + Math.PI / 7)
            );
            ctx.closePath();
            ctx.fill();

            ctx.font = isDominant ? `700 16px ${Chart.defaults.font.family}` : `600 15px ${Chart.defaults.font.family}`;
            ctx.fillStyle = t.ink;
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            // Name just beyond the tip, and beyond the circle line where the tip reaches it.
            const ux = Math.cos(angle);
            const uy = Math.sin(angle);
            const radius = circleRadius(xs);
            const base = Math.max(Math.hypot(tipX - originX, tipY - originY), radius);
            const textW = ctx.measureText(FEATURES[i]).width;
            const textH = 20;
            const pts = scores.map(([sx, sy]) => [xs.getPixelForValue(sx), ys.getPixelForValue(sy)]);
            // A spot is free when no score marker touches the label box and the
            // circle line stays clear of it.
            const isFree = (cx, cy) => {
                const hitsPoint = pts.some(
                    ([px, py]) =>
                        Math.abs(px - cx) < textW / 2 + 12 && Math.abs(py - cy) < textH / 2 + 12
                );
                const edge = [-1, 0, 1].flatMap((a) => [-1, 0, 1].map((b) => [cx + (a * textW) / 2, cy + (b * textH) / 2]));
                const hitsCircle = edge.some(([ex, ey]) => Math.abs(Math.hypot(ex - originX, ey - originY) - radius) < 6);
                return !hitsPoint && !hitsCircle;
            };
            let spot = null;
            for (const gap of [14, 26, 40]) {
                for (const side of [0, 1, -1, 2, -2]) {
                    const reach = base + gap;
                    const cx = originX + ux * reach + (ux * textW) / 2 - uy * side * 16;
                    const cy = originY + uy * reach + uy * 14 + ux * side * 16;
                    if (!spot && isFree(cx, cy)) spot = [cx, cy];
                }
            }
            if (!spot) spot = [originX + ux * (base + 14) + (ux * textW) / 2, originY + uy * (base + 14) + uy * 14];
            ctx.fillText(FEATURES[i], spot[0], spot[1]);
        });
        ctx.restore();
    },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
    type: "scatter",
    data: {
        datasets: lines.map((label, g) => ({
            label,
            data: scores
                .map((s, i) => ({ s, i }))
                .filter(({ i }) => groupIndex[i] === g)
                .map(({ s }) => ({ x: s[0], y: s[1] })),
            backgroundColor: t.palette[g] + "cc",
            borderColor: t.pageBg,
            borderWidth: 1,
            pointRadius: 8,
            pointHoverRadius: 8,
        })),
    },
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        layout: { padding: { top: 10, right: 6, bottom: 6, left: 6 } },
        plugins: {
            title: {
                display: true,
                text: titleText,
                color: t.ink,
                font: { size: titleFontSize, weight: "600" },
                padding: { top: 8, bottom: 16 },
            },
            legend: {
                position: "top",
                align: "end",
                labels: { color: t.ink, font: { size: 15 }, usePointStyle: true, boxWidth: 8 },
            },
            tooltip: {
                callbacks: {
                    label: (c) => `${c.dataset.label}: PC1 ${c.parsed.x.toFixed(2)}, PC2 ${c.parsed.y.toFixed(2)}`,
                },
            },
        },
        scales: {
            x: {
                min: -4,
                max: 4,
                title: {
                    display: true,
                    text: `PC1 (${varExplained1.toFixed(1)}%)`,
                    color: t.ink,
                    font: { size: 16 },
                },
                ticks: { color: t.inkSoft, font: { size: 14 } },
                grid: { color: t.grid },
                border: { display: false },
            },
            y: {
                min: -4,
                max: 4,
                title: {
                    display: true,
                    text: `PC2 (${varExplained2.toFixed(1)}%)`,
                    color: t.ink,
                    font: { size: 16 },
                },
                ticks: { color: t.inkSoft, font: { size: 14 } },
                grid: { color: t.grid },
                border: { display: false },
            },
        },
    },
    plugins: [chromePlugin, squarePlugin, unitCirclePlugin, loadingArrowPlugin],
});
