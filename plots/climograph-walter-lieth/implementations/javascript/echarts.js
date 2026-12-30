// anyplot.ai
// climograph-walter-lieth: Walter-Lieth Climate Diagram
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === 'dark';

// Constants — Walter-Lieth 1:2 axis convention: 10°C ↔ 20 mm (normal zone 0–100 mm)
// Above 100 mm the perhumid zone is compressed 1:10 (10°C ↔ 100 mm)
const PERHUMID_MM = 100;
const PERHUMID_Y  = PERHUMID_MM / 2; // 50 in temperature-axis units

// Columns: set these to your data's column names
const MONTH = 'Month';  // role: month
const TEMPERATURE = 'Temperature (°C)';  // role: temperature
const PRECIPITATION = 'Precipitation (mm)';  // role: precipitation
const STATION = 'Station';  // role: station_name
const ELEVATION = 'Elevation (m)';  // role: elevation

// Data: WMO climatological normals 1991-2020, Barcelona (Airport), Spain — one row per month
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const TEMPS  = [10.2, 10.7, 12.8, 15.0, 18.4, 22.5, 25.4, 25.9, 22.7, 18.9, 13.9, 10.8];
const PRECIPS = [42.6, 32.8, 41.7, 47.3, 41.9, 27.0, 27.2, 51.2, 86.1, 83.5, 47.5, 37.7];
const data = MONTHS.map((m, i) => ({
  [MONTH]: m,
  [TEMPERATURE]: TEMPS[i],
  [PRECIPITATION]: PRECIPS[i],
  [STATION]: 'Barcelona (Airport)',
  [ELEVATION]: 4
}));

// Plot: reads only data and the constants above
const months = data.map(d => d[MONTH]);
const temp   = data.map(d => d[TEMPERATURE]);
const precip = data.map(d => d[PRECIPITATION]);

// Transform precipitation to temperature-equivalent units for plotting
const precipNorm = precip.map(p =>
  p <= PERHUMID_MM ? p / 2 : PERHUMID_Y + (p - PERHUMID_MM) / 10
);

const annualTemp   = (temp.reduce((a, b) => a + b, 0) / temp.length).toFixed(1);
const annualPrecip = precip.reduce((a, b) => a + b, 0).toFixed(1);

// Dynamic y-axis range: at least 50 on top (extended for perhumid months), frost zone below 0
const yMax = Math.max(50, ...precipNorm.map(p => Math.ceil(p / 10) * 10));
// (a frost band below 0 °C is only reserved when some month is below freezing)
const yMin = Math.min(0, Math.floor(Math.min(...temp) / 10) * 10);

// Fill points on a numeric month axis (0 = first month): the 12 months plus every
// place where the curves cross each other or the 100 mm line, so each fill ends at the crossing
const fillPts = [];
temp.forEach((T, i) => {
  fillPts.push({ x: i, T, P: precipNorm[i] });
  if (i === temp.length - 1) return;
  const T1 = temp[i + 1], P0 = precipNorm[i], P1 = precipNorm[i + 1];
  const fs = [(P0 - T) / ((P0 - T) - (P1 - T1)), (P0 - PERHUMID_Y) / (P0 - P1)]
    .filter(f => f > 0 && f < 1).sort((a, b) => a - b);
  fs.forEach(f => fillPts.push({ x: i + f, T: T + f * (T1 - T), P: P0 + f * (P1 - P0) }));
});
const pairs = fn => fillPts.map(p => [p.x, fn(p)]);

// Band fill data: humid where P_norm > T (blue), arid where T > P_norm (red)
const humidBase = pairs(p => Math.min(p.T, p.P));
const humidFill = pairs(p => Math.max(0, p.P - p.T));
const aridBase  = pairs(p => Math.min(p.T, p.P));
const aridFill  = pairs(p => Math.max(0, p.T - p.P));

// Perhumid zone fill: solid blue for the compressed zone above 100 mm
const perhumidBase = pairs(p => Math.min(p.P, PERHUMID_Y));
const perhumidFill = pairs(p => Math.max(0, p.P - PERHUMID_Y));

// Theme-adaptive fill opacities — increase in dark mode to compensate for low contrast on #1A1A17
const HUMID_OPACITY = isDark ? 0.45 : 0.28;
const ARID_OPACITY  = isDark ? 0.55 : 0.28;

// Imprint palette — semantic exception: temperature = matte-red, precipitation = blue
const TEMP_COLOR   = '#AE3030'; // Imprint palette[4] matte-red — thermal/heat convention
const PRECIP_COLOR = '#4467A3'; // Imprint palette[2] blue — water/precipitation convention

// Frost indicator: months where mean temp < 0°C get a blue band in the -10 to 0 zone
// Barcelona has no frost months (min 10.2°C) — the mechanism is required by the spec
const frostAreas = months.reduce((acc, m, i) => {
  if (temp[i] < 0) {
    acc.push([
      { xAxis: Math.max(0, i - 0.5), yAxis: yMin },
      { xAxis: Math.min(months.length - 1, i + 0.5), yAxis: 0 }
    ]);
  }
  return acc;
}, []);

const chart = echarts.init(document.getElementById('container'));

chart.setOption({
  animation: false,
  backgroundColor: 'transparent',

  title: {
    text: 'climograph-walter-lieth · javascript · echarts · anyplot.ai',
    left: 'center',
    top: 16,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 'bold' }
  },

  graphic: [
    {
      type: 'group',
      left: '8%',
      top: 66,
      children: [
        {
          type: 'text',
          style: { text: data[0][STATION], fontSize: 22, fontWeight: 'bold', fill: t.ink }
        },
        {
          type: 'text',
          top: 30,
          style: {
            text: `${data[0][ELEVATION]} m a.s.l.  ·  ${annualTemp} °C  ·  ${annualPrecip} mm yr⁻¹`,
            fontSize: 15,
            fill: t.inkSoft
          }
        }
      ]
    }
  ],

  grid: { left: 95, right: 100, top: 135, bottom: 65 },

  xAxis: {
    type: 'value',
    min: 0, max: months.length - 1, interval: 1,
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: v => months[Math.round(v)] },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false }
  },

  yAxis: [
    {
      // Left axis: temperature scale (°C)
      type: 'value',
      name: TEMPERATURE,
      nameLocation: 'middle',
      nameGap: 60,
      nameTextStyle: { color: t.inkSoft, fontSize: 16 },
      position: 'left',
      min: yMin, max: yMax, interval: 10,
      axisLabel: {
        color: t.inkSoft,
        fontSize: 14,
        formatter: v => v + '°'
      },
      axisLine: { show: true, lineStyle: { color: TEMP_COLOR } },
      axisTick: { lineStyle: { color: TEMP_COLOR } },
      splitLine: { lineStyle: { color: t.grid, type: 'solid' } }
    },
    {
      // Right axis: precipitation scale (mm), two-zone: normal 0–100 mm, compressed above 100 mm
      type: 'value',
      name: PRECIPITATION,
      nameLocation: 'middle',
      nameGap: 68,
      nameTextStyle: { color: t.inkSoft, fontSize: 16 },
      position: 'right',
      min: yMin, max: yMax, interval: 10,
      axisLabel: {
        color: t.inkSoft,
        fontSize: 14,
        formatter: v => {
          if (v < 0) return '';
          if (v <= PERHUMID_Y) return (v * 2) + ' mm';
          return (PERHUMID_MM + (v - PERHUMID_Y) * 10) + ' mm';
        }
      },
      axisLine: { show: true, lineStyle: { color: PRECIP_COLOR } },
      axisTick: { lineStyle: { color: PRECIP_COLOR } },
      splitLine: { show: false }
    }
  ],

  legend: {
    data: [
      { name: 'Temperature', icon: 'roundRect', itemStyle: { color: TEMP_COLOR } },
      { name: 'Precipitation', icon: 'roundRect', itemStyle: { color: PRECIP_COLOR } },
      { name: 'Humid period', icon: 'roundRect', itemStyle: { color: `rgba(68,103,163,${isDark ? 0.7 : 0.5})` } },
      { name: 'Arid period', icon: 'roundRect', itemStyle: { color: `rgba(174,48,48,${isDark ? 0.75 : 0.5})` } }
    ],
    top: 70,
    right: '8%',
    textStyle: { color: t.ink, fontSize: 14 }
  },

  tooltip: {
    trigger: 'axis',
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 13 },
    axisPointer: { type: 'line', snap: false },
    formatter: params => {
      if (!params.length) return '';
      // nearest month to the pointer, wherever it hovers (also where the curves cross)
      const i = Math.min(months.length - 1, Math.max(0, Math.round(params[0].axisValue)));
      return `<b>${months[i]}</b><br/>Temp: ${temp[i].toFixed(1)} °C<br/>Precip: ${precip[i].toFixed(1)} mm`;
    }
  },

  series: [
    // Humid fill baseline — transparent area from 0 up to min(T, P_norm)
    {
      name: '_humid_base',
      type: 'line',
      data: humidBase,
      yAxisIndex: 0,
      stack: 'humid',
      symbol: 'none',
      lineStyle: { width: 0 },
      areaStyle: { color: 'rgba(0,0,0,0)' },
      legendHoverLink: false,
      silent: true
    },
    // Humid fill — blue where precipitation exceeds temperature curve (humid period)
    {
      name: 'Humid period',
      type: 'line',
      data: humidFill,
      yAxisIndex: 0,
      stack: 'humid',
      symbol: 'none',
      lineStyle: { width: 0 },
      areaStyle: { color: `rgba(68,103,163,${HUMID_OPACITY})` },
      legendHoverLink: false,
      silent: true
    },
    // Arid fill baseline — transparent area from 0 up to min(T, P_norm)
    {
      name: '_arid_base',
      type: 'line',
      data: aridBase,
      yAxisIndex: 0,
      stack: 'arid',
      symbol: 'none',
      lineStyle: { width: 0 },
      areaStyle: { color: 'rgba(0,0,0,0)' },
      legendHoverLink: false,
      silent: true
    },
    // Arid fill — red where temperature curve exceeds precipitation (arid/drought period)
    {
      name: 'Arid period',
      type: 'line',
      data: aridFill,
      yAxisIndex: 0,
      stack: 'arid',
      symbol: 'none',
      lineStyle: { width: 0 },
      areaStyle: { color: `rgba(174,48,48,${ARID_OPACITY})` },
      legendHoverLink: false,
      silent: true
    },
    // Perhumid zone baseline — transparent up to 100 mm (PERHUMID_Y on temp scale)
    {
      name: '_perhumid_base',
      type: 'line',
      data: perhumidBase,
      yAxisIndex: 0,
      stack: 'perhumid',
      symbol: 'none',
      lineStyle: { width: 0 },
      areaStyle: { color: 'rgba(0,0,0,0)' },
      legendHoverLink: false,
      silent: true
    },
    // Perhumid zone fill — solid blue above 100 mm (compressed scale zone)
    {
      name: '_perhumid_fill',
      type: 'line',
      data: perhumidFill,
      yAxisIndex: 0,
      stack: 'perhumid',
      symbol: 'none',
      lineStyle: { width: 0 },
      areaStyle: { color: 'rgba(68,103,163,0.85)' },
      legendHoverLink: false,
      silent: true
    },
    // Temperature line (red, left axis) with frost indicator and 0°C reference line
    {
      name: 'Temperature',
      type: 'line',
      data: temp.map((T, i) => [i, T]),
      yAxisIndex: 0,
      lineStyle: { color: TEMP_COLOR, width: 3 },
      itemStyle: { color: TEMP_COLOR },
      symbol: 'circle',
      symbolSize: 7,
      z: 10,
      markLine: {
        silent: true,
        symbol: ['none', 'none'],
        data: [{ yAxis: 0 }],
        lineStyle: { color: t.inkSoft, type: 'dashed', width: 1, opacity: 0.4 },
        label: { show: false }
      },
      // Frost indicator: solid blue band in -10 to 0 zone for months with mean temp < 0°C
      markArea: {
        silent: true,
        data: frostAreas,
        itemStyle: { color: 'rgba(68,103,163,0.6)', borderWidth: 0 },
        label: { show: false }
      }
    },
    // Precipitation line (blue, plotted as P_norm on temperature axis per Walter-Lieth convention)
    {
      name: 'Precipitation',
      type: 'line',
      data: precipNorm.map((P, i) => [i, P]),
      yAxisIndex: 0,
      lineStyle: { color: PRECIP_COLOR, width: 3 },
      itemStyle: { color: PRECIP_COLOR },
      symbol: 'circle',
      symbolSize: 7,
      z: 10
    }
  ]
});
