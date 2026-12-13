// anyplot.ai
// heatmap-periodic-table: Periodic Table Property Heatmap
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-15

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const THEME = window.ANYPLOT_THEME;

// Columns: set these to your data's column names
const SYMBOL = "Symbol";  // role: symbol
const ATOMIC_NUMBER = "Atomic number";  // role: atomic_number
const PERIOD = "Period";  // role: period
const GROUP = "Group";  // role: group
const ELECTRONEGATIVITY = "Electronegativity (Pauling scale)";  // role: value

// Data: Pauling electronegativity; one record per element, null where no value is known.
// Lanthanides (period 6) and actinides (period 7) have no group: they form the detached rows.
const rows = [
  [1,"H",1,1,2.20],[2,"He",1,18,null],[3,"Li",2,1,0.98],[4,"Be",2,2,1.57],[5,"B",2,13,2.04],[6,"C",2,14,2.55],
  [7,"N",2,15,3.04],[8,"O",2,16,3.44],[9,"F",2,17,3.98],[10,"Ne",2,18,null],[11,"Na",3,1,0.93],[12,"Mg",3,2,1.31],
  [13,"Al",3,13,1.61],[14,"Si",3,14,1.90],[15,"P",3,15,2.19],[16,"S",3,16,2.58],[17,"Cl",3,17,3.16],[18,"Ar",3,18,null],
  [19,"K",4,1,0.82],[20,"Ca",4,2,1.00],[21,"Sc",4,3,1.36],[22,"Ti",4,4,1.54],[23,"V",4,5,1.63],[24,"Cr",4,6,1.66],
  [25,"Mn",4,7,1.55],[26,"Fe",4,8,1.83],[27,"Co",4,9,1.88],[28,"Ni",4,10,1.91],[29,"Cu",4,11,1.90],[30,"Zn",4,12,1.65],
  [31,"Ga",4,13,1.81],[32,"Ge",4,14,2.01],[33,"As",4,15,2.18],[34,"Se",4,16,2.55],[35,"Br",4,17,2.96],[36,"Kr",4,18,3.00],
  [37,"Rb",5,1,0.82],[38,"Sr",5,2,0.95],[39,"Y",5,3,1.22],[40,"Zr",5,4,1.33],[41,"Nb",5,5,1.60],[42,"Mo",5,6,2.16],
  [43,"Tc",5,7,1.90],[44,"Ru",5,8,2.20],[45,"Rh",5,9,2.28],[46,"Pd",5,10,2.20],[47,"Ag",5,11,1.93],[48,"Cd",5,12,1.69],
  [49,"In",5,13,1.78],[50,"Sn",5,14,1.96],[51,"Sb",5,15,2.05],[52,"Te",5,16,2.10],[53,"I",5,17,2.66],[54,"Xe",5,18,2.60],
  [55,"Cs",6,1,0.79],[56,"Ba",6,2,0.89],[72,"Hf",6,4,1.30],[73,"Ta",6,5,1.50],[74,"W",6,6,2.36],[75,"Re",6,7,1.90],
  [76,"Os",6,8,2.20],[77,"Ir",6,9,2.20],[78,"Pt",6,10,2.28],[79,"Au",6,11,2.54],[80,"Hg",6,12,2.00],[81,"Tl",6,13,1.62],
  [82,"Pb",6,14,2.33],[83,"Bi",6,15,2.02],[84,"Po",6,16,2.00],[85,"At",6,17,2.20],[86,"Rn",6,18,null],[87,"Fr",7,1,0.70],
  [88,"Ra",7,2,0.90],[104,"Rf",7,4,null],[105,"Db",7,5,null],[106,"Sg",7,6,null],[107,"Bh",7,7,null],[108,"Hs",7,8,null],
  [109,"Mt",7,9,null],[110,"Ds",7,10,null],[111,"Rg",7,11,null],[112,"Cn",7,12,null],[113,"Nh",7,13,null],[114,"Fl",7,14,null],
  [115,"Mc",7,15,null],[116,"Lv",7,16,null],[117,"Ts",7,17,null],[118,"Og",7,18,null],[57,"La",6,null,1.10],[58,"Ce",6,null,1.12],
  [59,"Pr",6,null,1.13],[60,"Nd",6,null,1.14],[61,"Pm",6,null,1.13],[62,"Sm",6,null,1.17],[63,"Eu",6,null,null],[64,"Gd",6,null,1.20],
  [65,"Tb",6,null,null],[66,"Dy",6,null,1.22],[67,"Ho",6,null,1.23],[68,"Er",6,null,1.24],[69,"Tm",6,null,1.25],[70,"Yb",6,null,null],
  [71,"Lu",6,null,1.27],[89,"Ac",7,null,1.10],[90,"Th",7,null,1.30],[91,"Pa",7,null,1.50],[92,"U",7,null,1.38],[93,"Np",7,null,1.36],
  [94,"Pu",7,null,1.28],[95,"Am",7,null,1.30],[96,"Cm",7,null,1.30],[97,"Bk",7,null,1.30],[98,"Cf",7,null,1.30],[99,"Es",7,null,1.30],
  [100,"Fm",7,null,1.30],[101,"Md",7,null,1.30],[102,"No",7,null,1.30],[103,"Lr",7,null,null],
];
const data = rows.map(([n, s, p, g, e]) => ({
  [ATOMIC_NUMBER]: n, [SYMBOL]: s, [PERIOD]: p, [GROUP]: g, [ELECTRONEGATIVITY]: e,
}));

// Plot
const TILE = 70;
const INNER = 68;
const MAIN_LEFT = (width - 18 * TILE) / 2;
const MAIN_TOP = 72;
const FB_LEFT = MAIN_LEFT + 2 * TILE;  // f-block rows sit under the group-3 gap
const FB_TOP = MAIN_TOP + 7 * TILE + 30;
const CB_TOP = FB_TOP + 2 * TILE + 24;
const CB_H = 20;
const CB_W = 18 * TILE;

// Imprint sequential ramp for fields, stops placed by position over the data's range
const [valMin, valMax] = d3.extent(data, (d) => d[ELECTRONEGATIVITY]);
const colorScale = d3.scaleLinear()
  .domain(t.seqFields.map(([p]) => valMin + p * (valMax - valMin)))
  .range(t.seqFields.map(([, c]) => c))
  .clamp(true);

// Elements without a value sit outside the ramp as greyed tiles
const EMPTY_FILL = THEME === "light" ? "#CCCAC3" : "#3A3A36";
const PLACEHOLDER_FILL = THEME === "light" ? "#DEDAD3" : "#2D2D29";
const fillOf = (d) => (d[ELECTRONEGATIVITY] != null ? colorScale(d[ELECTRONEGATIVITY]) : EMPTY_FILL);
const textOn = (c) => (d3.lab(c).l > 55 ? "#1A1A17" : "#F0EFE8");

// Tile position: main body by group and period, f-block rows by atomic number in the series
const fblock = data.filter((d) => d[GROUP] == null);
const seriesStart = d3.rollup(fblock, (v) => d3.min(v, (d) => d[ATOMIC_NUMBER]), (d) => d[PERIOD]);
const tileX = (d) => (d[GROUP] != null
  ? MAIN_LEFT + (d[GROUP] - 1) * TILE
  : FB_LEFT + (d[ATOMIC_NUMBER] - seriesStart.get(d[PERIOD])) * TILE);
const tileY = (d) => (d[GROUP] != null
  ? MAIN_TOP + (d[PERIOD] - 1) * TILE
  : FB_TOP + (d[PERIOD] - 6) * TILE);

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 45)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .style("font-family", "system-ui, sans-serif")
  .text("heatmap-periodic-table · javascript · d3 · anyplot.ai");

// Tiles
const tiles = svg.selectAll("g.el-tile")
  .data(data)
  .join("g")
  .attr("class", "el-tile")
  .attr("transform", (d) => `translate(${tileX(d)},${tileY(d)})`);

tiles.append("rect")
  .attr("width", INNER).attr("height", INNER).attr("rx", 2)
  .attr("fill", fillOf);

tiles.append("text").attr("x", 4).attr("y", 14)
  .style("font-size", "11px").style("font-family", "sans-serif")
  .attr("fill", (d) => textOn(fillOf(d)))
  .text((d) => d[ATOMIC_NUMBER]);

tiles.append("text")
  .attr("x", INNER / 2).attr("y", INNER / 2 + 8)
  .attr("text-anchor", "middle")
  .style("font-size", "22px").style("font-weight", "700")
  .style("font-family", "sans-serif")
  .attr("fill", (d) => textOn(fillOf(d)))
  .text((d) => d[SYMBOL]);

tiles.filter((d) => d[ELECTRONEGATIVITY] != null)
  .append("text")
  .attr("x", INNER / 2).attr("y", INNER - 5)
  .attr("text-anchor", "middle")
  .style("font-size", "10px").style("font-family", "sans-serif")
  .attr("fill", (d) => textOn(fillOf(d)))
  .text((d) => d[ELECTRONEGATIVITY].toFixed(2));

// Star on the element with the highest value
tiles.filter((d) => d[ELECTRONEGATIVITY] === valMax)
  .append("text")
  .attr("x", INNER - 4).attr("y", 14)
  .attr("text-anchor", "end")
  .style("font-size", "12px").style("font-family", "sans-serif")
  .attr("fill", (d) => textOn(fillOf(d)))
  .text("★");

// Placeholders in the group-3 gap, naming the detached series
const seriesRanges = [...seriesStart].map(([period, first]) => {
  const members = fblock.filter((d) => d[PERIOD] === period);
  return { period, label: `${first}-${d3.max(members, (d) => d[ATOMIC_NUMBER])}` };
});
const placeholders = svg.selectAll("g.placeholder")
  .data(seriesRanges)
  .join("g")
  .attr("class", "placeholder")
  .attr("transform", (s) => `translate(${MAIN_LEFT + 2 * TILE},${MAIN_TOP + (s.period - 1) * TILE})`);
placeholders.append("rect")
  .attr("width", INNER).attr("height", INNER).attr("rx", 2)
  .attr("fill", PLACEHOLDER_FILL).attr("stroke", t.grid).attr("stroke-width", 0.8);
placeholders.append("text")
  .attr("x", INNER / 2).attr("y", INNER / 2 + 5)
  .attr("text-anchor", "middle")
  .style("font-size", "12px").style("font-family", "sans-serif")
  .attr("fill", t.inkSoft)
  .text((s) => s.label);

// Row labels: periods 1-7 and the two detached series
const rowLabels = d3.range(1, 8).map((p) => ({ y: MAIN_TOP + (p - 1) * TILE, text: p }))
  .concat([{ y: FB_TOP, text: "Ln" }, { y: FB_TOP + TILE, text: "An" }]);
svg.selectAll("text.row-label")
  .data(rowLabels)
  .join("text")
  .attr("class", "row-label")
  .attr("x", MAIN_LEFT - 10)
  .attr("y", (r) => r.y + INNER / 2 + 5)
  .attr("text-anchor", "end")
  .style("font-size", "14px").style("font-family", "sans-serif")
  .attr("fill", t.inkSoft)
  .text((r) => r.text);

// Group labels 1-18
svg.selectAll("text.group-label")
  .data(d3.range(1, 19))
  .join("text")
  .attr("class", "group-label")
  .attr("x", (grp) => MAIN_LEFT + (grp - 1) * TILE + INNER / 2)
  .attr("y", MAIN_TOP - 10)
  .attr("text-anchor", "middle")
  .style("font-size", "14px").style("font-family", "sans-serif")
  .attr("fill", t.inkSoft)
  .text((grp) => grp);

// Colorbar: one rect filled with a linearGradient on the same stops
const grad = svg.append("defs").append("linearGradient")
  .attr("id", "cb-grad")
  .attr("x1", "0%").attr("x2", "100%").attr("y1", "0%").attr("y2", "0%");
grad.selectAll("stop")
  .data(t.seqFields)
  .join("stop")
  .attr("offset", ([p]) => `${p * 100}%`)
  .attr("stop-color", ([, c]) => c);

svg.append("rect")
  .attr("x", MAIN_LEFT).attr("y", CB_TOP)
  .attr("width", CB_W).attr("height", CB_H)
  .attr("fill", "url(#cb-grad)")
  .attr("stroke", t.inkSoft).attr("stroke-width", 0.5);

const cbScale = d3.scaleLinear().domain([valMin, valMax]).range([MAIN_LEFT, MAIN_LEFT + CB_W]);
const cbAxisG = svg.append("g")
  .attr("transform", `translate(0,${CB_TOP + CB_H})`)
  .call(
    d3.axisBottom(cbScale)
      .tickValues(d3.ticks(valMin, valMax, 7).filter((v) => v >= valMin && v <= valMax))
      .tickFormat(d3.format(".1f"))
      .tickSize(4)
  );
cbAxisG.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-family", "sans-serif");
cbAxisG.selectAll("line").attr("stroke", t.inkSoft);
cbAxisG.select(".domain").attr("stroke", t.inkSoft);

svg.append("text")
  .attr("x", MAIN_LEFT + CB_W / 2)
  .attr("y", CB_TOP + CB_H + 46)
  .attr("text-anchor", "middle")
  .style("font-size", "16px").style("font-family", "sans-serif")
  .attr("fill", t.ink)
  .text(ELECTRONEGATIVITY);
