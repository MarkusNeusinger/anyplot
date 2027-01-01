// anyplot.ai
// map-marker-clustered: Clustered Marker Map
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// --- Basemap: Italian regions ------------------------------------------------
// Source: ISTAT administrative boundaries of the 20 regions (official Italian
// statistics office, CC BY 3.0 IT), as published by Openpolis in
// github.com/openpolis/geojson-italy. Each ring was simplified to about 2 km
// (1,600 vertices in all) and is stored as integer steps of 0.01 degrees: the
// first pair is the start as [lon, lat] x 100, every following pair a step.
const REGIONS = [
  ["Piemonte", ["714 4528 -3 5 8 7 -9 6 3 6 1 -4 8 -1 5 4 11 1 11 6 24 -3 10 5 7 -1 4 5 -4 4 4 4 -8 7 2 18 11 3 4 5 0 5 12 4 2 4 -9 8 23 12 0 5 14 3 2 -10 -4 -6 1 -5 9 -3 8 -10 10 -2 2 -7 -16 -13 3 -7 -4 -6 9 -6 -1 -3 4 0 1 -4 -3 0 4 -4 1 -8 8 -3 5 -10 -12 -1 4 -3 -7 -6 -6 6 -8 1 -5 -7 6 -5 -3 0 2 -4 -3 0 6 0 -4 -3 7 -4 5 -11 5 2 6 -3 12 5 3 -7 4 0 4 -8 6 -2 1 -7 9 -1 5 -6 -1 -15 -6 -3 -9 4 -4 6 -8 1 -5 -4 4 -8 -9 0 -4 -7 -8 9 -9 1 -4 -8 -16 0 -6 -5 -11 7 -5 -6 1 -7 -6 -2 -5 -8 -4 0 3 -3 -3 -2 3 -7 -2 -4 -9 0 3 -4 -25 4 -4 -2 1 -4 3 0 -4 -2 -5 7 0 5 -25 -7 -14 3 -9 6 -18 4 -1 4 -11 8 0 6 6 1 -9 10 11 9 -1 6 12 1 -8 10 2 3 -27 9 0 10 -8 1 -4 8 14 6 12 -2 0 3 6 0 5 5 8 -1 6 7"]],
  ["Valle d'Aosta", ["773 4592 13 0 0 -13 7 -5 -3 -6 4 -4 -4 -5 -5 1 -12 -5 -24 3 -11 -6 -11 -1 -5 -4 -8 1 0 4 -4 -5 -5 0 -6 6 1 11 -15 5 -4 6 1 8 17 4 4 5 7 -6 6 2 3 -2 10 6 10 -2 18 9 9 -1 7 -6"]],
  ["Liguria", ["755 4389 2 5 8 3 1 6 10 5 -4 2 1 3 27 -3 -1 4 8 1 2 5 -3 5 3 2 -3 3 4 0 5 8 6 2 -1 6 3 6 2 1 11 -7 6 5 16 0 4 8 10 -1 7 -9 4 7 9 0 -4 8 5 4 8 -1 4 -6 9 -4 10 5 11 -4 6 2 8 -4 1 -8 -3 0 -3 -6 12 2 9 -3 2 -5 18 -9 1 -9 5 3 2 -1 -4 -3 8 0 2 -7 3 2 5 -3 -9 -5 -14 7 -3 -1 4 -4 -2 -1 -59 30 -2 -5 -12 7 -36 6 -29 -14 -3 -10 -15 -5 -4 -10 -7 -5 1 -4 -10 -6 -40 -11 -14 0 -3 8 5 3"]],
  ["Lombardia", ["858 4575 -3 4 5 4 -3 7 16 12 -2 7 3 3 11 -4 -6 -9 10 -3 5 -9 -3 -4 12 -1 6 8 -10 7 4 2 -2 5 7 3 -1 5 18 11 5 10 -5 11 3 6 8 1 5 -4 5 4 0 -13 9 -8 15 -1 4 6 4 -2 17 5 5 -3 0 -7 6 -2 -1 -3 7 -1 6 4 -7 7 6 8 -13 3 0 10 6 7 14 3 0 -6 6 -3 12 0 6 -5 14 -5 -1 -7 -9 -2 6 -6 0 -6 -4 -5 3 -2 -2 -5 -10 -13 6 -7 -2 -4 1 -5 4 -1 -1 -3 17 5 14 -1 -21 -23 2 -15 -3 -1 10 -3 -3 -7 5 -5 4 3 7 -6 9 -3 6 -4 -1 -4 6 0 -2 -3 4 -2 13 1 -2 -5 9 0 0 -4 16 -7 -28 -2 -8 3 -18 -5 -15 4 -1 4 -10 -7 -11 -1 -11 7 -5 -1 -15 6 -16 1 -6 9 -7 -3 0 4 -4 -1 2 -5 -6 2 -2 -5 -6 6 -5 -5 -8 2 0 5 -4 -3 -4 3 -2 -5 -3 2 -9 -2 -9 -14 -3 -1 -1 -3 6 -3 2 -5 -8 -5 5 -3 -1 -5 -6 -1 -2 4 0 -3 -4 0 1 6 -5 6 -9 1 -1 7 -6 2 -4 8 -4 0 -3 7 -12 -5 -6 3 -5 -2 -5 11 -7 4 4 3 -6 0 3 0 -2 4 3 0 -6 5 5 7 8 -1 6 -6 7 6 -4 3 12 1 -5 10 -8 3 -1 8 -4 4 3 0 -1 4 -4 0 1 4 -7 3"]],
  ["Trentino-Alto Adige", ["1201 4655 -18 -4 -2 -3 7 -1 1 -3 -4 -1 -1 -6 -7 -1 6 -4 1 -5 9 -2 -2 -3 5 -2 -1 -3 -6 -5 -20 -3 2 -4 -4 -1 1 -7 -9 0 -1 4 -7 0 -14 -3 -2 -7 -9 1 -13 -23 -12 3 -9 -4 -8 4 5 9 -6 3 -17 -1 -2 -3 -9 -2 -5 5 1 9 -6 7 10 13 2 5 -3 2 5 6 -3 8 -4 2 11 5 -3 7 -14 4 3 11 -10 3 1 8 4 2 -1 4 4 7 8 -2 12 4 9 -6 -3 -3 29 -2 6 5 2 9 7 6 15 2 9 -2 7 4 6 -3 8 3 13 -4 44 12 5 -2 -4 -4 -8 -2 5 -7 -3 -3 8 -4 5 1 4 -4 -3 -6 8 -1 2 -5 10 -4 -9 -6 -13 1 -7 -4 0 3 -12 6 -6 -13"]],
  ["Veneto", ["1064 4554 -1 7 21 22 5 -2 -5 -9 10 -5 7 5 12 -3 5 5 -1 5 3 -1 -1 3 7 11 9 -1 2 7 14 3 7 0 1 -4 9 0 -1 7 4 1 -2 4 20 3 7 8 -5 2 2 3 -4 3 -5 -1 -1 5 -6 4 7 1 1 6 4 1 -1 3 -7 1 4 4 15 1 5 5 2 10 12 -6 0 -3 7 4 13 -1 9 6 25 -5 -11 -9 4 -7 -13 -1 -7 -9 -11 -5 -3 -5 18 -12 -1 -4 -9 -7 3 -9 8 -3 5 -9 5 1 6 -5 11 6 3 -3 5 3 7 -3 3 3 5 -13 2 2 3 -8 4 -2 -19 -3 -55 -21 -6 -15 3 -16 23 -12 -16 -18 -11 7 -1 8 -14 -1 -9 5 -25 0 -18 -9 -9 5 -10 -1 -1 3 -15 6 0 4 -9 0 2 5 -13 -1 -4 2 2 3 -6 0 1 4 -6 4 -9 3 -7 6 -5 -3 -4 6 3 6 -10 3 3 1 -1 9"]],
  ["Friuli-Venezia Giulia", ["1352 4638 -8 -2 1 -3 -7 -3 3 -9 7 1 18 -5 -16 -11 -2 -5 6 -5 10 2 -7 -14 3 -4 20 -6 12 -11 -8 -5 -12 1 9 2 -6 3 0 4 -22 12 -1 -6 3 -2 -12 -4 -18 4 -10 -2 -5 -6 -4 2 -3 8 -2 -2 -5 13 -3 -3 -7 3 -5 -3 -3 3 -11 -6 -6 5 -5 -1 -5 9 -8 3 -3 9 9 7 1 4 -5 6 -13 5 3 6 11 5 7 9 13 1 -3 9 13 9 9 -4 24 -1 14 -5 14 3 34 -6 -2 -8 -9 0 -8 -6"]],
  ["Emilia-Romagna", ["933 4474 -5 3 8 5 -2 5 -6 3 1 3 3 1 9 14 9 2 3 -2 2 5 4 -3 4 3 0 -5 8 -2 5 5 6 -6 2 5 6 -2 -2 5 4 1 0 -4 7 3 10 -11 12 1 36 -12 16 8 1 -4 15 -4 11 5 15 -3 17 3 21 -2 9 -5 19 9 24 0 9 -5 14 1 1 -8 11 -7 -8 0 7 0 -10 5 -5 -13 12 -44 16 -16 23 -14 -2 -10 -11 -5 -3 7 -10 -1 2 11 -11 -3 1 -6 5 -1 -6 -2 -1 -5 -10 -3 -1 -3 -9 -3 -3 3 -8 -2 -9 2 -28 12 1 4 -7 7 10 13 -17 -1 4 5 -10 0 -10 8 -14 -8 -8 -1 6 -3 -2 -2 -19 -1 -5 2 1 3 -10 -8 -16 9 -11 1 -5 -4 -11 10 -17 6 -6 -1 -11 8 -13 4 -4 7 -15 1 -6 -8 -9 -3 -7 8 -16 -2 3 6 3 0 -1 8 -8 4 -3 -2 -18 4 0 7 4 0 0 3 2 -4 6 1 1 5"]],
  ["Marche", ["1250 4352 -17 0 -2 2 6 7 -11 -2 -7 4 10 5 2 5 1 -5 5 3 -9 5 0 3 11 3 1 5 7 3 7 -4 5 3 3 -7 5 1 6 4 2 10 16 -5 38 -24 16 -7 6 2 12 -8 -1 -5 19 -33 11 -28 -21 -4 -5 -4 -13 1 -4 -8 -10 -5 -11 5 -9 -1 7 8 -2 6 -8 -4 -11 9 -7 -5 0 6 -8 3 0 13 -7 5 3 7 -7 7 0 5 -4 6 3 2 -1 5 -15 -4 -12 10"]],
  ["Toscana", ["990 4416 3 4 -4 1 -3 -3 -1 9 -16 10 17 10 11 -1 3 -7 14 -4 11 -8 6 1 17 -6 11 -10 5 4 11 -1 15 -9 11 8 -1 -3 5 -2 20 1 1 2 -6 3 8 1 14 8 10 -8 10 0 -4 -5 17 1 -10 -13 7 -7 1 -6 34 -12 9 2 3 -3 9 3 9 -5 -5 -3 -1 5 -2 -5 -10 -4 2 -3 -6 -8 -6 -2 5 -4 -11 -5 9 -6 1 -7 9 1 -13 -6 -5 1 -2 -6 -10 -4 0 -7 6 -3 -5 -14 3 -4 -15 -5 0 -3 -4 3 -2 -2 7 -5 -4 -4 3 -6 -17 -8 -6 0 -2 -5 6 -3 0 -5 -13 0 -4 -6 -21 4 -9 -6 -6 7 8 1 1 10 -6 2 -3 7 -8 3 -6 8 -22 6 4 3 0 8 -12 4 -15 -2 -2 6 4 1 2 8 -1 16 -24 31 3 3 -3 -2 -5 31 -10 11 -12 6 5 6 -5 2 -3 -3 -2 8 -7 -1", "1027 4274 -14 -1 -3 4 3 3 11 -1 2 4 9 -3 6 7 3 -2 -1 -7 -4 -2 4 -5 -5 1 -4 4 -2 -2 -1 2 -4 -2"]],
  ["Umbria", ["1316 4265 -28 -4 1 -5 -18 -6 3 -3 -7 -3 -5 3 -1 -7 -8 -4 -2 4 -6 0 1 3 -5 0 1 6 -13 0 -9 17 -4 2 -13 -4 -9 4 -1 2 5 6 -5 2 -4 6 7 3 -3 4 5 14 -4 1 -3 7 11 6 1 6 6 -1 13 6 -9 -1 -1 7 -9 4 11 7 -4 5 5 1 6 8 9 -2 6 3 1 -4 -6 -4 2 -2 15 1 14 -11 15 4 1 -5 -3 -2 4 -6 0 -5 7 -7 -3 -7 7 -5 0 -13 8 -3 0 -6 2 4 5 1 10 -8 9 3 1 -2 0 -8 -6 -1 -3 -11"]],
  ["Lazio", ["1181 4281 4 3 5 -1 3 -5 5 -2 -5 -6 10 -6 13 4 4 -2 9 -17 13 0 -1 -6 5 0 -1 -3 6 0 2 -4 8 4 1 7 5 -3 7 3 -3 3 18 6 0 5 26 4 4 8 13 -1 4 -3 -1 -2 6 -3 -2 -5 -20 0 -3 -5 2 -6 -6 -4 7 -5 -4 -3 23 -18 -13 -5 -16 5 0 -4 -6 -2 0 -7 2 -3 5 1 26 -11 2 -10 4 1 15 -8 8 6 8 -1 4 -5 15 -3 7 -6 4 -14 -6 -3 1 -3 -12 -4 3 -12 -13 -8 -14 4 -5 -2 1 -4 -29 10 -23 -8 -16 17 -28 6 -18 19 -22 10 -8 18 -23 12 -8 -1 -17 24 -21 11 4 6 13 0 0 5 -6 3 2 5 6 0 16 7 -2 7 4 4 -7 4 2 3 4 -1"]],
  ["Campania", ["1409 4146 3 5 4 -3 8 2 36 -14 7 5 8 0 3 4 8 -2 15 6 9 -6 0 -4 -4 -2 1 -4 21 -9 -3 0 1 -4 -5 -5 7 -5 12 1 15 -6 2 -7 -4 -7 -7 -4 -11 1 3 -4 -5 -1 5 -2 0 -9 12 -6 -5 -5 9 -4 0 -8 16 -11 3 -6 8 -5 -1 -5 -7 -2 -2 -8 -6 -4 3 -3 -16 2 -10 -8 -15 3 0 5 -14 10 -10 0 -12 7 9 15 -11 18 -10 9 -4 2 -6 -5 -7 2 -9 -4 -4 2 -17 -6 2 6 14 7 -3 5 -18 9 -8 -5 -8 4 -4 -1 2 -4 -5 1 -2 14 -26 29 13 8 -3 12 12 4 6 -7 7 0 -2 7"]],
  ["Abruzzo", ["1394 4169 -5 5 -12 1 -4 5 -8 1 -8 -6 -15 8 -4 -1 -1 10 -27 11 -5 -1 -3 5 7 11 16 -5 13 5 -23 18 4 3 -7 5 6 4 -2 6 3 5 19 -1 3 6 -6 3 1 3 13 4 4 8 13 -1 5 4 20 4 8 -18 12 -15 31 -20 9 -11 20 -7 1 -7 6 -4 0 -4 -29 -27 -4 0 -1 8 -6 4 -4 -2 -6 5 -13 -8 4 -8 -7 0 -1 -4 -4 3 -5 -6 -8 1"]],
  ["Molise", ["1442 4144 -30 7 -4 -6 3 -6 -7 0 -6 7 5 10 -4 10 -5 3 8 -1 5 6 4 -3 1 4 7 0 -3 9 12 7 6 -5 4 2 6 -4 1 -8 4 0 29 27 0 4 22 -6 14 -8 -4 -16 6 -6 -13 -9 -7 2 -3 -2 1 -9 7 -4 -15 -6 -8 2 -3 -4 -8 0 -7 -5 -18 8"]],
  ["Puglia", ["1510 4139 0 4 -16 10 -1 9 3 2 7 -2 13 9 -6 6 4 16 27 -3 68 4 10 -6 1 -8 -26 -16 1 -2 -5 0 0 -8 6 -8 62 -25 51 -15 39 -23 36 -14 10 0 4 -3 -5 -2 8 0 7 -11 15 -8 19 -16 10 -18 -11 -13 -4 -19 -17 5 -19 13 -2 3 3 3 -5 2 4 6 -15 17 -35 1 -30 12 4 5 -14 6 -12 -3 -13 -9 -6 6 -8 2 1 21 -3 1 2 1 -6 4 -11 1 -1 -3 -4 3 -10 -5 -16 13 -4 8 -4 1 -4 -3 -14 6 6 7 -17 11 -8 -5 -20 1 -5 -4 -14 5 -12 -1 -7 6 5 4 -1 4 3 0 -21 9 -1 4 4 2"]],
  ["Basilicata", ["1547 4063 3 3 -12 6 0 9 -5 2 5 1 -3 4 11 -1 7 4 4 7 -3 9 2 2 21 -1 10 6 17 -11 -6 -7 14 -6 4 3 4 -1 4 -8 16 -13 10 5 4 -3 0 2 3 -1 2 2 13 -5 -2 -1 3 -1 -1 -21 8 -2 7 -6 -22 -28 -23 2 -2 -12 -6 -8 1 -4 -8 3 -6 0 0 -3 -5 2 -11 -3 -4 7 2 3 -13 -1 -5 3 -9 -9 -12 12 4 1 -3 3 6 4 0 6 9 4 1 5 -8 5 -3 6 -16 11 0 8 -9 4 2 2"]],
  ["Calabria", ["1597 3947 -9 8 -6 13 -5 16 2 2 -3 6 1 4 8 5 5 -3 12 2 -1 -4 4 -7 11 3 5 -2 0 3 6 0 8 -3 -1 4 6 8 2 12 21 -1 -3 -9 3 -8 -14 -16 4 -8 -1 -5 10 -5 15 0 10 -8 29 -14 -5 -9 0 -6 4 -4 -4 -10 4 -6 6 -2 -12 -14 -14 5 -34 -12 -8 -11 5 -21 -2 -8 -9 -8 -15 -5 -15 -15 -3 -11 -8 -10 -30 -1 -12 9 2 3 -3 6 3 3 -3 9 16 6 12 17 2 10 -10 7 1 2 15 8 15 0 5 4 3 8 0 8 -12 11 -5 26 -8 18"]],
  ["Sicilia", ["1291 3803 17 6 -3 5 6 5 8 -2 12 5 6 -4 1 -7 16 0 3 -7 17 -7 28 7 27 -3 23 3 12 3 11 10 4 -2 12 4 19 -7 11 7 3 5 -2 3 3 -2 -1 -3 5 -1 25 9 11 -3 -7 -2 -9 -18 -28 -31 -3 -18 -9 -10 1 -16 11 -3 5 -5 -4 0 1 -4 -2 5 -2 -1 -1 -4 6 -5 -2 -1 2 -2 6 -1 -2 -7 6 -3 -6 0 -13 -10 -5 -11 4 -12 -6 -3 -6 5 -6 -1 -8 4 -10 -3 -29 9 -11 17 -12 10 -18 5 -19 -1 -7 4 -7 1 -19 14 -11 1 -18 9 -10 10 -15 1 -10 8 -26 -1 -6 7 -12 6 -5 10 6 7 -3 4 6 10 -3 1 15 6 2 3 5 0 2 8 4 -1 4 -10 10 -5"]],
  ["Sardegna", ["837 4050 -3 0 -4 9 -10 -2 2 3 -2 2 -4 -6 -1 3 -1 3 6 6 -7 5 9 14 -4 7 2 3 10 -12 20 -3 20 9 9 1 22 20 15 4 -2 9 10 1 4 -3 0 -4 1 3 4 -3 3 2 6 -3 -1 -2 3 -6 8 6 5 -4 -6 -11 5 3 0 -4 3 2 7 -3 -5 1 -4 -7 -7 -2 14 1 -2 -3 11 -5 -4 0 -2 -6 8 -10 0 -8 8 -7 -7 -14 -14 -14 4 -11 8 -6 -5 -10 3 -5 -4 -3 -3 -44 -5 -11 3 -5 -5 -4 0 -8 -6 -9 -2 4 -6 -1 -12 8 -11 3 -5 -5 -5 3 -7 -4 -3 -5 1 -3 3 0 -2 -1 0 -8 -17 -12 -14 6 -8 -8 1 3 -4 0 1 6 -5 5 0 3 -4 3 -6 0 -3 -9 -4 -1 -5 14 8 1 4 -5 2 2 -12 14 7 7 -7 8 4 6 -3 3 9 14 -3 16 6 -5 5 15 2 0 -8 5 -5 -5 -4 4 1 12 -3 2 11 5 -3 9 2 9 -2 5 -8 2 2 7 -3 9"]],
];

// Steps back to [lon, lat] vertices.
function decodeRing(steps) {
  const numbers = steps.split(" ").map(Number);
  const ring = [];
  let lon = 0;
  let lat = 0;
  for (let i = 0; i < numbers.length; i += 2) {
    lon += numbers[i];
    lat += numbers[i + 1];
    ring.push([lon / 100, lat / 100]);
  }
  return ring;
}

const LAND = REGIONS.flatMap(([, rings]) => rings.map(decodeRing));

// Ray casting: does the ring enclose the point?
function inRing(ring, lon, lat) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if (yi > lat !== yj > lat && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

// --- Constants ---------------------------------------------------------------
const SINGLE_RADIUS = 6; // px, a store drawn on its own
const MIN_CLUSTER_RADIUS = 8; // px, the radius a cluster circle would have with no store in it
const MAX_CLUSTER_RADIUS = 42; // px, the circle of the largest cluster on the opening view
const GAP_PX = 3; // free space kept between two circles; a closer pair is merged
const BOUNDARY_COLOR = t.theme === "dark" ? "rgba(240,239,232,0.34)" : "rgba(26,26,23,0.36)";

// Columns: set these to your data's column names
const LON = "lon"; // role: lon
const LAT = "lat"; // role: lat
const STORE_TYPE = "Store type"; // role: category
const LABEL = "label"; // role: label

// --- Data (in-memory, deterministic) -----------------------------------------
// Fixed-seed LCG — the browser has no seeded RNG.
let seed = 42;
function nextRandom() {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
}
function gaussianJitter() {
  const u1 = Math.max(nextRandom(), 1e-9);
  const u2 = nextRandom();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

const STORE_TYPES = ["Electronics", "Grocery", "Clothing", "Home & Garden"];

// Real Italian cities as retail hotspots; `dominant` indexes STORE_TYPES.
const CITIES = [
  { name: "Milan", lon: 9.19, lat: 45.46, count: 110, dominant: 0 },
  { name: "Rome", lon: 12.5, lat: 41.9, count: 130, dominant: 2 },
  { name: "Naples", lon: 14.27, lat: 40.85, count: 90, dominant: 1 },
  { name: "Turin", lon: 7.68, lat: 45.07, count: 60, dominant: 0 },
  { name: "Palermo", lon: 13.36, lat: 38.12, count: 65, dominant: 1 },
  { name: "Bologna", lon: 11.34, lat: 44.49, count: 50, dominant: 3 },
  { name: "Florence", lon: 11.26, lat: 43.77, count: 45, dominant: 2 },
  { name: "Venice", lon: 12.32, lat: 45.44, count: 40, dominant: 3 },
  { name: "Bari", lon: 16.87, lat: 41.13, count: 35, dominant: 1 },
  { name: "Catania", lon: 15.09, lat: 37.5, count: 30, dominant: 0 },
];

// Each store is a gaussian draw around its city; a draw that lands in the sea is redrawn.
const data = [];
CITIES.forEach((city) => {
  let placed = 0;
  while (placed < city.count) {
    const lon = city.lon + gaussianJitter() * 0.28;
    const lat = city.lat + gaussianJitter() * 0.22;
    const type =
      nextRandom() < 0.55 ? STORE_TYPES[city.dominant] : STORE_TYPES[Math.floor(nextRandom() * STORE_TYPES.length)];
    if (!LAND.some((ring) => inRing(ring, lon, lat))) continue;
    data.push({
      [LON]: Math.round(lon * 1e4) / 1e4,
      [LAT]: Math.round(lat * 1e4) / 1e4,
      [STORE_TYPE]: type,
      [LABEL]: `${city.name} — ${type}`,
    });
    placed += 1;
  }
});

// --- Plot --------------------------------------------------------------------
const types = [...new Set(data.map((d) => d[STORE_TYPE]))];
const typeColor = Object.fromEntries(types.map((type, i) => [type, t.palette[i % t.palette.length]]));

// Map extent: the Italian outline, widened to hold every store.
const allLon = [...LAND.flat().map((p) => p[0]), ...data.map((d) => d[LON])];
const allLat = [...LAND.flat().map((p) => p[1]), ...data.map((d) => d[LAT])];
const LON_MIN = Math.min(...allLon) - 0.4;
const LON_MAX = Math.max(...allLon) + 0.4;
const LAT_MIN = Math.min(...allLat) - 0.3;
const LAT_MAX = Math.max(...allLat) + 0.3;

// The region borders as one line series; a null point lifts the pen between rings.
const boundaryPath = LAND.flatMap((ring) => [...ring, [ring[0][0], null]]);

// Circle area grows linearly with the count: radius² = MIN² + areaPerStore × count.
// areaPerStore is set on the opening view so that its largest cluster gets MAX_CLUSTER_RADIUS,
// and stays the same while the user zooms, so a count always has the same size.
let areaPerStore = 12;
function radiusOf(count) {
  return count === 1 ? SINGLE_RADIUS : Math.sqrt(MIN_CLUSTER_RADIUS ** 2 + areaPerStore * count);
}

// Pure layout: stores in view become groups at the centroid of their members; any two
// groups whose circles would touch are merged until none does.
function groupStores(chart) {
  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  // A store type whose legend entry is switched off takes its stores out of the grouping.
  const shown = data.filter((d) => chart.get(`type-${d[STORE_TYPE]}`).visible);
  let groups = shown
    .map((d) => ({ members: [d], px: xAxis.toPixels(d[LON], true), py: yAxis.toPixels(d[LAT], true) }))
    .filter((g) => g.px >= 0 && g.px <= chart.plotWidth && g.py >= 0 && g.py <= chart.plotHeight);
  let merged = true;
  while (merged) {
    merged = false;
    const next = [];
    groups.forEach((group) => {
      const near = next.find(
        (other) =>
          Math.hypot(group.px - other.px, group.py - other.py) <
          radiusOf(group.members.length) + radiusOf(other.members.length) + GAP_PX
      );
      if (!near) {
        next.push(group);
        return;
      }
      const total = near.members.length + group.members.length;
      near.px = (near.px * near.members.length + group.px * group.members.length) / total;
      near.py = (near.py * near.members.length + group.py * group.members.length) / total;
      near.members = near.members.concat(group.members);
      merged = true;
    });
    groups = next;
  }
  return groups.map((group) => {
    const n = group.members.length;
    const counts = {};
    group.members.forEach((m) => {
      counts[m[STORE_TYPE]] = (counts[m[STORE_TYPE]] || 0) + 1;
    });
    const commonType = Object.keys(counts).reduce((a, b) => (counts[a] >= counts[b] ? a : b));
    return {
      members: group.members,
      count: n,
      lon: group.members.reduce((s, m) => s + m[LON], 0) / n,
      lat: group.members.reduce((s, m) => s + m[LAT], 0) / n,
      counts,
      commonType,
    };
  });
}

// Whichever of ink and page tone reads better on the fill (WCAG contrast).
function inkOn(fill) {
  const luminance = (hex) => {
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
    const lin = (c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  };
  const contrast = (a, b) => (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  const fillL = luminance(fill);
  return contrast(fillL, luminance(t.ink)) >= contrast(fillL, luminance(t.pageBg)) ? t.ink : t.pageBg;
}

// Re-cluster the stores in view at the current zoom and hand them to the series.
function recluster() {
  const chart = this.chart || this;
  const groups = groupStores(chart);
  chart.get("stores").setData(
    groups.map((g) => {
      const single = g.count === 1;
      const fill = typeColor[g.commonType];
      const radius = radiusOf(g.count);
      return {
        x: g.lon,
        y: g.lat,
        name: single ? g.members[0][LABEL] : undefined,
        marker: {
          radius,
          symbol: "circle",
          fillColor: fill,
          lineColor: single ? t.pageBg : t.ink,
          lineWidth: 1,
        },
        dataLabels: single
          ? { enabled: false }
          : {
              enabled: true,
              format: String(g.count),
              verticalAlign: "middle",
              align: "center",
              y: 0,
              allowOverlap: true,
              style: {
                color: inkOn(fill),
                fontSize: `${Math.round(Math.min(18, 11 + radius / 4))}px`,
                fontWeight: "600",
                textOutline: "none",
              },
            },
        custom: { isCluster: !single, members: g.members, count: g.count, counts: g.counts, commonType: g.commonType },
      };
    }),
    true,
    false,
    false
  );
}

// --- Hover spider-lines (member locations of a cluster) ---------------------
let spiderLines = [];
function clearSpiderLines() {
  spiderLines.forEach((line) => line.destroy());
  spiderLines = [];
}
function drawSpiderLines(point) {
  const custom = point.custom;
  if (!custom || !custom.isCluster) return;
  const chart = point.series.chart;
  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  const originX = point.plotX + chart.plotLeft;
  const originY = point.plotY + chart.plotTop;
  // Cap the fan-out so a very large cluster doesn't draw hundreds of lines.
  custom.members.slice(0, 40).forEach((member) => {
    const targetX = xAxis.toPixels(member[LON]);
    const targetY = yAxis.toPixels(member[LAT]);
    spiderLines.push(
      chart.renderer
        .path(["M", originX, originY, "L", targetX, targetY])
        .attr({ stroke: t.inkSoft, "stroke-width": 1, opacity: 0.55, zIndex: 6 })
        .add()
    );
  });
}

// --- Title (fontsize scaled to the ~67-char baseline) ------------------------
const TITLE = "Store Locations Across Italy · map-marker-clustered · javascript · highcharts · anyplot.ai";
const TITLE_FONT_SIZE = `${Math.round(22 * Math.min(1, 67 / TITLE.length))}px`;

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    zooming: { type: "xy" },
    style: { fontFamily: "inherit" },
    events: {
      load: function () {
        // Opening view: size the circles so that its largest cluster gets MAX_CLUSTER_RADIUS.
        // Merging grows the largest cluster as the circles grow, so the scale settles in a few rounds.
        for (let round = 0; round < 6; round++) {
          const largest = Math.max(...groupStores(this).map((g) => g.count));
          areaPerStore = (MAX_CLUSTER_RADIUS ** 2 - MIN_CLUSTER_RADIUS ** 2) / largest;
        }
        recluster.call(this);
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: TITLE, style: { color: t.ink, fontSize: TITLE_FONT_SIZE, fontWeight: "600" } },
  subtitle: {
    text: "Drag to zoom into a region · click a cluster to expand · hover a cluster to see its members",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: LON_MIN,
    max: LON_MAX,
    startOnTick: false,
    endOnTick: false,
    title: { text: "Longitude (°E)", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value}°" },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineDashStyle: "Dot",
    events: { afterSetExtremes: recluster },
  },
  yAxis: {
    min: LAT_MIN,
    max: LAT_MAX,
    startOnTick: false,
    endOnTick: false,
    title: { text: "Latitude (°N)", style: { color: t.inkSoft, fontSize: "16px" } },
    labels: { style: { color: t.inkSoft, fontSize: "14px" }, format: "{value}°" },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineDashStyle: "Dot",
    events: { afterSetExtremes: recluster },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    events: {
      // The cluster entry only explains the sign: a click on it changes nothing.
      itemClick: function (e) {
        if (!String(e.legendItem.options.id || "").startsWith("type-")) return false;
      },
    },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "13px" },
    formatter: function () {
      const custom = this.point.custom;
      if (custom && custom.isCluster) {
        const breakdown = Object.entries(custom.counts)
          .sort((a, b) => b[1] - a[1])
          .map(([type, count]) => `${type}: ${count}`)
          .join("<br>");
        return `<b>${custom.count} stores</b><br>Most common: ${custom.commonType}<br>${breakdown}`;
      }
      return `<b>${this.point.name}</b>`;
    },
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [
    {
      type: "line",
      name: "Regions of Italy",
      data: boundaryPath,
      color: BOUNDARY_COLOR,
      lineWidth: 1.2,
      cropThreshold: Infinity,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 0,
    },
    {
      type: "scatter",
      id: "stores",
      name: "Stores",
      data: [],
      cursor: "pointer",
      showInLegend: false,
      zIndex: 1,
      states: { hover: { halo: { size: 6 } } },
      point: {
        events: {
          click: function () {
            const custom = this.custom;
            if (!custom || !custom.isCluster) return;
            const chart = this.series.chart;
            const lons = custom.members.map((m) => m[LON]);
            const lats = custom.members.map((m) => m[LAT]);
            const lonPad = Math.max((Math.max(...lons) - Math.min(...lons)) * 0.4, 0.15);
            const latPad = Math.max((Math.max(...lats) - Math.min(...lats)) * 0.4, 0.15);
            chart.xAxis[0].setExtremes(Math.min(...lons) - lonPad, Math.max(...lons) + lonPad);
            chart.yAxis[0].setExtremes(Math.min(...lats) - latPad, Math.max(...lats) + latPad);
          },
          mouseOver: function () {
            drawSpiderLines(this);
          },
          mouseOut: clearSpiderLines,
        },
      },
    },
    ...types.map((type) => ({
      type: "scatter",
      id: `type-${type}`,
      name: type,
      color: typeColor[type],
      data: [],
      // The entry grays out or comes back; the stores are then grouped again from the types still shown.
      events: { hide: recluster, show: recluster },
      enableMouseTracking: false,
      marker: { symbol: "circle", radius: 6 },
      showInLegend: true,
      zIndex: 1,
    })),
    {
      type: "scatter",
      name: "Cluster (larger, bordered, count inside)",
      data: [],
      enableMouseTracking: false,
      marker: { symbol: "circle", radius: 9, fillColor: t.pageBg, lineColor: t.ink, lineWidth: 1 },
      showInLegend: true,
      zIndex: 1,
    },
  ],
});
