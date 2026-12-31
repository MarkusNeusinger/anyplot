// anyplot.ai
// area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;

// Constants
const FOCAL_PEAK = "Titlis"; // the best-known summit, set in bold and larger type
const START_BEARING = 124.1; // bearing of the first value of every ridge line
const BEARING_STEP = 0.2; // degrees between two values
const MILLI = 1000; // the ridge lines hold thousandths of a degree
const CREDIT = "Heights: © swisstopo";

// Columns: set these to your data's column names
const BEARING = "bearing_deg"; // role: bearing_deg
const ANGLE = "view_angle_deg"; // role: view_angle_deg
const RIDGE = "ridge"; // role: ridge
const PEAK = "peak"; // role: peak
const HEIGHT = "elevation_m"; // role: elevation_m

// Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
// Each ridge line is a list of short text lines of viewing angles in thousandths of a degree, ridge 1 (nearest) first
const RIDGE_LINES = [
  [
    "-650 -574 -502 -437 -392 -342 -244 -149 -94 -48 -12 50 92 141 165 185 224 235 218 128 189 180 231 289 346 364 397 412 402 341 327 331 272 59 -131 -452 -674 -810 -886 -900",
    "-900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -868 -758 -557 -484 -326 -230 -254 -285 -212 -208 -260 -273 -279",
    "-329 -362 -297 -248 -267 -374 -417 -506 -807 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900",
    "-900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900",
    "-900 -900 -900 -807 -723 -597 -440 -349 -240 58 302 422 473 465 441 418 387 349 303 302 261 215 185 167 122 -2 -130 -234 -336 -217 -15 231 482 583 722 735 727 725 742 795",
    "863 881 903 930 972 1109 1125 1153 1112 1072 976 876 808 764 724 705 682 691 640 556 445 476 501 432 377 329 230 196 169 205 181 76 111 96 110 104 103 48 144 182 195 287",
    "281 304 365 346 266 249 293 388 484 648 678 672 680 693 700 700 707 697 693 690 694 722 754 814 829 829 829 871 906 891 801 707 977 1278 1317 1352 1361 1367 1403 1551",
    "1595 1595 1578 1560 1536 1509 1479 1449 1423 1411 1402 1370 1404 1413 1372 1486 1618 1646 1617 1576 1515 1487 1476 1469 1464 1389 1290 1271 1256 1244 1348 1533 1683 1724",
    "1866 1888 1895 1841 1825 1800 1706 1724 1709 1653 1794 1887 1776 1629 1503 1421 1319 1216 1168 1162 1110 1044 949 848 861 854 808 769 688 596 557 548 507 453 402 392 365",
    "334 327 306 272 248 268 301 334 307 249 197 179 178 180 140 73 18 -34 -103 -242 -396 -517 -608 -711 -769 -817 -798 -707 -578 -425 -242 -120 -107 -78 -59 -57 -33 -15 -74",
    "-170 -263 -357 -442 -577 -696 -818 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900",
    "-900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900",
    "-873 -848 -830 -880 -852 -795 -686 -599 -607 -652 -513 -505 -508 -545 -468 -424 -317 -293 -245 -161 -27 19 124 191 232 202 95 -127 -220 -304 -501 -706 -900 -900",
  ],
  [
    "1131 1285 1335 1348 1341 1347 1460 1464 1397 1276 1187 1286 1421 1635 1519 1306 1272 1160 1049 1018 1019 1023 1101 1120 1187 1215 1232 1213 1212 1262 1334 1509 1571 1408",
    "1236 1287 1409 1547 1519 1264 1111 1151 1133 1101 1013 1027 1094 1072 972 872 890 890 928 844 905 918 902 820 950 1084 1112 978 756 706 750 686 559 482 472 562 655 736",
    "755 667 404 233 96 57 33 15 -8 -44 -77 86 127 71 -66 -179 -213 -256 -306 -365 -386 -339 -310 -303 -358 -393 -487 -686 -781 -900 -900 -900 -900 -900 -900 -900 -900 -900",
    "-900 -900 -900 -900 -862 -780 -725 -712 -687 -639 -567 -476 -414 -349 -255 -164 -50 45 171 258 210 11 -357 -603 -791 -900 -900 -900 -900 -900 -900 -900 -900 -900 -900",
    "-807 -723 -597 -440 -349 -240 58 302 422 473 465 441 418 387 349 303 302 261 215 185 167 122 -2 -130 -234 -43 -20 207 414 593 818 989 1140 1368 1446 1733 1842 1809 1750",
    "1793 1864 1869 1805 1741 1790 1814 1774 1799 1792 1750 1663 1647 1612 1621 1676 1820 1911 1874 2077 2121 1911 1775 1766 1826 2058 2220 2246 2226 2567 2553 2678 2677 2625",
    "2562 2478 2422 2427 2472 2536 2635 2781 2842 2740 2601 2505 2446 2401 2188 2160 2325 2383 2432 2480 2522 2526 2436 2305 2157 2022 1957 2041 2165 2238 2246 2142 2003 1968",
    "1989 2105 2315 2511 2541 2530 2488 2419 2390 2329 2314 2473 2455 2355 2198 2064 1981 2026 2010 1961 1927 1892 1955 2223 2269 2176 2105 2176 2363 2429 2365 2343 2318 2270",
    "2349 2435 2455 2459 2507 2494 2416 2388 2273 2055 1888 1797 1866 1888 1909 1948 1963 1936 1891 1879 1870 1842 1794 1887 1776 1629 1503 1432 1418 1312 1379 1454 1485 1596",
    "1715 1952 1983 1961 1918 1717 1718 1771 1757 1549 1638 1794 1745 1692 1707 1685 1674 1796 1847 1853 1843 1741 1664 1509 1438 1360 1286 1270 1263 1263 1285 1263 1080 900",
    "683 510 309 91 -14 -129 -261 -349 -451 -558 -425 -242 -120 -107 -78 -59 -57 -33 -15 -74 -170 -263 -357 -442 -577 -382 -159 21 240 454 450 485 479 477 562 788 822 776 739",
    "715 681 654 711 824 952 998 1025 1035 1037 1010 886 746 624 421 349 254 170 -13 131 280 446 562 526 476 532 611 575 456 508 510 486 461 505 507 516 484 461 478 423 444",
    "437 415 382 310 254 241 152 125 89 -14 -90 -144 -272 -358 -523 -461 -323 -273 -305 -315 -388 -495 -468 -424 -317 -293 -199 -119 -27 19 124 191 232 202 137 -125 -220 -304",
    "-501 -706 -828 -900",
  ],
  [
    "1523 1526 1526 1566 1553 1558 1653 1715 1725 1642 1509 1525 1562 1635 1646 1696 1733 1802 1939 1995 2062 2043 1961 1900 1887 1873 1893 1894 1866 1970 1934 1963 2018 2041",
    "2056 2034 1819 1724 1706 1563 1599 1639 1679 1737 1851 1907 2168 2159 2118 2026 1863 1760 1538 1540 1542 1538 1464 1683 1828 1807 1745 1654 1576 1658 1698 1701 1835 1948",
    "1941 1819 1757 1630 1502 1465 1541 1519 1545 1605 1692 1779 1919 2026 1979 1935 1884 1850 1838 1664 1641 1686 1697 1627 1556 1569 1454 1505 1686 1751 1763 1668 1771 1929",
    "1994 2104 2231 2226 2152 2041 2015 1960 1864 1680 1719 1765 1843 1924 1950 1896 1753 1851 1837 1711 1646 1599 1446 1341 1403 1447 1497 1523 1516 1414 1303 1217 1182 1060",
    "970 935 834 766 679 589 439 308 241 202 120 214 396 458 580 728 766 713 715 852 978 1116 1293 1429 1622 1724 1708 1599 1501 1334 1276 1359 1362 1239 1111 1112 1115 1136",
    "1116 1003 989 1140 1368 1446 1733 1842 1809 1750 1793 1864 1869 1805 1741 1790 1814 1774 1799 1792 1750 1663 1647 1612 1621 1676 1820 1911 1874 2077 2121 1911 1775 1766",
    "1826 2058 2220 2246 2226 2567 2553 2678 2677 2625 2562 2478 2422 2427 2472 2536 2635 2781 2842 2740 2601 2505 2446 2401 2188 2160 2325 2383 2432 2480 2522 2526 2480 2468",
    "2528 2571 2563 2484 2440 2521 2477 2351 2170 2258 2340 2363 2339 2511 2541 2530 2488 2419 2390 2329 2314 2473 2455 2355 2198 2064 2163 2208 2104 2088 2096 2070 2127 2223",
    "2269 2176 2105 2176 2363 2429 2365 2343 2318 2270 2349 2435 2455 2459 2507 2494 2416 2388 2273 2055 1923 1852 1866 1888 1909 1948 1963 1936 1891 1879 1884 2160 2443 2429",
    "2428 2404 2338 2263 2181 2118 2112 2129 2086 2024 1881 2051 2068 1961 1918 1717 1718 1771 1757 1823 1878 1922 1958 1939 1898 1871 1827 1796 1847 1853 1843 1753 1664 1806",
    "1947 1938 1870 1837 1859 1603 1806 1784 1735 1685 1578 1500 1469 1393 1444 1460 1337 1212 1184 1182 1090 1032 1081 1197 1279 1322 1402 1413 1373 1388 1407 1479 1466 1449",
    "1426 1552 1556 1527 1514 1434 1361 1324 1435 1403 1313 1383 1489 1540 1563 1521 1380 1335 1263 1235 1230 1128 1065 1035 1037 1010 886 895 905 943 916 830 850 927 980 977",
    "912 884 867 839 778 733 713 686 715 753 744 734 685 732 689 786 887 899 839 752 768 694 591 529 422 302 364 396 471 444 398 348 287 285 319 391 430 407 389 399 265 207",
    "150 182 225 233 171 77 173 224 236 191 232 202 137 62 47 -34 -161 -305 -416 -602",
  ],
  [
    "1523 1526 1526 1566 1553 1558 1653 1715 1725 1683 1763 1743 1779 1811 1849 1848 1911 2020 2010 2075 2122 2172 2222 2247 2267 2233 2153 2027 1990 1989 1961 1963 2018 2041",
    "2056 2034 1819 1724 1706 1563 1599 1639 1679 1737 1851 1907 2168 2159 2118 2026 1863 1760 1538 1540 1542 1538 1464 1683 1828 1807 1745 1654 1576 1658 1698 1701 1835 1948",
    "1941 1819 1757 1630 1502 1465 1541 1519 1545 1605 1692 1779 1919 2026 1979 1935 1884 1850 1838 1664 1641 1686 1697 1627 1556 1569 1454 1505 1686 1751 1763 1668 1771 1929",
    "1994 2104 2231 2226 2152 2041 2015 1960 1864 1680 1719 1765 1843 1924 1950 1896 1753 1851 1837 1711 1646 1599 1446 1341 1403 1447 1497 1523 1516 1414 1303 1217 1182 1060",
    "970 935 950 1019 1041 978 1026 1021 1049 1090 1041 955 1000 1010 1077 1072 1025 1098 1135 1085 1083 1171 1376 1486 1622 1724 1708 1599 1501 1510 1569 1523 1553 1487 1429",
    "1498 1463 1433 1409 1285 1170 1193 1368 1446 1733 1842 1809 1750 1793 1864 1869 1805 1741 1790 1814 1774 1799 1792 1750 1663 1647 1612 1621 1676 1820 1911 1874 2077 2121",
    "1911 1775 1766 1826 2058 2220 2246 2226 2567 2553 2678 2677 2625 2562 2478 2422 2427 2472 2536 2635 2781 2842 2740 2601 2505 2446 2401 2188 2160 2325 2383 2432 2480 2522",
    "2526 2480 2468 2528 2571 2563 2484 2440 2521 2477 2351 2170 2258 2340 2363 2339 2511 2541 2530 2488 2419 2390 2329 2314 2473 2455 2355 2198 2064 2163 2208 2104 2088 2096",
    "2070 2127 2223 2269 2176 2105 2176 2363 2429 2365 2343 2318 2270 2349 2435 2455 2459 2507 2494 2416 2388 2273 2055 1923 1852 1866 1888 1909 1948 1963 1936 1891 1889 2089",
    "2160 2443 2429 2428 2404 2338 2263 2181 2118 2112 2129 2086 2024 1992 2051 2068 1961 1918 1717 1718 1771 1757 1823 1878 1922 1958 1939 1898 1871 1827 1796 1847 1853 1843",
    "1753 1664 1806 1947 1938 1870 1837 1859 1603 1806 1784 1735 1685 1578 1500 1469 1393 1444 1460 1337 1212 1184 1210 1296 1270 1295 1333 1279 1322 1402 1413 1373 1388 1407",
    "1479 1466 1474 1426 1552 1556 1527 1514 1434 1361 1324 1435 1403 1313 1383 1489 1540 1563 1521 1380 1377 1395 1344 1388 1476 1535 1622 1812 1961 1938 1810 1742 1662 1602",
    "1670 1660 1736 1831 1917 1890 1900 1840 1905 1979 1917 1713 1685 1723 1772 1729 1675 1726 1719 1785 1763 1653 1572 1734 1772 1609 1491 1473 1510 1554 1528 1498 1472 1410",
    "1430 1540 1658 1704 1676 1567 1662 1635 1579 1418 1299 1267 1265 1173 1096 957 827 865 889 1035 995 1016 1027 1007 934 877 855 889 887 803 788 706 871",
  ]
];
// Summits as "name; bearing; height in meters"
const SUMMIT_LINES = [
  "Tödi; 128.9; 3612",
  "Gross Schärhorn; 133.3; 3296",
  "Gross Ruchen; 140.3; 3137",
  "Gross Windgällen; 144.9; 3187",
  "Bristen; 156.3; 3073",
  "Uri Rotstock; 169.3; 2929",
  "Ruchstock; 182.1; 2813",
  "Titlis; 185.7; 3238",
  "Finsteraarhorn; 204.7; 4274",
  "Schreckhorn; 207.7; 4078",
  "Mönch; 213.3; 4106"
];

// Data: one row per bearing and ridge; peak and elevation_m stand on ridge 4 (the skyline) only
const data = (() => {
  const summits = SUMMIT_LINES.map((l) => l.split(";").map((s) => s.trim()));
  const rows = [];
  RIDGE_LINES.forEach((lines, r) => {
    const values = lines.flatMap((l) => l.split(/\s+/).map(Number));
    values.forEach((v, i) => {
      rows.push({
        [BEARING]: Math.round((START_BEARING + i * BEARING_STEP) * 10) / 10,
        [ANGLE]: v / MILLI,
        [RIDGE]: r + 1,
        [PEAK]: null,
        [HEIGHT]: null,
      });
    });
  });
  const skyline = rows.filter((d) => d[RIDGE] === RIDGE_LINES.length);
  for (const [name, bearing, height] of summits) {
    const row = skyline.reduce((a, b) => (Math.abs(b[BEARING] - bearing) < Math.abs(a[BEARING] - bearing) ? b : a));
    row[PEAK] = name;
    row[HEIGHT] = Number(height);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const ridgeIds = [...new Set(data.map((d) => d[RIDGE]))].sort((a, b) => a - b);
const far = ridgeIds[ridgeIds.length - 1];
const bearings = data.map((d) => d[BEARING]);
const xMin = Math.min(...bearings);
const xMax = Math.max(...bearings);
const angles = data.map((d) => d[ANGLE]);
const yMin = Math.min(...angles);
const yMax = Math.max(...angles) * 1.62; // headroom for the staggered summit labels
const ridgeRows = (id) => data.filter((d) => d[RIDGE] === id);
const skylineRows = ridgeRows(far);
const summitRows = skylineRows.filter((d) => d[PEAK] != null);

// Rock tones, nearest ridge darkest, each farther layer one step closer to the sky
const rock = {
  light: ["#161b21", "#33414f", "#5c7084", "#8fa3b6"],
  dark: ["#050607", "#1d2733", "#37495f", "#576d8a"],
}[theme];
const skyHigh = theme === "light" ? "#2e6fa8" : "#080d1f";
const skyMid = theme === "light" ? "#7fb3d8" : "#0f1a36";
const skyLow = theme === "light" ? "#d6eaf8" : "#1A1A17";

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const skyPlugin = {
  id: "skyGradient",
  // beforeDraw keeps the gradient under the dataset fills
  beforeDraw(chart) {
    const { ctx, chartArea: { left, top, right, bottom } } = chart;
    const g = ctx.createLinearGradient(0, top, 0, bottom);
    g.addColorStop(0, skyHigh);
    g.addColorStop(0.42, skyMid);
    g.addColorStop(1, skyLow);
    ctx.save();
    ctx.fillStyle = g;
    ctx.fillRect(left, top, right - left, bottom - top);
    ctx.restore();
  },
};

const hits = (a, b) => a.l < b.r && a.r > b.l && a.t < b.b && a.b > b.t;

// the first few free spots of a label, lowest lift first and the least pushed aside first: it clears the
// skyline, the labels placed before it and their leader lines, and its own leader stays under it
const spots = (it, placed, { ca, skyX, skyY }) => {
  const { px, py, half } = it;
  const found = [];
  for (let lift = 30; found.length < 8 && lift < ca.bottom - ca.top; lift += 6) {
    for (const shift of [0, -0.5, 0.5, -1, 1]) {
      const cx = Math.min(Math.max(px + shift * (half - 14), ca.left + half + 4), ca.right - half - 4);
      const ly = py - lift;
      const cand = { l: cx - half, r: cx + half, t: ly - 20, b: ly + 24 };
      const leader = { l: px - 3, r: px + 3, t: cand.b, b: py - 6 };
      const clearSky = skyX.every((x, i) => x < cand.l - 4 || x > cand.r + 4 || skyY[i] > cand.b + 6);
      const clearLabels = placed.every((p) => !hits(cand, { l: p.l - 5, r: p.r + 5, t: p.t - 3, b: p.b + 3 })
        && !hits(cand, p.leader) && !hits(leader, p));
      if (px > cand.l + 6 && px < cand.r - 6 && cand.t >= ca.top + 4 && clearSky && clearLabels) {
        found.push({ ...cand, leader, ly, cx, it });
      }
    }
  }
  return found;
};

// depth-first search for a layout that holds every label; the budget in `state` makes it always end
const search = (i, placed, state) => {
  if (placed.length > state.best.length) state.best = placed;
  if (i === state.items.length || state.budget-- <= 0) return state.best.length === state.items.length;
  return spots(state.items[i], placed, state).some((spot) => search(i + 1, [...placed, spot], state));
};

const labelPlugin = {
  id: "summitLabels",
  afterDraw(chart) {
    const { ctx, chartArea: ca, scales: { x: xSc, y: ySc } } = chart;
    const skyX = skylineRows.map((d) => xSc.getPixelForValue(d[BEARING]));
    const skyY = skylineRows.map((d) => ySc.getPixelForValue(d[ANGLE]));
    ctx.save();
    ctx.textAlign = "center";
    const items = summitRows.map((s) => {
      const focal = s[PEAK] === FOCAL_PEAK;
      const nameFont = `${focal ? "bold 19" : "15"}px system-ui, sans-serif`;
      const heightFont = `${focal ? 16 : 14}px system-ui, sans-serif`;
      const heightText = `${s[HEIGHT]} m`;
      ctx.font = nameFont;
      const nameW = ctx.measureText(s[PEAK]).width;
      ctx.font = heightFont;
      const half = Math.max(nameW, ctx.measureText(heightText).width) / 2 + 7;
      return { s, nameFont, heightFont, heightText, half, px: xSc.getPixelForValue(s[BEARING]), py: ySc.getPixelForValue(s[ANGLE]) };
    });
    const state = { items, ca, skyX, skyY, budget: 20000, best: [] };
    search(0, [], state);
    state.best.forEach((box) => {
      const { s, px, py, nameFont, heightFont, heightText } = box.it;
      // thin leader from the summit up to its label
      ctx.strokeStyle = t.inkSoft;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.moveTo(px, py - 6);
      ctx.lineTo(px, box.b);
      ctx.stroke();
      // label plate so the text reads on every part of the sky
      ctx.globalAlpha = 0.88;
      ctx.fillStyle = t.pageBg;
      ctx.beginPath();
      ctx.roundRect(box.l, box.t, box.r - box.l, box.b - box.t, 5);
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.fillStyle = t.ink;
      ctx.font = nameFont;
      ctx.fillText(s[PEAK], box.cx, box.ly);
      ctx.font = heightFont;
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(heightText, box.cx, box.ly + 18);
    });
    // source credit in the lower left corner, on the nearest ridge
    ctx.textAlign = "left";
    ctx.font = "14px system-ui, sans-serif";
    ctx.fillStyle = "#FAF8F1";
    ctx.fillText(CREDIT, ca.left + 12, ca.bottom - 12);
    ctx.restore();
  },
};

const ridgeDatasets = [...ridgeIds].reverse().map((id) => ({
  type: "line",
  label: `Ridge ${id}`,
  order: id, // the farthest ridge draws first, the nearest last
  data: ridgeRows(id).map((d) => ({ x: d[BEARING], y: d[ANGLE] })),
  parsing: false,
  fill: "start",
  backgroundColor: rock[id - 1],
  borderColor: rock[id - 1],
  borderWidth: 0,
  pointRadius: 0,
  pointHoverRadius: 0,
  tension: 0,
}));

const summitDataset = {
  type: "scatter",
  label: "Summits",
  order: 0,
  data: summitRows.map((d) => ({ x: d[BEARING], y: d[ANGLE], name: d[PEAK], height: d[HEIGHT] })),
  parsing: false,
  backgroundColor: t.palette[0],
  borderColor: t.pageBg,
  borderWidth: 1.5,
  pointRadius: summitRows.map((d) => (d[PEAK] === FOCAL_PEAK ? 7 : 5)),
  pointHoverRadius: 9,
  hitRadius: 14,
};

new Chart(canvas, {
  type: "line",
  data: { datasets: [...ridgeDatasets, summitDataset] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 0, right: 0, top: 4, bottom: 0 } },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "Titlis and the Central Alps from Rigi Kulm · area-mountain-panorama · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 10, bottom: 10 },
      },
      legend: { display: false },
      tooltip: {
        filter: (item) => item.dataset.label === "Summits",
        callbacks: {
          title: (items) => items[0]?.raw?.name ?? "",
          label: (item) => (item.raw?.height == null ? "" : `${item.raw.height} m`),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        // a tick every 10 degrees, the compass point added where the bearing is one
        afterBuildTicks(axis) {
          const first = Math.ceil(xMin / 10) * 10;
          axis.ticks = Array.from({ length: Math.floor((xMax - first) / 10) + 1 }, (_, i) => ({ value: first + i * 10 }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 15 },
          callback: (v) => {
            const point = v % 45 === 0 ? ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][(v / 45) % 8] : "";
            return point ? `${point} ${v}°` : `${v}°`;
          },
        },
        grid: { display: false },
        border: { color: t.inkSoft },
        title: { display: true, text: "Bearing (clockwise from north)", color: t.ink, font: { size: 16 } },
      },
      y: { display: false, min: yMin, max: yMax, grid: { display: false } },
    },
  },
  plugins: [skyPlugin, labelPlugin],
});
