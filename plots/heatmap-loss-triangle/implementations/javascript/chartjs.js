// anyplot.ai
// heatmap-loss-triangle: Actuarial Loss Development Triangle
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Columns: set these to your data's column names
const YEAR = "Accident Year";  // role: accident_year
const PERIOD = "Development Period (Years)";  // role: development_period
const AMOUNT = "Cumulative Paid Claims (USD thousands)";  // role: cumulative_amount
const PROJECTED = "Projected";  // role: is_projected

// Data: replace this block with your own records, one object per cell
const ultimates = [18500, 19200, 17800, 20600, 21100, 19800, 22000, 20500, 19700, 21800];
const devPct = [0.30, 0.52, 0.68, 0.79, 0.87, 0.92, 0.96, 0.98, 0.99, 1.00];
const data = ultimates.flatMap((ult, r) =>
    devPct.map((pct, c) => ({
        [YEAR]: 2015 + r,
        [PERIOD]: c + 1,
        [AMOUNT]: Math.round(ult * pct),
        [PROJECTED]: r + c + 1 >= ultimates.length,
    })));

// Plot: reads only data and the constants above
const accidentYears = [...new Set(data.map((d) => d[YEAR]))];
const devPeriods    = [...new Set(data.map((d) => d[PERIOD]))];
const ROWS = accidentYears.length, COLS = devPeriods.length;
const cumulative = accidentYears.map((y) =>
    devPeriods.map((p) => data.find((d) => d[YEAR] === y && d[PERIOD] === p)?.[AMOUNT] ?? null));
const isProjected = accidentYears.map((y) =>
    devPeriods.map((p) => data.find((d) => d[YEAR] === y && d[PERIOD] === p)?.[PROJECTED] ?? false));

// Volume-weighted age-to-age factors (only observed pairs)
const ataFactors = [];
for (let c = 0; c < COLS - 1; c++) {
    let num = 0, den = 0;
    for (let r = 0; r < ROWS; r++) {
        if (!isProjected[r][c] && !isProjected[r][c + 1] && cumulative[r][c] != null && cumulative[r][c + 1] != null) {
            den += cumulative[r][c];
            num += cumulative[r][c + 1];
        }
    }
    ataFactors[c] = den > 0 ? num / den : null;
}

const values = cumulative.flat().filter((v) => v != null);
const minVal = Math.min(...values);
const maxVal = Math.max(...values);

const parseHex = (h) => [0, 1, 2].map((k) => parseInt(h.slice(1 + 2 * k, 3 + 2 * k), 16));
const mix = (a, b, f) => a.map((v, k) => Math.round(v + (b[k] - v) * f));
const rgb = (c) => `rgb(${c[0]},${c[1]},${c[2]})`;

// Imprint sequential (fields) ramp, blended linearly between [position, hex] stops
function rampAt(stops, v) {
    const x = Math.min(1, Math.max(0, v));
    const i = Math.max(1, stops.findIndex(([p]) => p >= x));
    const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
    return mix(parseHex(c0), parseHex(c1), (x - p0) / (p1 - p0));
}

// Projected cells keep the ramp hue but are blended toward the page
function cellColor(value, proj) {
    const base = rampAt(t.seqFields, (value - minVal) / (maxVal - minVal));
    return proj ? mix(parseHex(t.pageBg), base, 0.68) : base;
}

const luminance = ([r, g, b]) => (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
const fmtAmount = (v) => v.toLocaleString('en-US');

// --- Custom drawing plugin --------------------------------------------------
const trianglePlugin = {
    id: 'lossTriangle',
    beforeDraw(chart) {
        const { ctx, width, height } = chart;
        ctx.fillStyle = t.pageBg;
        ctx.fillRect(0, 0, width, height);
    },
    afterDraw(chart) {
        const { ctx, width, height } = chart;

        // Layout proportions
        const mTop   = height * 0.10;
        const mBot   = height * 0.13;
        const mLeft  = width  * 0.10;
        const mRight = width  * 0.02;
        const gX = mLeft, gY = mTop;
        const gW = width  - mLeft - mRight;
        const gH = height - mTop  - mBot;
        const cW = gW / COLS, cH = gH / ROWS;

        // Title
        const title     = 'heatmap-loss-triangle · javascript · chartjs · anyplot.ai';
        const titleSize = Math.round(Math.min(width, height) * 0.028);
        ctx.save();
        ctx.font         = `bold ${titleSize}px sans-serif`;
        ctx.fillStyle    = t.ink;
        ctx.textAlign    = 'center';
        ctx.textBaseline = 'top';
        ctx.fillText(title, width / 2, height * 0.013);
        ctx.restore();

        // Column axis label
        const axisLblSize = Math.round(cW * 0.17);
        ctx.save();
        ctx.font         = `${axisLblSize}px sans-serif`;
        ctx.fillStyle    = t.inkSoft;
        ctx.textAlign    = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(PERIOD, gX + gW / 2, gY - cH * 0.55);
        ctx.restore();

        // Column headers
        const hdrSize = Math.round(cW * 0.22);
        ctx.save();
        ctx.font         = `bold ${hdrSize}px sans-serif`;
        ctx.fillStyle    = t.ink;
        ctx.textAlign    = 'center';
        ctx.textBaseline = 'middle';
        for (let c = 0; c < COLS; c++) {
            ctx.fillText(devPeriods[c], gX + c * cW + cW / 2, gY - cH * 0.22);
        }
        ctx.restore();

        // Row axis label (rotated)
        ctx.save();
        ctx.translate(gX - mLeft * 0.90, gY + gH / 2);
        ctx.rotate(-Math.PI / 2);
        ctx.font         = `${axisLblSize}px sans-serif`;
        ctx.fillStyle    = t.inkSoft;
        ctx.textAlign    = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(YEAR, 0, 0);
        ctx.restore();

        // Row headers
        const rowHdrSize = Math.round(cH * 0.24);
        ctx.save();
        ctx.font         = `bold ${rowHdrSize}px sans-serif`;
        ctx.fillStyle    = t.ink;
        ctx.textAlign    = 'right';
        ctx.textBaseline = 'middle';
        for (let r = 0; r < ROWS; r++) {
            ctx.fillText(accidentYears[r], gX - cW * 0.07, gY + r * cH + cH / 2);
        }
        ctx.restore();

        // Draw all cells
        const valSize = Math.round(Math.min(cW, cH) * 0.22);
        for (let r = 0; r < ROWS; r++) {
            for (let c = 0; c < COLS; c++) {
                const cx   = gX + c * cW;
                const cy   = gY + r * cH;
                const val  = cumulative[r][c];
                if (val == null) continue;
                const proj = isProjected[r][c];

                const fillRgb = cellColor(val, proj);
                ctx.fillStyle = rgb(fillRgb);
                ctx.fillRect(cx + 1, cy + 1, cW - 2, cH - 2);

                // Diagonal hatching on projected cells
                if (proj) {
                    ctx.save();
                    ctx.beginPath();
                    ctx.rect(cx + 1, cy + 1, cW - 2, cH - 2);
                    ctx.clip();
                    ctx.globalAlpha    = 0.13;
                    ctx.strokeStyle    = THEME === 'light' ? '#1A1A17' : '#F0EFE8';
                    ctx.lineWidth      = 1;
                    const sp = cW * 0.22;
                    for (let d = -cH * 2; d < cW * 2; d += sp) {
                        ctx.beginPath();
                        ctx.moveTo(cx + d, cy);
                        ctx.lineTo(cx + d + cH * 1.5, cy + cH);
                        ctx.stroke();
                    }
                    ctx.restore();
                }

                // Cell border
                ctx.strokeStyle = THEME === 'light' ? 'rgba(26,26,23,0.18)' : 'rgba(240,239,232,0.18)';
                ctx.lineWidth   = 0.5;
                ctx.strokeRect(cx + 0.5, cy + 0.5, cW - 1, cH - 1);

                // Cell value text
                const darkBg  = luminance(fillRgb) < 0.45;
                ctx.save();
                ctx.font         = `${valSize}px sans-serif`;
                ctx.fillStyle    = darkBg ? '#FAF8F1' : '#1A1A17';
                ctx.textAlign    = 'center';
                ctx.textBaseline = 'middle';
                ctx.fillText(fmtAmount(val), cx + cW / 2, cy + cH / 2);
                ctx.restore();
            }
        }

        // Step diagonal: boundary between actual (upper-left) and projected (lower-right)
        ctx.save();
        ctx.strokeStyle = THEME === 'light' ? 'rgba(26,26,23,0.82)' : 'rgba(240,239,232,0.82)';
        ctx.lineWidth   = 2.5;
        ctx.lineJoin    = 'miter';
        ctx.beginPath();
        ctx.moveTo(gX + COLS * cW, gY);
        for (let r = 0; r < ROWS; r++) {
            const bx = gX + (ROWS - r) * cW;
            ctx.lineTo(bx, gY + (r + 1) * cH);
            if (r < ROWS - 1) ctx.lineTo(gX + (ROWS - r - 1) * cW, gY + (r + 1) * cH);
        }
        ctx.lineTo(gX, gY + ROWS * cH);
        ctx.stroke();
        ctx.restore();

        // ATA factors row
        const ataSize = Math.round(cH * 0.17);
        const ataY    = gY + gH + cH * 0.38;
        ctx.save();
        ctx.font         = `bold ${ataSize}px sans-serif`;
        ctx.fillStyle    = t.inkSoft;
        ctx.textAlign    = 'right';
        ctx.textBaseline = 'middle';
        ctx.fillText('ATA:', gX - cW * 0.07, ataY);
        ctx.font      = `${ataSize}px sans-serif`;
        ctx.textAlign = 'center';
        for (let c = 0; c < COLS - 1; c++) {
            const f = ataFactors[c];
            if (f != null) ctx.fillText(f.toFixed(3), gX + (c + 1) * cW, ataY);
        }
        ctx.restore();

        // Legend
        const legY   = gY + gH + cH * 0.82;
        const boxW   = cW * 1.1, boxH = cH * 0.30;
        const legSize = Math.round(cH * 0.19);

        // Actual swatch
        const legX1 = width * 0.28;
        ctx.fillStyle = rgb(cellColor(minVal + (maxVal - minVal) * 0.65, false));
        ctx.fillRect(legX1, legY - boxH / 2, boxW, boxH);
        ctx.strokeStyle = THEME === 'light' ? 'rgba(26,26,23,0.3)' : 'rgba(240,239,232,0.3)';
        ctx.lineWidth   = 0.5;
        ctx.strokeRect(legX1, legY - boxH / 2, boxW, boxH);
        ctx.font         = `${legSize}px sans-serif`;
        ctx.fillStyle    = t.ink;
        ctx.textAlign    = 'left';
        ctx.textBaseline = 'middle';
        ctx.fillText('Actual (Observed)', legX1 + boxW + cW * 0.14, legY);

        // Projected swatch
        const legX2 = width * 0.60;
        ctx.fillStyle = rgb(cellColor(minVal + (maxVal - minVal) * 0.5, true));
        ctx.fillRect(legX2, legY - boxH / 2, boxW, boxH);
        ctx.save();
        ctx.beginPath();
        ctx.rect(legX2, legY - boxH / 2, boxW, boxH);
        ctx.clip();
        ctx.globalAlpha  = 0.15;
        ctx.strokeStyle  = THEME === 'light' ? '#1A1A17' : '#F0EFE8';
        ctx.lineWidth    = 1;
        const sp2 = boxW * 0.28;
        for (let d = -boxH * 2; d < boxW * 2; d += sp2) {
            ctx.beginPath();
            ctx.moveTo(legX2 + d, legY - boxH / 2);
            ctx.lineTo(legX2 + d + boxH * 1.5, legY + boxH / 2);
            ctx.stroke();
        }
        ctx.restore();
        ctx.strokeStyle = THEME === 'light' ? 'rgba(26,26,23,0.3)' : 'rgba(240,239,232,0.3)';
        ctx.lineWidth   = 0.5;
        ctx.strokeRect(legX2, legY - boxH / 2, boxW, boxH);
        ctx.font         = `${legSize}px sans-serif`;
        ctx.fillStyle    = t.ink;
        ctx.textAlign    = 'left';
        ctx.textBaseline = 'middle';
        ctx.fillText('Projected / IBNR', legX2 + boxW + cW * 0.14, legY);
    }
};

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement('canvas');
document.getElementById('container').appendChild(canvas);

// --- Chart ------------------------------------------------------------------
new Chart(canvas, {
    type: 'scatter',
    data: { datasets: [] },
    plugins: [trianglePlugin],
    options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: false,
        plugins: {
            legend:  { display: false },
            title:   { display: false },
            tooltip: { enabled: false },
        },
        scales: {
            x: { display: false },
            y: { display: false },
        },
    },
});
