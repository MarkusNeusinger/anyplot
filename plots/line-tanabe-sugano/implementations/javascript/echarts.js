// anyplot.ai
// line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const C_OVER_B = 4.5; // C/B of the classic d3 diagram
const Y_MAX = 90; // top of the energy axis, E/B
const LABEL_GAP = 28; // minimum vertical distance between right-hand labels, in px
const LABEL_WIDTH = 94; // minimum horizontal distance between top labels, in px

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

  // Spin-allowed terms share the quartet multiplicity of the 4A2g ground term.
  // Every root of a block is its own term, numbered upward from the lowest.
  const terms = [
    ["⁴A₂g", true],
    ["⁴T₂g", true],
    ["⁴T₁g(F)", true],
    ["⁴T₁g(P)", true],
    ["²A₁g", false],
    ["²A₂g", false],
    ["²Eg(1)", false],
    ["²Eg(2)", false],
    ["²Eg(3)", false],
    ["²Eg(4)", false],
    ["²T₁g(1)", false],
    ["²T₁g(2)", false],
    ["²T₁g(3)", false],
    ["²T₁g(4)", false],
    ["²T₁g(5)", false],
    ["²T₂g(1)", false],
    ["²T₂g(2)", false],
    ["²T₂g(3)", false],
    ["²T₂g(4)", false],
    ["²T₂g(5)", false],
  ];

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

    // Term energies at this field strength, measured from the 4A2g ground term.
    const energies = [
      0,
      -2 * dq - 15 * B - ground,
      quartetT1[0] - ground,
      quartetT1[1] - ground,
      -2 * dq - 11 * B + 3 * C - ground,
      15 * B + 5 * C + 10 * dq, // 2A2g, a straight line
      ...doubletE.map((e) => e - ground),
      ...doubletT1.map((e) => e - ground),
      ...doubletT2.map((e) => e - ground),
    ];
    terms.forEach(([term, allowed], k) =>
      rows.push({
        [FIELD]: fieldStrength,
        [TERM]: term,
        [ENERGY]: energies[k],
        [SPIN_ALLOWED]: allowed,
      }),
    );
  }
  return rows;
})();

// Plot: reads only data and the constants above
const names = [...new Set(data.map((d) => d[TERM]))];
const curves = names.map((name) => data.filter((d) => d[TERM] === name));
const fieldValues = data.map((d) => d[FIELD]);
const energyValues = data.map((d) => d[ENERGY]).filter((v) => v != null);
const xMin = Math.min(...fieldValues);
const xMax = Math.max(...fieldValues);
const yMin = Math.min(...energyValues);
const yMax = Y_MAX;

const grid = { left: 104, right: 150, top: 184, bottom: 94 };
const plotWidth = window.ANYPLOT_SIZE.width - grid.left - grid.right;
const plotHeight = window.ANYPLOT_SIZE.height - grid.top - grid.bottom;
const px = (x) => grid.left + ((x - xMin) / (xMax - xMin)) * plotWidth;
const py = (y) => grid.top + ((yMax - y) / (yMax - yMin)) * plotHeight;

// One color per symmetry and multiplicity: the roots of a block share it.
const family = (name) => name.replace(/\([^)]*\)$/, "");
const families = [...new Set(names.map(family))];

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

// Cut each curve at the top edge, with the crossing point interpolated, so it
// ends where it leaves the frame.
const lines = curves.map((rows) => {
  const points = [];
  let exit = null;
  for (const d of rows) {
    if (d[ENERGY] <= yMax) {
      points.push([d[FIELD], d[ENERGY]]);
      continue;
    }
    const [x0, y0] = points[points.length - 1];
    const x = x0 + ((d[FIELD] - x0) * (yMax - y0)) / (d[ENERGY] - y0);
    points.push([x, yMax]);
    exit = x;
    break;
  }
  return { points, exit };
});

// Spread positions at least `gap` apart inside [lo, hi], each as near as it
// can stay to where it was. Only labels move, never a curve.
const spread = (wanted, gap, lo, hi) => {
  const order = wanted.map((_, i) => i).sort((i, j) => wanted[i] - wanted[j]);
  const out = wanted.slice();
  order.forEach((i, r) => {
    out[i] = Math.max(wanted[i], lo, r ? out[order[r - 1]] + gap : lo);
  });
  for (let r = order.length - 1; r >= 0; r -= 1) {
    const limit = r === order.length - 1 ? hi : out[order[r + 1]] - gap;
    out[order[r]] = Math.min(out[order[r]], limit);
  }
  return out;
};

// Labels at the right of the frame for curves that reach x = xMax, above the
// frame for curves that leave through the top edge.
const rightIdx = names.map((_, i) => i).filter((i) => lines[i].exit === null);
const topIdx = names.map((_, i) => i).filter((i) => lines[i].exit !== null);
const rightY = spread(
  rightIdx.map((i) => py(lines[i].points.at(-1)[1])),
  LABEL_GAP,
  grid.top + 16,
  grid.top + plotHeight + 10,
);
const topX = spread(
  topIdx.map((i) => px(lines[i].exit)),
  LABEL_WIDTH,
  grid.left + LABEL_WIDTH / 2,
  grid.left + plotWidth + 40,
);
const labelAt = names.map(() => null);
rightIdx.forEach((i, k) => {
  const [x, y] = lines[i].points.at(-1);
  labelAt[i] = {
    from: [px(x), py(y)],
    to: [px(xMax) + 13, rightY[k]],
    x: px(xMax) + 14,
    y: rightY[k],
    align: "left",
    valign: "middle",
  };
});
topIdx.forEach((i, k) => {
  labelAt[i] = {
    from: [px(lines[i].exit), grid.top],
    to: [topX[k], grid.top - 6],
    x: topX[k],
    y: grid.top - 6,
    align: "center",
    valign: "bottom",
  };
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
  tooltip: {
    trigger: "axis",
    valueFormatter: (v) => `E/B = ${v.toFixed(1)}`,
    confine: true,
  },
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
    const allowed = rows[0][SPIN_ALLOWED];
    return {
      type: "line",
      name: names[i],
      data: lines[i].points,
      showSymbol: false,
      lineStyle: {
        color: t.palette[families.indexOf(family(names[i])) % t.palette.length],
        width: allowed ? 4.5 : 2.4,
        type: allowed ? "solid" : [11, 7],
      },
    };
  }),
  // Term symbols with true super- and subscripts, each tied to its curve end
  // by a thin leader line.
  graphic: names.flatMap((name, i) => {
    const color = t.palette[families.indexOf(family(name)) % t.palette.length];
    const { sup, core, sub, tail } = parts(name);
    const at = labelAt[i];
    return [
      {
        type: "line",
        z: 5,
        shape: { x1: at.from[0], y1: at.from[1], x2: at.to[0], y2: at.to[1] },
        style: { stroke: color, lineWidth: 1.2 },
        silent: true,
      },
      {
        type: "text",
        z: 6,
        x: at.x,
        y: at.y,
        silent: true,
        style: {
          text: `{s|${sup}}${core}{b|${sub}}${tail}`,
          fill: color,
          fontSize: 20,
          textAlign: at.align,
          textVerticalAlign: at.valign,
          rich: {
            s: { fill: color, fontSize: 16, verticalAlign: "top" },
            b: { fill: color, fontSize: 16, verticalAlign: "bottom" },
          },
        },
      },
    ];
  }),
});
