// anyplot.ai
// line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const C_OVER_B = 4.5; // C/B of the classic d3 diagram
const Y_MAX = 90; // E/B ends at 90; higher curves leave through the top edge
const LABEL_GAP = 26; // minimum vertical distance between end labels, in px
const LABEL_WIDTH = 84; // minimum horizontal distance between labels above the frame, in px
const RIGHT_GAP = 14; // distance of the right-hand labels from the frame, in px
const TOP_GAP = 6; // distance of the labels above the frame from the frame, in px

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
  // The 20 terms of d3 in octahedral symmetry; roots of one block are numbered
  // upward in energy, so same-symmetry curves never swap identity.
  const terms = [
    ["⁴A₂g", true],
    ["⁴T₂g", true],
    ["⁴T₁g(F)", true],
    ["⁴T₁g(P)", true],
    ...[1, 2, 3, 4].map((n) => [`²Eg(${n})`, false]),
    ...[1, 2, 3, 4, 5].map((n) => [`²T₁g(${n})`, false]),
    ...[1, 2, 3, 4, 5].map((n) => [`²T₂g(${n})`, false]),
    ["²A₁g", false],
    ["²A₂g", false],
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
      ...doubletE.map((e) => e - ground),
      ...doubletT1.map((e) => e - ground),
      ...doubletT2.map((e) => e - ground),
      -2 * dq - 11 * B + 3 * C - ground,
      8 * dq - 11 * B + 3 * C - ground,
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

const grid = { left: 104, right: 136, top: 192, bottom: 94 };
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

// Pixel position of a data point inside the grid.
const plotWidth = window.ANYPLOT_SIZE.width - grid.left - grid.right;
const px = (x) => grid.left + ((x - xMin) / (xMax - xMin)) * plotWidth;
const py = (y) => grid.top + ((yMax - y) / (yMax - yMin)) * plotHeight;

// One color per symmetry and multiplicity: a term key minus its "(n)" or "(F)".
const classOf = (name) => name.replace(/\(.*\)$/, "");
const classes = [...new Set(names.map(classOf))];

// A curve that passes the top edge is cut at E/B = yMax: the points above it
// are replaced by the interpolated crossing, so the line ends on the frame.
const drawn = curves.map((rows) => {
  const points = rows.map((d) => [d[FIELD], d[ENERGY]]);
  const out = points.findIndex(([, e]) => e > yMax);
  if (out < 0) return { points, exit: null };
  const [x0, e0] = points[out - 1];
  const [x1, e1] = points[out];
  const exitX = x0 + ((yMax - e0) / (e1 - e0)) * (x1 - x0);
  return { points: [...points.slice(0, out), [exitX, yMax]], exit: exitX };
});

// Spread positions so neighbours keep at least `gap` between them. Only the
// labels move, never a curve.
const spread = (targets, gap, lo, hi) => {
  const order = targets.map((_, i) => i).sort((a, b) => targets[a] - targets[b]);
  const p = order.map((i) => targets[i]);
  for (let pass = 0; pass < 2000; pass += 1) {
    for (let k = 1; k < p.length; k += 1) {
      const over = gap - (p[k] - p[k - 1]);
      if (over > 0) {
        p[k - 1] -= over / 2;
        p[k] += over / 2;
      }
    }
    p.forEach((v, k) => {
      p[k] = Math.min(hi, Math.max(lo, v));
    });
  }
  const result = [];
  order.forEach((i, k) => {
    result[i] = p[k];
  });
  return result;
};

// End labels: curves that end inside the frame are labelled right of it, at the
// height of their last point; curves that leave the top edge are labelled above
// it, at the column where they leave.
const right = drawn.map((c, i) => i).filter((i) => drawn[i].exit === null);
const top = drawn.map((c, i) => i).filter((i) => drawn[i].exit !== null);
const rightY = spread(
  right.map((i) => py(drawn[i].points[drawn[i].points.length - 1][1])),
  LABEL_GAP,
  grid.top + LABEL_GAP / 2,
  grid.top + plotHeight,
);
const topX = spread(
  top.map((i) => px(drawn[i].exit)),
  LABEL_WIDTH,
  grid.left + LABEL_WIDTH / 2,
  grid.left + plotWidth + RIGHT_GAP + LABEL_WIDTH / 2,
);
const labelAt = {};
right.forEach((i, k) => {
  labelAt[i] = { x: grid.left + plotWidth + RIGHT_GAP, y: rightY[k], align: "left", valign: "middle" };
});
top.forEach((i, k) => {
  labelAt[i] = { x: topX[k], y: grid.top - TOP_GAP, align: "center", valign: "bottom" };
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
    confine: true,
    axisPointer: { type: "line", lineStyle: { color: t.inkSoft, type: "dashed" } },
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 13 },
    formatter: (items) =>
      `${FIELD} = ${Number(items[0].value[0]).toFixed(1)}<br/>` +
      [...items]
        .sort((a, b) => b.value[1] - a.value[1])
        .map((s) => `${s.marker}${s.seriesName}: ${s.value[1].toFixed(1)}`)
        .join("<br/>"),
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
      data: drawn[i].points,
      showSymbol: false,
      clip: false,
      lineStyle: {
        color: t.palette[classes.indexOf(classOf(names[i]))],
        width: allowed ? 4.5 : 2.4,
        type: allowed ? "solid" : [11, 7],
      },
    };
  }),
  graphic: curves.flatMap((rows, i) => {
    const color = t.palette[classes.indexOf(classOf(names[i]))];
    const { sup, core, sub, tail } = parts(names[i]);
    const at = labelAt[i];
    const endPoint = drawn[i].points[drawn[i].points.length - 1];
    // Leader: from the curve's end on the frame to the near edge of its label.
    const leaderEnd =
      at.align === "left"
        ? [at.x - 3, at.y]
        : [at.x, at.y + 1];
    return [
      {
        type: "polyline",
        silent: true,
        z: 10,
        shape: { points: [[px(endPoint[0]), py(endPoint[1])], leaderEnd] },
        style: { stroke: color, fill: "none", lineWidth: 1.2 },
      },
      {
        type: "text",
        silent: true,
        z: 11,
        style: {
          x: at.x,
          y: at.y,
          text: `{s|${sup}}${core}{b|${sub}}${tail}`,
          textAlign: at.align,
          textVerticalAlign: at.valign,
          fill: color,
          fontSize: 20,
          rich: {
            s: { fill: color, fontSize: 16, verticalAlign: "top" },
            b: { fill: color, fontSize: 16, verticalAlign: "bottom" },
          },
        },
      },
    ];
  }),
});
