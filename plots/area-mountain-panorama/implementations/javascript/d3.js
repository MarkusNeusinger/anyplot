// anyplot.ai
// area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Created: 2026-12-31

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 50, bottom: 110, left: 50 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const theme = window.ANYPLOT_THEME;

// Constants
const ANCHOR = "Les Diablerets"; // the best-known summit of the view, drawn in bold
const COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"];
const HEADROOM = 0.6; // share of the angle range kept free above the skyline for the labels
// Rock tones from the farthest layer (toward the sky) to the nearest one, per theme
const ROCK = theme === "light" ? ["#7B95AD", "#101C28"] : ["#2A4258", "#060A0E"];
const SKY = theme === "light"
  ? [["0%", "#6FB2D2"], ["65%", "#BDD9EE"], ["100%", "#DCEEF8"]]
  : [["0%", "#14283D"], ["65%", "#2A4A68"], ["100%", "#3F6485"]];
const RIM = theme === "light" ? "#E8F2FA" : "#9DBBD4"; // thin light edge that separates a layer from the next

// Columns: set these to your data's column names
const BEARING = "bearing_deg"; // role: bearing_deg
const ANGLE = "view_angle_deg"; // role: view_angle_deg
const RIDGE = "ridge"; // role: ridge
const PEAK = "peak"; // role: peak
const ELEV = "elevation_m"; // role: elevation_m

// Data: replace this block with your own records, one object per bearing and ridge
const data = (() => {
  const FIRST_BEARING = 100.1;
  const STEP = 0.2;
  // Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
  const RIDGE_LINES = [
    [
      "-1600 -1600 -1600 -1600 -1600 -1567 -1472 -1389 -1347 -1336 -1380 -1502 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1519 -1449 -1411 -1381 -1349 -1338 -1374",
      "-1427 -1444 -1447 -1419 -1357 -1374 -1442 -1463 -1445 -1403 -1299 -1257 -1209 -1153 -1143 -1093 -1101 -1013 -884 -802 -698 -657 -660 -520 -439 -402 -362 -316 -237 -160",
      "-110 -38 -37 -77 -82 -111 -138 -163 -161 -166 -206 -224 -270 -248 -274 -288 -306 -305 -344 -405 -417 -339 -232 -60 25 96 121 133 157 210 328 535 649 774 881 889 874 866",
      "973 953 878 894 973 961 955 942 987 965 824 868 832 838 825 796 731 672 700 666 608 510 494 489 418 421 416 415 451 497 454 416 417 407 398 419 483 534 652 847 866 831",
      "735 649 500 328 186 44 -109 -234 -373 -504 -652 -805 -958 -1095 -1244 -1386 -1518 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600",
      "-1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1579",
      "-1536 -1495 -1469 -1437 -1365 -1368 -1374 -1372 -1364 -1339 -1289 -1186 -1073 -1037 -958 -919 -877 -838 -794 -726 -650 -598 -548 -487 -444 -388 -357 -309 -242 -55 112 200",
      "306 532 754 780 735 695 654 558 648 669 550 424 262 288 314 312 301 358 412 479 520 571 632 710 811 896 958 1003 1045 1073 1113 1133 1178 1215 1233 1244 1251 1260 1272",
      "1280 1287 1291 1297 1298 1291 1233 1215 1159 1141 1105 1091 1083 1024 1025 1019 982 944 864 858 873 929 1158 1389 1650 1958 2194 2362 2338 2288 2273 2095 1888 1774 1631",
      "1309 989 907 813 845 845 850 893 946 1022 1175 1318 1582 1869 2165 2309 2338 2143 1671 1306 1192 1109 1061 1069 1132 1183 1262 1338 1329 1286 1238 1176 1165 1131 1089",
      "1050 964 867 758 680 594 507 420 322 232 150 73 -1 -79 -139 -192 -245 -286 -302 -337 -414 -479 -477 -477 -439 -381 -332 -292 -296 -351 -439 -532 -634 -728 -840 -936 -1033",
      "-1133 -1250 -1363 -1475 -1585 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600",
      "-1600 -1600 -1600",
    ],
    [
      "38 51 70 84 80 123 180 173 235 254 213 197 196 163 174 150 136 66 78 85 117 153 131 12 -66 -158 -234 -260 -219 -207 -214 -273 -177 -62 31 94 141 187 235 307 325 350 386",
      "430 461 463 520 584 636 724 787 800 844 922 976 1058 1178 1353 1523 1641 1813 1870 1759 1761 1872 1962 1892 1735 1635 1585 1529 1493 1547 1663 1755 1749 1635 1556 1441",
      "1341 1276 1217 1132 1037 957 935 1063 1098 1009 1024 1134 1197 1109 1075 1043 979 1027 1002 1087 1195 1268 1364 1389 1370 1226 1102 931 868 832 838 825 796 731 672 700",
      "666 608 510 494 489 418 421 416 415 451 497 454 416 417 407 398 419 483 534 652 847 866 831 735 649 500 328 186 44 -109 -234 -373 -504 -652 -805 -958 -1095 -1004 -841",
      "-710 -633 -609 -611 -562 -402 -207 -181 -238 -289 -312 -327 -323 -317 -330 -461 -520 -501 -436 -403 -401 -409 -415 -417 -420 -363 -266 -155 -15 78 -82 -135 -209 -287 -343",
      "-358 -296 -157 -52 -10 -79 -125 -259 -302 -342 -302 -266 -217 -173 -201 -354 -280 -183 4 82 44 -90 -162 -147 -155 -155 -146 -120 -102 -31 38 51 -10 -70 -142 -183 -162 -55",
      "112 200 306 532 754 780 735 695 654 558 648 669 550 424 262 288 314 312 301 358 412 479 520 571 632 710 811 896 958 1003 1045 1073 1113 1133 1178 1215 1233 1244 1251 1260",
      "1272 1280 1287 1291 1297 1298 1291 1233 1215 1159 1141 1105 1091 1083 1024 1025 1019 982 944 864 858 873 929 1158 1389 1650 1958 2194 2362 2338 2288 2273 2095 1888 1774",
      "1631 1309 989 907 813 845 845 850 893 946 1022 1175 1318 1582 1869 2165 2309 2338 2143 1671 1306 1192 1109 1061 1069 1132 1183 1262 1338 1329 1286 1238 1176 1165 1131",
      "1089 1050 964 867 758 680 594 507 420 322 232 150 73 -1 -79 -139 -192 -245 -286 -302 -337 -414 -479 -477 -477 -439 -381 -332 -292 -296 -351 -439 -532 -634 -728 -840 -936",
      "-1033 -1133 -1250 -1363 -1475 -1585 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600",
      "-1600 -1600 -1600 -1600",
    ],
    [
      "38 51 70 84 80 123 180 173 235 254 213 197 196 163 174 150 136 224 486 694 865 963 930 824 701 353 244 377 359 264 185 145 109 41 31 94 141 187 235 307 325 350 386 562",
      "599 518 633 695 759 870 928 1012 1102 1163 1150 1059 1178 1353 1523 1641 1813 1870 1759 1761 1872 1962 1892 1735 1635 1589 1707 1733 1573 1663 1758 1819 1905 1938 1967",
      "1978 1878 1805 1734 1699 1721 1736 1720 1778 1804 1809 1818 1815 1778 1758 1779 1868 1968 2030 2109 2136 2170 2165 2222 2247 2290 2421 2652 2712 2559 2457 2405 2383 2352",
      "2295 2119 2014 2035 2148 2263 2371 2435 2244 2059 2096 2137 2151 2184 2218 2252 2287 2338 2382 2418 2412 2401 2373 2435 2552 2646 2675 2688 2730 2735 2746 2750 2748 2716",
      "2701 2765 2790 2838 2891 2940 2968 2973 2975 2983 2863 2606 2417 2323 2292 2437 2552 2599 2581 2499 2348 2160 1980 1914 1874 1837 1796 1864 1916 1963 2012 2040 2075 2036",
      "1989 1912 1861 1715 1607 1427 1237 1167 1107 1022 1007 1017 1111 1212 1223 1134 1182 1172 1120 1163 1243 1273 1315 1398 1458 1457 1447 1425 1492 1496 1481 1477 1485 1538",
      "1555 1503 1544 1582 1633 1651 1702 1707 1739 1772 1795 1850 1885 1879 1857 1805 1703 1600 1505 1538 1518 1611 1636 1509 1430 1481 1534 1563 1686 1710 1651 1566 1637 1676",
      "1774 1856 1912 1940 1996 2038 2063 2072 2139 2160 2177 2210 2238 2168 2066 1974 1910 1538 1272 1280 1306 1365 1533 1544 1337 1233 1215 1159 1141 1105 1139 1192 1159 1025",
      "1019 982 944 864 858 873 929 1158 1389 1650 1958 2194 2362 2338 2288 2273 2095 1888 1774 1631 1309 989 907 813 845 845 896 1059 1082 1047 1175 1318 1582 1869 2165 2309",
      "2338 2143 1671 1306 1192 1109 1061 1069 1132 1183 1262 1338 1329 1286 1238 1176 1165 1131 1089 1050 964 867 758 680 594 507 420 322 232 150 73 -1 -79 -139 -192 -245 -286",
      "-302 -337 -414 -479 -477 -477 -439 -381 -332 -292 -296 -351 -439 -532 -634 -728 -840 -936 -1033 -1133 -1250 -1363 -1475 -1585 -1600 -1600 -1600 -1600 -1600 -1600 -1600",
      "-1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600 -1600",
    ],
    [
      "1184 1179 1219 1176 1234 1248 1310 1354 1426 1409 1413 1341 1311 1222 1282 1353 1369 1348 1329 1487 1548 1520 1569 1577 1668 1763 1839 1867 1948 2062 2087 2107 2115 2051",
      "2007 1916 1916 1878 1934 1927 1755 1693 1729 1686 1741 1856 1889 1827 1819 1866 1890 1864 1847 1919 1928 1870 1713 1703 1654 1641 1813 1870 1759 1761 1872 1962 1892 1735",
      "1635 1589 1707 1733 1573 1663 1758 1819 1905 1938 1967 1978 1878 1805 1734 1699 1721 1736 1720 1778 1804 1809 1818 1815 1778 1758 1779 1868 1968 2030 2109 2136 2170 2165",
      "2222 2247 2290 2421 2652 2712 2559 2457 2405 2383 2352 2295 2119 2014 2035 2148 2263 2371 2435 2244 2059 2096 2137 2151 2184 2218 2252 2287 2338 2382 2418 2412 2401 2373",
      "2435 2552 2646 2675 2688 2730 2735 2746 2750 2748 2716 2701 2765 2790 2838 2891 2940 2968 2973 2975 2983 2863 2606 2417 2323 2292 2437 2552 2599 2581 2499 2348 2160 1980",
      "1914 1874 1837 1796 1864 1916 1963 2012 2040 2075 2036 1989 1912 1861 1715 1607 1427 1237 1226 1213 1175 1125 1225 1265 1266 1298 1349 1318 1283 1396 1454 1326 1362 1362",
      "1485 1674 1727 1693 1721 1805 1761 1654 1642 1548 1538 1555 1503 1544 1582 1633 1651 1702 1707 1739 1772 1795 1850 1885 1879 1857 1805 1703 1600 1505 1538 1518 1611 1636",
      "1509 1430 1481 1534 1563 1686 1710 1651 1566 1637 1676 1774 1856 1912 1940 1996 2038 2063 2072 2139 2160 2177 2210 2238 2168 2066 1974 1910 1538 1327 1280 1317 1391 1533",
      "1544 1738 1755 1733 1739 1859 1904 1910 1858 1793 1802 1686 1451 1290 1305 1354 1381 1474 1552 1657 1764 1958 2194 2362 2338 2288 2273 2095 1888 1774 1631 1309 1473 1543",
      "1513 1613 1638 1584 1534 1500 1534 1551 1591 1639 1869 2165 2309 2338 2143 1735 1777 1468 1257 1094 1069 1132 1183 1262 1338 1329 1286 1238 1176 1165 1131 1089 1050 964",
      "867 758 680 668 508 483 509 480 364 441 503 544 628 689 740 764 827 889 940 934 996 1004 1002 1144 1248 1312 1365 1360 1321 1307 1286 1374 1364 1488 1563 1526 1683 1542",
      "1486 1487 1586 1723 1772 1806 1770 1671 1626 1586 1628 1685 1758 1758 1617 1557 1590 1718 1773 1736 1717 1744 1650 1816 1882 1913 1935 1861",
    ],
  ];
  // Summits as "name; bearing; height in meters"
  const SUMMITS = [
    "Wildhorn; 106.5; 3250",
    "Le Tarent; 113.1; 2548",
    "Oldenhorn; 121.5; 3123",
    "Les Diablerets; 131.1; 3216",
    "Haut de Cry; 141.9; 2970",
    "Tête à Pierre Grept; 145.5; 2904",
    "Grand Muveran; 152.3; 3051",
    "Grand Combin; 155.9; 4310",
    "Tour de Mayen; 159.1; 2327",
    "Tour d'Aï; 163.9; 2331",
    "Le Tour Noir; 175.3; 3836",
  ];
  const named = new Map(SUMMITS.map((line) => {
    const [name, bearing, elev] = line.split("; ");
    return [Math.round((Number(bearing) - FIRST_BEARING) / STEP), { name, elev: Number(elev) }];
  }));
  return RIDGE_LINES.flatMap((lines, r) => lines.join(" ").split(" ").map((v, i) => {
    const summit = r === RIDGE_LINES.length - 1 ? named.get(i) : undefined;
    return {
      [BEARING]: Math.round((FIRST_BEARING + i * STEP) * 10) / 10,
      [ANGLE]: Number(v) / 1000,
      [RIDGE]: r + 1,
      [PEAK]: summit ? summit.name : null,
      [ELEV]: summit ? summit.elev : null,
    };
  }));
})();

// Plot
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const defs = svg.append("defs");
defs.append("clipPath").attr("id", "clip-inner").append("rect").attr("width", iw).attr("height", ih);
const skyGrad = defs.append("linearGradient").attr("id", "grad-sky")
  .attr("x1", "0").attr("y1", "0").attr("x2", "0").attr("y2", "1");
skyGrad.selectAll("stop").data(SKY).join("stop")
  .attr("offset", (d) => d[0]).attr("stop-color", (d) => d[1]);

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);
g.append("rect").attr("width", iw).attr("height", ih).attr("fill", "url(#grad-sky)");

// Scales: the angle axis is stretched so the skyline fills most of the plot height
const [bearingMin, bearingMax] = d3.extent(data, (d) => d[BEARING]);
const [angleMin, angleMax] = d3.extent(data, (d) => d[ANGLE]);
const x = d3.scaleLinear().domain([bearingMin, bearingMax]).range([0, iw]);
const y = d3.scaleLinear().domain([angleMin, angleMax + HEADROOM * (angleMax - angleMin)]).range([ih, 0]);

// Ridge layers from the farthest (largest number) to the nearest, each filled down to the lower edge
const ridges = d3.groups(data, (d) => d[RIDGE]).sort((a, b) => b[0] - a[0]);
const rock = d3.scaleLinear().domain([0, 1]).range(ROCK).interpolate(d3.interpolateRgb);
const area = d3.area().x((d) => x(d[BEARING])).y0(ih).y1((d) => y(d[ANGLE])).defined((d) => Number.isFinite(d[ANGLE]) && Number.isFinite(d[BEARING])).curve(d3.curveLinear);
const edge = d3.line().x((d) => x(d[BEARING])).y((d) => y(d[ANGLE]))
  .defined((d) => Number.isFinite(d[ANGLE]) && Number.isFinite(d[BEARING]) && d[ANGLE] > angleMin).curve(d3.curveLinear);
ridges.forEach(([, rows], k) => {
  const fill = rock(ridges.length > 1 ? k / (ridges.length - 1) : 0);
  g.append("path").datum(rows).attr("clip-path", "url(#clip-inner)")
    .attr("d", area).attr("fill", fill);
  g.append("path").datum(rows).attr("clip-path", "url(#clip-inner)")
    .attr("d", edge).attr("fill", "none").attr("stroke", RIM)
    .attr("stroke-opacity", 0.55).attr("stroke-width", 1.4).attr("stroke-linejoin", "round");
});

// Horizontal axis: compass points every 22.5 degrees with their bearing
const compassTicks = d3.range(Math.ceil(bearingMin / 22.5), Math.floor(bearingMax / 22.5) + 1).map((k) => k * 22.5);
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(
  d3.axisBottom(x).tickValues(compassTicks).tickSize(8)
    .tickFormat((v) => `${COMPASS[((Math.round(v / 22.5) % 16) + 16) % 16]} ${v}°`)
);
xAxis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "17px").attr("dy", "1.1em");
xAxis.selectAll("line").attr("stroke", t.inkSoft);
xAxis.select(".domain").attr("stroke", t.inkSoft);
g.append("text").attr("x", iw / 2).attr("y", ih + 78).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "18px").text("Bearing (degrees clockwise from north)");

// Summit labels: name with its height below, each raised to the lowest place where no label
// touches another label or a leader line and none leaves the plot
const summits = data.filter((d) => d[PEAK] != null && Number.isFinite(d[ANGLE]) && Number.isFinite(d[BEARING])).sort((a, b) => a[BEARING] - b[BEARING]).map((d) => ({
  name: d[PEAK], elev: d[ELEV], px: x(d[BEARING]), py: y(d[ANGLE]), anchor: d[PEAK] === ANCHOR,
}));
const measure = svg.append("text").style("visibility", "hidden");
const textWidth = (str, size, weight) => {
  measure.style("font-size", `${size}px`).style("font-weight", weight).text(str);
  return measure.node().getComputedTextLength();
};
summits.forEach((s) => {
  s.nameSize = s.anchor ? 22 : 17;
  s.elevSize = s.anchor ? 18 : 15;
  s.half = Math.max(
    textWidth(s.name, s.nameSize, s.anchor ? 700 : 600),
    textWidth(`${s.elev} m`, s.elevSize, 400)
  ) / 2 + 6;
  s.blockH = s.nameSize + s.elevSize + 8;
});
measure.remove();
const overlaps = (a0, a1, b0, b1) => a0 < b1 && b0 < a1;
// Backtracking search for a place for every label: the crowded summits go first, each label tries
// the lowest places first, centred on its leader or shifted to one side, and none may touch
// another label or a leader line
const crowd = (s) => summits.filter((o) => Math.abs(o.px - s.px) < s.half + o.half + 20).length;
const queue = [...summits].sort((a, b) => crowd(b) - crowd(a) || a.px - b.px);
let budget = 20000;
const isFree = (s, { top, bottom, cx }, done) => cx - s.half >= 2 && cx + s.half <= iw - 2 && done.every((o) =>
  !(overlaps(cx - s.half, cx + s.half, o.cx - o.half, o.cx + o.half) && overlaps(top - 4, bottom + 4, o.top - 4, o.bottom + 4))
  && !(Math.abs(s.px - o.cx) < o.half + 6 && overlaps(bottom, s.py, o.top - 3, o.bottom + 3))
  && !(Math.abs(o.px - cx) < s.half + 6 && overlaps(o.bottom, o.py, top - 3, bottom + 3))
);
const boxes = (s) => d3.range(s.py - 28, s.blockH + 4, -6).flatMap((bottom) =>
  [0, -0.6, 0.6, -1, 1].map((shift) => ({ top: bottom - s.blockH, bottom, cx: s.px + shift * s.half })));
const place = (i, done) => {
  if (i === queue.length) return done;
  const s = queue[i];
  for (const box of boxes(s)) {
    // Forward check: every label still to place must keep at least one free place
    const next = [...done, { ...s, ...box }];
    if (budget-- > 0 && isFree(s, box, done)
      && queue.slice(i + 1).every((r) => boxes(r).some((b) => isFree(r, b, next)))) {
      const result = place(i + 1, next);
      if (result) return result;
    }
  }
  return null;
};
const layout = place(0, []) ?? queue.map((s) => ({ ...s, top: s.py - 28 - s.blockH, bottom: s.py - 28, cx: s.px }));
layout.forEach((b) => Object.assign(summits.find((s) => s.name === b.name), { top: b.top, bottom: b.bottom, cx: b.cx }));

const peaks = g.selectAll(".peak").data(summits).join("g").attr("class", "peak");
peaks.append("line")
  .attr("x1", (s) => s.px).attr("x2", (s) => s.px)
  .attr("y1", (s) => s.py - 8).attr("y2", (s) => s.bottom + 4)
  .attr("stroke", (s) => (s.anchor ? t.palette[0] : t.inkSoft))
  .attr("stroke-width", (s) => (s.anchor ? 2.4 : 1.4));
peaks.append("circle")
  .attr("cx", (s) => s.px).attr("cy", (s) => s.py).attr("r", (s) => (s.anchor ? 6 : 4))
  .attr("fill", (s) => (s.anchor ? t.palette[0] : t.inkSoft))
  .attr("stroke", RIM).attr("stroke-width", 1.2);
peaks.append("text")
  .attr("x", (s) => s.cx).attr("y", (s) => s.top + s.nameSize - 3).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-weight", (s) => (s.anchor ? "700" : "600"))
  .style("font-size", (s) => `${s.nameSize}px`)
  .text((s) => s.name);
peaks.append("text")
  .attr("x", (s) => s.cx).attr("y", (s) => s.bottom - 2).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", (s) => `${s.elevSize}px`)
  .text((s) => `${s.elev} m`);
// Pointing at a summit shows its name and height
peaks.append("circle")
  .attr("cx", (s) => s.px).attr("cy", (s) => s.py).attr("r", 14).attr("fill", "transparent")
  .append("title").text((s) => `${s.name}: ${s.elev} m`);

// Source, small print on the rock
g.append("text").attr("x", iw * 0.55).attr("y", ih - 14).attr("text-anchor", "start")
  .attr("fill", "#E3E8EC").style("font-size", "15px").text("Heights: © swisstopo");

// Title
svg.append("text").attr("x", width / 2).attr("y", 50).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "24px").style("font-weight", "600")
  .text("Les Diablerets from Rochers de Naye · area-mountain-panorama · javascript · d3 · anyplot.ai");
