// anyplot.ai
// spectrogram-basic: Spectrogram Time-Frequency Heatmap
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const DB_FLOOR = -70; // the color scale shows this many dB below the loudest cell

// Columns: set these to your data's column names
const SIGNAL = "Amplitude"; // role: signal
const SAMPLE_RATE = "Sample rate (Hz)"; // role: sample_rate

// Data: replace this block with your own samples, one object per sample
const sampleRate = 4000;
const duration = 3;
const freqStart = 200;
const freqEnd = 1500;
let seed = 42;
const noise = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff - 0.5;
};
const data = Array.from({ length: sampleRate * duration }, (_, i) => {
  const time = i / sampleRate;
  const phase = freqStart * time + ((freqEnd - freqStart) * time * time) / (2 * duration);
  return { [SIGNAL]: Math.sin(2 * Math.PI * phase) + 0.08 * noise(), [SAMPLE_RATE]: sampleRate };
});

// Plot: reads only data and the constants above
const rate = d3.max(data, (d) => d[SAMPLE_RATE]);
const numSamples = data.length;

// --- STFT: Hann-windowed frames, radix-2 FFT ---------------------------------
const winSize = Math.min(256, 2 ** Math.floor(Math.log2(Math.max(numSamples, 2))));
const hop = winSize / 2;
const numBins = winSize / 2 + 1;
const numFrames = Math.max(1, Math.floor((numSamples - winSize) / hop) + 1);

const hann = new Float64Array(winSize);
for (let i = 0; i < winSize; i++) {
  hann[i] = 0.5 * (1 - Math.cos((2 * Math.PI * i) / (winSize - 1)));
}

const fft = (re, im) => {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) {
      [re[i], re[j]] = [re[j], re[i]];
      [im[i], im[j]] = [im[j], im[i]];
    }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = -(2 * Math.PI) / len;
    const wr = Math.cos(ang);
    const wi = Math.sin(ang);
    for (let i = 0; i < n; i += len) {
      let curWr = 1;
      let curWi = 0;
      for (let j = 0; j < len / 2; j++) {
        const ur = re[i + j];
        const ui = im[i + j];
        const vr = re[i + j + len / 2] * curWr - im[i + j + len / 2] * curWi;
        const vi = re[i + j + len / 2] * curWi + im[i + j + len / 2] * curWr;
        re[i + j] = ur + vr;
        im[i + j] = ui + vi;
        re[i + j + len / 2] = ur - vr;
        im[i + j + len / 2] = ui - vi;
        const nextWr = curWr * wr - curWi * wi;
        const nextWi = curWr * wi + curWi * wr;
        curWr = nextWr;
        curWi = nextWi;
      }
    }
  }
};

// A frame holding a missing sample has no spectrum and stays empty.
const magnitudeDb = [];
let maxDb = -Infinity;
for (let f = 0; f < numFrames; f++) {
  const start = f * hop;
  const frame = data.slice(start, start + winSize).map((d) => d[SIGNAL]);
  if (frame.length < winSize || frame.some((v) => v == null)) {
    magnitudeDb.push(null);
    continue;
  }
  const re = Float64Array.from(frame, (v, i) => v * hann[i]);
  const im = new Float64Array(winSize);
  fft(re, im);
  const frameDb = new Float64Array(numBins);
  for (let k = 0; k < numBins; k++) {
    const magnitude = Math.hypot(re[k], im[k]) / winSize;
    const db = 20 * Math.log10(magnitude + 1e-9);
    frameDb[k] = db;
    if (db > maxDb) maxDb = db;
  }
  magnitudeDb.push(frameDb);
}

const cells = [];
for (let f = 0; f < numFrames; f++) {
  if (magnitudeDb[f] == null) continue;
  for (let k = 0; k < numBins; k++) {
    cells.push({ frame: f, bin: k, db: Math.max(DB_FLOOR, magnitudeDb[f][k] - maxDb) });
  }
}

// --- Layout -------------------------------------------------------------------
const margin = { top: 90, right: 170, bottom: 80, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const dt = hop / rate;
const df = rate / winSize;
const nyquist = rate / 2;
const firstCentre = winSize / (2 * rate); // centre time of frame 0

// Each cell is centred on its frame centre and its bin frequency; the domains span the cells' extent.
const xScale = d3
  .scaleLinear()
  .domain([firstCentre - dt / 2, firstCentre + (numFrames - 1) * dt + dt / 2])
  .range([0, iw]);
const yScale = d3
  .scaleLinear()
  .domain([-df / 2, nyquist + df / 2])
  .range([ih, 0]);
const cellWidth = xScale(dt) - xScale(0);
const cellHeight = yScale(0) - yScale(df);
const frameStart = (f) => f * dt + firstCentre - dt / 2;
const binTop = (k) => k * df + df / 2;

// Imprint fields ramp: one domain value per stop keeps the stop positions
const color = d3
  .scaleLinear()
  .domain(t.seqFields.map(([p]) => DB_FLOOR + p * -DB_FLOOR))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// --- SVG mount ------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Heatmap cells ----------------------------------------------------------
// A small sub-pixel overlap (plus crispEdges) avoids the anti-aliasing seam
// that otherwise appears as hairlines between adjacent rects.
const heatmap = g.append("g").attr("shape-rendering", "crispEdges");
heatmap
  .selectAll("rect")
  .data(cells)
  .join("rect")
  .attr("x", (d) => xScale(frameStart(d.frame)))
  .attr("y", (d) => yScale(binTop(d.bin)))
  .attr("width", cellWidth + 0.75)
  .attr("height", cellHeight + 0.75)
  .attr("fill", (d) => color(d.db));

// --- Axes ---------------------------------------------------------------------
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(xScale).ticks(8));
const yAxis = g.append("g").call(d3.axisLeft(yScale).ticks(8));
for (const axisGroup of [xAxis, yAxis]) {
  axisGroup.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axisGroup.selectAll("line").attr("stroke", t.grid);
  axisGroup.select(".domain").attr("stroke", t.inkSoft);
}

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Time (s)");

g.append("text")
  .attr("transform", `translate(${-64}, ${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Frequency (Hz)");

// --- Colorbar (power, dB relative to peak) -----------------------------------
const barWidth = 24;
const barX = iw + 50;
const defs = svg.append("defs");
const gradient = defs
  .append("linearGradient")
  .attr("id", "spectrogram-db-gradient")
  .attr("x1", "0").attr("y1", "1").attr("x2", "0").attr("y2", "0");
gradient
  .selectAll("stop")
  .data(t.seqFields)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);

const bar = g.append("g").attr("transform", `translate(${barX},0)`);
bar
  .append("rect")
  .attr("width", barWidth)
  .attr("height", ih)
  .attr("fill", "url(#spectrogram-db-gradient)");

const barScale = d3.scaleLinear().domain([DB_FLOOR, 0]).range([ih, 0]);
const barAxis = bar
  .append("g")
  .attr("transform", `translate(${barWidth},0)`)
  .call(d3.axisRight(barScale).ticks(5).tickFormat((d) => `${d} dB`));
barAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
barAxis.selectAll("line").attr("stroke", t.grid);
barAxis.select(".domain").attr("stroke", t.inkSoft);

bar
  .append("text")
  .attr("transform", `translate(${barWidth + 76},${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Power (dB)");

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("spectrogram-basic · javascript · d3 · anyplot.ai");
