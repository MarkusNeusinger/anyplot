// anyplot.ai
// line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const C_OVER_B = 4.5; // C/B of the classic d3 diagram
const ENERGY_WINDOW = 110; // highest E/B a curve may reach to be drawn
const LABEL_GAP = 26; // minimum vertical distance between end labels, in px

// Columns: set these to your data's column names
const FIELD = "Δₒ / B"; // role: delta_over_b
const TERM = "term"; // role: term
const ENERGY = "E / B"; // role: energy_over_b
const SPIN_ALLOWED = "spin allowed"; // role: spin_allowed

// Data: d3 (Cr3+) term energies from the Tanabe-Sugano matrices, one row per term and field strength
const data = (() => {
  // Energies are in units of the Racah parameter B, the field strength is
  // Dq/B with the octahedral splitting delta_o = 10 Dq.
  const B = 1;
  const C = C_OVER_B * B;
  const r2 = Math.SQRT2;
  const r3 = Math.sqrt(3);

  // Symmetric matrix from its diagonal plus the upper-triangle entries.
  const symmetric = (diagonal, offDiagonal) => {
    const m = diagonal.map((d, i) => diagonal.map((_, j) => (i === j ? d : 0)));
    offDiagonal.forEach(([i, j, value]) => {
      m[i][j] = value;
      m[j][i] = value;
    });
    return m;
  };

  // Ascending eigenvalues by cyclic Jacobi rotation — the browser has no
  // linear-algebra package, so the sweep is written out.
  const eigenvalues = (matrix) => {
    const n = matrix.length;
    const a = matrix.map((row) => row.slice());
    for (let sweep = 0; sweep < 40; sweep += 1) {
      let offSquared = 0;
      for (let p = 0; p < n - 1; p += 1) {
        for (let q = p + 1; q < n; q += 1) offSquared += a[p][q] * a[p][q];
      }
      if (offSquared < 1e-20) break;
      for (let p = 0; p < n - 1; p += 1) {
        for (let q = p + 1; q < n; q += 1) {
          if (a[p][q] === 0) continue;
          const theta = (a[q][q] - a[p][p]) / (2 * a[p][q]);
          const tan =
            Math.sign(theta || 1) /
            (Math.abs(theta) + Math.sqrt(theta * theta + 1));
          const cos = 1 / Math.sqrt(tan * tan + 1);
          const sin = tan * cos;
          for (let k = 0; k < n; k += 1) {
            const kp = a[k][p];
            const kq = a[k][q];
            a[k][p] = cos * kp - sin * kq;
            a[k][q] = sin * kp + cos * kq;
          }
          for (let k = 0; k < n; k += 1) {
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

  // Every root of a doublet block is its own curve: the lowest keeps the
  // plain symbol, the higher ones carry their root index, e.g. "²Eg(2)".
  const roots = (symbol, values, ground) =>
    values.map((v, k) => [k === 0 ? symbol : `${symbol}(${k + 1})`, false, v - ground]);

  const samples = 321;
  const rows = [];
  for (let i = 0; i < samples; i += 1) {
    const fieldStrength = (i * 40) / (samples - 1);
    const dq = fieldStrength / 10;
    const ground = -12 * dq - 15 * B; // t2g^3, 4A2g

    const quartetT1 = eigenvalues(
      symmetric([-2 * dq - 3 * B, 8 * dq - 12 * B], [[0, 1, 6 * B]]),
    );
    const doubletE = eigenvalues(
      symmetric(
        [
          -12 * dq - 6 * B + 3 * C,
          -2 * dq + 8 * B + 6 * C,
          -2 * dq - B + 3 * C,
          18 * dq - 8 * B + 4 * C,
        ],
        [
          [0, 1, -6 * r2 * B],
          [0, 2, -3 * r2 * B],
          [1, 2, 10 * B],
          [1, 3, r3 * (2 * B + C)],
          [2, 3, 2 * r3 * B],
        ],
      ),
    );
    const doubletT1 = eigenvalues(
      symmetric(
        [
          -12 * dq - 6 * B + 3 * C,
          -2 * dq + 3 * C,
          -2 * dq - 6 * B + 3 * C,
          8 * dq - 6 * B + 3 * C,
          8 * dq - 2 * B + 3 * C,
        ],
        [
          [0, 1, -3 * B],
          [0, 2, 3 * B],
          [0, 4, -2 * r3 * B],
          [1, 2, -3 * B],
          [1, 3, 3 * B],
          [1, 4, 3 * r3 * B],
          [2, 3, -3 * B],
          [2, 4, -r3 * B],
          [3, 4, 2 * r3 * B],
        ],
      ),
    );
    const doubletT2 = eigenvalues(
      symmetric(
        [
          -12 * dq + 5 * C,
          -2 * dq - 6 * B + 3 * C,
          -2 * dq + 4 * B + 3 * C,
          8 * dq + 6 * B + 5 * C,
          8 * dq - 2 * B + 3 * C,
        ],
        [
          [0, 1, -3 * r3 * B],
          [0, 2, -5 * r3 * B],
          [0, 3, 4 * B + 2 * C],
          [0, 4, 2 * B],
          [1, 2, 3 * B],
          [1, 3, -3 * r3 * B],
          [1, 4, -3 * r3 * B],
          [2, 3, -r3 * B],
          [2, 4, r3 * B],
          [3, 4, 10 * B],
        ],
      ),
    );

    // Term energies at this field strength, measured from the 4A2g ground
    // term. Spin-allowed terms share the quartet multiplicity of the ground term.
    const energies = [
      ["⁴A₂g", true, 0],
      ["⁴T₂g", true, -2 * dq - 15 * B - ground],
      ["⁴T₁g(F)", true, quartetT1[0] - ground],
      ["⁴T₁g(P)", true, quartetT1[1] - ground],
      ...roots("²Eg", doubletE, ground),
      ...roots("²T₁g", doubletT1, ground),
      ...roots("²T₂g", doubletT2, ground),
      ["²A₁g", false, -2 * dq - 11 * B + 3 * C - ground],
    ];
    energies.forEach(([term, allowed, energy]) =>
      rows.push({
        [FIELD]: fieldStrength,
        [TERM]: term,
        [ENERGY]: energy,
        [SPIN_ALLOWED]: allowed,
      }),
    );
  }

  // Keep the curves that stay inside the plotted energy window; the highest
  // roots of the doublet blocks climb out of it.
  const peak = new Map();
  rows.forEach((r) => peak.set(r[TERM], Math.max(peak.get(r[TERM]) ?? -Infinity, r[ENERGY])));
  return rows.filter((r) => peak.get(r[TERM]) <= ENERGY_WINDOW);
})();

// Plot: reads only data and the constants above
const names = [...new Set(data.map((d) => d[TERM]))];
// Roots of one block share a color: the family is the symbol without its root index.
const families = [...new Set(names.map((n) => n.replace(/\(\d+\)$/, "")))];
const curves = names.map((name) => data.filter((d) => d[TERM] === name));
const fieldValues = data.map((d) => d[FIELD]);
const energyValues = data.map((d) => d[ENERGY]).filter((v) => v != null);
const xMin = Math.min(...fieldValues);
const xMax = Math.max(...fieldValues);
const yMin = Math.min(...energyValues);
const yMax = Math.ceil(Math.max(...energyValues) / 10) * 10;

const grid = { left: 104, right: 136, top: 158, bottom: 94 };
const plotHeight = window.ANYPLOT_SIZE.height - grid.top - grid.bottom;

// Typeset a term key such as "⁴T₁g(F)" as multiplicity, symmetry and subscript.
const SUPERSCRIPTS = "⁰¹²³⁴⁵⁶⁷⁸⁹";
const SUBSCRIPTS = "₀₁₂₃₄₅₆₇₈₉";
const parts = (name) => {
  const [, multiplicity, symmetry, subscript, tail] = name.match(
    /^(.)(.)([₀-₉]?g)(\(.*\))?$/,
  );
  const sub = [...subscript]
    .map((c) => (SUBSCRIPTS.includes(c) ? SUBSCRIPTS.indexOf(c) : c))
    .join("");
  return {
    sup: SUPERSCRIPTS.indexOf(multiplicity),
    core: symmetry,
    sub,
    tail: tail ?? "",
  };
};

// Keep the end labels a minimum distance apart: the lower label stays, the
// next one up moves clear of it. Only the labels move, never a curve.
const ends = curves.map((rows) => rows[rows.length - 1][ENERGY]);
const pxPerUnit = plotHeight / (yMax - yMin);
const labelShift = names.map(() => 0);
const byEnergy = ends.map((_, i) => i).sort((i, j) => ends[i] - ends[j]);
byEnergy.forEach((i, rank) => {
  if (rank === 0) return;
  const below = byEnergy[rank - 1];
  const gap = (ends[i] - ends[below]) * pxPerUnit - labelShift[i] + labelShift[below];
  if (gap < LABEL_GAP) labelShift[i] = -(LABEL_GAP - gap);
});

const chart = echarts.init(document.getElementById("container"));

const axis = {
  type: "value",
  nameLocation: "middle",
  nameTextStyle: { color: t.ink, fontSize: 17 },
  axisLabel: { color: t.inkSoft, fontSize: 15 },
  axisLine: { lineStyle: { color: t.inkSoft, width: 1.5 } },
  axisTick: { show: false },
  splitLine: { lineStyle: { color: t.grid, width: 1 } },
};

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "line-tanabe-sugano · javascript · echarts · anyplot.ai",
    subtext:
      `d³ (Cr³⁺) in an octahedral field · C/B = ${C_OVER_B}\n` +
      "solid = spin-allowed (quartet) · dashed = spin-forbidden (doublet)",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15, lineHeight: 23 },
  },
  grid,
  xAxis: {
    ...axis,
    min: xMin,
    max: xMax,
    interval: 5,
    name: `${FIELD}   ligand-field strength`,
    nameGap: 46,
  },
  yAxis: {
    ...axis,
    min: yMin,
    max: yMax,
    interval: 10,
    name: `${ENERGY}   term energy above ground`,
    nameGap: 60,
  },
  series: curves.map((rows, i) => {
    const color = t.palette[families.indexOf(names[i].replace(/\(\d+\)$/, ""))];
    const allowed = rows[0][SPIN_ALLOWED];
    const { sup, core, sub, tail } = parts(names[i]);
    return {
      type: "line",
      name: names[i],
      data: rows.map((d) => [d[FIELD], d[ENERGY]]),
      showSymbol: false,
      clip: false,
      lineStyle: {
        color,
        width: allowed ? 4.5 : 2.4,
        type: allowed ? "solid" : [11, 7],
      },
      endLabel: {
        show: true,
        distance: 12,
        offset: [0, labelShift[i]],
        color,
        fontSize: 20,
        formatter: `{s|${sup}}${core}{b|${sub}}${tail}`,
        rich: {
          s: { color, fontSize: 16, verticalAlign: "top" },
          b: { color, fontSize: 16, verticalAlign: "bottom" },
        },
      },
    };
  }),
});
