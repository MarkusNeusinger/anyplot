// anyplot.ai
// area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
// Library: Highcharts | Node
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Updated: 2026-12-31

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Sky and rock tones are thematic, not Imprint categories: the nearest ridge is the darkest
// rock and every farther ridge steps toward the sky, so the layers read as depth.
const SKY_TOP = THEME === "dark" ? "#1B2B3A" : "#BBD5E8";
const SKY_BOTTOM = THEME === "dark" ? "#6E8392" : "#FAF8F1";
const ROCK_NEAR = THEME === "dark" ? "#080A0B" : "#25221C";
const ROCK_FAR = THEME === "dark" ? "#33444F" : "#9DAEBB";
const RIM = THEME === "dark" ? "#B9C7D2" : "#FFFFFF";
const CREDIT_INK = "#EFEBE1";
const FOCAL = "Piz Bernina"; // best-known summit, drawn larger and bold

// Columns: set these to your data's column names
const BEARING = "Bearing (°)"; // role: bearing_deg
const VIEW_ANGLE = "View angle (°)"; // role: view_angle_deg
const RIDGE = "Ridge (1 = nearest)"; // role: ridge
const PEAK = "Peak"; // role: peak
const ELEVATION = "Elevation (m)"; // role: elevation_m

// Data: one row per bearing and ridge line, summits on ridge 4 (the skyline) only
const FIRST_BEARING = 160.05; // bearing of the first value of every ridge line
const STEP = 0.1; // degrees between two values

// Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
// Each ridge line is a list of text lines of viewing angles in thousandths of a degree.
const RIDGE_LINES = [
  // ridge 1: terrain up to 6 km away
  [
    "5198 5148 5099 5051 5004 4958 4913 4866 4813 4757 4702 4647 4592 4537 4483 4429 4375 4321 4268 4215 4163 4111 4060 4010 3960 3907 3850 3794 3739 3685 3632 3581 3530 3480",
    "3431 3383 3336 3286 3235 3183 3132 3080 3029 2976 2915 2853 2791 2729 2667 2605 2542 2480 2417 2354 2292 2229 2165 2101 2036 1975 1923 1869 1815 1760 1704 1647 1589 1530",
    "1470 1407 1342 1270 1197 1125 1052 980 908 835 761 687 613 540 467 395 324 253 183 115 49 -17 -83 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -70 -16 31 95 155 211 266 316 366 408 442 476 506 544 574 601 635 656 676 679 679 679 672 662 637 572 507 421 332 259 202 146",
    "82 20 -69 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -64 68 195 324 450",
    "529 589 638 681 726 791 850 904 963 1022 1071 1119 1193 1273 1332 1335 1354 1399 1465 1533 1637 1755 1900 2007 2084 2176 2264 2362 2508 2672 2827 2993 3167 3340 3425 3513",
    "3525 3521 3553 3590 3635 3635 3628 3620 3577 3489 3416 3339 3284 3189 3094 2982 2896 2766 2588 2416 2238 2162 2137 2110 2079 2050 2026 2003 1979 1960 1944 1942 1945 1956",
    "1975 1989 1991 1993 2001 2023 2044 2071 2098 2120 2203 2281 2368 2506 2646 2699 2697 2678 2639 2597 2571 2544 2492 2439 2396 2362 2337 2329 2315 2281 2216 2149 2092 2057",
    "2024 1995 1971 1947 1896 1848 1805 1771 1729 1670 1607 1543 1460 1380 1302 1214 1134 1057 966 873 788 715 655 609 565 523 467 414 368 327 285",
  ],
  // ridge 2: terrain up to 11 km away
  [
    "5198 5148 5099 5051 5004 4958 4913 4866 4813 4757 4702 4647 4592 4537 4483 4429 4375 4321 4268 4215 4163 4111 4060 4010 3960 3907 3850 3794 3739 3685 3632 3581 3530 3480",
    "3431 3383 3336 3286 3235 3183 3132 3080 3029 2976 2915 2853 2791 2729 2667 2605 2542 2480 2417 2354 2292 2229 2165 2101 2036 1975 1923 1869 1815 1760 1704 1647 1589 1530",
    "1470 1407 1342 1331 1369 1415 1462 1505 1547 1571 1584 1588 1593 1607 1624 1631 1640 1653 1664 1707 1746 1785 1902 1967 2029 2079 2127 2170 2219 2277 2334 2395 2459 2523",
    "2596 2667 2742 2817 2902 2985 3065 3141 3205 3262 3319 3364 3416 3447 3482 3513 3543 3575 3596 3621 3636 3676 3721 3775 3827 3876 3927 3987 4052 4122 4197 4271 4345 4411",
    "4470 4509 4544 4576 4609 4638 4651 4659 4670 4682 4697 4711 4723 4735 4748 4766 4789 4813 4838 4857 4873 4880 4887 4899 4918 4951 4977 4986 4988 4962 4923 4875 4825 4813",
    "4797 4759 4718 4661 4612 4546 4479 4408 4331 4276 4203 4125 4059 3992 3925 3855 3801 3754 3700 3721 3760 3788 3796 3797 3741 3712 3681 3652 3643 3629 3581 3520 3457 3495",
    "3610 3692 3754 3831 3918 4004 4061 4104 4123 4124 4103 4143 4172 4149 4080 3916 3776 3751 3726 3703 3682 3665 3652 3645 3642 3631 3613 3600 3594 3588 3585 3593 3602 3603",
    "3577 3565 3560 3552 3545 3537 3529 3520 3517 3513 3515 3508 3499 3468 3460 3459 3457 3406 3311 3242 3158 3099 3015 2953 2898 2836 2756 2687 2621 2502 2438 2391 2308 2245",
    "2181 2098 2026 1970 1917 1849 1770 1676 1580 1483 1394 1318 1241 1147 1081 1021 963 889 780 702 643 583 518 407 300 214 87 -33 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100",
    "-100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -55 99 250 391 527 645 767 895 1026 1108 1181 1258 1338 1406 1475 1543 1607",
    "1667 1724 1777 1831 1890 1948 2004 2062 2112 2182 2258 2333 2410 2474 2541 2604 2656 2709 2761 2826 2896 2965 3043 3096 3143 3210 3310 3382 3449 3493 3538 3572 3605 3658",
    "3723 3779 3821 3857 3899 3951 4014 4073 4126 4172 4207 4236 4266 4295 4323 4346 4363 4378 4396 4415 4437 4455 4472 4496 4524 4550 4571 4594 4619 4644 4654 4659 4664 4668",
    "4673 4679 4682 4684 4683 4681 4680 4671 4651 4640 4642 4638 4626 4604 4570 4540 4503 4555 4610 4667 4701 4768 4746 4651 4586 4615 4668 4702 4703 4702 4614 4607 4604 4581",
    "4589 4579 4565 4578 4580 4564 4537 4515 4567 4585 4583 4561 4526 4532 4529 4485 4507 4509 4510 4461 4392 4352 4330 4299 4217 4121 4018 3900 3806 3695 3599 3503 3370 3272",
    "3178 3077 2953 2821 2704 2609 2531",
  ],
  // ridge 3: terrain up to 16 km away
  [
    "5198 5148 5099 5051 5004 4958 4913 4866 4813 4757 4702 4647 4592 4537 4483 4429 4375 4321 4268 4215 4163 4111 4060 4010 3960 3907 3850 3794 3739 3685 3632 3581 3530 3480",
    "3431 3383 3336 3286 3235 3239 3278 3347 3417 3434 3430 3412 3374 3355 3354 3354 3345 3332 3268 3161 3094 3091 3111 3111 3111 3146 3236 3338 3442 3551 3658 3754 3842 3972",
    "4051 4077 4082 4078 4066 4049 4035 4027 4023 4036 4049 4063 4080 4104 4131 4158 4179 4191 4206 4213 4208 4185 4130 3968 3839 3778 3738 3715 3696 3683 3669 3639 3604 3560",
    "3522 3513 3524 3540 3541 3540 3537 3528 3518 3518 3527 3536 3539 3539 3534 3514 3543 3575 3596 3621 3636 3676 3721 3775 3827 3876 3927 3987 4052 4122 4197 4271 4345 4411",
    "4470 4509 4544 4576 4609 4638 4651 4659 4670 4682 4697 4711 4723 4735 4748 4766 4789 4813 4838 4887 4985 5099 5194 5243 5266 5322 5447 5549 5618 5704 5744 5655 5586 5617",
    "5652 5587 5522 5444 5389 5341 5225 5162 5281 5353 5390 5427 5471 5487 5488 5466 5374 5295 5245 5128 5009 4921 4817 4764 4704 4636 4545 4451 4358 4265 4203 4113 4097 4119",
    "4139 4158 4179 4206 4233 4258 4289 4315 4330 4345 4365 4380 4394 4409 4427 4450 4472 4494 4513 4530 4553 4580 4610 4638 4681 4717 4753 4798 4844 4887 4902 4915 4933 4958",
    "4984 5014 5071 5081 5081 4998 4955 4903 4827 4736 4692 4634 4539 4475 4450 4392 4339 4281 4240 4215 4183 4129 4078 4027 3993 3976 3943 3967 3968 3942 3934 3899 3848 3725",
    "3625 3562 3482 3401 3294 3199 3091 2996 2916 2828 2734 2683 2618 2526 2485 2497 2519 2526 2544 2555 2550 2484 2471 2472 2453 2423 2395 2388 2395 2379 2330 2282 2224 2168",
    "2116 2056 1977 1884 1781 1651 1559 1468 1381 1274 1196 1188 1192 1186 1119 1039 959 879 751 677 612 551 493 464 433 422 420 409 396 380 370 366 343 342 326 265 216 157",
    "-26 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -100 -55 99 250 391 527 645 767 895 1026 1108 1181 1258 1338 1406 1475 1543 1607 1667 1724",
    "1777 1831 1890 1948 2004 2062 2112 2182 2258 2333 2410 2474 2541 2604 2656 2709 2761 2826 2896 2965 3043 3096 3143 3210 3310 3382 3449 3493 3538 3572 3605 3658 3723 3779",
    "3821 3857 3899 3951 4014 4073 4126 4172 4207 4236 4266 4295 4323 4346 4363 4378 4396 4415 4437 4455 4472 4496 4524 4550 4571 4594 4619 4644 4654 4659 4664 4668 4673 4679",
    "4682 4684 4683 4681 4680 4671 4651 4640 4642 4638 4626 4604 4570 4540 4503 4555 4610 4667 4701 4768 4746 4651 4586 4615 4668 4702 4703 4702 4614 4607 4604 4581 4589 4579",
    "4565 4578 4580 4564 4537 4515 4567 4585 4583 4561 4526 4532 4529 4485 4507 4509 4510 4461 4392 4352 4330 4299 4217 4121 4018 3900 3806 3695 3599 3503 3370 3272 3178 3077",
    "2953 2821 2704 2609 2531",
  ],
  // ridge 4: all terrain, the skyline
  [
    "5198 5148 5099 5051 5004 4958 4913 4866 4813 4757 4702 4691 4727 4769 4817 4809 4784 4743 4709 4701 4697 4717 4774 4815 4851 4912 4940 4936 4940 4907 4916 4912 4886 4870",
    "4845 4792 4744 4718 4647 4628 4614 4617 4642 4642 4675 4683 4660 4606 4599 4586 4559 4530 4503 4444 4407 4415 4409 4353 4321 4300 4293 4264 4244 4229 4227 4250 4296 4371",
    "4436 4517 4576 4573 4563 4549 4542 4554 4563 4595 4634 4647 4662 4684 4721 4770 4812 4853 4866 4875 4864 4816 4797 4771 4782 4779 4784 4817 4846 4855 4845 4836 4847 4888",
    "4921 4914 4861 4831 4891 4963 4998 4962 4887 4823 4738 4675 4595 4534 4514 4526 4545 4588 4639 4704 4726 4748 4772 4729 4697 4602 4516 4508 4490 4475 4454 4395 4345 4411",
    "4470 4509 4544 4576 4609 4638 4651 4659 4670 4682 4697 4711 4723 4735 4748 4766 4789 4813 4838 4887 4985 5099 5194 5243 5266 5322 5447 5549 5618 5704 5744 5655 5586 5617",
    "5652 5587 5522 5444 5389 5341 5225 5162 5281 5353 5390 5427 5471 5487 5488 5466 5374 5295 5250 5195 5114 5073 5008 4946 4899 4863 4821 4867 4891 4891 4833 4719 4602 4480",
    "4391 4274 4179 4206 4233 4258 4289 4315 4330 4345 4365 4380 4394 4409 4427 4450 4472 4494 4513 4591 4700 4759 4725 4639 4681 4717 4777 4852 4918 4976 4986 4982 4955 4958",
    "4984 5014 5071 5081 5081 5022 4988 4940 4877 4812 4743 4694 4643 4575 4507 4447 4384 4363 4353 4234 4183 4129 4078 4027 3993 3976 3943 3967 3968 3942 3934 3899 3848 3725",
    "3625 3562 3482 3401 3294 3199 3184 3209 3255 3246 3201 3199 3198 3216 3240 3269 3263 3235 3212 3196 3168 3141 3084 3039 3072 3093 3089 3065 3040 3051 3065 3079 3143 3291",
    "3391 3416 3379 3273 3176 3209 3300 3409 3435 3398 3234 3154 3177 3207 3238 3249 3276 3267 3207 3170 3143 3137 3168 3188 3256 3350 3422 3434 3391 3315 3279 3198 3119 3050",
    "2955 2925 2913 2883 2851 2821 2774 2741 2731 2756 2772 2756 2723 2738 2772 2812 2851 2893 2914 2918 2914 2906 2900 2897 2890 2880 2866 2842 2825 2846 2883 2908 2868 2742",
    "2624 2605 2583 2561 2545 2525 2515 2514 2508 2507 2443 2430 2459 2503 2559 2605 2668 2730 2791 2854 2903 2933 2934 2882 2896 2965 3043 3096 3143 3210 3310 3382 3449 3493",
    "3538 3572 3605 3658 3723 3779 3821 3857 3899 3951 4014 4073 4126 4172 4207 4236 4266 4295 4323 4346 4363 4378 4396 4415 4437 4455 4472 4496 4524 4550 4571 4594 4619 4644",
    "4654 4659 4664 4668 4673 4679 4682 4684 4683 4681 4680 4671 4651 4640 4642 4638 4626 4604 4570 4540 4503 4555 4610 4667 4701 4768 4746 4651 4586 4615 4668 4702 4703 4702",
    "4614 4607 4604 4581 4589 4579 4565 4578 4580 4564 4537 4515 4567 4585 4583 4561 4526 4532 4529 4485 4507 4509 4510 4461 4392 4352 4330 4299 4217 4121 4018 3900 3806 3695",
    "3599 3503 3370 3272 3178 3077 2953 2821 2704 2609 2531",
  ],
];
// Summits: name; bearing; height in meters
const SUMMIT_LINES = [
  "Piz Palü; 162.85; 3899",
  "Piz Zupò; 170.85; 3995",
  "Piz Bernina; 176.65; 4048",
  "Piz Tschierva; 184.25; 3545",
  "La Sella; 191.45; 3584",
  "La Muongia; 197.15; 3414",
  "Piz Rosatsch; 206.75; 3121",
];
const data = RIDGE_LINES.flatMap((lines, r) =>
  lines
    .join(" ")
    .split(" ")
    .map((milli, i) => {
      const bearing = Math.round((FIRST_BEARING + i * STEP) * 100) / 100;
      const summit =
        r === RIDGE_LINES.length - 1
          ? SUMMIT_LINES.map((l) => l.split(";").map((x) => x.trim())).find((x) => Math.abs(Number(x[1]) - bearing) < STEP / 2)
          : undefined;
      return {
        [BEARING]: bearing,
        [VIEW_ANGLE]: Number(milli) / 1000,
        [RIDGE]: r + 1,
        [PEAK]: summit ? summit[0] : null,
        [ELEVATION]: summit ? Number(summit[2]) : null,
      };
    }),
);

// Plot: reads only data and the constants above
const skylineRidge = Math.max(...data.map((d) => d[RIDGE]));
const TICK_STEP = 15; // degrees between two bearing ticks
const ticks = Array.from({ length: Math.floor((Math.max(...data.map((d) => d[BEARING])) - Math.ceil(Math.min(...data.map((d) => d[BEARING])) / TICK_STEP) * TICK_STEP) / TICK_STEP) + 1 }, (_, i) => (Math.ceil(Math.min(...data.map((d) => d[BEARING])) / TICK_STEP) + i) * TICK_STEP);
const ridges = [...new Set(data.map((d) => d[RIDGE]))].sort((a, b) => b - a); // far to near
const bearings = data.map((d) => d[BEARING]);
const xMin = Math.min(...bearings);
const xMax = Math.max(...bearings);
const yMin = Math.min(...data.map((d) => d[VIEW_ANGLE]));
const skyline = data.filter((d) => d[RIDGE] === skylineRidge);
const skyMax = Math.max(...skyline.map((d) => d[VIEW_ANGLE]));
const summits = skyline.filter((d) => d[PEAK] != null);

const TITLE = "Piz Bernina from Muottas Muragl · area-mountain-panorama · javascript · highcharts · anyplot.ai";
const TITLE_SIZE = Math.round(22 * Math.min(1, 67 / TITLE.length));
const tone = (rank) =>
  Highcharts.color(ROCK_NEAR).tweenTo(Highcharts.color(ROCK_FAR), ridges.length > 1 ? rank / (ridges.length - 1) : 0);

// Label placement in data units: a label rises above the highest skyline point under its
// width, every second one a tier higher, with a straight vertical leader from the summit.
const U = skyMax / 10;
const PX_PER_DEGREE = 28;
const labelBottoms = summits.map((s, i) => {
  const half = (s[PEAK].length * (s[PEAK] === FOCAL ? 9 : 8) + 20) / 2 / PX_PER_DEGREE;
  const under = skyline.filter((d) => Math.abs(d[BEARING] - s[BEARING]) <= half).map((d) => d[VIEW_ANGLE]);
  return Math.max(s[VIEW_ANGLE] + U * (0.9 + (i % 2) * 1.7), Math.max(...under) + U * 0.5);
});
const labelTop = Math.max(...labelBottoms) + U * 0.9;
const yMax = Math.max(skyMax * 1.43, labelTop);
const compass = { 180: "S" };

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    plotBackgroundColor: {
      linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
      stops: [[0, SKY_TOP], [1, SKY_BOTTOM]],
    },
    animation: false,
    style: { fontFamily: "inherit" },
    margin: [64, 24, 84, 24],
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: TITLE,
    style: { color: t.ink, fontSize: `${TITLE_SIZE}px`, fontWeight: "600" },
    y: 30,
  },
  xAxis: {
    min: xMin,
    max: xMax,
    minPadding: 0,
    maxPadding: 0,
    tickPositions: ticks,
    labels: {
      formatter: function () {
        return `${this.value}°${compass[this.value] ? " " + compass[this.value] : ""}`;
      },
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    title: { text: "Bearing, clockwise from north", style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    visible: false,
    min: yMin,
    max: yMax,
    startOnTick: false,
    endOnTick: false,
    gridLineWidth: 0,
    title: { text: null },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "14px" },
    headerFormat: "",
    pointFormat: "<b>{point.name}</b><br/>{point.custom.elevation} m",
  },
  plotOptions: {
    series: { animation: false },
    area: {
      lineWidth: 1.2,
      threshold: yMin,
      marker: { enabled: false },
      enableMouseTracking: false,
    },
  },
  series: [
    ...ridges.map((ridge, i) => {
      const fill = tone(ridges.length - 1 - i);
      return {
        type: "area",
        name: `Ridge ${ridge}`,
        color: fill,
        fillColor: fill,
        fillOpacity: 1,
        lineColor: Highcharts.color(fill).tweenTo(Highcharts.color(RIM), 0.3),
        data: data.filter((d) => d[RIDGE] === ridge).map((d) => [d[BEARING], d[VIEW_ANGLE]]),
        zIndex: i,
      };
    }),
    {
      type: "line",
      name: "Leaders",
      color: t.ink,
      lineWidth: 1.2,
      zIndex: 20,
      marker: { enabled: false },
      enableMouseTracking: false,
      data: summits.flatMap((s, i) => [[s[BEARING], s[VIEW_ANGLE]], [s[BEARING], labelBottoms[i]], [s[BEARING], null]]),
    },
    {
      type: "scatter",
      name: "Summit labels",
      zIndex: 21,
      marker: { enabled: false },
      enableMouseTracking: false,
      data: summits.map((s, i) => ({ x: s[BEARING], y: labelBottoms[i], name: s[PEAK], custom: { elevation: s[ELEVATION] } })),
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        verticalAlign: "bottom",
        y: 0,
        padding: 0,
        useHTML: false,
        style: { color: t.ink, textOutline: "none" },
        formatter: function () {
          const focal = this.point.name === FOCAL;
          const size = focal ? 17 : 14;
          return `<span style="font-size:${size}px;font-weight:${focal ? 800 : 600}">${this.point.name}</span><br/><span style="font-size:${focal ? 14 : 13}px;font-weight:400">${this.point.custom.elevation} m</span>`;
        },
      },
    },
    {
      type: "scatter",
      name: "Summits",
      zIndex: 22,
      color: t.palette[0],
      marker: { enabled: true, symbol: "circle", radius: 5, lineWidth: 1.5, lineColor: t.ink },
      stickyTracking: false,
      data: summits.map((s) => ({ x: s[BEARING], y: s[VIEW_ANGLE], name: s[PEAK], custom: { elevation: s[ELEVATION] } })),
    },
    {
      type: "scatter",
      name: "Source",
      zIndex: 23,
      marker: { enabled: false },
      enableMouseTracking: false,
      data: [{ x: xMin, y: yMin }],
      dataLabels: {
        enabled: true,
        allowOverlap: true,
        crop: false,
        overflow: "allow",
        align: "left",
        verticalAlign: "bottom",
        x: 12,
        y: -8,
        style: { color: CREDIT_INK, fontSize: "14px", fontWeight: "400", textOutline: "none" },
        formatter: function () {
          return "Heights: © swisstopo";
        },
      },
    },
  ],
});
