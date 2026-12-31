// anyplot.ai
// area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME || "light";

// Columns: set these to your data's column names
const BEARING = "bearing_deg"; // role: bearing_deg
const VIEW_ANGLE = "view_angle_deg"; // role: view_angle_deg
const RIDGE = "ridge"; // role: ridge
const PEAK = "peak"; // role: peak
const ELEVATION = "elevation_m"; // role: elevation_m

// Constants
const BEARING_START = 128.1;
const BEARING_STEP = 0.2;
const FOCAL_PEAK = "Tödi"; // the best-known summit, set in bold
// Label block bottom (degrees) per summit, in the order of the summit lines: a staircase where summits stand close
const LABEL_LEVEL = [2.4, 2.15, 2.85, 2.6, 2.35, 2.12, 1.85, 2.3, 2.1, 2.25, 2.05];

// Data: Tödi and the Glarus Alps seen from Uetliberg, one row per bearing and ridge
// Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
const ridgeLines = [
  // ridge 1
  [
    "219 258 290 342 393 439 493 526 527 534 535 552 570 583 588 577 522 462 416 413 415 407 402 364 325 299 284 286 277 290 282 246 232 203 168 159 127 157 178 175 156 114",
    "110 60 9 4 7 9 -2 -2 16 44 52 50 61 143 239 294 299 316 337 371 406 416 409 460 493 484 511 596 599 560 631 619 603 606 623 640 655 668 677 672 678 706 755 756 736 750",
    "842 880 859 846 824 804 790 764 799 803 778 771 764 767 768 740 711 653 606 577 547 641 690 722 770 829 919 926 959 988 962 922 901 916 917 908 947 972 989 973 938 893",
    "859 790 756 707 669 732 779 844 873 903 933 960 966 894 879 866 791 655 565 523 570 577 614 609 565 569 571 565 526 419 317 414 567 646 730 876 936 949 943 911 867 799",
    "752 768 753 736 777 871 993 1037 1074 1088 1128 1142 1159 1160 1177 1202 1207 1168 1127 1111 1149 1210 1215 1162 1136 1127 1134 1135 1110 1123 1133 1155 1193 1191 1171",
    "1154 1042 970 915 873 830 807 707 591 595 488 358 241 187 180 177 175 175 181 166 143 132 120 112 97 52 81 135 214 319 451 589 706 713 654 624 588 572 683 775 778 746 804",
    "868 939 993 1108 1160 1198 1256 1321 1405 1484 1489 1478 1428 1372 1360 1278 1235 1197 1145 1151 1191 1204 1150 1089 1049 1049 1049 1020 950 884 778 647 569 500 503 438",
    "290 183 82 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
    "-50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50",
  ],
  // ridge 2
  [
    "1341 1328 1293 1277 1214 1308 1353 1392 1353 1234 1184 1194 1199 1193 1198 1193 1138 1144 1162 1196 1207 1237 1274 1359 1375 1461 1484 1503 1480 1403 1382 1307 1285 1250",
    "1260 1306 1336 1371 1285 1317 1372 1427 1370 1250 1246 1270 1112 1161 1177 1118 1202 1191 1209 1232 1213 1213 1136 1152 1218 1286 1331 1367 1379 1388 1389 1408 1407 1405",
    "1378 1360 1306 1268 1219 1299 1330 1380 1410 1416 1379 1416 1448 1403 1389 1394 1473 1533 1531 1468 1353 1388 1477 1432 1284 1178 1227 1206 1187 1192 1177 1171 1098 1072",
    "1051 1031 1042 1044 1009 997 974 961 981 988 988 983 957 956 991 988 962 922 901 916 917 909 947 972 989 973 952 944 967 965 930 979 1092 1220 1283 1333 1371 1369 1397",
    "1359 1351 1363 1417 1545 1545 1565 1541 1409 1501 1602 1489 1466 1415 1312 1199 1172 1159 1137 1367 1351 1307 1304 1216 1042 1125 1144 1203 1239 1343 1325 1219 1188 1156",
    "1165 1245 1377 1364 1216 1221 1221 1194 1202 1166 1235 1177 1202 1207 1168 1127 1111 1149 1210 1215 1162 1136 1127 1134 1135 1110 1123 1133 1155 1193 1191 1171 1154 1042",
    "970 915 873 830 909 957 978 1059 1074 1004 912 751 755 872 1066 1160 1147 1114 1194 1192 1235 1253 1319 1328 1249 1185 1166 1101 1092 1107 1113 1102 1084 1068 1059 1037",
    "1143 1156 1160 1160 1180 1202 1220 1189 1368 1372 1437 1435 1415 1405 1484 1489 1478 1428 1401 1360 1322 1314 1363 1359 1396 1437 1336 1282 1180 1119 1143 1143 1093 1060",
    "1026 1011 987 1010 964 959 977 999 989 911 795 680 550 421 257 115 -13 -50 -50 -50 -50 -50 -8 36 108 153 233 401 506 528 496 407 483 583 666 680 668 748 744 778 776 792",
    "834 877 947 988 1022 1014 875 701 602 452 343 239 147 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -50 -46 56 114 243 315 382",
    "464 519 600 707 841 872 1013 1216 1227 1263 1398 1382 1387 1372 1333 1364 1377 1257 1224 1279 1287 1224 1182 1118 1046 958 883 858 820 806 870 912 932 951 951 948 1007",
    "1046",
  ],
  // ridge 3
  [
    "1341 1328 1329 1358 1368 1347 1353 1392 1353 1234 1235 1277 1199 1193 1198 1193 1138 1226 1494 1585 1670 1708 1846 1894 1886 1797 1937 1936 1884 1898 1874 1875 1913 1874",
    "1915 1915 1899 1914 1728 1650 1629 1616 1613 1614 1592 1565 1614 1576 1583 1559 1548 1488 1481 1458 1417 1433 1529 1636 1734 1756 1799 1681 1695 1666 1713 1710 1586 1543",
    "1495 1420 1404 1478 1574 1603 1570 1530 1469 1446 1445 1460 1453 1403 1389 1394 1473 1533 1531 1468 1442 1413 1477 1438 1433 1400 1400 1390 1351 1373 1342 1329 1284 1334",
    "1342 1302 1243 1234 1223 1206 1187 1221 1295 1317 1315 1328 1354 1342 1337 1320 1297 1289 1371 1399 1409 1434 1451 1552 1539 1360 1232 1323 1286 1364 1526 1574 1643 1684",
    "1700 1543 1588 1459 1397 1385 1410 1464 1507 1545 1545 1595 1556 1523 1663 1646 1489 1466 1415 1362 1441 1511 1600 1535 1451 1583 1440 1400 1354 1342 1376 1298 1276 1305",
    "1343 1325 1286 1249 1229 1253 1323 1377 1364 1216 1237 1221 1194 1202 1198 1253 1252 1202 1207 1168 1127 1111 1149 1210 1215 1162 1136 1127 1134 1135 1110 1123 1133 1155",
    "1193 1191 1171 1154 1042 970 915 873 958 1000 1007 1032 1224 1238 1219 1299 1353 1559 1562 1573 1538 1539 1511 1504 1574 1674 1612 1714 1850 1896 1871 1797 1802 1834 1946",
    "1915 1840 1865 1858 1882 1845 1760 1692 1699 1607 1707 1837 1817 1769 1794 1776 1627 1611 1574 1679 1698 1759 1753 1737 1781 1809 1789 1718 1552 1557 1597 1563 1547 1471",
    "1373 1370 1351 1437 1594 1598 1494 1507 1498 1505 1478 1545 1547 1462 1369 1311 1313 1240 1035 841 720 659 650 638 587 553 469 470 549 651 796 890 1005 1149 1238 1411",
    "1423 1371 1268 1369 1444 1439 1333 1295 1237 1136 1053 1012 1017 1024 1014 988 1022 1014 913 857 849 792 728 643 541 482 664 675 650 677 753 827 861 872 889 906 892 864",
    "772 784 812 729 688 618 574 521 419 285 171 87 114 243 315 382 464 519 600 707 841 872 1013 1216 1227 1263 1398 1382 1387 1372 1333 1364 1377 1257 1224 1279 1287 1224",
    "1182 1118 1046 958 883 858 820 806 870 912 932 951 951 948 1007 1046",
  ],
  // ridge 4
  [
    "1341 1348 1380 1358 1368 1347 1353 1392 1397 1396 1323 1277 1258 1220 1198 1212 1181 1226 1494 1585 1670 1708 1846 1894 1886 1797 1937 1936 1884 1898 1874 1875 1913 1874",
    "1915 1915 1899 1914 1728 1650 1629 1616 1613 1614 1592 1565 1614 1576 1583 1559 1548 1488 1481 1458 1417 1433 1530 1641 1734 1756 1799 1681 1695 1666 1713 1710 1596 1562",
    "1515 1541 1498 1478 1574 1603 1570 1530 1469 1446 1445 1460 1453 1403 1389 1394 1473 1533 1531 1468 1470 1487 1479 1531 1518 1464 1492 1510 1596 1635 1666 1695 1750 1740",
    "1761 1793 1806 1674 1639 1626 1623 1825 1928 1980 2006 2028 2039 1970 1862 1803 1821 1892 1917 1844 1824 1796 1792 1797 1754 1841 1844 1873 1860 1725 1648 1590 1734 1787",
    "1918 1883 1869 1732 1636 1533 1668 1764 1735 1604 1545 1614 1588 1562 1663 1646 1489 1510 1543 1621 1743 1777 1720 1692 1662 1583 1576 1533 1511 1517 1576 1626 1697 1671",
    "1759 1845 1818 1745 1682 1522 1476 1556 1636 1567 1516 1384 1259 1202 1198 1253 1252 1202 1207 1169 1245 1377 1326 1303 1328 1487 1525 1444 1384 1358 1334 1215 1316 1263",
    "1193 1191 1171 1154 1095 1106 1131 1205 1270 1262 1289 1152 1224 1262 1347 1306 1353 1559 1562 1573 1538 1539 1539 1593 1691 1762 1737 1714 1850 1896 1871 1797 1802 1834",
    "1946 1915 1840 1865 1858 1882 1867 1853 1766 1797 1745 1707 1837 1817 1769 1794 1776 1679 1688 1705 1679 1698 1759 1753 1737 1781 1809 1789 1721 1792 1704 1605 1563 1547",
    "1576 1602 1843 1839 1806 1729 1686 1694 1675 1611 1609 1675 1682 1565 1607 1600 1562 1499 1493 1536 1549 1618 1573 1561 1533 1526 1459 1385 1354 1376 1380 1315 1353 1351",
    "1390 1383 1431 1423 1371 1268 1369 1444 1439 1333 1295 1237 1280 1356 1274 1158 1196 1119 1121 1241 1241 1188 1236 1217 1240 1299 1184 1202 1191 1207 1259 1300 1326 1316",
    "1414 1559 1676 1618 1527 1556 1667 1659 1617 1702 1691 1528 1513 1588 1548 1481 1589 1502 1546 1471 1405 1382 1388 1370 1327 1335 1388 1435 1415 1389 1320 1448 1549 1553",
    "1492 1394 1414 1497 1438 1377 1257 1224 1279 1287 1224 1182 1123 1089 958 905 899 992 965 870 912 932 951 951 948 1007 1046",
  ],
];
const summitLines = [
  "Vrenelisgärtli; 132.7; 2905",
  "Bös Fulen; 140.1; 2801",
  "Tödi; 150.9; 3612",
  "Gross Schärhorn; 155.3; 3296",
  "Gross Ruchen; 159.5; 3137",
  "Gross Windgällen; 162.3; 3187",
  "Bristen; 167.3; 3073",
  "Uri Rotstock; 175.7; 2929",
  "Titlis; 182.9; 3238",
  "Schreckhorn; 197.9; 4078",
  "Mönch; 202.7; 4106",
];
const summits = new Map(
  summitLines.map((line) => {
    const [name, bearing, height] = line.split("; ");
    return [Number(bearing), { name, height: Number(height) }];
  }),
);
const data = ridgeLines.flatMap((lines, k) =>
  lines
    .join(" ")
    .split(/\s+/)
    .map((v, i) => {
      const bearing = Math.round((BEARING_START + i * BEARING_STEP) * 10) / 10;
      const summit = k === ridgeLines.length - 1 ? summits.get(bearing) : undefined;
      return {
        [BEARING]: bearing,
        [VIEW_ANGLE]: Number(v) / 1000,
        [RIDGE]: k + 1,
        [PEAK]: summit?.name ?? null,
        [ELEVATION]: summit?.height ?? null,
      };
    }),
);

// Plot
const ridges = [...new Set(data.map((d) => d[RIDGE]))].sort((a, b) => b - a); // far to near
const xMin = Math.min(...data.map((d) => d[BEARING]));
const xMax = Math.max(...data.map((d) => d[BEARING]));
const yMin = Math.min(...data.map((d) => d[VIEW_ANGLE]));
const peaks = data.filter((d) => d[PEAK] != null);
const yMax = Math.max(...LABEL_LEVEL) + 0.32;

const mix = (a, b, f) => {
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(a, k) + (ch(b, k) - ch(a, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Imprint blue, blended with the page color, is the sky from the zenith (top) to the horizon (bottom)
const IMPRINT_BLUE = "#4467A3";
const sky = THEME === "dark"
  ? { top: mix(t.pageBg, IMPRINT_BLUE, 0.3), mid: mix(t.pageBg, IMPRINT_BLUE, 0.65), bottom: IMPRINT_BLUE }
  : { top: mix(IMPRINT_BLUE, t.pageBg, 0.6), mid: mix(IMPRINT_BLUE, t.pageBg, 0.8), bottom: mix(IMPRINT_BLUE, t.pageBg, 0.93) };
// Distance layers step through the imprint_seq marks ramp (low -> high); the nearest layer is the strongest
const SEQ_MARKS = THEME === "dark"
  ? [[0, "#6F7E20"], [0.21, "#009E73"], [1, "#CDD9FF"]]
  : [[0, "#009E73"], [0.687, "#024582"], [1, "#351E45"]];
const rampAt = (p) => {
  const j = Math.max(1, SEQ_MARKS.findIndex(([pos]) => pos >= p));
  const [p0, c0] = SEQ_MARKS[j - 1];
  const [p1, c1] = SEQ_MARKS[j];
  return mix(c0, c1, (p - p0) / (p1 - p0));
};
// Light page: far = low end of the ramp, near = high end; dark page: the ramp runs dark -> bright, so near = low end
const layerColor = (ridge) => {
  const nearness = ridges.indexOf(ridge) / (ridges.length - 1); // ridges run far to near: 0 = farthest
  return rampAt(THEME === "dark" ? 1 - nearness : nearness);
};
const labelInk = t.ink;
const rockInk = THEME === "dark" ? t.ink : t.pageBg;

const titleText = "Tödi and the Glarus Alps from Uetliberg · area-mountain-panorama · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round(22 * Math.min(1.0, 67 / titleText.length)));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: t.pageBg,
  title: { text: titleText, left: "center", top: 18, textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "normal" } },
  grid: { left: 40, right: 40, top: 70, bottom: 70 },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (p) => (p.seriesType === "scatter" ? `<b>${p.data[2]}</b><br/>${p.data[3]} m` : ""),
  },
  xAxis: {
    type: "value",
    min: xMin,
    max: xMax,
    name: "Bearing (clockwise from north)",
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.inkSoft, fontSize: 16 },
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      customValues: [135, 157.5, 180, 202.5],
      formatter: (v) => `${v}° ${{ 135: "SE", 157.5: "SSE", 180: "S", 202.5: "SSW" }[v]}`,
    },
    axisLine: { show: false },
    axisTick: { show: true, customValues: [135, 157.5, 180, 202.5], lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },
  yAxis: { type: "value", min: yMin, max: yMax, show: false, splitLine: { show: false } },
  series: [
    {
      // Sky: a gradient that fills the whole plot behind the layers
      type: "line",
      data: [[xMin, yMax], [xMax, yMax]],
      symbol: "none",
      silent: true,
      lineStyle: { width: 0 },
      areaStyle: {
        origin: "start",
        opacity: 1,
        color: {
          type: "linear", x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [{ offset: 0, color: sky.top }, { offset: 0.5, color: sky.mid }, { offset: 1, color: sky.bottom }],
        },
      },
      z: 0,
    },
    ...ridges.map((ridge, n) => ({
      type: "line",
      name: `Ridge ${ridge}`,
      data: data.filter((d) => d[RIDGE] === ridge).map((d) => [d[BEARING], d[VIEW_ANGLE]]),
      symbol: "none",
      silent: true,
      lineStyle: { width: 0 },
      areaStyle: { origin: "start", opacity: 1, color: layerColor(ridge) },
      z: 2 + n,
    })),
    {
      // One invisible hit target per labeled summit, at its top on the skyline
      type: "scatter",
      data: peaks.map((d) => [d[BEARING], d[VIEW_ANGLE], d[PEAK], d[ELEVATION]]),
      symbolSize: 18,
      itemStyle: { color: "transparent" },
      emphasis: { itemStyle: { color: t.palette[0] } },
      z: 20,
    },
  ],
});

// Summit labels: a thin leader line up from the top, the name and below it the height beside the line
const graphics = peaks.flatMap((d, i) => {
  const [px, py] = chart.convertToPixel("grid", [d[BEARING], d[VIEW_ANGLE]]);
  const top = chart.convertToPixel("grid", [d[BEARING], LABEL_LEVEL[i] + 0.18])[1];
  const focal = d[PEAK] === FOCAL_PEAK;
  return [
    { type: "line", z: 30, shape: { x1: px, y1: py - 2, x2: px, y2: top }, style: { stroke: labelInk, lineWidth: focal ? 1.8 : 1.2, opacity: 0.75 } },
    { type: "circle", z: 30, shape: { cx: px, cy: py - 2, r: focal ? 5 : 3.5 }, style: { fill: t.palette[0], stroke: labelInk, lineWidth: 1 } },
    {
      type: "text", z: 30, x: px + 6, y: top - 2,
      style: { text: d[PEAK], fill: labelInk, fontSize: focal ? 22 : 17, fontWeight: focal ? "bold" : "normal", textVerticalAlign: "top" },
    },
    {
      type: "text", z: 30, x: px + 6, y: top + (focal ? 25 : 21),
      style: { text: `${d[ELEVATION]} m`, fill: t.inkSoft, fontSize: focal ? 19 : 15, textVerticalAlign: "top" },
    },
  ];
});

// Source line, small print in the lower right corner on the rock
const [cornerX, cornerY] = chart.convertToPixel("grid", [xMax, yMin]);
graphics.push({
  type: "text", z: 30, x: cornerX - 12, y: cornerY - 12,
  style: { text: "Heights: © swisstopo", fill: rockInk, fontSize: 14, textAlign: "right", textVerticalAlign: "bottom" },
});

chart.setOption({ graphic: graphics });
