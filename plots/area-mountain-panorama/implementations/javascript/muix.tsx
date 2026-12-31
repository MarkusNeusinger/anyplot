// anyplot.ai
// area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-31
//# anyplot-orientation: landscape

import { LineChart } from "@mui/x-charts/LineChart";
import { useDrawingArea, useXScale, useYScale } from "@mui/x-charts/hooks";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";

const t = window.ANYPLOT_TOKENS;
const dark = window.ANYPLOT_THEME === "dark";

// Constants
const TITLE = "Blüemlisalp and the Bernese Alps from Niederhorn · area-mountain-panorama · javascript · muix · anyplot.ai";
const SOURCE = "Heights: © swisstopo";
const FEATURED = "Blüemlisalphorn"; // the summit the view is named after: bold label
const TITLE_H = 84;
const X_AXIS_H = 56; // band under the plot for the bearing ticks and title
const HEADROOM_DEG = 3.1; // sky above the highest skyline for the label shelves, in degrees
const BEARING_TICK_STEP = 15;
const COMPASS = { 135: "SE", 180: "S" }; // compass points on the bearing axis
const SKY_SHARE = dark ? 0.68 : 0.42; // how far the horizon sky is tinted toward the Imprint blue
const NEAR_ROCK_SHADE = dark ? 0.2 : 0.26; // the nearest ridge is the brand green darkened to this brightness
const FAR_SHARE = dark ? 0.25 : 0.5; // the farthest ridge's share of the nearest ridge's rock tone
const SHELF_H = 48; // vertical step between label shelves (px)
const LABEL_GAP_PX = 14; // minimum clear space between a label and a neighbouring label or leader
const CHAR_W_PX = 8.6; // approximate width of one 15 px bold label character
const CHAR_W_FEATURED_PX = 10.2; // the same at the featured summit's 17 px
const ELEV_UNIT = "m";

// Columns: set these to your data's column names
const BEARING = "bearing_deg"; // role: bearing_deg
const VIEW_ANGLE = "view_angle_deg"; // role: view_angle_deg
const RIDGE = "ridge"; // role: ridge
const PEAK = "peak"; // role: peak
const ELEVATION = "elevation_m"; // role: elevation_m

// Data: replace this block with your own records, one object per row
// Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
const RIDGE_LINES = [
  [
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2199 -2108 -2044 -2011 -1980 -1957 -1942 -1930 -1930 -1950 -1996 -2047",
    "-2107 -2175 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2179 -2090 -2065 -2118 -2068 -2009 -1921 -1970 -2027 -1941 -1884 -1771 -1696 -1613 -1556 -1458 -1412 -1357 -1297 -1215 -1112 -1088 -1029 -1044 -1037 -1056 -1115",
    "-1121 -1165 -1181 -1170 -1174 -1157 -1198 -1244 -1240 -1208 -1111 -1032 -917 -828 -784 -734 -634 -600 -584 -576 -645 -722 -759 -838 -873 -862 -730 -649 -571 -491 -445",
    "-339 -270 -297 -365 -438 -456 -479 -470 -423 -371 -201 -35 89 263 370 378 356 345 344 336 347 321 318 285 211 191 157 117 85 48 18 1 14 81 158 199 234 296 483 585 759 879",
    "984 1135 1317 1451 1509 1512 1448 1405 1346 1302 1246 1204 1142 1058 905 774 651 529 402 278 150 29 -69 -198 -329 -472 -627 -826 -995 -1125 -1242 -1344 -1436 -1513 -1581",
    "-1650 -1758 -1906 -2023 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200 -2200",
    "-2200 -2200 -2200 -2200 -2200 -2200",
  ],
  [
    "1667 1496 1513 1506 1349 1130 899 597 462 392 381 353 251 268 274 310 202 78 69 2 -3 -36 -40 -42 -42 -46 -52 -75 -86 -8 79 172 243 443 418 272 86 122 162 157 192 262 340",
    "377 420 441 490 492 513 436 349 418 401 281 210 146 74 -6 -98 -179 -221 -258 -337 -272 -246 -126 5 3 36 80 145 158 244 369 470 505 539 566 629 681 757 855 986 1025 1051",
    "1103 1165 1229 1278 1268 1165 1075 980 913 974 1105 1233 1503 2118 2175 2205 2135 1975 1860 1807 1737 1644 1547 1453 1364 1286 1253 1243 1237 1459 1486 1390 1328 1299",
    "1175 1145 1088 1038 1009 1161 1144 1111 1193 1132 1086 1058 1032 950 821 775 721 678 652 619 663 645 510 653 796 980 1228 1228 1372 1544 1841 1947 1942 1948 1940 1913",
    "1919 1802 1765 1847 1895 1887 1852 1806 1822 1902 1966 2048 2101 2123 2113 2030 1932 1833 1715 1731 1761 1638 1471 1365 1277 1305 1427 1518 1592 1715 1836 1982 2069 2138",
    "2176 2161 2155 2146 2128 2118 2098 2053 2034 2014 1983 1960 1986 1939 1926 1887 1824 1981 2076 2176 2292 2324 2318 2216 2311 2441 2508 2619 2692 2660 2562 2473 2379 2282",
    "2389 2455 2435 2398 2397 2406 2416 2392 2413 2448 2478 2400 2454 2469 2477 2508 2517 2513 2526 2510 2480 2495 2526 2566 2596 2659 2665 2609 2512 2448 2396 2398 2410 2440",
    "2558 2649 2745 2794 2804 2916 3028 3114 3158 3218 3242 3187 3249 3230 3261 3364 3361 3319 3239 3145 3086 3033 2950 2883 2776 2843 2857 2859 2772 2474 2472 2616 2686 2647",
    "2759 2844 2967 3142 3148 2973 2895 2753 2675 2639 2663 2771 2828 2836 2792 2639 2483 2299 2327 2373 2436 2529 2659 2669 2582 2455 2378 2300 2212 2211 2198 2120 2183 2259",
    "2270 2173 2039 1918 1812 1719 1639 1553 1428 1384 1412 1393 1313 1286 1311 1358 1370 1401 1493 1671 1739 1737 1770 1807 1855 2009 2133 2089 2052 2018 2028 2022 1974 1945",
    "1919 1879 1886 1940 1949 2056 2145 2287 2327 2258 2154 2062 1974 1841 1773 1819 1811 1807 1814 1810 1846 1872 1894 1960 1998 2069 2156 2241 2263 2147 2149 2019 1846 1728",
    "1608 1564 1487 1407 1569 1560 1432 1412 1581 1553 1474 1447 1503 1753 1967 2076 2085 2172 2152 1963 1865 1761 1588 1534 1472 1405 1345 1273 1214 1289 1290 1214 1154 1100",
    "1048 1023 1011 996 979 997 1040 1137 1165 1002 825 774 688 568 469 342 285 286 296 332 435 512 531 485 473 439 482 454 96 -73 -322 -482 -590 -678 -733 -727 -799 -832 -864",
    "-772 -693 -596 -540 -499 -496 -458 -344 -342 -263 -161 156 354 522 573 525 481 389 293 178 80 -23 -119 -239 -358 -493 -619 -750 -878 -975 -1058 -1138 -1222 -1300 -1369",
    "-1452 -1531 -1607 -1680 -1800",
  ],
  [
    "1907 1850 1771 1689 1653 1648 1655 1663 1663 1710 1802 1957 2137 2286 2399 2513 2599 2814 3028 3002 3175 3319 3409 3438 3268 3088 2936 2849 2751 2645 2567 2479 2343 2176",
    "2024 1789 1561 1415 1316 1216 1179 1083 990 913 911 995 1219 1469 1598 1647 1671 1747 1885 2017 2108 2208 2178 2273 2382 2467 2494 2483 2509 2563 2625 2674 2733 2859 2996",
    "3082 3149 3307 3498 3706 3691 3647 3597 3629 3693 3738 3884 3990 4120 4226 4458 4580 4711 4758 4828 4852 4856 4826 4728 4547 4428 4267 4145 4099 4190 4236 4195 4234 4221",
    "4205 4198 4192 4197 4217 4287 4379 4432 4562 4767 4907 4985 4964 4893 4820 4712 4606 4427 4248 4155 4028 3858 3771 3675 3677 3568 3544 3571 3595 3659 3653 3602 3520 3524",
    "3560 3701 3727 3697 3814 3957 4044 4198 4330 4355 4438 4563 4717 4736 4734 4754 4894 4970 4968 5006 5079 5048 4927 4806 4632 4493 4402 4362 4268 4057 4087 4003 4013 4216",
    "4240 4164 4087 4044 4068 4021 3957 3874 3832 3939 4081 4136 4217 4232 4173 4082 4051 4034 4002 3980 4008 3972 3914 3821 3775 3794 3780 3825 3825 3788 3736 3710 3805 4060",
    "4034 3985 3923 3907 3887 3853 3857 3785 3754 3636 3618 3537 3491 3509 3495 3450 3415 3357 3325 3415 3567 3657 3668 3636 3550 3530 3485 3396 3385 3329 3217 3045 2889 2808",
    "2776 2761 2778 2852 2890 2879 2850 2962 3065 3033 3019 3095 3210 3294 3494 3589 3720 3737 3708 3655 3594 3437 3288 3179 3081 3114 3158 3218 3242 3187 3249 3230 3261 3364",
    "3361 3319 3239 3268 3287 3362 3365 3277 3178 3162 3143 3024 3075 3250 3335 3585 3628 3563 3453 3357 3238 3142 3148 2973 2895 2753 2675 2639 2663 2771 2828 2836 2792 2639",
    "2594 2647 2945 3069 3100 3063 3116 3187 3254 3334 3421 3522 3592 3627 3647 3706 3775 3830 3834 3815 3777 3769 3738 3760 3817 3859 3798 3747 3632 3601 3613 3668 3667 3717",
    "3793 3819 3797 3702 3566 3464 3303 3219 3116 3039 3041 3006 3025 2929 2967 2892 2714 2570 2409 2234 2185 2327 2736 2939 3000 3019 3104 3119 3192 3214 3263 3410 3374 3277",
    "3165 3060 3014 3024 3056 2957 2811 2693 2610 2545 2516 2404 2263 2147 2149 2019 1847 1865 1867 1775 1775 1902 1937 1960 1891 1889 1802 1709 1807 1827 1889 1770 1967 2076",
    "2085 2172 2152 1963 1865 1761 1588 1534 1472 1405 1345 1273 1214 1289 1290 1214 1154 1100 1048 1023 1011 996 979 997 1040 1137 1165 1002 825 774 688 568 469 342 285 286",
    "296 332 435 512 531 485 484 489 538 626 760 859 1030 1184 1216 1179 1225 1242 1393 1548 1490 1445 1404 1389 1355 1257 978 845 721 590 550 699 782 858 865 760 720 615 588",
    "490 350 212 123 12 -151 -305 -483 -609 -701 -777 -830 -960 -1015 -1048 -1098 -1156 -1191 -1276 -1382 -1455 -1536",
  ],
  [
    "2470 2383 2328 2324 2295 2194 2145 2143 2161 2228 2352 2417 2486 2579 2632 2667 2758 2828 3028 3006 3175 3319 3489 3735 3967 3935 3752 3760 3687 3391 3247 2998 2852 2759",
    "2669 2644 2556 2606 2692 2642 2560 2518 2548 2500 2480 2477 2434 2524 2578 2555 2475 2482 2562 2490 2516 2565 2524 2392 2382 2467 2494 2612 2805 3087 3415 3441 3621 3847",
    "3791 3600 3408 3323 3498 3706 3691 3647 3597 3629 3693 3738 3884 3990 4120 4226 4458 4580 4711 4758 4828 4852 4856 4826 4728 4547 4428 4267 4145 4099 4190 4236 4195 4234",
    "4221 4205 4198 4192 4197 4217 4287 4379 4432 4562 4767 4907 4985 4964 4893 4820 4712 4606 4427 4248 4155 4028 3858 3771 3675 3677 3568 3544 3571 3595 3659 3653 3602 3520",
    "3524 3560 3701 3727 3697 3814 3957 4044 4198 4330 4355 4438 4563 4717 4736 4734 4754 4894 4970 4968 5006 5079 5048 4927 4806 4632 4493 4402 4362 4268 4057 4087 4003 4013",
    "4216 4240 4164 4087 4044 4068 4021 3957 3874 3832 3939 4081 4136 4217 4232 4173 4082 4051 4034 4002 3980 4008 3972 3914 3821 3775 3794 3780 3825 3825 3788 3736 3710 3805",
    "4060 4034 3985 3923 3907 3887 3853 3857 3785 3754 3636 3618 3537 3491 3509 3495 3450 3415 3357 3325 3415 3567 3657 3668 3636 3550 3530 3485 3396 3385 3329 3217 3045 2889",
    "2808 2776 2761 2778 2860 2890 2879 2850 2962 3065 3033 3019 3095 3210 3294 3494 3589 3720 3737 3708 3655 3594 3437 3288 3179 3081 3114 3158 3218 3242 3187 3249 3230 3261",
    "3364 3361 3319 3239 3268 3287 3362 3365 3277 3178 3162 3143 3024 3075 3250 3335 3585 3628 3563 3453 3357 3238 3142 3148 2973 2895 2753 2675 2639 2663 2771 2828 2836 2792",
    "2639 2594 2647 2945 3069 3100 3063 3116 3187 3254 3334 3421 3522 3592 3627 3647 3706 3775 3830 3834 3815 3777 3769 3738 3760 3817 3859 3798 3747 3632 3601 3613 3668 3667",
    "3717 3793 3819 3797 3702 3566 3464 3303 3219 3116 3039 3041 3006 3025 2929 2967 2892 2714 2570 2409 2234 2245 2327 2736 2939 3000 3019 3104 3119 3192 3214 3263 3410 3374",
    "3277 3165 3060 3014 3024 3056 2957 2811 2693 2610 2545 2516 2404 2263 2147 2149 2133 2373 2469 2623 2798 2918 2902 2865 2861 2776 2697 2656 2641 2694 2707 2784 2797 2775",
    "2680 2549 2425 2284 2174 2074 1975 1952 2139 2277 2315 2304 2239 2134 2016 1913 1791 1644 1534 1611 1630 1588 1475 1352 1196 1040 1137 1165 1002 947 1017 1139 1280 1292",
    "1278 1321 1299 1316 1349 1319 1245 1297 1417 1506 1501 1481 1429 1378 1456 1472 1498 1608 1739 1721 1686 1761 1750 1825 1861 1800 1852 1856 1820 1823 1787 1752 1715 1682",
    "1645 1654 1653 1694 1706 1713 1734 1739 1742 1633 1516 1399 1407 1336 1184 1079 1051 985 944 924 1047 1162 1075 1056 1075 1111 1131 1072 1083 977",
  ],
];
const SUMMIT_LINES = [
  "Schreckhorn; 116.9; 4078",
  "Finsteraarhorn; 125.5; 4274",
  "Eiger; 130.1; 3967",
  "Mönch; 134.9; 4106",
  "Jungfrau; 143.5; 4158",
  "Grosshorn; 157.5; 3754",
  "Breithorn; 163.3; 3780",
  "Gspaltenhorn; 169.9; 3436",
  "Blüemlisalphorn; 180.5; 3660",
  "Doldenhorn; 186.5; 3638",
  "Balmhorn; 191.1; 3690",
  "Rinderhorn; 195.7; 3449",
  "Wildstrubel; 208.7; 3244",
];
const data = (() => {
  const START = 112.1; // bearing of the first value of every ridge line, in degrees
  const STEP = 0.2; // bearing step between two values
  const summits = SUMMIT_LINES.map((line) => {
    const [name, bearing, height] = line.split(";").map((s) => s.trim());
    return { name, index: Math.round((Number(bearing) - START) / STEP), height: Number(height) };
  });
  // Ridge 1 is the nearest; the last one is the skyline, which carries the summit names
  return RIDGE_LINES.flatMap((lines, r) =>
    lines
      .join(" ")
      .split(/\s+/)
      .map((v, i) => {
        const summit = r === RIDGE_LINES.length - 1 ? summits.find((s) => s.index === i) : undefined;
        return {
          [BEARING]: Number((START + STEP * i).toFixed(1)),
          [VIEW_ANGLE]: Number(v) / 1000, // thousandths of a degree
          [RIDGE]: r + 1,
          [PEAK]: summit ? summit.name : null,
          [ELEVATION]: summit ? summit.height : null,
        };
      }),
  );
})();

// Plot: reads only data and the constants above
const mix = (a: string, b: string, share: number) =>
  "#" +
  [0, 1, 2]
    .map((k) => {
      const ch = (c: string) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
      return Math.round(ch(a) + (ch(b) - ch(a)) * share)
        .toString(16)
        .padStart(2, "0");
    })
    .join("");

const rows = data.filter((d) => Number.isFinite(d[VIEW_ANGLE]) && Number.isFinite(d[BEARING]));
const ridgeIds = [...new Set(rows.map((d) => d[RIDGE]))].sort((a, b) => b - a); // far to near
const bearings = [...new Set(rows.map((d) => d[BEARING]))].sort((a, b) => a - b);
const anglesOf = (ridge: number) => {
  const byBearing = new Map(rows.filter((d) => d[RIDGE] === ridge).map((d) => [d[BEARING], d[VIEW_ANGLE]]));
  return bearings.map((b) => byBearing.get(b) ?? null);
};
const peaks = rows.filter((d) => d[RIDGE] === ridgeIds[0] && d[PEAK]);

const allAngles = rows.map((d) => d[VIEW_ANGLE]);
const yLo = Math.min(...allAngles);
const yHi = Math.max(...allAngles) + HEADROOM_DEG;
const skylineMax = Math.max(...peaks.map((d) => d[VIEW_ANGLE]), ...anglesOf(ridgeIds[0]).filter((v) => v != null));

const BEARING_UNIT = "°";
const bearingTicks: number[] = [];
for (let v = Math.ceil(bearings[0] / BEARING_TICK_STEP) * BEARING_TICK_STEP; v <= bearings[bearings.length - 1]; v += BEARING_TICK_STEP) {
  bearingTicks.push(v);
}
const fmtBearing = (v: number) => `${v}${BEARING_UNIT}${COMPASS[v] ? ` ${COMPASS[v]}` : ""}`;
const fmtAngle = (v: number | null) => (v == null ? "" : `${v.toFixed(2)}${BEARING_UNIT}`);

// Sky from the page color down to a tinted horizon; rock from the sky's tone (far) to dark green (near)
const horizon = mix(t.pageBg, t.palette[2], SKY_SHARE);
const nearRock = mix("#000000", t.palette[0], NEAR_ROCK_SHADE);
const farRock = mix(horizon, nearRock, FAR_SHARE);
const rockAt = (i: number) => mix(farRock, nearRock, ridgeIds.length > 1 ? i / (ridgeIds.length - 1) : 1);
const onRock = dark ? t.ink : t.pageBg;

const SUBTITLE = `View from Niederhorn · ${peaks.length} named summits · bearing ${bearings[0]}${BEARING_UNIT} to ${bearings[bearings.length - 1]}${BEARING_UNIT} · height of the skyline as viewing angle above eye level`;

// Summit labels on shelves in the sky: each label takes the lowest shelf where it stays clear
// of the labels and leader lines already placed, so no leader runs through a name
function PeakLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  const { left, top, width, height } = useDrawingArea();

  const items = peaks.map((d) => ({
    d,
    x: xScale(d[BEARING]),
    w: String(d[PEAK]).length * (d[PEAK] === FEATURED ? CHAR_W_FEATURED_PX : CHAR_W_PX),
    shelf: 0,
  }));
  // Narrow labels first and lowest: a wide label above them only needs its leader to miss their names
  const order = [...items].sort((a, b) => a.w - b.w);
  order.forEach((it, i) => {
    const placed = order.slice(0, i);
    const clear = (s: number, o: (typeof items)[number]) => {
      const dx = Math.abs(it.x - o.x);
      if (s === o.shelf) return dx >= (it.w + o.w) / 2 + LABEL_GAP_PX;
      return dx >= (s > o.shelf ? o.w : it.w) / 2 + LABEL_GAP_PX;
    };
    it.shelf = [...Array(items.length).keys()].find((s) => placed.every((o) => clear(s, o))) ?? 0;
  });
  const baseY = yScale(skylineMax) - 52;

  return (
    <g>
      {items.map(({ d, x, shelf }) => {
        const featured = d[PEAK] === FEATURED;
        const apexY = yScale(d[VIEW_ANGLE]);
        const labelY = baseY - shelf * SHELF_H;
        const hint = `${d[PEAK]}, ${d[ELEVATION]} ${ELEV_UNIT}`;
        return (
          <g key={`${d[PEAK]}-${d[BEARING]}`}>
            <title>{hint}</title>
            <line
              x1={x}
              x2={x}
              y1={labelY + 26}
              y2={apexY - 5}
              stroke={t.inkSoft}
              strokeWidth={featured ? 1.8 : 1.2}
              strokeOpacity={0.75}
            />
            <circle cx={x} cy={apexY} r={featured ? 5 : 3.5} fill={t.palette[0]} stroke={onRock} strokeWidth={1.5} />
            <circle cx={x} cy={apexY} r={16} fill="none" pointerEvents="all" />
            <text x={x} y={labelY} textAnchor="middle" fontSize={featured ? 17 : 15} fontWeight={featured ? 800 : 700} fill={t.ink}>
              {d[PEAK]}
            </text>
            <text x={x} y={labelY + 19} textAnchor="middle" fontSize={featured ? 15 : 14} fill={t.inkSoft}>
              {`${d[ELEVATION]} ${ELEV_UNIT}`}
            </text>
          </g>
        );
      })}
      <text
        x={left + 14}
        y={top + height - 12}
        fontSize={14}
        fill={onRock}
        stroke={rockAt(ridgeIds.length - 1)}
        strokeWidth={3}
        paintOrder="stroke"
      >
        {SOURCE}
      </text>
    </g>
  );
}

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;

  return (
    <Box sx={{ width, height, bgcolor: t.pageBg, display: "flex", flexDirection: "column" }}>
      <Box sx={{ height: TITLE_H, px: "40px", pt: "18px", boxSizing: "border-box" }}>
        <Typography sx={{ color: t.ink, fontSize: "22px", fontWeight: 600, lineHeight: 1.2 }}>{TITLE}</Typography>
        <Typography sx={{ color: t.inkSoft, fontSize: "15px", lineHeight: 1.2, mt: "8px" }}>{SUBTITLE}</Typography>
      </Box>
      <Box
        sx={{
          background: `linear-gradient(to bottom, ${t.pageBg}, ${horizon} 70%, ${horizon} calc(100% - ${X_AXIS_H}px), ${t.pageBg} calc(100% - ${X_AXIS_H}px))`,
        }}
      >
        <LineChart
          width={width}
          height={height - TITLE_H}
          skipAnimation
          hideLegend
          xAxis={[
            {
              data: bearings,
              scaleType: "linear",
              min: bearings[0],
              max: bearings[bearings.length - 1],
              label: "Bearing, clockwise from north",
              height: X_AXIS_H,
              tickInterval: bearingTicks,
              valueFormatter: fmtBearing,
              tickLabelStyle: { fontSize: 15, fill: t.inkSoft },
              labelStyle: { fontSize: 16, fill: t.ink },
            },
          ]}
          yAxis={[{ min: yLo, max: yHi, position: "none" }]}
          series={ridgeIds.map((r, i) => ({
            id: `ridge${r}`,
            data: anglesOf(r),
            label: `Ridge ${r}`,
            color: rockAt(i),
            area: true,
            baseline: "min",
            showMark: false,
            curve: "linear",
            connectNulls: true,
            valueFormatter: fmtAngle,
          }))}
          margin={{ top: 0, right: 0, bottom: 0, left: 0 }}
          sx={{
            // MUI brightens area fills by default; each ridge keeps its own solid rock tone
            "& .MuiLineChart-area": { fillOpacity: 1, filter: "none" },
            // lines are drawn above every area, so a far ridge's outline would cross the nearer ones
            "& .MuiLineChart-line": { display: "none" },
            "& .MuiChartsAxis-line": { stroke: t.inkSoft },
            "& .MuiChartsAxis-tick": { stroke: t.inkSoft },
          }}
        >
          <PeakLabels />
        </LineChart>
      </Box>
    </Box>
  );
}
