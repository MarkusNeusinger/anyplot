// anyplot.ai
// map-projections: World Map with Different Projections
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-20

const t = window.ANYPLOT_TOKENS;
const SIZE = window.ANYPLOT_SIZE;

// Columns: one record per geographic feature
const NAME = "Feature"; // role: label
const KIND = "Kind"; // role: category (land, lake or border)
const PATH = "Lon/lat path"; // role: path

// Data: hand-digitised coarse coastlines, major islands, inland seas and a
// selection of national borders, as [lon, lat] degrees. No world dataset ships
// with the offline runtime, so the geometry is simplified, not survey-accurate.
const data = [
  { [NAME]: "Africa", [KIND]: "land", [PATH]: [
    [-17, 14.7], [-16.5, 19], [-16, 21], [-13, 27.5], [-10, 29.5], [-9.7, 31.5], [-6.8, 34], [-5.5, 35.8],
    [-2, 35], [2, 36.8], [10, 37.2], [11, 36], [10.2, 34], [11, 33], [15, 32.3], [20, 32], [20, 30.5],
    [19, 30.3], [24, 32], [29, 30.9], [32.3, 31.3], [32.6, 29.9], [34, 26], [35.5, 23.5], [37.2, 20],
    [38.5, 18], [40, 15.5], [42.8, 13], [43.3, 11.8], [44, 10.5], [48, 11.2], [51.2, 11.8], [50.8, 10],
    [48, 5], [45, 2], [41.5, -1.5], [40, -4], [39, -6.5], [39.5, -10], [40.5, -15], [35, -20], [35.5, -24],
    [32.8, -26], [32.5, -29], [30, -31.5], [27, -33.8], [25, -34], [22, -34], [20, -34.8], [18.4, -34],
    [18, -31], [16.5, -28.5], [15, -26], [14.5, -22.5], [11.8, -17.5], [12, -13], [13.5, -11], [13, -8.5],
    [12, -5.5], [9, -1], [9.5, 3.7], [8.5, 4.5], [6, 4.3], [4.5, 6.3], [2, 6.2], [-2, 4.8], [-4.5, 5.2],
    [-7.5, 4.3], [-11, 6.8], [-13.2, 8.5], [-15, 11], [-17.2, 14.5],
  ] },
  { [NAME]: "Eurasia", [KIND]: "land", [PATH]: [
    [-8.9, 37], [-9, 43], [-2, 43.5], [-1.5, 46], [-4.5, 48.5], [-1.5, 48.7], [2, 51], [4, 52], [8, 54],
    [8.5, 57], [10.5, 57.5], [10, 54.5], [14, 54], [19, 54.5], [21, 57], [24, 57.5], [24, 59.5], [30, 60],
    [23, 60], [21.5, 61], [21.5, 63], [25, 65], [22, 65.8], [17.5, 62.5], [17, 60.5], [19, 59.5], [16.5, 56.5],
    [14, 55.5], [12.5, 56], [11, 59], [8, 58], [5.5, 59], [5, 62], [11, 64.5], [14.5, 67.5], [18, 69.5],
    [25, 71], [31, 70], [41, 67], [33, 66], [40, 64.5], [44, 66], [44, 68.5], [54, 68.5], [60, 69], [68, 69],
    [69, 73], [80, 73], [87, 75], [100, 77], [105, 77.5], [113, 74], [130, 71], [140, 72], [150, 71],
    [160, 70], [170, 70], [180, 69], [180, 65], [178, 64.5], [170, 60], [163, 58], [162, 55], [156, 51],
    [156.5, 57], [155, 59.5], [143, 59], [135, 55], [141, 53], [140, 48], [135, 43], [130, 42.5],
    [129.5, 40], [128, 38], [129, 35.5], [126.5, 34.5], [126, 37.5], [125, 39.5], [121.5, 39], [121, 41],
    [118, 39], [119, 37], [122.5, 37], [120, 36], [121, 32], [122, 30], [120, 26], [116, 23], [110, 21],
    [108, 21.5], [106, 19], [109, 15], [109, 11.5], [105, 8.7], [103, 11], [101, 12.7], [100, 13.5],
    [99.7, 10.5], [100.3, 7.5], [102, 6], [103.5, 4], [104.2, 1.4], [102.5, 2.2], [101, 3], [100.2, 5.5],
    [98.3, 8], [98.6, 10.5], [98.5, 13], [97.7, 16.5], [95, 15.8], [94.2, 18.5], [92.3, 21], [90.5, 22.2],
    [87.5, 21.6], [86.5, 20], [84.5, 18.5], [82, 16.5], [80.2, 15.2], [80.3, 13], [79.8, 10.5], [78.5, 8.8],
    [77.5, 8], [76.3, 9.8], [75, 12.5], [73.5, 16], [72.8, 19.5], [72.5, 21.5], [70.5, 20.8], [69, 22.3],
    [68.5, 23.6], [66.5, 25.5], [61.5, 25.2], [57.5, 25.8], [56.3, 27.2], [54.5, 26.6], [51.5, 27.9],
    [50.2, 30], [48.5, 30], [48, 29.5], [49.8, 26.8], [50.2, 25.4], [51.3, 24.6], [52, 24], [54, 24.2],
    [56, 26], [56.4, 24.6], [58.5, 23.6], [59.8, 22.5], [58, 20.5], [55.5, 17.8], [52.2, 16], [48, 14],
    [45, 12.8], [43.3, 12.7], [42.5, 16], [39, 21.5], [37, 25.5], [35, 28], [34.9, 29.5], [34.2, 31.3],
    [34.9, 32.5], [35.5, 34], [35.9, 35.8], [36.2, 36.6], [34, 36.8], [32, 36.1], [30.5, 36.5], [29, 36.6],
    [27.3, 37], [26.5, 38.5], [26.2, 40.2], [24, 40.8], [23.5, 40], [24, 38], [23, 36.5], [21.7, 36.8],
    [21, 38.3], [20, 40], [19.5, 40.5], [19, 42], [15.5, 44.5], [13.5, 45.7], [12.3, 45.3], [12.5, 44],
    [14, 42], [16, 41.8], [18.5, 40.2], [17, 39.5], [16.1, 38], [15.7, 38], [16, 39.5], [15, 40.2],
    [14, 40.8], [12, 41.6], [10.5, 43], [8.8, 44.3], [7, 43.6], [4, 43.4], [3.1, 42.4], [3.2, 41.9],
    [0.8, 41], [0, 39.5], [-0.5, 38.3], [-1.5, 37.2], [-2.2, 36.7], [-5.4, 36], [-6.3, 36.8],
  ] },
  { [NAME]: "North America", [KIND]: "land", [PATH]: [
    [-168, 65.5], [-166, 68.3], [-156.5, 71.3], [-141, 69.6], [-128, 70], [-115, 68], [-108, 68], [-98, 68],
    [-95, 71], [-90, 69], [-82.5, 69.5], [-81, 66], [-85, 66], [-87, 64], [-93, 61], [-94.5, 58.7],
    [-92.5, 57], [-86, 55.5], [-82.2, 53], [-79.5, 51.5], [-79, 54.5], [-77, 56], [-78.5, 58.5],
    [-77.5, 60.5], [-73, 62], [-69.5, 59], [-65, 60.5], [-61.5, 56.5], [-57, 53.5], [-56, 52], [-60, 50.2],
    [-66, 50.2], [-69.5, 48], [-64.5, 49], [-64, 46.5], [-61, 45.5], [-65.5, 43.5], [-67, 44.7],
    [-70, 43.7], [-70.5, 41.7], [-74, 40.5], [-75.5, 38], [-76, 35], [-78, 33.8], [-81, 31.5], [-80, 27],
    [-80.4, 25.2], [-81.8, 26.2], [-82.8, 28.5], [-84, 30], [-86, 30.3], [-89, 30.2], [-90, 29],
    [-94, 29.5], [-97.3, 27.5], [-97.5, 24], [-97.8, 22], [-96, 19], [-94.5, 18.2], [-91, 18.8],
    [-90.5, 21], [-87, 21.5], [-87.5, 18], [-88.3, 15.8], [-83.5, 15], [-83.5, 11], [-81, 9],
    [-79.5, 9.5], [-77.5, 8.5], [-78, 7.5], [-80, 7.3], [-83, 8.3], [-85.7, 10.7], [-87.5, 13], [-91, 14],
    [-94.5, 16.2], [-98, 16], [-102, 18], [-105.5, 20], [-105.5, 22.5], [-109.5, 25.5], [-112.3, 29.5],
    [-114.8, 31.8], [-113, 29], [-110, 24], [-112, 24.6], [-114.5, 28], [-115.5, 30], [-117, 32.5],
    [-118.5, 34], [-121, 35], [-122.5, 37.5], [-124, 40.3], [-124.2, 43], [-124, 46.5], [-123, 48.3],
    [-125, 50], [-128, 52], [-130, 55], [-134, 58], [-139, 59.8], [-145, 60.2], [-150, 59.3], [-152, 57.5],
    [-157, 56.3], [-162, 55], [-158, 58.5], [-162, 59.8], [-165, 61], [-166, 63], [-161, 64.5],
  ] },
  { [NAME]: "South America", [KIND]: "land", [PATH]: [
    [-77.3, 8.7], [-75.5, 10.8], [-72, 12], [-71.5, 11.8], [-70, 12.2], [-68, 10.6], [-64, 10.6], [-62, 10.6],
    [-60, 8.5], [-57, 6], [-52, 5], [-50, 1.8], [-48, -1], [-44, -2.5], [-40, -3], [-35, -5.5], [-35, -9],
    [-39, -13.5], [-39, -18], [-41, -22], [-45, -23.3], [-48.5, -26], [-48.7, -28.5], [-52, -32],
    [-54, -34.8], [-58, -34.5], [-57, -36], [-57.5, -38], [-62, -39], [-65, -41], [-64, -42.5],
    [-65.5, -45], [-67.5, -46.5], [-66, -48], [-69, -51], [-68.4, -53], [-65.5, -55], [-70, -55],
    [-74, -52], [-75.5, -47], [-73.5, -42], [-73.7, -37], [-71.5, -30], [-70.5, -23], [-70.3, -18.3],
    [-76, -14], [-79, -8], [-81, -5], [-80, -2.5], [-80.5, 0], [-78.8, 1.5], [-77.5, 4],
  ] },
  { [NAME]: "Greenland", [KIND]: "land", [PATH]: [
    [-73, 78], [-67, 76], [-58, 75.7], [-55, 71], [-52, 69.5], [-51, 64], [-48, 61], [-43, 60], [-41, 63],
    [-35, 66], [-24, 70], [-22, 72], [-19, 75.5], [-20, 80.5], [-30, 83.5], [-50, 82.5], [-62, 81.5],
  ] },
  { [NAME]: "Australia", [KIND]: "land", [PATH]: [
    [113.5, -22], [114, -26], [115, -34], [118, -35], [123, -34], [129, -31.5], [135, -34.7], [138, -35.5],
    [140, -38], [144, -38.3], [146.5, -39], [150, -37.5], [151, -33.5], [153, -28], [153, -25],
    [150.8, -22.5], [146, -18.7], [145.4, -14.5], [143.5, -14], [142.5, -10.8], [141.5, -13.5],
    [140.5, -17.5], [137, -15.7], [135, -15], [136.8, -12.2], [132, -11.3], [129.5, -14.8], [127, -14],
    [125, -15.5], [122, -17.5], [121, -19.5], [116, -20.6],
  ] },
  { [NAME]: "Antarctica", [KIND]: "land", [PATH]: [
    [-180, -63], [-150, -66], [-120, -66], [-90, -70], [-70, -73], [-62, -66], [-58, -64], [-60, -68],
    [-45, -70], [-30, -70], [0, -70], [30, -69], [60, -67], [90, -66], [120, -66], [150, -68], [170, -71],
    [180, -68], [180, -90], [-180, -90],
  ] },
  { [NAME]: "Great Britain", [KIND]: "land", [PATH]: [
    [-5.5, 50], [1.5, 51], [1.7, 52.8], [-0.2, 54.2], [-1.8, 57.5], [-3, 58.6], [-5, 58.6], [-6, 56.5],
    [-5, 55], [-3, 54.8], [-4.5, 53.3], [-5, 51.7], [-3.5, 50.5],
  ] },
  { [NAME]: "Ireland", [KIND]: "land", [PATH]: [[-10, 51.8], [-6, 52], [-6, 54.5], [-8, 55.2], [-10, 54]] },
  { [NAME]: "Iceland", [KIND]: "land", [PATH]: [
    [-24, 65.5], [-22, 66.4], [-16, 66.5], [-13.5, 65], [-18, 63.4], [-22.5, 63.8],
  ] },
  { [NAME]: "Sicily", [KIND]: "land", [PATH]: [[12.4, 37.8], [15.6, 38.2], [15.1, 36.7]] },
  { [NAME]: "Honshu", [KIND]: "land", [PATH]: [
    [130.8, 33.9], [132, 35.5], [136, 36], [137, 37.4], [139.5, 38.5], [140, 40.5], [141.5, 41.4], [142, 39.5],
    [141, 37], [140.8, 35.7], [139.8, 35], [137, 34.6], [135.2, 33.6], [133, 34.2],
  ] },
  { [NAME]: "Hokkaido", [KIND]: "land", [PATH]: [[140, 42], [141.5, 45.4], [145.5, 43.5], [143, 42]] },
  { [NAME]: "Kyushu", [KIND]: "land", [PATH]: [[129.8, 33], [131.8, 33.8], [131.2, 31.3], [130.2, 31.2]] },
  { [NAME]: "Sakhalin", [KIND]: "land", [PATH]: [[142, 46], [143, 49], [143, 54], [142, 54]] },
  { [NAME]: "Taiwan", [KIND]: "land", [PATH]: [[120.2, 23], [121.5, 25.2], [121.9, 24.5], [120.8, 22]] },
  { [NAME]: "Hainan", [KIND]: "land", [PATH]: [[108.7, 19.2], [110.5, 20], [111, 19.6], [109, 18.2]] },
  { [NAME]: "Sri Lanka", [KIND]: "land", [PATH]: [[79.8, 9.5], [81.8, 7.5], [81.2, 6], [80, 6]] },
  { [NAME]: "Sumatra", [KIND]: "land", [PATH]: [
    [95.3, 5.6], [98.7, 3.9], [103.5, -1], [106, -3.2], [105.8, -5.9], [102, -4], [99.8, -1.7], [97, 2.5],
  ] },
  { [NAME]: "Java", [KIND]: "land", [PATH]: [
    [105.2, -6.8], [106.5, -6], [110.5, -6.9], [114.4, -7.8], [114.5, -8.7], [110, -8.2], [106.4, -7.4],
  ] },
  { [NAME]: "Borneo", [KIND]: "land", [PATH]: [
    [109, 1.5], [111, 2.2], [113, 3.2], [115.5, 5.2], [117.8, 6.5], [119, 5], [117.5, 2.5], [118.5, 1],
    [116.5, -3.5], [114.5, -3.8], [111.5, -3.2], [110, -2.5], [109, -0.5],
  ] },
  { [NAME]: "Sulawesi", [KIND]: "land", [PATH]: [
    [120, 0.5], [124.5, 1.2], [121, -1], [123, -4], [121.5, -4.8], [120.4, -5.5], [119.4, -5.5], [119.7, -3.5],
    [118.8, -2.8], [119.7, 0],
  ] },
  { [NAME]: "New Guinea", [KIND]: "land", [PATH]: [
    [131, -1], [135, -3.3], [138, -1.7], [141, -2.6], [145, -4.5], [147.5, -6], [147.5, -8.5], [150.5, -10.5],
    [147, -10], [144, -7.8], [141, -9.1], [138, -8.4], [137.5, -5.5], [133.5, -4], [132, -2.8],
  ] },
  { [NAME]: "Luzon", [KIND]: "land", [PATH]: [
    [120.5, 18.5], [122.3, 18.4], [122, 15.5], [124, 13], [121, 13.5], [120.6, 14.5], [120.4, 16.3],
  ] },
  { [NAME]: "Mindanao", [KIND]: "land", [PATH]: [[122, 7], [125.5, 9.5], [126.5, 7], [125.5, 5.8], [123.5, 7.5]] },
  { [NAME]: "Madagascar", [KIND]: "land", [PATH]: [
    [49.3, -12], [50.5, -15.5], [49.5, -18], [47.5, -24.5], [45, -25.5], [43.7, -23], [44.5, -19.5],
    [44, -16.5], [47, -15],
  ] },
  { [NAME]: "North Island (NZ)", [KIND]: "land", [PATH]: [
    [172.7, -34.5], [175, -37], [178.5, -37.7], [176, -41.5], [174.8, -41.2], [174.5, -39.5], [173.8, -36.5],
  ] },
  { [NAME]: "South Island (NZ)", [KIND]: "land", [PATH]: [
    [172.7, -40.5], [174.2, -41.7], [172.5, -43.8], [170.5, -46.2], [166.5, -46], [168, -44], [171, -42],
  ] },
  { [NAME]: "Tasmania", [KIND]: "land", [PATH]: [[144.7, -40.7], [148.3, -40.9], [148, -43.2], [146, -43.5]] },
  { [NAME]: "Cuba", [KIND]: "land", [PATH]: [
    [-85, 21.8], [-82.5, 23.1], [-78, 22.7], [-74.2, 20.2], [-77.7, 19.9], [-81, 21.8],
  ] },
  { [NAME]: "Hispaniola", [KIND]: "land", [PATH]: [
    [-74.4, 18.5], [-72.5, 19.9], [-69, 19.2], [-68.4, 18.5], [-71, 17.8],
  ] },
  { [NAME]: "Newfoundland", [KIND]: "land", [PATH]: [
    [-59.3, 47.7], [-55.6, 51.6], [-53, 48.5], [-53.5, 46.8], [-56, 47.5],
  ] },
  { [NAME]: "Baffin Island", [KIND]: "land", [PATH]: [
    [-78, 64], [-72, 63.5], [-65, 62], [-61.5, 66.5], [-68, 70.5], [-78, 73.5], [-89, 72.5], [-85, 69], [-82, 66],
  ] },
  { [NAME]: "Victoria Island", [KIND]: "land", [PATH]: [
    [-118, 70.5], [-107, 69], [-101, 70], [-104, 72.5], [-114, 73.3],
  ] },
  { [NAME]: "Ellesmere Island", [KIND]: "land", [PATH]: [[-90, 76.5], [-78, 76.5], [-62, 82], [-75, 83], [-90, 81]] },
  { [NAME]: "Svalbard", [KIND]: "land", [PATH]: [[11, 78.5], [17, 76.7], [27, 78.7], [20, 80.3], [11, 79.5]] },
  { [NAME]: "Novaya Zemlya", [KIND]: "land", [PATH]: [[52, 71], [57, 70.7], [68, 76.5], [60, 76.5]] },
  { [NAME]: "Black Sea", [KIND]: "lake", [PATH]: [
    [28, 41.2], [31, 41.2], [35, 42], [38, 41], [41.5, 41.5], [41.5, 43], [37.5, 44.8], [36.5, 45.3], [35, 45],
    [33.5, 44.3], [32.5, 45.3], [30.5, 46.3], [29.7, 45.2], [28.7, 44], [28, 42.5],
  ] },
  { [NAME]: "Caspian Sea", [KIND]: "lake", [PATH]: [
    [47, 45], [51, 47], [53, 46.5], [53, 45], [51, 44.5], [52.5, 42], [54, 40.5], [53.5, 37.5], [50.5, 37],
    [49, 38.5], [49.5, 40.5], [47.5, 43],
  ] },
  { [NAME]: "Canada–United States", [KIND]: "border", [PATH]: [
    [-123, 49], [-95.2, 49], [-89.5, 48], [-84.5, 46.5], [-82.5, 43], [-79, 43.3], [-75, 45], [-71.5, 45],
    [-70.3, 46.5], [-67.8, 47], [-67.2, 45],
  ] },
  { [NAME]: "Alaska–Canada", [KIND]: "border", [PATH]: [[-141, 69.5], [-141, 60.3]] },
  { [NAME]: "United States–Mexico", [KIND]: "border", [PATH]: [
    [-116.8, 32.6], [-114.8, 32.5], [-111, 31.3], [-108.2, 31.3], [-106.5, 31.8], [-104.5, 29.6], [-103, 29],
    [-101, 29.8], [-99.5, 27.5], [-98, 26.2],
  ] },
  { [NAME]: "Mexico–Guatemala–Belize", [KIND]: "border", [PATH]: [[-92, 15.2], [-90.9, 17.8], [-89.2, 17.8], [-88.3, 18.5]] },
  { [NAME]: "Argentina–Chile", [KIND]: "border", [PATH]: [
    [-68.5, -22.5], [-69.5, -28], [-70, -34], [-71.5, -41], [-72, -47], [-72.5, -51.5], [-69, -51.8],
  ] },
  { [NAME]: "Brazil (west and south)", [KIND]: "border", [PATH]: [
    [-60, 5], [-64, 4], [-67, 1.5], [-70, -4.2], [-73.5, -7.5], [-72, -10], [-69.5, -11], [-65, -10], [-60, -13],
    [-58, -16.5], [-58, -20], [-55.5, -22], [-54.5, -26], [-56, -30], [-53.5, -33.7],
  ] },
  { [NAME]: "Egypt–Libya–Sudan", [KIND]: "border", [PATH]: [[25, 31.6], [25, 22], [35, 22]] },
  { [NAME]: "Algeria–Mali–Niger", [KIND]: "border", [PATH]: [[-8.7, 27.7], [-4.8, 25], [4.2, 19.2], [12, 23.5]] },
  { [NAME]: "Chad–Sudan", [KIND]: "border", [PATH]: [[24, 20], [24, 15], [22.5, 12.5], [22, 10]] },
  { [NAME]: "Congo basin", [KIND]: "border", [PATH]: [[30, -1], [29.5, -8.5], [28, -12], [24, -12], [22, -13]] },
  { [NAME]: "Namibia–Botswana–South Africa", [KIND]: "border", [PATH]: [[20, -22], [20, -25], [20, -28.5], [17, -28.7]] },
  { [NAME]: "Russia–Kazakhstan", [KIND]: "border", [PATH]: [
    [37, 50], [40, 49], [47, 50], [50.5, 51.5], [61, 50.5], [70, 55], [76.5, 54], [80, 51], [87, 49],
  ] },
  { [NAME]: "Kazakhstan–China", [KIND]: "border", [PATH]: [[80, 45], [87, 49]] },
  { [NAME]: "China–India–Myanmar", [KIND]: "border", [PATH]: [[74, 37], [78, 32], [88, 27.5], [92, 28], [97, 28], [98.5, 24]] },
  { [NAME]: "Russia–China", [KIND]: "border", [PATH]: [[87, 49], [90, 51], [98, 52.2], [108, 50], [116, 49.5], [120, 52.5], [127, 50], [134, 48], [131, 43]] },
  { [NAME]: "Mongolia–China", [KIND]: "border", [PATH]: [[87, 49], [91, 45], [97, 42.5], [105, 41.7], [111, 43.5], [117, 46], [119.5, 50]] },
  { [NAME]: "Pakistan–India", [KIND]: "border", [PATH]: [[74.5, 37], [75, 32.5], [71.5, 27.8], [68.8, 23.8]] },
  { [NAME]: "Turkey–Iraq–Iran", [KIND]: "border", [PATH]: [[41.5, 41.5], [43.5, 40], [44.5, 37.2], [42, 37.2], [36, 36.7]] },
  { [NAME]: "Iran–Iraq", [KIND]: "border", [PATH]: [[44.8, 37.2], [45.5, 35], [47.8, 33], [48.5, 30]] },
  { [NAME]: "Germany–France", [KIND]: "border", [PATH]: [[6, 51], [7.5, 49], [7.5, 47.5], [6, 46]] },
  { [NAME]: "Spain–France", [KIND]: "border", [PATH]: [[-1.8, 43.3], [3, 42.5]] },
  { [NAME]: "Spain–Portugal", [KIND]: "border", [PATH]: [[-8.8, 42], [-7, 41.8], [-7, 38.5], [-7.4, 37.2]] },
  { [NAME]: "Alps", [KIND]: "border", [PATH]: [[7, 44], [7, 46], [10, 46.5], [13.5, 46.5]] },
  { [NAME]: "Poland", [KIND]: "border", [PATH]: [[14.5, 54], [14.5, 51], [18.5, 49.5], [23.5, 50.5], [24, 52.5], [23.5, 54]] },
  { [NAME]: "Russia–Finland", [KIND]: "border", [PATH]: [[28, 60.5], [30, 63], [31.5, 67], [29, 69.5]] },
  { [NAME]: "Norway–Sweden", [KIND]: "border", [PATH]: [[12, 59], [12, 62], [15, 65], [19, 69.3]] },
  { [NAME]: "Ukraine", [KIND]: "border", [PATH]: [[22.5, 48], [24, 50], [31.5, 52], [35, 52], [40, 49.5]] },
  { [NAME]: "Thailand–Myanmar", [KIND]: "border", [PATH]: [[99, 11], [99, 16], [98, 19], [100, 20.4]] },
  { [NAME]: "Vietnam–Laos", [KIND]: "border", [PATH]: [[102, 22], [104, 19], [106, 16], [107.5, 14], [107, 11.5]] },
];

// Plot
const MERC_CLIP = 85; // latitude cut-off: Mercator diverges at the poles
const toRad = (deg) => (deg * Math.PI) / 180;

const mercatorXY = (lon, lat) => {
  const phi = toRad(Math.max(-MERC_CLIP, Math.min(MERC_CLIP, lat)));
  return [toRad(lon), Math.log(Math.tan(Math.PI / 4 + phi / 2))];
};

const mollweideXY = (lon, lat) => {
  const phi = toRad(lat);
  let theta = phi;
  if (Math.PI / 2 - Math.abs(phi) > 1e-9) {
    for (let i = 0; i < 10; i++) {
      theta -= (2 * theta + Math.sin(2 * theta) - Math.PI * Math.sin(phi)) / (2 + 2 * Math.cos(2 * theta));
    }
  } else {
    theta = Math.sign(phi) * (Math.PI / 2);
  }
  return [((2 * Math.SQRT2) / Math.PI) * toRad(lon) * Math.cos(theta), Math.SQRT2 * Math.sin(theta)];
};

const mercY = mercatorXY(0, MERC_CLIP)[1];
const PANELS = [
  {
    label: "Mercator — conformal (shape-true, area-distorted)",
    xy: mercatorXY,
    xMax: Math.PI,
    yMax: mercY,
    latMax: MERC_CLIP,
  },
  {
    label: "Mollweide — equal-area (area-true, shape-distorted)",
    xy: mollweideXY,
    xMax: 2 * Math.SQRT2,
    yMax: Math.SQRT2,
    latMax: 90,
  },
];

// Insert a vertex at least every 2° so straight lon/lat segments curve under the projection
const densify = (path) => {
  const out = [];
  path.forEach((p, i) => {
    out.push(p);
    const q = path[i + 1];
    if (!q) return;
    const n = Math.ceil(Math.max(Math.abs(q[0] - p[0]), Math.abs(q[1] - p[1])) / 2);
    for (let k = 1; k < n; k++) out.push([p[0] + ((q[0] - p[0]) * k) / n, p[1] + ((q[1] - p[1]) * k) / n]);
  });
  return out;
};

const rowsOf = (kind) => data.filter((d) => d[KIND] === kind);
const land = rowsOf("land");
const lakes = rowsOf("lake");
const borders = rowsOf("border");

// Graticule every 30°, as lon/lat paths
const graticule = [];
for (let lon = -150; lon <= 150; lon += 30) {
  graticule.push(Array.from({ length: 91 }, (_, k) => [lon, -90 + 2 * k]));
}
for (let lat = -60; lat <= 60; lat += 30) graticule.push([[-180, lat], [180, lat]]);

// Neutral land: the soft ink mixed into the ocean tint
const mix = (a, b, f) => {
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(a, k) + (ch(b, k) - ch(a, k)) * f).toString(16).padStart(2, "0")).join("");
};
const OCEAN = t.elevatedBg;
const LAND = mix(t.elevatedBg, t.inkSoft, 0.32);

// Layout: Mercator is a square, Mollweide twice as wide as high
const MARGIN_X = 40;
const GAP_X = 50;
const PANEL_H = Math.floor((SIZE.width - 2 * MARGIN_X - GAP_X) / 3);
const PANEL_Y = Math.round((SIZE.height - PANEL_H) / 2) + 25;
const RECTS = [
  { x: MARGIN_X, y: PANEL_Y, w: PANEL_H, h: PANEL_H },
  { x: MARGIN_X + PANEL_H + GAP_X, y: PANEL_Y, w: 2 * PANEL_H, h: PANEL_H },
];

const frameGraphics = PANELS.flatMap((p, i) => {
  const r = RECTS[i];
  return [
    {
      type: i === 0 ? "rect" : "ellipse",
      shape: i === 0
        ? { x: r.x, y: r.y, width: r.w, height: r.h }
        : { cx: r.x + r.w / 2, cy: r.y + r.h / 2, rx: r.w / 2, ry: r.h / 2 },
      style: { fill: OCEAN, stroke: t.inkSoft, lineWidth: 2 },
      silent: true,
    },
    {
      type: "text",
      style: { text: p.label, x: r.x + r.w / 2, y: r.y - 40, fill: t.ink, font: "600 20px sans-serif", textAlign: "center" },
    },
  ];
});

const lineSeries = (i, rows, z, lineStyle) => ({
  type: "lines",
  coordinateSystem: "cartesian2d",
  xAxisIndex: i,
  yAxisIndex: i,
  polyline: true,
  silent: true,
  z,
  lineStyle,
  data: rows.map((path) => ({ coords: densify(path).map(([lon, lat]) => PANELS[i].xy(lon, lat)) })),
});

const polygonSeries = (i, rows, z, style) => ({
  type: "custom",
  coordinateSystem: "cartesian2d",
  xAxisIndex: i,
  yAxisIndex: i,
  z,
  silent: style.silent,
  renderItem: (params, api) => ({
    type: "polygon",
    shape: { points: densify(rows[params.dataIndex][PATH]).map(([lon, lat]) => api.coord(PANELS[i].xy(lon, lat))) },
    style: { fill: style.fill, stroke: style.stroke, lineWidth: style.lineWidth, lineJoin: "round" },
  }),
  data: rows.map((d) => ({ name: d[NAME], value: d[NAME] })),
});

const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "map-projections · javascript · echarts · anyplot.ai",
    left: "center",
    top: 20,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (p) => p.name,
  },
  graphic: {
    elements: [
      ...frameGraphics,
      {
        type: "text",
        style: {
          x: SIZE.width / 2,
          y: PANEL_Y + PANEL_H + 40,
          text: "Simplified coastlines, major islands and a selection of national borders (grey lines every 30°)",
          fill: t.inkSoft,
          font: "17px sans-serif",
          textAlign: "center",
        },
      },
    ],
  },
  grid: RECTS.map((r) => ({ left: r.x, top: r.y, width: r.w, height: r.h, show: false })),
  xAxis: PANELS.map((p, i) => ({ gridIndex: i, type: "value", min: -p.xMax, max: p.xMax, show: false })),
  yAxis: PANELS.map((p, i) => ({ gridIndex: i, type: "value", min: -p.yMax, max: p.yMax, show: false })),
  series: PANELS.flatMap((p, i) => [
    polygonSeries(i, land, 2, { fill: LAND, stroke: t.ink, lineWidth: 1.4, silent: false }),
    polygonSeries(i, lakes, 3, { fill: OCEAN, stroke: t.inkSoft, lineWidth: 1.2, silent: true }),
    lineSeries(i, graticule.map((g) => g.filter(([, lat]) => Math.abs(lat) <= p.latMax)), 4, { color: t.inkSoft, width: 1, opacity: 0.3 }),
    lineSeries(i, borders.map((d) => d[PATH]), 5, { color: t.ink, width: 1.3, opacity: 0.6 }),
  ]),
});
