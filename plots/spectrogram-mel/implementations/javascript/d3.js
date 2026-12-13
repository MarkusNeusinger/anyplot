// anyplot.ai
// spectrogram-mel: Mel-Spectrogram for Audio Analysis
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-03

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Mel scale helpers
const hzToMel = (hz) => 2595 * Math.log10(1 + hz / 700);
const melToHz = (mel) => 700 * (Math.pow(10, mel / 2595) - 1);

// Columns: set these to your data's column names
const TIME = "Time (s)"; // role: sample_rate
const FREQ = "Frequency (Hz)"; // role: n_mels
const POWER = "Power (dB)"; // role: audio_signal

// Data: C major scale up and down, 10 harmonics per note, 128 mel bands x 200 frames
const data = (() => {
  const nMels = 128;
  const nFrames = 200;
  const duration = 4.0;
  const fmin = 40;
  const fmax = 8000;
  const melMin = hzToMel(fmin);
  const melMax = hzToMel(fmax);
  const notes = [
    261.6, 293.7, 329.6, 349.2, 392.0, 440.0, 493.9, 523.3,
    493.9, 440.0, 392.0, 349.2, 329.6, 293.7, 261.6, 261.6,
  ];
  const framesPerNote = nFrames / notes.length;
  const rows = [];
  for (let f = 0; f < nFrames; f++) {
    const ni = Math.min(Math.floor(f / framesPerNote), notes.length - 1);
    const phase = f / framesPerNote - ni;
    const env = phase < 0.12 ? phase / 0.12 : phase > 0.8 ? (1 - phase) / 0.2 : 1.0;
    for (let m = 0; m < nMels; m++) {
      const hz = melToHz(melMin + ((melMax - melMin) * (m + 0.5)) / nMels);
      let power = 2e-8;
      for (let h = 1; h <= 10; h++) {
        const hf = notes[ni] * h;
        if (hf > fmax * 1.1) break;
        const dn = (hz - hf) / (hf * 0.03 + 18);
        power += env * Math.pow(0.6, h - 1) * Math.exp(-2 * dn * dn);
      }
      rows.push({
        [TIME]: ((f + 0.5) * duration) / nFrames,
        [FREQ]: hz,
        [POWER]: Math.max(-80, Math.min(0, 10 * Math.log10(power))),
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const cells = data.filter((d) => d[POWER] != null);
const times = Array.from(new Set(cells.map((d) => d[TIME]))).sort(d3.ascending);
const freqs = Array.from(new Set(cells.map((d) => d[FREQ]))).sort(d3.ascending);
const nFrames = times.length;
const nMels = freqs.length;
const dt = (times[nFrames - 1] - times[0]) / (nFrames - 1);
const melStep = (hzToMel(freqs[nMels - 1]) - hzToMel(freqs[0])) / (nMels - 1);
const melLo = hzToMel(freqs[0]) - melStep / 2;
const melHi = hzToMel(freqs[nMels - 1]) + melStep / 2;

// Layout
const margin = { top: 72, right: 160, bottom: 88, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: time linear, frequency linear in mel so every band is one equal-height row
const x = d3.scaleLinear().domain([times[0] - dt / 2, times[nFrames - 1] + dt / 2]).range([0, iw]);
const yMel = d3.scaleLinear().domain([melLo, melHi]).range([ih, 0]);
const yHz = (hz) => yMel(hzToMel(hz));

// Imprint sequential ramp for filled cells, positioned over the dB range
const [dbMin, dbMax] = d3.extent(cells, (d) => d[POWER]);
const color = d3.scaleLinear()
  .domain(t.seqFields.map(([p]) => dbMin + p * (dbMax - dbMin)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// Heatmap cells, contiguous in time and mel band
const cw = iw / nFrames;
const ch = ih / nMels;
g.selectAll("rect.cell").data(cells).join("rect")
  .attr("class", "cell")
  .attr("x", (d) => x(d[TIME] - dt / 2))
  .attr("y", (d) => yMel(hzToMel(d[FREQ]) + melStep / 2))
  .attr("width", cw + 0.5)
  .attr("height", ch + 0.5)
  .attr("fill", (d) => color(d[POWER]));

// Hz ticks at key positions inside the mel range
const keyHz = [100, 250, 500, 1000, 2000, 4000, 8000]
  .filter((hz) => hzToMel(hz) >= melLo && hzToMel(hz) <= melHi);

keyHz.forEach((hz) => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw).attr("y1", yHz(hz)).attr("y2", yHz(hz))
    .attr("stroke", t.grid).attr("stroke-width", 0.8)
    .attr("stroke-dasharray", "3,6");
});

// X axis: time
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat((d) => `${d.toFixed(1)}s`));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1);

// Y axis: mel-positioned, Hz labels
const yAxis = g.append("g").call(
  d3.axisLeft(yMel).tickValues(keyHz.map(hzToMel))
    .tickFormat((m) => {
      const hz = Math.round(melToHz(m));
      return hz >= 1000 ? `${hz / 1000}kHz` : `${hz}Hz`;
    })
);
yAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
yAxis.selectAll("line").attr("stroke", t.grid);
yAxis.select(".domain").attr("stroke", t.inkSoft).attr("stroke-width", 1);

// Axis labels
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 68)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "20px")
  .text(TIME);
svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2)).attr("y", 26)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "20px")
  .text(FREQ);

// Colorbar: low dB at the bottom
const cbX = margin.left + iw + 28;
const cbW = 22;
const grad = svg.append("defs").append("linearGradient").attr("id", "cb-grad")
  .attr("x1", "0%").attr("y1", "100%").attr("x2", "0%").attr("y2", "0%");
t.seqFields.forEach(([p, c]) => {
  grad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c);
});
svg.append("rect")
  .attr("x", cbX).attr("y", margin.top)
  .attr("width", cbW).attr("height", ih)
  .attr("fill", "url(#cb-grad)");

const cbScale = d3.scaleLinear().domain([dbMin, dbMax]).range([ih, 0]);
const cbAxis = svg.append("g")
  .attr("transform", `translate(${cbX + cbW},${margin.top})`)
  .call(d3.axisRight(cbScale).ticks(6).tickFormat((d) => `${d}`));
cbAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
cbAxis.selectAll("line").attr("stroke", t.inkSoft);
cbAxis.select(".domain").attr("stroke", t.inkSoft);

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", cbX + cbW + 64)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "18px")
  .text(POWER);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px").style("font-weight", "600")
  .text("spectrogram-mel · javascript · d3 · anyplot.ai");
