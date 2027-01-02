// anyplot.ai
// cartogram-area-distortion: Cartogram with Area Distortion by Data Value
// Library: muix 9.17.0 | JavaScript 22.23.4
// Quality: pending | Updated: 2026-11-08
import { ChartsDataProvider } from "@mui/x-charts/ChartsDataProvider";
import { ChartsWrapper } from "@mui/x-charts/ChartsWrapper";
import { ChartsSurface } from "@mui/x-charts/ChartsSurface";
import { ChartsLegend } from "@mui/x-charts/ChartsLegend";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const AREA_SHARE = 0.45; // all circles together cover this share of the state outlines's area
const GAP_SHARE = 0.03; // free space between touching circles, as a share of the largest radius
const ITERATIONS = 400; // separation steps of the Dorling layout
const PULL = 0.08; // per-step drift back toward the centroid at the first step, falling to zero by the last
const PAD_SHARE = 0.03; // map padding as a share of the span of the outline and the circles
const LABEL_MIN_RADIUS = 12; // px: smaller circles stay unlabeled, a 14 px abbreviation would not fit
const YEAR = 2023; // year of the population estimates
const LABEL_DARK ="#1A1A17";
const LABEL_LIGHT = "#FAF8F1";

// Columns: set these to your data's column names
const STATE = "State"; // role: region
const ABBR = "Abbreviation"; // role: label
const LON = "Centroid longitude"; // role: geometry
const LAT = "Centroid latitude"; // role: geometry
const POPULATION = "Population (millions)"; // role: value
const CENSUS_REGION = "Census region"; // role: extra

// Data: replace this block with your own records, one object per row
// 2023 US Census population estimates for the 48 contiguous states,
// each at its approximate geographic centroid.
const data = [
  { [STATE]: "California", [ABBR]: "CA", [LON]: -119.4, [LAT]: 36.8, [POPULATION]: 38.9, [CENSUS_REGION]: "West" },
  { [STATE]: "Texas", [ABBR]: "TX", [LON]: -99.3, [LAT]: 31.0, [POPULATION]: 30.5, [CENSUS_REGION]: "South" },
  { [STATE]: "Florida", [ABBR]: "FL", [LON]: -81.6, [LAT]: 27.8, [POPULATION]: 22.6, [CENSUS_REGION]: "South" },
  { [STATE]: "New York", [ABBR]: "NY", [LON]: -75.5, [LAT]: 43.0, [POPULATION]: 19.6, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Pennsylvania", [ABBR]: "PA", [LON]: -77.8, [LAT]: 40.9, [POPULATION]: 13.0, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Illinois", [ABBR]: "IL", [LON]: -89.2, [LAT]: 40.0, [POPULATION]: 12.5, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "Ohio", [ABBR]: "OH", [LON]: -82.8, [LAT]: 40.4, [POPULATION]: 11.8, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "Georgia", [ABBR]: "GA", [LON]: -83.5, [LAT]: 32.6, [POPULATION]: 11.0, [CENSUS_REGION]: "South" },
  { [STATE]: "North Carolina", [ABBR]: "NC", [LON]: -79.4, [LAT]: 35.5, [POPULATION]: 10.8, [CENSUS_REGION]: "South" },
  { [STATE]: "Michigan", [ABBR]: "MI", [LON]: -85.0, [LAT]: 44.3, [POPULATION]: 10.0, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "New Jersey", [ABBR]: "NJ", [LON]: -74.7, [LAT]: 40.1, [POPULATION]: 9.3, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Virginia", [ABBR]: "VA", [LON]: -78.2, [LAT]: 37.5, [POPULATION]: 8.7, [CENSUS_REGION]: "South" },
  { [STATE]: "Washington", [ABBR]: "WA", [LON]: -120.4, [LAT]: 47.0, [POPULATION]: 7.8, [CENSUS_REGION]: "West" },
  { [STATE]: "Arizona", [ABBR]: "AZ", [LON]: -111.4, [LAT]: 34.0, [POPULATION]: 7.4, [CENSUS_REGION]: "West" },
  { [STATE]: "Tennessee", [ABBR]: "TN", [LON]: -86.3, [LAT]: 35.8, [POPULATION]: 7.1, [CENSUS_REGION]: "South" },
  { [STATE]: "Massachusetts", [ABBR]: "MA", [LON]: -72.0, [LAT]: 42.4, [POPULATION]: 7.0, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Indiana", [ABBR]: "IN", [LON]: -86.1, [LAT]: 39.9, [POPULATION]: 6.8, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "Maryland", [ABBR]: "MD", [LON]: -76.8, [LAT]: 39.0, [POPULATION]: 6.2, [CENSUS_REGION]: "South" },
  { [STATE]: "Missouri", [ABBR]: "MO", [LON]: -92.5, [LAT]: 38.5, [POPULATION]: 6.2, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "Wisconsin", [ABBR]: "WI", [LON]: -89.6, [LAT]: 44.6, [POPULATION]: 5.9, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "Colorado", [ABBR]: "CO", [LON]: -105.5, [LAT]: 39.0, [POPULATION]: 5.9, [CENSUS_REGION]: "West" },
  { [STATE]: "Minnesota", [ABBR]: "MN", [LON]: -94.3, [LAT]: 46.0, [POPULATION]: 5.7, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "South Carolina", [ABBR]: "SC", [LON]: -80.9, [LAT]: 33.9, [POPULATION]: 5.4, [CENSUS_REGION]: "South" },
  { [STATE]: "Alabama", [ABBR]: "AL", [LON]: -86.8, [LAT]: 32.8, [POPULATION]: 5.1, [CENSUS_REGION]: "South" },
  { [STATE]: "Louisiana", [ABBR]: "LA", [LON]: -92.0, [LAT]: 31.0, [POPULATION]: 4.6, [CENSUS_REGION]: "South" },
  { [STATE]: "Kentucky", [ABBR]: "KY", [LON]: -85.3, [LAT]: 37.5, [POPULATION]: 4.5, [CENSUS_REGION]: "South" },
  { [STATE]: "Oregon", [ABBR]: "OR", [LON]: -120.6, [LAT]: 43.9, [POPULATION]: 4.2, [CENSUS_REGION]: "West" },
  { [STATE]: "Oklahoma", [ABBR]: "OK", [LON]: -97.5, [LAT]: 35.6, [POPULATION]: 4.1, [CENSUS_REGION]: "South" },
  { [STATE]: "Connecticut", [ABBR]: "CT", [LON]: -72.7, [LAT]: 41.6, [POPULATION]: 3.6, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Utah", [ABBR]: "UT", [LON]: -111.7, [LAT]: 39.3, [POPULATION]: 3.4, [CENSUS_REGION]: "West" },
  { [STATE]: "Iowa", [ABBR]: "IA", [LON]: -93.5, [LAT]: 42.1, [POPULATION]: 3.2, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "Nevada", [ABBR]: "NV", [LON]: -116.6, [LAT]: 39.3, [POPULATION]: 3.2, [CENSUS_REGION]: "West" },
  { [STATE]: "Arkansas", [ABBR]: "AR", [LON]: -92.4, [LAT]: 34.9, [POPULATION]: 3.1, [CENSUS_REGION]: "South" },
  { [STATE]: "Mississippi", [ABBR]: "MS", [LON]: -89.7, [LAT]: 32.7, [POPULATION]: 2.9, [CENSUS_REGION]: "South" },
  { [STATE]: "Kansas", [ABBR]: "KS", [LON]: -98.4, [LAT]: 38.5, [POPULATION]: 2.9, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "New Mexico", [ABBR]: "NM", [LON]: -106.1, [LAT]: 34.4, [POPULATION]: 2.1, [CENSUS_REGION]: "West" },
  { [STATE]: "Nebraska", [ABBR]: "NE", [LON]: -99.8, [LAT]: 41.5, [POPULATION]: 2.0, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "Idaho", [ABBR]: "ID", [LON]: -114.6, [LAT]: 44.4, [POPULATION]: 2.0, [CENSUS_REGION]: "West" },
  { [STATE]: "West Virginia", [ABBR]: "WV", [LON]: -80.6, [LAT]: 38.6, [POPULATION]: 1.8, [CENSUS_REGION]: "South" },
  { [STATE]: "New Hampshire", [ABBR]: "NH", [LON]: -71.6, [LAT]: 43.7, [POPULATION]: 1.4, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Maine", [ABBR]: "ME", [LON]: -69.2, [LAT]: 45.4, [POPULATION]: 1.4, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Montana", [ABBR]: "MT", [LON]: -109.6, [LAT]: 47.0, [POPULATION]: 1.1, [CENSUS_REGION]: "West" },
  { [STATE]: "Rhode Island", [ABBR]: "RI", [LON]: -71.5, [LAT]: 41.7, [POPULATION]: 1.1, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Delaware", [ABBR]: "DE", [LON]: -75.5, [LAT]: 39.0, [POPULATION]: 1.0, [CENSUS_REGION]: "South" },
  { [STATE]: "South Dakota", [ABBR]: "SD", [LON]: -100.2, [LAT]: 44.4, [POPULATION]: 0.9, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "North Dakota", [ABBR]: "ND", [LON]: -100.5, [LAT]: 47.5, [POPULATION]: 0.8, [CENSUS_REGION]: "Midwest" },
  { [STATE]: "Vermont", [ABBR]: "VT", [LON]: -72.7, [LAT]: 44.0, [POPULATION]: 0.6, [CENSUS_REGION]: "Northeast" },
  { [STATE]: "Wyoming", [ABBR]: "WY", [LON]: -107.6, [LAT]: 43.0, [POPULATION]: 0.6, [CENSUS_REGION]: "West" },
];

// Reference geography: the 48 contiguous states as [longitude, latitude] rings, from the US Census
// Bureau's cartographic boundary file cb_2023_us_state_20m (https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html),
// simplified (Douglas-Peucker, 0.07 degrees) and rounded to 0.1 degrees to keep the file small
const STATE_OUTLINES: Record<string, [number, number][][]> = {
  TX: [[[-106.6,31.9],[-106.6,32.0],[-103.1,32.0],[-103.0,36.5],[-100.0,36.5],[-100.0,34.6],[-99.7,34.4],[-99.4,34.4],[-99.2,34.2],[-98.5,34.1],[-98.1,34.2],[-98.0,33.9],[-97.7,34.0],[-97.4,33.8],[-97.2,33.9],[-97.1,33.7],[-97.0,33.9],[-96.7,33.8],[-96.7,33.9],[-96.4,33.7],[-96.2,33.8],[-95.6,33.9],[-95.4,33.9],[-95.2,34.0],[-94.4,33.6],[-94.0,33.6],[-94.0,32.0],[-93.5,31.2],[-93.5,30.9],[-93.7,30.5],[-93.7,30.1],[-93.9,29.8],[-93.8,29.7],[-94.7,29.4],[-95.4,28.9],[-96.3,28.4],[-97.0,27.9],[-97.3,27.4],[-97.4,27.1],[-97.1,26.0],[-97.4,25.8],[-97.6,26.0],[-98.2,26.1],[-98.8,26.4],[-99.1,26.4],[-99.4,27.0],[-99.5,27.6],[-100.3,28.3],[-100.7,29.1],[-101.4,29.7],[-102.3,29.9],[-102.4,29.8],[-102.7,29.7],[-102.9,29.2],[-103.1,29.0],[-103.3,29.0],[-104.5,29.7],[-104.9,30.6],[-105.4,30.9]]],
  CA: [[[-124.4,40.5],[-124.1,41.0],[-124.1,41.4],[-124.2,41.8],[-124.2,42.0],[-120.0,42.0],[-120.0,39.0],[-114.6,35.0],[-114.4,34.5],[-114.1,34.3],[-114.5,33.9],[-114.5,33.6],[-114.7,33.4],[-114.7,33.1],[-114.5,33.0],[-114.5,32.8],[-114.7,32.7],[-117.1,32.5],[-117.4,33.3],[-118.1,33.8],[-118.4,33.7],[-118.5,34.0],[-119.1,34.1],[-119.6,34.4],[-120.5,34.4],[-120.6,34.6],[-120.6,35.1],[-120.9,35.2],[-120.9,35.4],[-121.3,35.7],[-121.9,36.3],[-122.0,36.6],[-121.8,36.7],[-121.9,36.9],[-122.1,37.0],[-122.4,37.2],[-122.5,37.8],[-122.4,37.8],[-122.4,37.6],[-122.1,37.5],[-122.4,38.0],[-122.3,38.1],[-122.5,38.1],[-122.5,37.8],[-123.0,38.0],[-123.0,38.3],[-123.7,38.9],[-123.9,39.8],[-124.4,40.3]]],
  KY: [[[-89.5,36.6],[-89.2,36.6],[-89.1,37.0],[-89.2,37.1],[-89.0,37.2],[-88.5,37.1],[-88.5,37.4],[-88.1,37.5],[-88.2,37.7],[-87.9,37.8],[-87.9,37.9],[-87.6,37.9],[-87.4,37.9],[-87.1,37.8],[-86.8,38.0],[-86.6,37.9],[-86.5,37.9],[-86.5,38.0],[-86.3,38.1],[-86.2,38.0],[-85.9,38.0],[-85.8,38.3],[-85.4,38.5],[-85.4,38.7],[-84.8,38.8],[-84.9,39.1],[-84.8,39.1],[-84.4,39.1],[-84.2,38.8],[-83.7,38.6],[-83.5,38.7],[-83.3,38.6],[-82.9,38.8],[-82.9,38.6],[-82.6,38.5],[-82.6,38.1],[-82.5,37.9],[-82.3,37.7],[-82.0,37.5],[-82.7,37.1],[-83.1,36.7],[-83.7,36.6],[-88.1,36.7],[-88.1,36.5],[-89.5,36.5]]],
  GA: [[[-85.6,35.0],[-83.1,35.0],[-83.3,34.7],[-82.9,34.5],[-82.6,33.9],[-81.5,33.0],[-81.1,32.1],[-80.8,32.0],[-81.1,31.7],[-81.4,31.1],[-81.4,30.7],[-81.9,30.8],[-82.1,30.4],[-82.2,30.6],[-84.9,30.7],[-85.1,31.2],[-85.0,31.5],[-85.1,31.8],[-85.1,32.1],[-84.9,32.3],[-85.0,32.3],[-85.2,32.9]]],
  WI: [[[-92.9,45.6],[-92.7,45.9],[-92.3,46.1],[-92.3,46.7],[-91.5,46.8],[-90.9,47.0],[-90.7,46.9],[-91.0,46.6],[-90.7,46.7],[-90.2,46.5],[-90.1,46.3],[-88.2,45.9],[-88.1,45.8],[-87.8,45.7],[-87.9,45.4],[-87.7,45.4],[-87.7,45.2],[-87.6,45.1],[-87.6,45.0],[-87.8,44.9],[-88.0,44.5],[-87.0,45.3],[-87.4,44.6],[-87.5,44.2],[-87.7,43.9],[-87.7,43.7],[-87.9,43.1],[-87.8,42.8],[-87.8,42.5],[-90.6,42.5],[-90.7,42.6],[-91.0,42.7],[-91.2,43.0],[-91.1,43.3],[-91.2,43.4],[-91.3,43.9],[-92.0,44.4],[-92.8,44.8],[-92.8,45.3],[-92.6,45.4]]],
  OR: [[[-124.6,42.8],[-124.2,43.9],[-124.0,45.3],[-124.0,46.2],[-123.1,46.2],[-122.8,46.0],[-122.7,45.6],[-122.3,45.5],[-121.8,45.7],[-121.3,45.7],[-121.2,45.6],[-120.6,45.7],[-120.4,45.7],[-119.0,46.0],[-116.9,46.0],[-116.5,45.6],[-117.2,44.4],[-117.2,44.3],[-116.9,44.2],[-117.0,43.8],[-117.0,42.0],[-124.2,42.0],[-124.4,42.3],[-124.4,42.7]]],
  MO: [[[-95.8,40.6],[-91.7,40.6],[-91.4,40.4],[-91.5,40.2],[-91.4,39.7],[-90.7,39.3],[-90.7,38.9],[-90.4,39.0],[-90.1,38.8],[-90.4,38.2],[-89.5,37.7],[-89.4,37.4],[-89.5,37.3],[-89.4,37.0],[-89.1,37.0],[-89.2,36.7],[-89.2,36.6],[-89.5,36.6],[-89.5,36.4],[-89.7,36.2],[-89.6,36.1],[-89.7,36.0],[-90.4,36.0],[-90.1,36.3],[-90.2,36.5],[-94.6,36.5],[-94.6,39.2],[-94.8,39.2],[-95.1,39.6],[-94.9,39.8],[-95.4,40.0]]],
  VA: [[[-76.0,37.3],[-75.8,37.8],[-75.7,37.8],[-75.8,37.9],[-75.2,38.0],[-75.6,37.7],[-75.8,37.2],[-76.0,37.1]],[[-83.6,36.6],[-83.1,36.7],[-82.7,37.1],[-82.0,37.5],[-81.9,37.3],[-81.7,37.2],[-81.4,37.3],[-81.2,37.2],[-80.8,37.3],[-80.9,37.4],[-80.5,37.4],[-80.2,37.6],[-80.3,37.7],[-79.8,38.3],[-79.6,38.6],[-79.3,38.4],[-79.0,38.8],[-78.9,38.8],[-78.4,39.2],[-78.3,39.5],[-77.8,39.1],[-77.7,39.3],[-77.6,39.3],[-77.5,39.2],[-77.5,39.1],[-77.0,38.9],[-77.3,38.4],[-77.0,38.4],[-77.0,38.2],[-76.6,38.1],[-76.2,37.9],[-76.3,37.7],[-76.2,37.4],[-76.4,37.4],[-76.3,37.0],[-76.0,36.9],[-75.9,36.6]]],
  TN: [[[-90.3,35.0],[-90.1,35.1],[-90.2,35.3],[-90.0,35.6],[-89.9,35.6],[-89.9,35.8],[-89.6,35.9],[-89.7,36.0],[-89.6,36.1],[-89.7,36.2],[-89.6,36.3],[-89.5,36.5],[-88.1,36.5],[-88.1,36.7],[-81.6,36.6],[-81.7,36.3],[-81.9,36.3],[-82.0,36.1],[-82.3,36.1],[-82.6,36.0],[-82.6,36.1],[-82.9,35.9],[-83.0,35.8],[-83.5,35.6],[-83.8,35.6],[-84.0,35.4],[-84.0,35.3],[-84.3,35.2],[-84.3,35.0]]],
  LA: [[[-94.0,32.7],[-94.0,33.0],[-91.1,32.9],[-91.2,32.8],[-90.9,32.3],[-91.1,32.2],[-91.1,32.0],[-91.3,31.8],[-91.5,31.3],[-91.6,31.2],[-91.6,31.0],[-91.6,31.0],[-89.7,31.0],[-89.8,30.6],[-89.5,30.2],[-89.9,30.0],[-89.6,29.9],[-89.5,30.0],[-89.2,30.1],[-89.3,29.8],[-89.6,29.6],[-89.5,29.4],[-89.0,29.2],[-89.1,29.1],[-89.4,28.9],[-89.4,29.1],[-89.5,29.2],[-89.8,29.3],[-90.2,29.1],[-90.9,29.1],[-91.3,29.2],[-91.3,29.4],[-91.7,29.7],[-91.9,29.7],[-91.7,29.6],[-91.8,29.5],[-93.2,29.8],[-93.8,29.7],[-93.9,29.8],[-93.7,30.1],[-93.7,30.5],[-93.5,30.9],[-93.5,31.2],[-94.0,32.0]]],
  NY: [[[-79.8,42.3],[-78.9,42.8],[-79.1,43.1],[-79.1,43.3],[-78.5,43.4],[-77.8,43.3],[-77.6,43.2],[-76.8,43.3],[-76.2,43.6],[-76.2,43.8],[-76.4,43.9],[-76.3,44.0],[-76.4,44.0],[-76.3,44.2],[-75.3,44.9],[-74.8,45.0],[-73.3,45.0],[-73.4,44.6],[-73.3,44.4],[-73.4,44.0],[-73.4,43.8],[-73.4,43.6],[-73.2,43.5],[-73.3,42.7],[-73.5,42.1],[-73.5,41.2],[-73.7,41.1],[-73.7,41.0],[-73.8,40.9],[-72.6,41.0],[-72.2,41.2],[-72.2,41.0],[-71.9,41.1],[-73.2,40.6],[-74.3,40.5],[-73.9,41.0],[-75.0,41.5],[-75.1,41.8],[-75.3,42.0],[-79.8,42.0]]],
  ID: [[[-117.2,44.4],[-116.5,45.6],[-116.9,45.9],[-117.1,46.4],[-117.0,49.0],[-116.0,49.0],[-116.0,48.0],[-115.7,47.7],[-115.6,47.5],[-115.7,47.4],[-115.3,47.3],[-114.8,46.7],[-114.3,46.6],[-114.5,46.2],[-114.4,45.9],[-114.6,45.8],[-114.5,45.6],[-114.3,45.5],[-114.0,45.7],[-113.8,45.6],[-113.7,45.3],[-113.5,45.1],[-113.5,44.9],[-113.1,44.8],[-112.9,44.4],[-112.7,44.5],[-112.4,44.4],[-112.3,44.6],[-111.6,44.6],[-111.4,44.8],[-111.0,44.5],[-111.0,42.0],[-117.0,42.0],[-117.0,43.8],[-116.9,44.2],[-117.2,44.3]]],
  FL: [[[-87.6,31.0],[-85.0,31.0],[-84.9,30.7],[-82.2,30.6],[-82.1,30.4],[-81.9,30.8],[-81.4,30.7],[-81.3,29.8],[-80.5,28.5],[-80.6,28.2],[-80.0,26.9],[-80.1,25.8],[-80.3,25.5],[-80.3,25.4],[-80.2,25.5],[-80.4,25.2],[-80.7,24.9],[-81.1,24.7],[-80.6,25.0],[-80.5,25.2],[-81.1,25.1],[-81.3,25.7],[-81.7,25.9],[-81.9,26.4],[-82.2,26.5],[-82.7,27.5],[-82.4,27.8],[-82.6,27.8],[-82.7,27.6],[-82.8,27.9],[-82.9,28.2],[-82.7,28.5],[-82.7,28.9],[-82.8,29.2],[-83.1,29.1],[-83.7,29.9],[-84.0,30.1],[-84.2,30.1],[-84.4,30.0],[-84.3,29.9],[-84.5,29.9],[-85.0,29.6],[-85.4,29.7],[-85.4,29.9],[-86.2,30.3],[-86.6,30.4],[-87.5,30.3],[-87.4,30.4],[-87.4,30.7],[-87.6,30.9]]],
  IL: [[[-91.5,40.2],[-91.4,40.6],[-91.1,40.7],[-91.0,41.0],[-91.0,41.1],[-91.1,41.3],[-91.0,41.4],[-90.5,41.5],[-90.2,41.8],[-90.2,42.1],[-90.6,42.5],[-87.8,42.5],[-87.8,42.3],[-87.5,41.7],[-87.5,39.3],[-87.6,39.2],[-87.5,38.8],[-88.0,38.2],[-88.0,37.8],[-88.2,37.7],[-88.1,37.5],[-88.5,37.4],[-88.5,37.1],[-88.9,37.2],[-89.2,37.1],[-89.1,37.0],[-89.4,37.0],[-89.5,37.3],[-89.4,37.4],[-89.5,37.7],[-90.4,38.2],[-90.1,38.8],[-90.4,39.0],[-90.7,38.9],[-90.7,39.3],[-91.4,39.7]]],
  MT: [[[-116.0,49.0],[-104.0,49.0],[-104.0,45.0],[-111.0,45.0],[-111.0,44.5],[-111.4,44.8],[-111.6,44.6],[-112.3,44.6],[-112.4,44.4],[-112.7,44.5],[-112.9,44.4],[-113.1,44.8],[-113.5,44.9],[-113.5,45.1],[-113.7,45.3],[-113.8,45.6],[-114.0,45.7],[-114.3,45.5],[-114.5,45.6],[-114.6,45.8],[-114.4,45.9],[-114.5,46.2],[-114.3,46.6],[-114.8,46.7],[-115.3,47.3],[-115.7,47.4],[-115.6,47.5],[-115.7,47.7],[-116.0,48.0]]],
  MN: [[[-97.2,49.0],[-95.2,49.0],[-95.2,49.4],[-95.0,49.4],[-94.8,49.3],[-94.7,48.8],[-93.8,48.6],[-93.8,48.5],[-93.0,48.6],[-92.6,48.5],[-92.4,48.2],[-92.3,48.4],[-92.1,48.4],[-91.5,48.1],[-90.8,48.2],[-90.7,48.1],[-89.5,48.0],[-90.7,47.6],[-92.1,46.8],[-92.0,46.7],[-92.3,46.7],[-92.3,46.1],[-92.9,45.7],[-92.9,45.6],[-92.6,45.4],[-92.8,45.3],[-92.8,44.8],[-91.4,44.0],[-91.2,43.8],[-91.2,43.5],[-96.5,43.5],[-96.5,45.3],[-96.9,45.6],[-96.6,45.8],[-96.6,46.1],[-96.8,46.6],[-96.9,47.6],[-97.1,48.2],[-97.1,48.7]]],
  MD: [[[-79.5,39.3],[-79.5,39.7],[-75.8,39.7],[-75.7,38.5],[-75.0,38.5],[-75.2,38.0],[-75.9,37.9],[-75.9,38.2],[-76.0,38.3],[-76.0,38.1],[-76.1,38.1],[-76.3,38.5],[-76.2,38.7],[-76.4,38.8],[-76.2,38.8],[-76.2,38.9],[-76.4,38.9],[-76.4,38.9],[-76.0,39.5],[-76.5,39.2],[-76.4,39.0],[-76.6,38.8],[-76.3,38.0],[-76.9,38.3],[-77.0,38.4],[-77.2,38.4],[-77.2,38.5],[-76.9,38.9],[-77.5,39.1],[-77.5,39.2],[-77.7,39.3],[-77.8,39.6],[-78.1,39.7],[-78.6,39.5],[-78.8,39.6],[-79.4,39.2]]],
  IA: [[[-96.6,42.8],[-96.4,43.1],[-96.6,43.5],[-91.2,43.5],[-91.1,43.3],[-91.2,43.1],[-91.1,42.8],[-90.7,42.6],[-90.1,42.0],[-90.4,41.6],[-91.0,41.4],[-91.1,41.3],[-91.0,41.1],[-91.0,41.0],[-91.1,40.7],[-91.4,40.6],[-91.4,40.4],[-91.7,40.6],[-95.8,40.6],[-95.9,40.7],[-95.8,40.9],[-95.9,41.5],[-96.1,41.5],[-96.1,42.0],[-96.3,42.2],[-96.4,42.5]]],
  WA: [[[-124.7,48.4],[-124.1,48.2],[-122.8,48.1],[-122.7,47.9],[-122.5,48.0],[-122.8,48.3],[-122.6,48.6],[-122.8,48.9],[-122.8,49.0],[-117.0,49.0],[-117.1,46.4],[-116.9,46.0],[-119.0,46.0],[-121.2,45.6],[-121.5,45.7],[-122.3,45.5],[-122.6,45.6],[-122.8,45.7],[-122.9,46.1],[-123.1,46.2],[-123.4,46.1],[-123.7,46.3],[-124.1,46.3],[-124.1,46.6],[-123.9,46.7],[-124.1,46.7],[-124.4,47.7],[-124.7,48.0]]],
  SD: [[[-104.1,45.0],[-104.0,45.9],[-96.6,45.9],[-96.9,45.6],[-96.5,45.3],[-96.5,43.5],[-96.6,43.5],[-96.4,43.1],[-96.6,42.7],[-96.4,42.5],[-97.2,42.9],[-97.9,42.9],[-98.0,42.8],[-98.5,43.0],[-104.1,43.0]]],
  OH: [[[-84.8,39.2],[-84.8,41.7],[-83.5,41.7],[-82.5,41.4],[-81.7,41.5],[-81.3,41.8],[-80.5,42.0],[-80.5,40.6],[-80.7,40.6],[-80.6,40.3],[-80.8,39.7],[-81.1,39.4],[-81.7,39.3],[-81.8,38.9],[-82.0,39.0],[-82.3,38.4],[-82.6,38.4],[-82.9,38.6],[-82.9,38.8],[-83.3,38.6],[-83.5,38.7],[-83.8,38.7],[-84.2,38.8],[-84.5,39.1],[-84.8,39.1]]],
  NE: [[[-104.1,41.1],[-104.1,43.0],[-98.5,43.0],[-98.0,42.8],[-97.9,42.9],[-97.3,42.9],[-96.4,42.5],[-96.3,42.2],[-96.1,41.8],[-96.1,41.5],[-95.9,41.5],[-95.8,40.9],[-95.9,40.7],[-95.7,40.3],[-95.3,40.0],[-102.1,40.0],[-102.1,41.0],[-104.1,41.0]]],
  IN: [[[-88.1,37.9],[-88.0,38.2],[-87.5,38.8],[-87.6,39.2],[-87.5,39.3],[-87.5,41.7],[-87.3,41.6],[-86.8,41.8],[-84.8,41.8],[-84.8,39.1],[-84.9,39.1],[-84.8,38.8],[-85.4,38.7],[-85.4,38.5],[-85.8,38.3],[-86.0,38.0],[-86.3,38.1],[-86.5,38.0],[-86.5,37.9],[-86.6,37.9],[-86.8,38.0],[-87.1,37.8],[-87.4,37.9],[-87.6,37.9],[-87.9,37.9],[-88.0,37.8]]],
  MA: [[[-73.5,42.1],[-73.3,42.7],[-71.3,42.7],[-70.8,42.9],[-70.8,42.7],[-70.6,42.6],[-71.0,42.4],[-71.0,42.3],[-70.7,42.2],[-70.7,42.0],[-70.4,41.8],[-70.0,41.8],[-70.1,42.0],[-70.2,42.1],[-70.0,42.1],[-69.9,41.6],[-70.0,41.5],[-70.0,41.7],[-70.3,41.6],[-70.9,41.4],[-70.7,41.6],[-71.1,41.5],[-71.4,42.0]]],
  NV: [[[-120.0,39.3],[-120.0,42.0],[-114.0,42.0],[-114.0,36.2],[-114.2,36.0],[-114.4,36.1],[-114.7,36.1],[-114.6,35.1],[-114.6,35.0],[-120.0,39.0]]],
  ND: [[[-104.0,49.0],[-97.2,49.0],[-97.1,48.7],[-97.1,48.2],[-96.9,47.6],[-96.8,46.6],[-96.6,46.3],[-96.6,45.9],[-104.0,45.9]]],
  AR: [[[-94.6,36.5],[-90.2,36.5],[-90.1,36.3],[-90.4,36.0],[-89.7,36.0],[-89.6,35.9],[-90.0,35.7],[-89.9,35.6],[-90.0,35.6],[-90.2,35.3],[-90.1,35.1],[-90.3,35.0],[-90.3,34.9],[-90.5,34.8],[-90.6,34.4],[-90.9,34.2],[-90.9,34.0],[-91.1,34.0],[-91.0,33.8],[-91.1,33.7],[-91.1,33.7],[-91.2,33.5],[-91.1,33.2],[-91.2,33.0],[-94.0,33.0],[-94.0,33.6],[-94.5,33.6],[-94.4,35.4]]],
  MS: [[[-91.6,31.3],[-91.5,31.3],[-91.3,31.8],[-91.0,32.1],[-91.1,32.2],[-90.9,32.3],[-91.2,32.8],[-91.1,32.9],[-91.2,33.1],[-91.1,33.2],[-91.2,33.5],[-91.1,33.7],[-91.1,33.7],[-91.0,33.8],[-91.1,34.0],[-90.9,34.0],[-90.9,34.2],[-90.6,34.4],[-90.5,34.8],[-90.3,34.9],[-90.3,35.0],[-88.2,35.0],[-88.1,34.9],[-88.5,31.9],[-88.4,30.3],[-89.0,30.4],[-89.5,30.2],[-89.8,30.6],[-89.7,31.0],[-91.6,31.0],[-91.6,31.0]]],
  CO: [[[-109.1,38.5],[-109.1,41.0],[-102.1,41.0],[-102.0,37.0],[-109.0,37.0]]],
  NC: [[[-84.3,35.2],[-84.0,35.3],[-84.0,35.4],[-83.8,35.6],[-83.5,35.6],[-83.0,35.8],[-82.9,35.9],[-82.6,36.1],[-82.6,36.0],[-82.3,36.1],[-82.0,36.1],[-81.9,36.3],[-81.7,36.3],[-81.7,36.6],[-75.9,36.6],[-75.5,35.6],[-75.5,35.2],[-76.1,35.0],[-76.5,34.6],[-76.9,34.7],[-77.5,34.5],[-77.8,34.2],[-78.0,33.9],[-78.5,33.9],[-79.7,34.8],[-80.8,34.8],[-80.8,34.9],[-80.9,35.1],[-81.0,35.0],[-81.0,35.1],[-82.4,35.2],[-83.1,35.0],[-84.3,35.0]]],
  UT: [[[-114.1,37.6],[-114.0,42.0],[-111.0,42.0],[-111.0,41.0],[-109.1,41.0],[-109.0,37.0],[-114.1,37.0]]],
  OK: [[[-103.0,36.7],[-103.0,37.0],[-94.6,37.0],[-94.4,35.4],[-94.5,33.6],[-95.2,34.0],[-95.4,33.9],[-95.6,33.9],[-96.2,33.8],[-96.4,33.7],[-96.7,33.9],[-96.7,33.8],[-97.0,33.9],[-97.1,33.7],[-97.2,33.9],[-97.4,33.8],[-97.7,34.0],[-98.0,33.9],[-98.1,34.2],[-98.5,34.1],[-99.2,34.2],[-99.4,34.4],[-99.7,34.4],[-100.0,34.6],[-100.0,36.5],[-103.0,36.5]]],
  WY: [[[-111.1,44.9],[-111.0,45.0],[-104.1,45.0],[-104.1,41.0],[-111.0,41.0]]],
  WV: [[[-82.6,38.2],[-82.6,38.4],[-82.3,38.4],[-82.2,38.6],[-82.2,38.8],[-82.0,39.0],[-81.8,38.9],[-81.7,39.3],[-81.5,39.4],[-81.2,39.4],[-80.9,39.7],[-80.6,40.3],[-80.6,40.6],[-80.5,40.6],[-80.5,39.7],[-79.5,39.7],[-79.5,39.2],[-79.1,39.5],[-79.0,39.4],[-78.8,39.6],[-78.5,39.5],[-78.1,39.7],[-77.8,39.6],[-77.7,39.3],[-77.8,39.1],[-78.3,39.5],[-78.4,39.2],[-78.9,38.8],[-79.0,38.8],[-79.3,38.4],[-79.6,38.6],[-79.8,38.3],[-80.3,37.7],[-80.3,37.5],[-81.2,37.2],[-81.4,37.3],[-81.6,37.2],[-81.8,37.3],[-81.9,37.5],[-82.3,37.7],[-82.5,37.9]]],
  SC: [[[-83.4,34.7],[-83.1,35.0],[-82.4,35.2],[-81.0,35.1],[-81.0,35.0],[-80.9,35.1],[-80.8,34.9],[-80.8,34.8],[-79.7,34.8],[-78.5,33.9],[-78.9,33.6],[-79.4,33.0],[-79.6,33.0],[-80.0,32.6],[-80.5,32.5],[-80.5,32.3],[-80.8,32.3],[-80.7,32.2],[-80.9,32.0],[-81.1,32.1],[-81.5,33.0],[-82.6,33.9],[-82.9,34.5]]],
  ME: [[[-71.1,45.3],[-70.8,45.2],[-70.8,45.4],[-70.6,45.4],[-70.7,45.5],[-70.3,45.9],[-70.3,46.2],[-70.1,46.4],[-70.0,46.7],[-69.2,47.5],[-69.0,47.4],[-69.0,47.2],[-68.9,47.2],[-68.3,47.4],[-67.8,47.1],[-67.8,45.7],[-67.5,45.6],[-67.5,45.3],[-67.3,45.1],[-67.2,45.2],[-66.9,44.8],[-67.4,44.6],[-67.6,44.4],[-67.7,44.5],[-68.0,44.3],[-68.2,44.4],[-68.2,44.2],[-68.6,44.0],[-68.9,44.0],[-68.9,44.2],[-69.0,44.2],[-69.1,44.0],[-70.2,43.7],[-70.7,43.1],[-71.0,43.4]]],
  AL: [[[-88.5,31.9],[-88.1,34.9],[-88.2,35.0],[-85.6,35.0],[-85.2,32.9],[-85.0,32.3],[-84.9,32.3],[-85.1,32.1],[-85.1,31.8],[-85.0,31.5],[-85.1,31.2],[-85.0,31.0],[-87.6,31.0],[-87.6,30.9],[-87.4,30.7],[-87.5,30.3],[-87.9,30.2],[-87.8,30.3],[-88.0,30.7],[-88.1,30.3],[-88.3,30.3],[-88.4,30.4]]],
  KS: [[[-102.1,40.0],[-95.3,40.0],[-95.1,39.9],[-95.0,39.9],[-94.9,39.7],[-95.1,39.6],[-94.8,39.2],[-94.6,39.2],[-94.6,37.0],[-102.0,37.0]]],
  RI: [[[-71.9,41.3],[-71.8,42.0],[-71.4,42.0],[-71.1,41.5]]],
  CT: [[[-73.7,41.1],[-73.5,41.2],[-73.5,42.0],[-71.8,42.0],[-71.9,41.3],[-72.9,41.3],[-73.7,41.0]]],
  MI: [[[-86.8,41.8],[-86.6,41.9],[-86.2,42.5],[-86.2,43.0],[-86.5,43.6],[-86.4,43.8],[-86.5,44.1],[-86.3,44.3],[-86.2,44.7],[-86.1,44.7],[-86.1,44.9],[-85.8,45.0],[-85.6,45.2],[-85.5,45.0],[-85.4,45.3],[-84.9,45.4],[-85.1,45.5],[-85.0,45.8],[-84.3,45.7],[-83.4,45.3],[-83.3,45.0],[-83.4,45.1],[-83.3,44.7],[-83.3,44.3],[-83.5,44.3],[-83.6,44.1],[-83.9,44.0],[-83.9,43.7],[-83.7,43.6],[-83.4,43.9],[-82.8,44.0],[-82.6,43.8],[-82.4,43.0],[-82.6,42.6],[-82.7,42.5],[-82.6,42.7],[-82.8,42.6],[-82.8,42.6],[-83.1,42.3],[-83.1,42.1],[-83.5,41.7]],[[-90.4,46.6],[-89.0,47.0],[-88.2,47.4],[-87.8,47.5],[-87.6,47.4],[-87.9,47.4],[-88.5,46.9],[-88.1,47.0],[-87.9,46.9],[-87.6,46.8],[-87.4,46.5],[-86.8,46.4],[-86.1,46.7],[-85.0,46.8],[-85.0,46.5],[-84.1,46.5],[-84.1,46.2],[-83.5,46.0],[-83.6,45.9],[-84.5,46.0],[-84.7,45.8],[-85.4,46.1],[-85.9,45.9],[-86.3,45.9],[-86.6,45.5],[-86.7,45.6],[-86.6,45.7],[-86.8,45.8],[-87.2,45.7],[-87.6,45.1],[-87.7,45.2],[-87.7,45.4],[-87.9,45.4],[-87.8,45.7],[-88.1,45.8],[-88.1,45.9],[-90.1,46.3],[-90.2,46.5]]],
  DE: [[[-75.8,39.7],[-75.7,39.8],[-75.4,39.8],[-75.6,39.5],[-75.3,38.9],[-75.1,38.8],[-75.0,38.5],[-75.7,38.5]]],
  NM: [[[-109.0,31.8],[-109.0,37.0],[-103.0,37.0],[-103.1,32.0],[-106.6,32.0],[-106.5,31.8],[-108.2,31.8],[-108.2,31.3],[-109.1,31.3]]],
  VT: [[[-73.4,44.1],[-73.3,44.4],[-73.4,44.6],[-73.3,45.0],[-71.5,45.0],[-71.6,44.7],[-71.6,44.5],[-72.0,44.3],[-72.1,43.9],[-72.4,43.6],[-72.4,43.0],[-72.6,42.9],[-72.5,42.7],[-73.3,42.7],[-73.2,43.5],[-73.4,43.6],[-73.4,43.8]]],
  NJ: [[[-75.6,39.6],[-74.7,40.2],[-75.2,40.6],[-75.1,40.9],[-75.1,41.0],[-74.8,41.3],[-74.7,41.4],[-73.9,41.0],[-74.3,40.5],[-74.0,40.4],[-74.1,39.8],[-74.8,39.0],[-75.0,38.9],[-74.9,39.2],[-75.1,39.2],[-75.5,39.5]]],
  PA: [[[-80.5,40.9],[-80.5,42.0],[-79.8,42.3],[-79.8,42.0],[-75.3,42.0],[-75.1,41.8],[-75.0,41.5],[-74.7,41.4],[-75.1,41.0],[-75.1,40.9],[-75.2,40.7],[-75.2,40.6],[-74.7,40.2],[-75.1,39.9],[-75.8,39.7],[-80.5,39.7]]],
  NH: [[[-72.6,42.9],[-72.4,43.0],[-72.4,43.6],[-72.0,44.1],[-72.0,44.3],[-71.6,44.5],[-71.6,44.7],[-71.4,45.2],[-71.1,45.3],[-71.0,43.4],[-70.7,43.1],[-70.8,42.9],[-71.3,42.7],[-72.5,42.7]]],
  AZ: [[[-114.8,32.6],[-114.5,32.8],[-114.5,33.0],[-114.7,33.0],[-114.7,33.3],[-114.7,33.4],[-114.5,33.6],[-114.5,33.9],[-114.1,34.3],[-114.6,34.9],[-114.6,35.1],[-114.7,36.1],[-114.4,36.1],[-114.2,36.0],[-114.0,36.2],[-114.1,37.0],[-109.0,37.0],[-109.1,31.3],[-111.1,31.3],[-114.8,32.5]]],
};

// Plot: reads only data, the outline and the constants above
const { width: W, height: H } = window.ANYPLOT_SIZE;
const TITLE_H = 80;
const LEGEND_H = 44; // the region legend above the map adds its own height
const SIZE_LEGEND_W = 230;
const MARGIN = { top: 16, right: 16, bottom: 24, left: 40 };
const CHART_W = W - SIZE_LEGEND_W;
const CHART_H = H - TITLE_H - LEGEND_H;
const DRAW_W = CHART_W - MARGIN.left - MARGIN.right;
const DRAW_H = CHART_H - MARGIN.top - MARGIN.bottom;

// Layout plane: equirectangular at the centroids' mean latitude, longitude scaled by
// cos(mean latitude), so one unit is one degree of latitude on both axes and areas compare
const cosMeanLat = Math.cos(((data.reduce((s, d) => s + d[LAT], 0) / data.length) * Math.PI) / 180);
const home = data.map((d) => ({ x: d[LON] * cosMeanLat, y: d[LAT] }));
const rings = Object.values(STATE_OUTLINES).flat();
const outline = rings.flat().map(([lon, lat]) => ({ x: lon * cosMeanLat, y: lat }));
const outlineArea = rings.reduce((sum, ring) => {
  const pts = ring.map(([lon, lat]) => ({ x: lon * cosMeanLat, y: lat }));
  return sum + Math.abs(pts.reduce((s, p, i) => s + p.x * pts[(i + 1) % pts.length].y - pts[(i + 1) % pts.length].x * p.y, 0)) / 2;
}, 0);

// Dorling circles: area proportional to the value, all of them together AREA_SHARE of the outline's area
const values = data.map((d) => d[POPULATION]);
const total = values.reduce((s, v) => s + v, 0);
const maxValue = Math.max(...values);
const radius = values.map((v) => Math.sqrt((AREA_SHARE * outlineArea * v) / (total * Math.PI)));
const gap = GAP_SHARE * Math.max(...radius);

// Separation pass, deterministic: each step pulls every circle back toward its centroid, with a
// strength that falls to zero, then pushes every overlapping pair apart along the line between their
// centers, the smaller circle moving more. Neighbors stay close and the last steps leave no overlap.
const pos = home.map((p) => ({ ...p }));
for (let step = 0; step < ITERATIONS; step += 1) {
  const pull = PULL * (1 - step / (ITERATIONS - 1));
  pos.forEach((p, i) => {
    p.x += (home[i].x - p.x) * pull;
    p.y += (home[i].y - p.y) * pull;
  });
  for (let i = 0; i < pos.length; i += 1) {
    for (let j = i + 1; j < pos.length; j += 1) {
      const dx = pos[j].x - pos[i].x;
      const dy = pos[j].y - pos[i].y;
      const dist = Math.hypot(dx, dy);
      const overlap = radius[i] + radius[j] + gap - dist;
      if (overlap > 0) {
        // two circles on the same spot split along a direction fixed by their indices
        const ux = dist > 0 ? dx / dist : Math.cos(i + j);
        const uy = dist > 0 ? dy / dist : Math.sin(i + j);
        const shareI = radius[j] ** 2 / (radius[i] ** 2 + radius[j] ** 2);
        pos[i].x -= ux * overlap * shareI;
        pos[i].y -= uy * overlap * shareI;
        pos[j].x += ux * overlap * (1 - shareI);
        pos[j].y += uy * overlap * (1 - shareI);
      }
    }
  }
}

// View: the padded extent of the outline and the circles, grown along one axis until it fills the
// drawing area; px per degree of latitude is px per degree of longitude divided by cos(mean latitude)
const extentX = [...outline.map((p) => p.x), ...pos.flatMap((p, i) => [p.x - radius[i], p.x + radius[i]])];
const extentY = [...outline.map((p) => p.y), ...pos.flatMap((p, i) => [p.y - radius[i], p.y + radius[i]])];
const [xMin, xMax, yMin, yMax] = [Math.min(...extentX), Math.max(...extentX), Math.min(...extentY), Math.max(...extentY)];
const spanX = Math.max(xMax - xMin, ((yMax - yMin) * DRAW_W) / DRAW_H) * (1 + 2 * PAD_SHARE);
const spanY = (spanX * DRAW_H) / DRAW_W;
const pxPerUnit = DRAW_W / spanX;
const maxRadius = Math.max(...radius) * pxPerUnit;

// Census regions in order of first appearance; each label ink is the one with the higher
// contrast against its region's color
const regions = [...new Set(data.map((d) => d[CENSUS_REGION]))];
const labelInk = regions.map((_, i) => {
  const [r, g, b] = [1, 3, 5]
    .map((k) => parseInt(t.palette[i].slice(k, k + 2), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  const lum = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return (lum + 0.05) / 0.06 >= 0.98 / (lum + 0.05) ? LABEL_DARK : LABEL_LIGHT;
});
// Each circle back in longitude and latitude, the coordinates of the axes
const placed = data.map((d, i) => ({
  state: d[STATE],
  text: d[ABBR],
  region: d[CENSUS_REGION],
  value: d[POPULATION],
  lon: pos[i].x / cosMeanLat,
  lat: pos[i].y,
  r: radius[i] * pxPerUnit,
}));
const series = regions.map((region, i) => ({
  type: "scatter" as const,
  id: `region-${i}`,
  label: region,
  color: t.palette[i],
  sizeAxisId: "value",
  data: placed.filter((c) => c.region === region).map((c) => ({ id: c.state, x: c.lon, y: c.lat, sizeValue: c.value })),
  valueFormatter: (v: { id: string; sizeValue: number }) => `${v.id} · ${POPULATION} ${v.sizeValue}`,
}));
const labels = placed
  .filter((c) => c.r >= LABEL_MIN_RADIUS)
  .map((c) => ({ ...c, ink: labelInk[regions.indexOf(c.region)] }));

// Size legend: three reference values, the largest rounded down to one significant digit
const magnitude = 10 ** Math.floor(Math.log10(maxValue));
const topRef = Math.floor(maxValue / magnitude) * magnitude;
const sizeRefs = [topRef / 10, topRef / 3, topRef].map((v) => Number(v.toPrecision(1)));
const sizeRefRadii = sizeRefs.map((v) => maxRadius * Math.sqrt(v / maxValue));

const TITLE = "cartogram-area-distortion · javascript · muix · anyplot.ai";
const subtitle = `Dorling cartogram of ${data.length} ${STATE.toLowerCase()}s · circle area proportional to ${POPULATION.toLowerCase()} in ${YEAR} · circles pushed apart from their centroids until none overlap · color by ${CENSUS_REGION.toLowerCase()}`;

function ReferenceOutline() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g fill={t.grid} stroke={t.inkSoft} strokeOpacity={0.75} strokeWidth={1.2} strokeLinejoin="round">
      {Object.entries(STATE_OUTLINES).map(([abbr, stateRings]) => (
        <path key={abbr} d={stateRings.map((ring) => `M${ring.map(([lon, lat]) => `${xScale(lon)},${yScale(lat)}`).join("L")}Z`).join("")} />
      ))}
    </g>
  );
}

function StateLabels() {
  const xScale = useXScale();
  const yScale = useYScale();
  return (
    <g pointerEvents="none">
      {labels.map((l) => (
        <text
          key={l.text}
          x={xScale(l.lon)}
          y={yScale(l.lat)}
          textAnchor="middle"
          dominantBaseline="central"
          fontSize={l.r >= 2 * LABEL_MIN_RADIUS ? 16 : 14}
          fontWeight={700}
          fill={l.ink}
        >
          {l.text}
        </text>
      ))}
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width: W, height: H, display: "flex", flexDirection: "column", background: t.pageBg }}>
      <div style={{ height: TITLE_H, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 6, paddingTop: 10 }}>
        <div style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: 15, color: t.inkSoft }}>{subtitle}</div>
      </div>
      <div style={{ display: "flex", flexDirection: "row" }}>
        <ChartsDataProvider
          width={CHART_W}
          height={CHART_H}
          margin={MARGIN}
          series={series}
          xAxis={[{ min: (xMin + xMax - spanX) / 2 / cosMeanLat, max: (xMin + xMax + spanX) / 2 / cosMeanLat, position: "none" }]}
          yAxis={[{ min: (yMin + yMax - spanY) / 2, max: (yMin + yMax + spanY) / 2, position: "none" }]}
          zAxis={[
            {
              id: "value",
              sizeMap: { type: "continuous", min: 0, max: maxValue, size: (share: number) => maxRadius * Math.sqrt(share) },
            },
          ]}
          skipAnimation
        >
          <ChartsWrapper legendPosition={{ vertical: "top", horizontal: "center" }} legendDirection="horizontal">
            <ChartsLegend sx={{ fontSize: 15, color: t.inkSoft }} />
            <ChartsSurface sx={{ "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 1.5 } }}>
              <ReferenceOutline />
              <ScatterPlot />
              <StateLabels />
            </ChartsSurface>
            <ChartsTooltip trigger="item" />
          </ChartsWrapper>
        </ChartsDataProvider>
        <div style={{ width: SIZE_LEGEND_W, display: "flex", flexDirection: "column", justifyContent: "center", paddingRight: 24, boxSizing: "border-box" }}>
          <div style={{ fontSize: 15, color: t.inkSoft, marginBottom: 14 }}>{POPULATION}</div>
          {sizeRefs.map((v, i) => (
            <div key={v} style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 12 }}>
              <svg width={2 * sizeRefRadii[sizeRefRadii.length - 1] + 2} height={2 * sizeRefRadii[i] + 2}>
                <circle
                  cx={sizeRefRadii[sizeRefRadii.length - 1] + 1}
                  cy={sizeRefRadii[i] + 1}
                  r={sizeRefRadii[i]}
                  fill={t.inkSoft}
                  stroke={t.pageBg}
                  strokeWidth={1.5}
                />
              </svg>
              <span style={{ fontSize: 15, color: t.inkSoft }}>{v}</span>
            </div>
          ))}
          <div style={{ fontSize: 14, color: t.inkSoft, marginTop: 6 }}>Shaded outline: true geography</div>
        </div>
      </div>
    </div>
  );
}
