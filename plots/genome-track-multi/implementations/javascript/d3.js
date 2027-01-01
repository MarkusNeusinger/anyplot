// anyplot.ai
// genome-track-multi: Genome Track Viewer
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants: encoding notes and relative heights for the usual track names (any other track gets an equal share)
const TRACK_STYLE = {
  genes: { weight: 0.3, note: "solid = exon · line = intron · chevrons = strand" },
  coverage: { weight: 0.26, note: "shaded area = read depth" },
  variants: { weight: 0.24, note: "circle = SNP · diamond = indel · height ∝ quality" },
  regulatory: { weight: 0.2, note: "colored block = regulatory element" },
};
const DEFAULT_WEIGHT = 0.2;

// Columns: set these to your data's column names
const CHROMOSOME = "chromosome"; // role: chromosome
const START = "start"; // role: start
const END = "end"; // role: end
const TRACK = "track"; // role: track
const FEATURE_TYPE = "feature_type"; // role: feature_type
const VALUE = "value"; // role: value
const STRAND = "strand"; // role: strand
const LABEL = "label"; // role: label

// Data: replace this block with your own records, one object per genomic feature
const data = (() => {
  const chrom = "chr7";
  const rows = [];
  const add = (track, start, end, featureType, value, strand, label) =>
    rows.push({
      [CHROMOSOME]: chrom,
      [START]: start,
      [END]: end,
      [TRACK]: track,
      [FEATURE_TYPE]: featureType,
      [VALUE]: value,
      [STRAND]: strand,
      [LABEL]: label,
    });

  // Gene model: one transcript on the + strand with 6 exons
  add("genes", 140500200, 140519800, "gene", null, "+", "GENEA-201");
  [
    [140500200, 140500460],
    [140503780, 140503940],
    [140508160, 140508510],
    [140513390, 140513710],
    [140517880, 140518310],
    [140519380, 140519800],
  ].forEach(([s, e]) => add("genes", s, e, "exon", null, "+", null));

  // Read-depth coverage: one bin per 350 bp, 30 to 35 over every exon, about 10 in every intron
  const exonSpans = [
    [140500200, 140500460],
    [140503780, 140503940],
    [140508160, 140508510],
    [140513390, 140513710],
    [140517880, 140518310],
    [140519380, 140519800],
  ];
  for (let pos = 140500000; pos < 140521000; pos += 350) {
    const wobble = Math.sin(pos / 230);
    const inExon = exonSpans.some(([s, e]) => pos < e && pos + 350 > s);
    add("coverage", pos, pos + 350, "bin", inExon ? 32.5 + 2.5 * wobble : 10 + 0.8 * wobble, null, null);
  }

  // Variant calls: SNPs and indels (value = call quality), clustered mostly in coding exons
  [
    [140500320, "SNP", 58],
    [140503860, "SNP", 41],
    [140503905, "indel", 33],
    [140505900, "SNP", 22],
    [140508260, "SNP", 64],
    [140508430, "indel", 47],
    [140513500, "SNP", 52],
    [140516200, "SNP", 18],
    [140518050, "SNP", 38],
    [140519500, "indel", 29],
  ].forEach(([pos, type, quality]) => add("variants", pos, pos, type, quality, null, null));

  // Regulatory elements: a promoter upstream of the gene, two enhancers
  add("regulatory", 140499850, 140500180, "Promoter", null, null, "Promoter");
  add("regulatory", 140514600, 140515000, "Enhancer", null, null, "Enhancer");
  add("regulatory", 140520100, 140520500, "Enhancer", null, null, "Enhancer");
  return rows;
})();

// Plot: reads only data and the constants above
const margin = { top: 130, right: 70, bottom: 90, left: 190 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const [dataStart, dataEnd] = [d3.min(data, (d) => d[START]), d3.max(data, (d) => d[END])];
const pad = (dataEnd - dataStart) * 0.005;
const x = d3
  .scaleLinear()
  .domain([dataStart - pad, dataEnd + pad])
  .range([0, iw]);

// Tracks in order of appearance, stacked with equal gaps and weighted heights
const trackNames = Array.from(new Set(data.map((d) => d[TRACK])));
const tracks = trackNames.map((name) => ({
  name,
  label: String(name).charAt(0).toUpperCase() + String(name).slice(1),
  note: TRACK_STYLE[name]?.note ?? "",
  weight: TRACK_STYLE[name]?.weight ?? DEFAULT_WEIGHT,
  rows: data.filter((d) => d[TRACK] === name),
}));
const GAP = tracks.length > 1 ? Math.min(22, (ih * 0.1) / (tracks.length - 1)) : 0;
const usableHeight = ih - GAP * (tracks.length - 1);
const totalWeight = d3.sum(tracks, (d) => d.weight);
let cursor = 0;
for (const track of tracks) {
  track.height = (usableHeight * track.weight) / totalWeight;
  track.y0 = cursor;
  track.baseline = cursor + track.height;
  cursor += track.height + GAP;
}
// A table with fewer tracks than the four layers below leaves the missing layers empty
const emptyTrack = { rows: [], y0: 0, height: 0, baseline: 0 };
const trackAt = (i) => tracks[i] ?? emptyTrack;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Alternating track-lane shading
g.selectAll(".lane")
  .data(tracks.filter((_, i) => i % 2 === 1))
  .join("rect")
  .attr("class", "lane")
  .attr("x", 0)
  .attr("y", (d) => d.y0)
  .attr("width", iw)
  .attr("height", (d) => d.height)
  .attr("fill", t.elevatedBg);

// Shared vertical guides so a position lines up across every track
g.selectAll(".vgrid")
  .data(x.ticks(6))
  .join("line")
  .attr("class", "vgrid")
  .attr("x1", (d) => x(d))
  .attr("x2", (d) => x(d))
  .attr("y1", 0)
  .attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Track labels and encoding notes
tracks.forEach((track) => {
  g.append("text")
    .attr("x", -42)
    .attr("y", track.y0 + track.height / 2)
    .attr("text-anchor", "end")
    .attr("dominant-baseline", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text(track.label);

  g.append("text")
    .attr("x", 6)
    .attr("y", track.y0 + 15)
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(track.note);
});

// Genes track: exons joined by intron lines with strand chevrons
const genesTrack = trackAt(0);
const geneColor = t.palette[0];
const geneY = genesTrack.y0 + genesTrack.height / 2 + 8;
const exonHeight = genesTrack.height * 0.5;
const geneRows = genesTrack.rows.filter((d) => d[LABEL] != null);
const exonRows = genesTrack.rows.filter((d) => d[LABEL] == null);

const introns = [];
for (const gene of geneRows) {
  const geneExons = exonRows.filter((d) => d[START] >= gene[START] && d[END] <= gene[END]).sort((a, b) => a[START] - b[START]);
  geneExons.slice(0, -1).forEach((exon, i) => introns.push({ start: exon[END], end: geneExons[i + 1][START], strand: gene[STRAND] }));
}

g.selectAll(".intron")
  .data(introns)
  .join("line")
  .attr("class", "intron")
  .attr("x1", (d) => x(d.start))
  .attr("x2", (d) => x(d.end))
  .attr("y1", geneY)
  .attr("y2", geneY)
  .attr("stroke", geneColor)
  .attr("stroke-width", 2.5);

const chevron = 7;
const chevronsPerIntron = 3;
for (const intron of introns) {
  const dir = intron.strand === "-" ? -1 : 1;
  for (let i = 1; i <= chevronsPerIntron; i++) {
    const cx = x(intron.start + ((intron.end - intron.start) * i) / (chevronsPerIntron + 1));
    g.append("path")
      .attr("d", `M ${cx - dir * chevron},${geneY - chevron} L ${cx + dir * chevron},${geneY} L ${cx - dir * chevron},${geneY + chevron}`)
      .attr("fill", "none")
      .attr("stroke", t.inkSoft)
      .attr("stroke-width", 2)
      .attr("stroke-linecap", "round")
      .attr("stroke-linejoin", "round");
  }
}

g.selectAll(".exon")
  .data(exonRows)
  .join("rect")
  .attr("class", "exon")
  .attr("x", (d) => x(d[START]))
  .attr("y", geneY - exonHeight / 2)
  .attr("width", (d) => Math.max(2, x(d[END]) - x(d[START])))
  .attr("height", exonHeight)
  .attr("fill", geneColor)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((d) => `Exon: ${d3.format(",")(d[START])}–${d3.format(",")(d[END])} bp (${d[END] - d[START]} bp)`);

g.selectAll(".gene-label")
  .data(geneRows)
  .join("text")
  .attr("class", "gene-label")
  .attr("x", (d) => x(d[START]))
  .attr("y", geneY - exonHeight / 2 - 14)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-style", "italic")
  .text((d) => `${d[LABEL]} (${d[STRAND]} strand)`);

// Coverage track: filled area rising from the track's zero baseline
const coverageTrack = trackAt(1);
const coverageRows = coverageTrack.rows.filter((d) => d[VALUE] != null).sort((a, b) => a[START] - b[START]);
const yCoverage = d3
  .scaleLinear()
  .domain([0, d3.max(coverageRows, (d) => d[VALUE]) ?? 1])
  .nice(3)
  .range([coverageTrack.baseline, coverageTrack.y0 + 30]);

g.append("path")
  .datum(coverageRows)
  .attr(
    "d",
    d3
      .area()
      .x((d) => x((d[START] + d[END]) / 2))
      .y0(coverageTrack.baseline)
      .y1((d) => yCoverage(d[VALUE]))
      .curve(d3.curveMonotoneX)
  )
  .attr("fill", t.palette[1])
  .attr("fill-opacity", 0.55)
  .attr("stroke", t.palette[1])
  .attr("stroke-width", 2);

// Variants track: lollipops measured from the track baseline
const variantsTrack = trackAt(2);
const variantRows = variantsTrack.rows.filter((d) => d[VALUE] != null);
const yVariant = d3
  .scaleLinear()
  .domain([0, d3.max(variantRows, (d) => d[VALUE]) ?? 1])
  .nice()
  .range([variantsTrack.baseline, variantsTrack.y0 + 30]);

g.append("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", variantsTrack.baseline)
  .attr("y2", variantsTrack.baseline)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

g.selectAll(".variant-stem")
  .data(variantRows)
  .join("line")
  .attr("class", "variant-stem")
  .attr("x1", (d) => x(d[START]))
  .attr("x2", (d) => x(d[START]))
  .attr("y1", variantsTrack.baseline)
  .attr("y2", (d) => yVariant(d[VALUE]))
  .attr("stroke", t.palette[2])
  .attr("stroke-width", 2);

// The first variant type in the data is drawn as circles, every other type as diamonds
const snpType = variantRows[0]?.[FEATURE_TYPE];
g.selectAll(".variant-snp")
  .data(variantRows.filter((d) => d[FEATURE_TYPE] === snpType))
  .join("circle")
  .attr("class", "variant-snp")
  .attr("cx", (d) => x(d[START]))
  .attr("cy", (d) => yVariant(d[VALUE]))
  .attr("r", 10)
  .attr("fill", t.palette[2])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((d) => `${d[FEATURE_TYPE]} at ${d3.format(",")(d[START])} bp, quality ${d[VALUE]}`);

g.selectAll(".variant-indel")
  .data(variantRows.filter((d) => d[FEATURE_TYPE] !== snpType))
  .join("path")
  .attr("class", "variant-indel")
  .attr("transform", (d) => `translate(${x(d[START])},${yVariant(d[VALUE])}) rotate(45)`)
  .attr("d", d3.symbol().type(d3.symbolSquare).size(190))
  .attr("fill", t.palette[2])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.5)
  .append("title")
  .text((d) => `${d[FEATURE_TYPE]} at ${d3.format(",")(d[START])} bp, quality ${d[VALUE]}`);

// Faint quality ticks on the left of the lane, like the coverage track
for (const scale of [
  yCoverage,
  yVariant,
]) {
  const axis = g.append("g").call(d3.axisLeft(scale).ticks(3).tickSize(-4));
  axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  axis.selectAll("line").attr("stroke", t.grid);
  axis.select(".domain").remove();
}

// Regulatory track: colored rectangles labeled by element type
const regulatoryTrack = trackAt(3);
const regulatoryY0 = regulatoryTrack.y0 + regulatoryTrack.height * 0.25;
const regulatoryHeight = regulatoryTrack.height * 0.5;

g.selectAll(".regulatory")
  .data(regulatoryTrack.rows)
  .join("rect")
  .attr("class", "regulatory")
  .attr("x", (d) => x(d[START]))
  .attr("y", regulatoryY0)
  .attr("width", (d) => Math.max(2, x(d[END]) - x(d[START])))
  .attr("height", regulatoryHeight)
  .attr("fill", (d) => (d[FEATURE_TYPE] === "Promoter" ? t.palette[3] : t.palette[4]))
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1)
  .append("title")
  .text((d) => `${d[FEATURE_TYPE]}: ${d3.format(",")(d[START])}–${d3.format(",")(d[END])} bp`);

g.selectAll(".regulatory-label")
  .data(regulatoryTrack.rows)
  .join("text")
  .attr("class", "regulatory-label")
  .attr("x", (d) => (x(d[START]) + x(d[END])) / 2)
  .attr("y", regulatoryY0 + regulatoryHeight + 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text((d) => d[LABEL]);

// Shared x-axis (genomic position)
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(6).tickFormat(d3.format(",")));
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
xAxis.selectAll("line").attr("stroke", t.grid);
xAxis.select(".domain").attr("stroke", t.inkSoft);

g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 60)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text(`Genomic position — ${data[0][CHROMOSOME]} (bp)`);

// Title
const title = "GENEA-201 Locus · genome-track-multi · javascript · d3 · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
