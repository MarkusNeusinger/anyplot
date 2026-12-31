// anyplot.ai
// map-connection-lines: Connection Lines Map (Origin-Destination)
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-29

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ChartsXAxis } from "@mui/x-charts/ChartsXAxis";
import { ChartsYAxis } from "@mui/x-charts/ChartsYAxis";
import { ChartsGrid } from "@mui/x-charts/ChartsGrid";
import { ChartsReferenceLine } from "@mui/x-charts/ChartsReferenceLine";
import { ChartsTooltip } from "@mui/x-charts/ChartsTooltip";
import { LinePlot } from "@mui/x-charts/LineChart";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale, useDrawingArea } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const TITLE = "map-connection-lines · javascript · muix · anyplot.ai";
const LON_PAD_FRAC = 0.08;
const LAT_PAD_FRAC = 0.15;
const ARC_BOW_FACTOR = 0.16;
const NEIGHBOR_THRESHOLD_SHARE = 0.045;
const TICK_STEP = 30;

// Land outlines: Natural Earth 1:110m land (public domain, naturalearthdata.com),
// simplified to about 1,300 points. Rings are "lon,lat lon,lat …" separated by "|".
const LAND_SHAPES =
  "-59.6,-80 -60.2,-81 -66.3,-80.3 -59.6,-80|-159.2,-79.5 -163.7,-78.6 -161.2,-78.4 -159.2,-79.5|-45.2,-78 -43.9,-78.5 -43.3,-80 -54.2,-80.6 -48.7,-78 -45.2,-78|-68.5,-71 -68.8,-72.2 -71.1,-72.5 -75,-71.7 -72.1,-71.2 -71.7,-69.5 -70.3,-68.9 -68.5,-71|-58.6,-64.2 -62,-64.8 -62.1,-66.2 -65.7,-68 -61.8,-70.7 -60.8,-73.7 -70.6,-76.6 -77.2,-76.7 -73.7,-77.9 -77.9,-78.4 -78,-79.2 -58.2,-83.2 -49.8,-81.7 -42.8,-82.1 -28.5,-80.3 -29.7,-79.3 -35.6,-79.5 -35.3,-78.1 -17.5,-75.1 -15.7,-74.5 -16.5,-73.9 -15.4,-73.1 -10.3,-71.3 -7.4,-71.7 -6.9,-70.9 -0.2,-71.6 7.7,-69.9 10.8,-70.8 13.4,-70 27.1,-70.5 33.9,-68.5 38.6,-69.8 54.5,-65.8 61.4,-68 68.9,-67.9 69.7,-69.2 67.8,-70.3 69.1,-70.7 67.9,-71.9 69.9,-72.3 73.9,-69.9 77.6,-69.5 82.8,-67.2 86.8,-67.2 88,-66.2 89.7,-67.2 95.8,-67.4 99.7,-67.2 102.8,-65.6 106.2,-66.9 113.6,-65.9 119.8,-67.3 134.8,-66.2 135.1,-65.3 137.5,-67 145.5,-66.9 148.8,-68.4 154.3,-68.6 161.6,-70.6 171.2,-71.7 169.3,-73.7 166.1,-74.4 163.6,-76.2 164.7,-78.2 167,-78.8 161.8,-79.2 159.8,-80.9 169.4,-83.8 180,-84.7 180,-90 -180,-90 -180,-84.7 -179.1,-84.1 -170,-83.9 -158.1,-85.4 -143.1,-85 -153.6,-83.7 -152.9,-82 -156.8,-81.1 -150.6,-81.3 -146.4,-80.3 -155.3,-79.1 -158.1,-78 -158.4,-76.9 -151.3,-77.4 -146.1,-76.5 -146.2,-75.4 -144.9,-75.2 -113.9,-73.7 -112.3,-74.7 -100.6,-75.3 -100.1,-74.9 -102.5,-74.1 -103.7,-72.6 -96.3,-73.6 -90.1,-73.3 -89.2,-72.6 -74.9,-73.9 -67.4,-72.5 -68.5,-69.7 -67.7,-67.3 -63,-64.6 -57.8,-63.3 -57.2,-63.5 -58.6,-64.2|-67.8,-53.9 -65,-54.7 -69.2,-55.5 -74.7,-52.8 -71.1,-54.1 -69.3,-52.5 -67.8,-53.9|-58.5,-51.1 -58,-51.9 -61.2,-51.9 -58.5,-51.1|145.4,-40.8 148.3,-40.9 147.9,-43.2 146,-43.5 144.7,-41.2 145.4,-40.8|173,-40.9 174.2,-41.3 173.1,-43.9 171.5,-44.2 169.3,-46.6 166.7,-46.2 167,-45.1 173,-40.9|174.6,-36.2 176.8,-37.9 178.5,-37.7 175.2,-41.7 174.9,-39.9 173.8,-39.5 174.7,-37.4 172.6,-34.5 174.6,-36.2|50.1,-13.6 50.4,-15.7 49.7,-15.7 47.1,-24.9 45.4,-25.6 44,-25 43.3,-22.1 44.4,-20.1 44.4,-16.2 47.7,-14.6 49.2,-12 50.1,-13.6|143.6,-13.8 145.4,-15 146.4,-19 148.8,-20.4 153.1,-26.1 152.9,-31.6 150,-37.4 146.3,-39 145,-37.9 143.6,-38.8 140.6,-38 139.6,-36.1 138.1,-35.6 138.2,-34.4 136.8,-35.3 137.8,-32.9 136,-34.9 134.3,-32.6 131.3,-31.5 126.1,-32.2 123.7,-33.9 119.9,-34 118,-35.1 115,-34.2 115.7,-31.6 113.3,-26.1 114.2,-26.3 113.4,-24.4 114.1,-21.8 114.2,-22.5 116.7,-20.7 120.9,-19.7 125.7,-14.2 127.1,-13.8 129.6,-15 130.6,-12.5 132.6,-12.1 132.4,-11.1 136.5,-11.9 135.5,-15 140.2,-17.7 141.7,-15 142.1,-11 143.6,-13.8|124.4,-10.1 123.5,-10.2 124,-9.3 127.3,-8.4 124.4,-10.1|108.6,-6.8 110.8,-6.5 115.7,-8.4 108.3,-7.8 105.4,-6.9 106.1,-5.9 108.6,-6.8|152,-5.5 150.2,-6.3 148.3,-5.7 150.8,-5.5 151.5,-4.2 152.3,-4.3 152,-5.5|134.1,-1.2 135.5,-3.4 138.3,-1.7 144.6,-3.9 147.6,-6.1 147.2,-7.4 150.7,-10.6 147.9,-10.1 144.7,-7.6 142.6,-9.3 137.6,-8.4 138.7,-7.3 137.9,-5.4 133.7,-3.5 133,-4.1 132,-2.8 133.7,-2.2 130.5,-0.9 132.4,-0.4 134.1,-1.2|125.2,1.4 123.7,0.2 120.2,0.2 120.9,-1.4 123.3,-0.6 121.5,-1.9 123.2,-5.3 122.2,-5.3 122.7,-4.5 121.5,-4.6 121,-2.6 120.4,-5.5 119.4,-5.4 118.8,-2.8 120,0.6 125.2,1.4|128.7,1.1 128.1,-0.9 127.6,1.8 128.7,1.1|105.8,-5.9 102.6,-4.2 95.3,5.5 97.5,5.2 103.8,0.1 103.4,-0.7 106.1,-3.1 105.8,-5.9|117.9,1.8 119,0.9 117.8,0.8 116.1,-4 110.2,-2.9 109.1,-0.5 109.7,2 111.2,1.9 113,3.1 116.7,6.9 119.2,5.4 117.3,3.2 117.9,1.8|126.4,8.4 125.4,5.6 123.6,7.8 121.9,7.2 123.5,8.7 125.5,9 125.4,9.8 126.4,8.4|81.2,6.2 79.9,6.8 80.1,9.8 81.8,7.5 81.2,6.2|124,10.3 123,9 122.4,9.7 122.9,10.9 123.3,10.3 124.1,11.2 124,10.3|125.5,12.2 125.8,11 125,11.3 124.8,10.1 124.3,12.6 125.5,12.2|121.3,18.5 122.2,18.5 122.5,17.1 121.7,14.3 124,13.8 124.1,12.5 120.6,13.9 121,14.5 120.1,15 119.9,16.4 121.3,18.5|-72.6,19.9 -68.3,18.6 -71.4,17.6 -73.9,18 -74.4,18.7 -72.3,18.7 -73.4,19.6 -72.6,19.9|110.3,18.7 108.7,18.5 108.6,19.4 110.8,20.1 110.3,18.7|-79.7,22.8 -74.2,20.3 -77.8,19.9 -77.1,20.4 -78.7,21.6 -81.8,22.6 -85,21.9 -82.3,23.2 -79.7,22.8|121.2,22.8 120.7,22 120.1,23.6 121.5,25.3 121.2,22.8|134.6,34.1 134.2,33.2 132.4,33 132.9,34.1 134.6,34.1|15.5,38.2 15.1,36.6 12.4,37.6 15.5,38.2|9.2,41.2 9.7,39.2 8.8,38.9 8.2,41 9.2,41.2|141,37.1 140.3,35.1 135.8,33.5 135.1,34.6 131,33.9 132,33.1 131.3,31.5 130.2,31.4 129.4,33.3 132.6,35.4 135.7,35.5 136.7,37.3 137.4,36.8 139.4,38.2 140.3,41.2 141.4,41.4 141.9,40 141,37.1|143.9,44.2 145.3,44.4 145.5,43.3 140,41.6 142,45.6 143.9,44.2|-123.5,48.5 -125.7,48.8 -128.4,50.8 -125.8,50.3 -123.5,48.5|-56.1,50.7 -56.8,49.8 -53.5,49.2 -53.1,46.7 -54.2,46.8 -54.2,47.8 -55.4,46.9 -59.3,47.6 -57.4,50.7 -55.9,51.6 -56.1,50.7|-132.7,54 -131.7,54.1 -132,53 -131.2,52.2 -133.1,53.4 -132.7,54|143.6,50.7 144.7,49 143.2,49.3 142.6,47.9 143.5,46.1 142.7,46.7 142.1,46 141.7,53.3 142.7,54.4 143.6,50.7|-6.8,52.3 -10,51.8 -9.2,52.9 -9.7,53.9 -6.7,55.2 -5.7,54.6 -6.8,52.3|-153,57.1 -154.7,57.5 -152.6,57.9 -153,57.1|-3,58.6 -4.1,57.6 -2,57.7 -3.1,56 1.7,52.7 1.4,51.3 -5.2,50 -3.4,51.4 -5.3,52 -4.2,52.3 -4.6,53.5 -2.9,54 -4.8,54.8 -5,55.8 -5.6,55.3 -6.1,56.8 -5,58.6 -3,58.6|-85.2,65.7 -80.1,63.7 -87.2,63.5 -85.2,65.7|-14.5,66.5 -13.6,65.1 -18.7,63.5 -22.8,64 -21.8,64.4 -24,64.9 -22.2,65.4 -24.3,65.6 -22.1,66.4 -20.6,65.7 -14.5,66.5|-75.9,67.1 -77.2,67.6 -75.9,68.3 -75.1,67.6 -75.9,67.1|-175,66.6 -171.9,66.9 -169.9,66 -172.5,65.4 -173,64.3 -178.7,66.1 -179.9,65.9 -180,65 -180,69 -175,66.6|-95.6,69.1 -99.8,69.4 -98.2,70.1 -95.6,69.1|-90.5,69.5 -90.6,68.5 -89.2,69.3 -87.4,67.2 -85.5,69.9 -82.6,69.7 -81.3,69.2 -82,68.1 -81.3,67.6 -83.3,66.4 -85.8,66.6 -87.3,64.8 -93.2,62 -94.7,58.9 -93.2,58.8 -92.3,57.1 -82.3,55.1 -82.1,53.3 -79.9,51.2 -78.6,52.6 -79.8,54.7 -76.5,56.5 -78.5,58.8 -77.3,59.9 -78.1,62.3 -73.8,62.4 -69.6,61.1 -69.3,59 -67.6,58.2 -64.6,60.3 -61.4,57 -61.8,56.3 -57.3,54.6 -55.7,52.1 -60,50.2 -66.4,50.2 -71.1,46.8 -65.1,49.2 -64.2,48.7 -65.1,48.1 -64.5,46.2 -61.5,45.9 -60.5,47 -59.8,45.9 -65.4,43.5 -66.2,44.5 -64.4,45.3 -67.1,45.1 -70.7,43 -70,41.6 -73.7,40.9 -71.9,40.9 -74,40.8 -74.9,38.9 -75.5,39.5 -75.1,38.4 -75.9,37.2 -76.3,39.2 -76.3,38.1 -77,38.2 -75.7,35.6 -81.3,31.4 -80.4,25.2 -81.7,25.9 -84.1,30.1 -89.2,30.3 -89.2,29.3 -90.2,29.1 -93.8,29.7 -96.6,28.3 -97.9,22.4 -96.3,19.3 -94.4,18.1 -92,18.7 -90.8,19.3 -90.3,21 -87.1,21.5 -88.9,15.9 -83.4,15.3 -83.8,11.1 -81.4,8.8 -79.6,9.6 -76.8,8.6 -74.9,11.1 -71.8,12.4 -71.1,12.1 -71.9,11.4 -71.7,9.1 -71.4,11 -69.9,12.2 -68.2,10.6 -61.9,10.7 -62.4,9.9 -57.1,6 -54,5.8 -51.3,4.2 -50,1.7 -50.4,-0.1 -48.6,-0.2 -48.6,-1.2 -47.8,-0.6 -44.9,-1.6 -44.6,-2.7 -40,-2.9 -35.6,-5.1 -34.7,-7.3 -35.1,-9 -38.7,-13.1 -39.3,-17.9 -40.9,-21.9 -47.6,-24.9 -48.9,-28.7 -53.8,-34.4 -56.2,-34.9 -58.4,-33.9 -56.8,-36.9 -59.2,-38.7 -62.3,-38.8 -62.7,-41 -65.1,-41.1 -65,-42.1 -63.5,-42.6 -65.2,-43.5 -65.6,-45 -67.3,-45.6 -67.6,-46.3 -65.6,-47.2 -66,-48.1 -69.1,-50.7 -68.2,-52.3 -70.8,-52.9 -71,-53.8 -74.9,-52.3 -75.6,-48.7 -74.1,-46.9 -75.6,-46.6 -74.4,-44.1 -73.2,-44.5 -72.7,-42.4 -74.3,-43.2 -73.2,-39.3 -73.6,-37.2 -71.4,-32.4 -70.2,-19.8 -71.5,-17.4 -76,-14.6 -79.8,-7.2 -81.2,-6.1 -81.4,-4.7 -79.8,-2.7 -81,-2.2 -80.9,-1.1 -77.1,3.8 -78.2,8.3 -79.6,8.9 -80.9,7.2 -85.7,9.9 -87.5,13.3 -91.2,13.9 -94.7,16.2 -96.6,15.7 -103.5,18.3 -105.5,19.9 -106,22.8 -113.9,31.6 -114.8,31.8 -114.7,30.2 -109.4,23.4 -110,22.8 -112.2,24.7 -112.3,26 -115.1,27.7 -114.2,28.6 -117.3,33 -120.6,34.6 -124.4,40.3 -123.9,45.5 -124.7,48.2 -122.6,47.1 -122.8,49 -127.4,50.8 -127.9,52.3 -134.1,58.1 -147.1,60.9 -151.7,59.2 -150.6,61.3 -158.4,56 -164.8,54.4 -157.7,57.6 -157,58.9 -162,58.7 -161.9,59.6 -163.8,59.8 -166.1,61.5 -164.6,63.1 -160.8,63.8 -161.5,64.4 -160.8,64.8 -165,64.4 -168.1,65.7 -164.5,66.6 -161.7,66.1 -166.8,68.4 -156.6,71.4 -136.5,68.9 -128.1,70.5 -125.8,69.5 -121.5,69.8 -115.2,68.9 -113.9,68.4 -115.3,67.9 -108.9,67.4 -107.8,67.9 -108.8,68.3 -108.2,68.7 -106.2,68.8 -101.5,67.6 -97.7,68.6 -96.1,68.2 -96.1,67.3 -94.2,69.1 -96.5,70.1 -95.2,71.9 -92.9,71.3 -91.5,70.2 -92.4,69.7 -90.5,69.5|-114.2,73.1 -109.9,73 -108.2,71.7 -108.4,73.1 -106.5,73.1 -104.5,71 -101.1,69.6 -102.7,69.5 -102.4,68.8 -116.1,69.2 -117.3,70 -112.4,70.4 -117.9,70.5 -116.1,71.3 -119.4,71.6 -117.9,72.7 -114.2,73.1|-86.6,73.2 -85.8,72.5 -82.3,73.8 -80.7,72.1 -77.8,72.7 -74.1,71.3 -72.2,71.6 -67.9,70.1 -67,69.2 -68.8,68.7 -61.9,66.9 -63.9,65 -68,66.3 -64.7,63.4 -65,62.7 -68.8,63.7 -66.2,61.9 -74.8,64.7 -77.7,64.2 -78.6,64.6 -77.9,65.3 -74,65.5 -72.9,67.7 -79,70.2 -88.7,70.4 -89.5,70.8 -88.5,71.2 -89.9,71.2 -90.2,72.2 -88.4,73.5 -85.8,73.8 -86.6,73.2|-100.4,73.8 -97.4,73.8 -98.1,73 -96.5,72.6 -96.7,71.7 -99.3,71.4 -102.5,72.5 -100.4,72.7 -101.5,73.4 -100.4,73.8|-93.2,72.8 -95.4,72.1 -96,73.4 -90.5,73.9 -93.2,72.8|-120.5,71.4 -123.1,70.9 -125.9,71.9 -123.9,73.7 -124.9,74.3 -117.6,74.2 -115.5,73.5 -120.5,71.4|-93.6,75 -96.8,74.9 -94.9,75.6 -93.6,75|145.1,75.6 144.3,74.8 139,74.6 137,75.3 138.8,76.1 145.1,75.6|-98.5,76.7 -97.7,76.3 -98.2,75 -102.5,75.6 -102.6,76.3 -98.5,76.7|-108.2,76.2 -105.9,76 -106.3,75 -113.7,74.4 -111.8,75.2 -117.7,75.2 -115.4,76.5 -109.1,75.5 -110.5,76.4 -108.2,76.2|57.5,70.7 51.6,71.5 55.6,75.1 68.9,76.5 58.5,74.3 55.4,72.4 57.5,70.7|-94.7,77.1 -89.2,75.6 -81.1,75.7 -79.8,74.9 -92.4,74.8 -93.9,76.3 -97.1,76.8 -94.7,77.1|-116.2,77.6 -117.1,76.5 -122.9,76.1 -116.2,77.6|107,77 114.1,75.8 109.4,74.2 123.2,73 123.3,73.7 127,73.6 131.3,70.8 132.3,71.8 139.9,71.5 139.1,72.4 140.5,72.8 149.5,72.2 153,70.8 159,70.9 160.9,69.4 167.8,69.6 169.6,68.7 170.8,69 170.5,70.1 178.6,69.4 180,69 180,65 177.4,64.6 179.5,62.6 173.7,61.7 170.3,59.9 168.9,60.6 163.5,59.9 162,58.2 163.2,57.6 162.1,54.9 160.4,54.3 156.8,51 155.4,55.4 155.9,56.8 163.7,61.1 164.5,62.6 160.1,60.5 159.3,61.8 156.7,61.4 154.2,59.8 155,59.1 142.2,59 135.1,54.7 138.2,53.8 139.9,54.2 141.4,52.2 140.1,48.4 138.2,46.3 134.9,43.4 132.3,43.3 127.5,39.8 129.5,36.8 129.1,35.1 126.5,34.4 126.1,36.7 126.9,36.9 124.7,38.1 125.3,39.6 121.1,38.9 122.2,40.4 121.6,40.9 118,39.2 117.5,38.7 118.9,37.4 122.4,37.5 119.2,34.9 121.9,31.7 121.7,28.2 118.7,24.5 115.9,22.8 110.8,21.4 110.4,20.3 108.5,21.7 105.9,19.8 109.3,13.4 109.2,11.7 105.2,8.6 105.1,9.9 100.1,13.4 99.2,9.2 103,5.5 104.2,1.3 101.4,2.8 100.1,6.5 98.3,7.8 98.8,11.4 97.2,16.9 95.4,15.7 94.2,16 94.3,18.2 91.4,22.8 87,21.5 86.5,20.2 80.3,15.9 79.9,10.4 77.5,8 73.5,16 72.6,21.4 70.5,20.9 66.4,25.4 57.4,25.7 56.5,27.1 54.7,26.5 51.5,27.9 50.1,30.1 48,30 50.8,24.8 51.6,25.8 51.8,24 54,24.1 56.4,26.4 56.8,24.2 59.8,22.3 57.7,18.9 55.3,17.2 48.7,14 43.5,12.6 42.6,16.8 39.1,21.3 38.5,23.7 34.6,28.1 34.9,29.5 33.9,27.6 32.4,29.9 35.5,23.1 36.9,22 37.5,18.6 43.3,12.4 42.7,11.7 44.6,10.4 51.1,12 51,10.6 47.7,4.2 40.3,-2.6 39.2,-4.7 38.8,-6.5 40.5,-10.8 40.8,-14.7 39.5,-16.7 34.8,-19.8 35.6,-23.7 32.6,-25.7 32.2,-28.8 28.2,-32.8 25.8,-33.9 19.6,-34.8 18.4,-34.1 18.2,-31.7 15.2,-27.1 14.3,-22.1 11.8,-18.1 13.7,-10.7 11.9,-5 8.8,-1.1 9.4,3.7 8.5,4.8 5.9,4.3 4.3,6.3 -2,4.7 -9,4.8 -12.4,7.3 -16.6,12.2 -17.6,14.7 -16.1,18.1 -17,21.9 -14.4,26.3 -9.6,29.9 -9.3,32.6 -5.9,35.8 -2.2,35.2 1.5,36.6 9.5,37.4 11.1,36.9 10.3,33.8 19.1,30.3 20.1,32.2 21.5,32.8 28.9,30.9 31,31.6 33.8,31 36,34.6 36.2,36.7 27.6,36.7 26.2,39.5 29.2,41.2 33.5,42 38.3,40.9 41.7,42 36.7,45.2 39.1,47.3 35,46.3 36.3,45.1 33.9,44.4 32.5,45.3 33.3,46.1 30.7,46.6 27.7,42.6 28.8,41.1 22.6,40.3 24,37.7 23.1,37.9 23.2,36.4 22.5,36.4 19.4,40.3 19.5,41.7 13.1,45.7 12.3,45.4 12.6,44.1 18.5,40.2 16.9,40.4 17.1,38.9 16.1,38 15.4,40 8.9,44.4 6.5,43.1 3.1,43.1 3,41.9 0.8,41 0.1,38.7 -2.1,36.7 -5.4,35.9 -6.5,36.9 -8.9,36.9 -9.4,43 -1.4,44 -1.2,46 -4.6,48.7 -1.6,48.6 -1.9,49.8 1.3,50.1 4.7,53.1 8.1,53.5 8.8,54 8.5,57.1 10.6,57.7 10.9,56.5 9.7,55.5 10.9,54 19.7,54.4 21.3,55.2 21.6,57.4 24.1,57 24.4,58.4 23.3,59.2 29.1,60 22.9,59.8 21.3,60.7 21.5,63.2 25.4,65.1 22.2,65.7 21.4,64.4 17.8,62.7 17.1,61.3 18.8,60.1 16.8,58.7 15.9,56.1 12.9,55.4 10.4,59.5 8.4,58.3 5.7,58.6 5,62 10.5,64.5 14.8,67.8 24.5,71 28.2,71.2 31.3,70.5 30,70.2 31.1,69.6 40.3,67.9 41.1,66.8 40,66.3 33.2,66.6 34.8,65.9 34.9,64.4 37,63.8 36.5,64.8 37.2,65.1 39.6,64.5 40.4,64.8 39.8,65.5 42.1,66.5 43.9,66.1 44.5,66.8 43.5,68.6 46.3,68.3 46.8,67.7 45.6,67 46.3,66.7 53.7,68.9 54.5,68.8 53.5,68.2 58.8,68.9 59.9,68.3 61.1,68.9 60,69.5 60.6,69.9 68.5,68.1 69.2,68.6 66.9,69.5 66.7,71 69.2,72.8 72.6,72.8 71.8,71.4 72.8,70.4 72.6,69 73.7,68.4 71.3,66.3 72.4,66.2 75.1,67.8 74.9,69 73.6,69.6 74.4,70.6 73.1,71.4 74.9,72.1 74.7,72.8 75.7,72.3 75.3,71.3 76.4,71.2 75.9,71.9 77.6,72.3 81.5,71.8 80.5,73.6 86.8,73.9 86,74.5 87.2,75.1 100.8,76.4 104.4,77.7 107,77|24.7,77.9 20.7,77.7 22.9,78.5 24.7,77.9|-95.8,78.1 -98.1,78.1 -98.6,78.9 -95.8,78.1|-100.1,78.3 -105.2,78.4 -104.2,78.7 -105.5,79.3 -100.1,78.3|105.1,78.3 99.4,77.9 102.1,79.3 105.1,78.3|18.3,79.7 21.5,79 15.9,76.8 10.4,79.7 18.3,79.7|25.4,80.4 27.4,80.1 23,79.4 17.4,80.3 25.4,80.4|99.9,78.9 95,79 91.2,80.3 95.9,81.3 100.2,79.8 99.9,78.9|-87,79.7 -85.8,79.3 -90.8,78.2 -96.7,80.2 -92.4,81.3 -87,79.7|-68.5,83.1 -61.9,82.4 -67.7,81.5 -65.5,81.5 -71.2,79.8 -76.9,79.3 -75.4,78.5 -79.8,77.2 -77.9,76.8 -80.6,76.2 -89.5,76.5 -87.8,77.2 -88.3,77.9 -85,77.5 -88,78.4 -85.1,79.3 -86.9,80.3 -81.8,80.5 -87.6,80.5 -91.6,81.9 -68.5,83.1|-27.1,83.5 -20.8,82.7 -31.4,82 -12.2,81.3 -20,80.2 -17.7,80.1 -19.7,78.8 -19.7,77.6 -18.5,77 -21.7,76.6 -19.8,76.1 -19.6,75.2 -20.7,75.2 -19.4,74.3 -23.6,73.3 -22.3,72.2 -24.8,72.3 -21.8,70.7 -25.5,71.4 -25.2,70.8 -26.4,70.2 -22.3,70.1 -39.8,65.5 -42.8,62.7 -43.4,60.1 -48.3,60.9 -51.6,63.6 -54,67.2 -50.9,69.9 -54.7,69.6 -54.4,70.8 -51.4,70.6 -55.8,71.7 -54.7,72.6 -58.6,75.5 -68.5,76.1 -71.4,77 -66.8,77.4 -73.3,78 -65.7,79.4 -68,80.1 -62.7,81.8 -50.4,82.4 -44.5,81.7 -46.8,82.6 -43.4,83.2 -27.1,83.5";
const CONTINENTS: Array<Array<[number, number]>> = LAND_SHAPES.split("|").map((ring) =>
  ring.split(" ").map((pt) => pt.split(",").map(Number) as [number, number]),
);

// Columns: set these to your data's column names
const ORIGIN_CODE = "Origin airport"; // role: label
const ORIGIN_LAT = "Origin latitude (°)"; // role: origin_lat
const ORIGIN_LON = "Origin longitude (°)"; // role: origin_lon
const DEST_CODE = "Destination airport"; // role: dest_label
const DEST_LAT = "Destination latitude (°)"; // role: dest_lat
const DEST_LON = "Destination longitude (°)"; // role: dest_lon
const PASSENGERS = "Annual passengers (thousands)"; // role: value

// Data: replace this block with your own records
const data: Array<Record<string, string | number>> = [
  { [ORIGIN_CODE]: "JFK", [ORIGIN_LAT]: 40.64, [ORIGIN_LON]: -73.78, [DEST_CODE]: "LHR", [DEST_LAT]: 51.47, [DEST_LON]: -0.45, [PASSENGERS]: 820 },
  { [ORIGIN_CODE]: "JFK", [ORIGIN_LAT]: 40.64, [ORIGIN_LON]: -73.78, [DEST_CODE]: "CDG", [DEST_LAT]: 49.01, [DEST_LON]: 2.55, [PASSENGERS]: 610 },
  { [ORIGIN_CODE]: "LAX", [ORIGIN_LAT]: 33.94, [ORIGIN_LON]: -118.41, [DEST_CODE]: "NRT", [DEST_LAT]: 35.76, [DEST_LON]: 140.39, [PASSENGERS]: 540 },
  { [ORIGIN_CODE]: "LAX", [ORIGIN_LAT]: 33.94, [ORIGIN_LON]: -118.41, [DEST_CODE]: "SYD", [DEST_LAT]: -33.95, [DEST_LON]: 151.18, [PASSENGERS]: 310 },
  { [ORIGIN_CODE]: "SFO", [ORIGIN_LAT]: 37.62, [ORIGIN_LON]: -122.38, [DEST_CODE]: "HKG", [DEST_LAT]: 22.31, [DEST_LON]: 113.91, [PASSENGERS]: 460 },
  { [ORIGIN_CODE]: "ORD", [ORIGIN_LAT]: 41.98, [ORIGIN_LON]: -87.9, [DEST_CODE]: "FRA", [DEST_LAT]: 50.03, [DEST_LON]: 8.57, [PASSENGERS]: 390 },
  { [ORIGIN_CODE]: "DXB", [ORIGIN_LAT]: 25.25, [ORIGIN_LON]: 55.36, [DEST_CODE]: "LHR", [DEST_LAT]: 51.47, [DEST_LON]: -0.45, [PASSENGERS]: 705 },
  { [ORIGIN_CODE]: "DXB", [ORIGIN_LAT]: 25.25, [ORIGIN_LON]: 55.36, [DEST_CODE]: "JFK", [DEST_LAT]: 40.64, [DEST_LON]: -73.78, [PASSENGERS]: 480 },
  { [ORIGIN_CODE]: "SIN", [ORIGIN_LAT]: 1.35, [ORIGIN_LON]: 103.99, [DEST_CODE]: "SYD", [DEST_LAT]: -33.95, [DEST_LON]: 151.18, [PASSENGERS]: 520 },
  { [ORIGIN_CODE]: "SIN", [ORIGIN_LAT]: 1.35, [ORIGIN_LON]: 103.99, [DEST_CODE]: "NRT", [DEST_LAT]: 35.76, [DEST_LON]: 140.39, [PASSENGERS]: 445 },
  { [ORIGIN_CODE]: "GRU", [ORIGIN_LAT]: -23.43, [ORIGIN_LON]: -46.47, [DEST_CODE]: "JFK", [DEST_LAT]: 40.64, [DEST_LON]: -73.78, [PASSENGERS]: 385 },
  { [ORIGIN_CODE]: "GRU", [ORIGIN_LAT]: -23.43, [ORIGIN_LON]: -46.47, [DEST_CODE]: "CDG", [DEST_LAT]: 49.01, [DEST_LON]: 2.55, [PASSENGERS]: 260 },
  { [ORIGIN_CODE]: "JNB", [ORIGIN_LAT]: -26.13, [ORIGIN_LON]: 28.24, [DEST_CODE]: "DXB", [DEST_LAT]: 25.25, [DEST_LON]: 55.36, [PASSENGERS]: 300 },
  { [ORIGIN_CODE]: "DEL", [ORIGIN_LAT]: 28.56, [ORIGIN_LON]: 77.1, [DEST_CODE]: "LHR", [DEST_LAT]: 51.47, [DEST_LON]: -0.45, [PASSENGERS]: 560 },
  { [ORIGIN_CODE]: "PEK", [ORIGIN_LAT]: 40.08, [ORIGIN_LON]: 116.58, [DEST_CODE]: "LAX", [DEST_LAT]: 33.94, [DEST_LON]: -118.41, [PASSENGERS]: 415 },
  { [ORIGIN_CODE]: "HKG", [ORIGIN_LAT]: 22.31, [ORIGIN_LON]: 113.91, [DEST_CODE]: "SYD", [DEST_LAT]: -33.95, [DEST_LON]: 151.18, [PASSENGERS]: 330 },
];

// Plot: reads only data and the constants above
const airportsMap = new Map<
  string,
  { code: string; lat: number; lon: number; degree: number }
>();
for (const row of data) {
  const oCode = String(row[ORIGIN_CODE]);
  const dCode = String(row[DEST_CODE]);
  if (!airportsMap.has(oCode)) {
    airportsMap.set(oCode, {
      code: oCode,
      lat: Number(row[ORIGIN_LAT]),
      lon: Number(row[ORIGIN_LON]),
      degree: 0,
    });
  }
  if (!airportsMap.has(dCode)) {
    airportsMap.set(dCode, {
      code: dCode,
      lat: Number(row[DEST_LAT]),
      lon: Number(row[DEST_LON]),
      degree: 0,
    });
  }
  airportsMap.get(oCode)!.degree += 1;
  airportsMap.get(dCode)!.degree += 1;
}
const airportList = Array.from(airportsMap.values());

const passengerValues = data.map((r) => Number(r[PASSENGERS]));
const minPassengers = Math.min(...passengerValues);
const maxPassengers = Math.max(...passengerValues);

const lons = airportList.map((a) => a.lon);
const lats = airportList.map((a) => a.lat);
const rawLonMin = Math.min(...lons);
const rawLonMax = Math.max(...lons);
const rawLatMin = Math.min(...lats);
const rawLatMax = Math.max(...lats);

const { width: W, height: H } = window.ANYPLOT_SIZE;
const MARGIN = { top: 82, right: 56, bottom: 52, left: 22 };
const X_AXIS_H = 56;
const Y_AXIS_W = 68;
const DRAW_W = W - MARGIN.left - MARGIN.right - Y_AXIS_W;
const DRAW_H = H - MARGIN.top - MARGIN.bottom - X_AXIS_H;

const meanLatDeg = (rawLatMin + rawLatMax) / 2;
const cosMeanLat = Math.cos((meanLatDeg * Math.PI) / 180);
const paddedLonSpan = (rawLonMax - rawLonMin) * (1 + 2 * LON_PAD_FRAC);
const paddedLatSpan = (rawLatMax - rawLatMin) * (1 + 2 * LAT_PAD_FRAC);
const targetAspect = DRAW_W / DRAW_H;
const groundAspect = (paddedLonSpan * cosMeanLat) / paddedLatSpan;

// Routes crossing the antimeridian need the whole globe in frame to stay whole
const wrapsAntimeridian = data.some(
  (r) => Math.abs(Number(r[DEST_LON]) - Number(r[ORIGIN_LON])) > 180,
);

// Regional data widens longitude to keep the ground aspect; a wide frame keeps
// the latitude range tight instead of padding it with empty bands
const finalLonSpan = wrapsAntimeridian
  ? 360
  : groundAspect >= targetAspect
    ? paddedLonSpan
    : (paddedLatSpan * targetAspect) / cosMeanLat;
const finalLatSpan = paddedLatSpan;

const lonCenter = wrapsAntimeridian ? 0 : (rawLonMin + rawLonMax) / 2;
const latCenter = (rawLatMin + rawLatMax) / 2;
const LON_MIN = lonCenter - finalLonSpan / 2;
const LON_MAX = lonCenter + finalLonSpan / 2;
const LAT_MIN = latCenter - finalLatSpan / 2;
const LAT_MAX = latCenter + finalLatSpan / 2;

const neighborThresholdDeg = finalLonSpan * NEIGHBOR_THRESHOLD_SHARE;
const airportLabelOffsets: Record<string, { dx: number; dy: number }> = {};
for (const a of airportList) {
  const radius = 5 + a.degree * 1.8;
  const neighbors = airportList.filter(
    (b) =>
      b.code !== a.code &&
      Math.hypot((b.lon - a.lon) * cosMeanLat, b.lat - a.lat) <
        neighborThresholdDeg,
  );
  if (neighbors.length === 0) {
    // Isolated label goes on the side away from where its routes leave
    const partnerLatShift = data.reduce((s, r) => {
      if (r[ORIGIN_CODE] === a.code) return s + Number(r[DEST_LAT]) - a.lat;
      if (r[DEST_CODE] === a.code) return s + Number(r[ORIGIN_LAT]) - a.lat;
      return s;
    }, 0);
    airportLabelOffsets[a.code] =
      partnerLatShift > 0
        ? { dx: 0, dy: radius + 20 }
        : { dx: 0, dy: -(radius + 9) };
  } else {
    const meanLon = neighbors.reduce((s, n) => s + n.lon, 0) / neighbors.length;
    const meanLat = neighbors.reduce((s, n) => s + n.lat, 0) / neighbors.length;
    const vx = (a.lon - meanLon) * cosMeanLat;
    const vy = -(a.lat - meanLat);
    const len = Math.hypot(vx, vy);
    const dist = radius + 16;
    airportLabelOffsets[a.code] = {
      dx: (vx / len) * dist * 1.25,
      dy: (vy / len) * dist + 4,
    };
  }
}

const lonUnitMatch = ORIGIN_LON.match(/\(([^)]+)\)/);
const LON_UNIT = lonUnitMatch ? lonUnitMatch[1] : "";
const latUnitMatch = ORIGIN_LAT.match(/\(([^)]+)\)/);
const LAT_UNIT = latUnitMatch ? latUnitMatch[1] : "";

// Series: one line series per route (arc sampled on a shared longitude grid,
// null outside the route so antimeridian routes split cleanly) and one scatter
// series per marker size, so the library draws every data mark
const pxPerLon = DRAW_W / finalLonSpan;
const pxPerLat = DRAW_H / finalLatSpan;
const lonGrid = Array.from(
  new Set([
    ...Array.from({ length: 721 }, (_, i) => LON_MIN + (i * finalLonSpan) / 720),
    ...airportList.map((a) => a.lon),
    ...(wrapsAntimeridian ? [-180, 180] : []),
  ]),
).sort((a, b) => a - b);

const routeSeries = data.map((row, i) => {
  const lon1 = Number(row[ORIGIN_LON]);
  const lat1 = Number(row[ORIGIN_LAT]);
  const lon2 = Number(row[DEST_LON]);
  const lat2 = Number(row[DEST_LAT]);
  const ratio =
    (Number(row[PASSENGERS]) - minPassengers) / (maxPassengers - minPassengers);

  const segments: Array<[number, number, number, number]> = [];
  if (Math.abs(lon2 - lon1) <= 180) {
    segments.push([lon1, lat1, lon2, lat2]);
  } else {
    const lon2Unwrapped = lon2 > lon1 ? lon2 - 360 : lon2 + 360;
    const edgeLon1 = lon1 < 0 ? -180 : 180;
    const frac = (edgeLon1 - lon1) / (lon2Unwrapped - lon1);
    const crossLat = lat1 + frac * (lat2 - lat1);
    segments.push([lon1, lat1, edgeLon1, crossLat]);
    segments.push([-edgeLon1, crossLat, lon2, lat2]);
  }

  const arcs = segments.map(([a, b, c, d]) => {
    const distPx = Math.hypot((c - a) * pxPerLon, (d - b) * pxPerLat);
    const bowLat = (Math.sign(b + d || 1) * distPx * ARC_BOW_FACTOR) / pxPerLat;
    return { fromLon: Math.min(a, c), toLon: Math.max(a, c), a, b, c, d, bowLat };
  });

  const values = lonGrid.map((x) => {
    const arc = arcs.find((s) => x >= s.fromLon && x <= s.toLon);
    if (!arc) return null;
    const f = (x - arc.a) / (arc.c - arc.a);
    return arc.b + f * (arc.d - arc.b) + 2 * f * (1 - f) * arc.bowLat;
  });

  return {
    series: {
      type: "line" as const,
      id: `route-${i}`,
      data: values,
      color: t.palette[0],
      showMark: false,
      curve: "linear" as const,
      label: `${row[ORIGIN_CODE]} → ${row[DEST_CODE]}`,
      valueFormatter: () => `${Number(row[PASSENGERS])} thousand passengers a year`,
      xAxisId: "lon",
      yAxisId: "lat",
    },
    style: {
      strokeWidth: 3 + ratio * 6,
      strokeOpacity: 0.45 + ratio * 0.25,
      strokeLinecap: "round",
    },
  };
});

const routeStyles: Record<string, Record<string, string | number>> = {};
routeSeries.forEach(({ series, style }) => {
  routeStyles[`& .MuiLineChart-line[data-series="${series.id}"]`] = style;
});

// Ticks (and grid lines) every 30 degrees on both axes
const tickEvery30 = (lo: number, hi: number) =>
  Array.from(
    { length: Math.floor(hi / TICK_STEP) - Math.ceil(lo / TICK_STEP) + 1 },
    (_, i) => (Math.ceil(lo / TICK_STEP) + i) * TICK_STEP,
  );

// Partner airports of every airport, for the hover text
const partnersOf: Record<string, string[]> = {};
for (const row of data) {
  const o = String(row[ORIGIN_CODE]);
  const d = String(row[DEST_CODE]);
  (partnersOf[o] ||= []).push(d);
  (partnersOf[d] ||= []).push(o);
}

const degreeLevels = [...new Set(airportList.map((a) => a.degree))].sort((a, b) => a - b);
const markerSeries = degreeLevels.map((degree) => ({
  type: "scatter" as const,
  id: `airports-${degree}`,
  data: airportList
    .filter((a) => a.degree === degree)
    .map((a) => ({ x: a.lon, y: a.lat, id: a.code })),
  color: t.palette[0],
  markerSize: 5 + degree * 1.8,
  label: "Airport",
  valueFormatter: (v: { id?: string | number } | null) =>
    v ? `${v.id}: routes to ${partnersOf[String(v.id)].join(", ")}` : "",
  xAxisId: "lon",
  yAxisId: "lat",
}));

function BaseMapLayer() {
  const xScale = useXScale("lon") as (v: number) => number;
  const yScale = useYScale("lat") as (v: number) => number;
  const drawingArea = useDrawingArea();

  return (
    <g>
      <defs>
        <clipPath id="worldClip">
          <rect
            x={drawingArea.left}
            y={drawingArea.top}
            width={drawingArea.width}
            height={drawingArea.height}
          />
        </clipPath>
      </defs>

      {/* Simplified land masses */}
      <g clipPath="url(#worldClip)">
        {CONTINENTS.map((points, i) => {
          const d =
            points
              .map(
                ([lon, lat], j) =>
                  `${j === 0 ? "M" : "L"} ${xScale(lon)},${yScale(lat)}`,
              )
              .join(" ") + " Z";
          return (
            <path
              key={i}
              d={d}
              fill={t.grid}
              fillOpacity={0.6}
              stroke={t.inkSoft}
              strokeWidth={1}
              strokeOpacity={0.5}
            />
          );
        })}

      </g>
    </g>
  );
}

function LabelLayer() {
  const xScale = useXScale("lon") as (v: number) => number;
  const yScale = useYScale("lat") as (v: number) => number;
  const drawingArea = useDrawingArea();

  return (
    <g>
      {/* Airport codes */}
      {airportList.map((airport) => {
        const cx = xScale(airport.lon);
        const cy = yScale(airport.lat);
        const nudge = airportLabelOffsets[airport.code];
        return (
          <g key={airport.code}>
            <text
              x={cx + nudge.dx}
              y={cy + nudge.dy}
              textAnchor="middle"
              fontSize={14}
              fontWeight={500}
              fill={t.ink}
            >
              {airport.code}
            </text>
          </g>
        );
      })}

      {/* Title */}
      <text
        x={W / 2}
        y={36}
        textAnchor="middle"
        dominantBaseline="hanging"
        fontSize={22}
        fontWeight={500}
        fill={t.ink}
      >
        {TITLE}
      </text>

      {/* Encoding caption */}
      <text
        x={drawingArea.left}
        y={drawingArea.top + drawingArea.height + 68}
        textAnchor="start"
        dominantBaseline="hanging"
        fontSize={14}
        fontWeight={400}
        fill={t.inkSoft}
      >
        {`Line thickness and opacity encode ${PASSENGERS}; marker size encodes route degree.`}
      </text>
    </g>
  );
}

export default function Chart() {
  return (
    <div style={{ width: W, height: H, backgroundColor: t.pageBg }}>
      <ChartsContainer
        width={W}
        height={H}
        margin={MARGIN}
        series={[...routeSeries.map((r) => r.series), ...markerSeries]}
        skipAnimation
        disableAxisListener
        sx={{
          ...routeStyles,
          "& .MuiScatterChart-marker": { stroke: t.pageBg, strokeWidth: 2 },
        }}
        xAxis={[
          {
            id: "lon",
            scaleType: "linear",
            data: lonGrid,
            min: LON_MIN,
            max: LON_MAX,
            tickInterval: tickEvery30(LON_MIN, LON_MAX),
            height: X_AXIS_H,
            label: `Longitude (${LON_UNIT})`,
            valueFormatter: (v: number | null) =>
              v === null ? "" : `${Math.round(v)}${LON_UNIT}`,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
        yAxis={[
          {
            id: "lat",
            scaleType: "linear",
            min: LAT_MIN,
            max: LAT_MAX,
            tickInterval: tickEvery30(LAT_MIN, LAT_MAX),
            width: Y_AXIS_W,
            label: `Latitude (${LAT_UNIT})`,
            valueFormatter: (v: number | null) =>
              v === null ? "" : `${Math.round(v)}${LAT_UNIT}`,
            labelStyle: { fontSize: 16, fill: t.ink },
            tickLabelStyle: { fontSize: 14, fill: t.inkSoft },
          },
        ]}
      >
        <ChartsGrid horizontal vertical />
        <ChartsReferenceLine
          y={0}
          axisId="lat"
          label="Equator"
          labelAlign="end"
          lineStyle={{ stroke: t.inkSoft, strokeDasharray: "6 6", strokeOpacity: 0.6 }}
          labelStyle={{ fontSize: 14, fill: t.inkSoft }}
        />
        <ChartsReferenceLine
          x={0}
          axisId="lon"
          label="Prime Meridian"
          labelAlign="start"
          lineStyle={{ stroke: t.inkSoft, strokeDasharray: "6 6", strokeOpacity: 0.6 }}
          labelStyle={{ fontSize: 14, fill: t.inkSoft }}
        />
        <BaseMapLayer />
        <LinePlot />
        <ScatterPlot />
        <LabelLayer />
        <ChartsTooltip trigger="item" />
        <ChartsXAxis axisId="lon" />
        <ChartsYAxis axisId="lat" />
      </ChartsContainer>
    </div>
  );
}
