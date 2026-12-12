// anyplot.ai
// network-transport-static: Static Transport Network Diagram
// Library: muix 9.18.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12
//# anyplot-orientation: square

import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { ScatterPlot } from "@mui/x-charts/ScatterChart";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const FONT = "Inter, system-ui, -apple-system, sans-serif";
const TITLE = "network-transport-static · javascript · muix · anyplot.ai";
const TITLE_H = 54;
const LEGEND_H = 36;
const CAPTION_H = 32;
const HUB_RADIUS = 46;
const BASE_STATION_RADIUS = 17;
const DEGREE_RADIUS_STEP = 1.4;
const CODE_FONT_SIZE = 14;
const CODE_CHAR_W = 11;
const CODE_CLEARANCE = 6;
const PLOT_MARGIN = { top: 64, right: 130, bottom: 64, left: 130 };
const DEFAULT_BOW_PX = 18;
const ROUTE_TYPE_STYLES: Record<
  string,
  { dashed: boolean; bowShare?: number; strokeWidth: number; labelT: number }
> = {
  Express: { dashed: true, bowShare: 0.5, strokeWidth: 2.5, labelT: 0.5 },
};
const STATION_NAMES: Record<string, string> = {
  CTR: "Central",
  NJC: "North Jct.",
  EPT: "Eastport",
  WFD: "Westfield",
  SGT: "Southgate",
  UPT: "Uptown",
  HBS: "Harborside",
  WBK: "Westbrook",
  SPK: "Southpark",
};
const DEFAULT_ROUTE_STYLE = { dashed: false, strokeWidth: 2, labelT: 0.54 };
// Columns: set these to your data's column names
const ROUTE_ID = "Route ID"; // role: route_id
const ROUTE_TYPE = "Service type"; // role: route_type
const DEP_TIME = "Departure"; // role: departure_time
const ARR_TIME = "Arrival"; // role: arrival_time
const SOURCE = "Origin station"; // role: source
const TARGET = "Destination station"; // role: target
const SOURCE_X = "Origin east-west offset (km)"; // role: source_x
const SOURCE_Y = "Origin north-south offset (km)"; // role: source_y
const TARGET_X = "Destination east-west offset (km)"; // role: target_x
const TARGET_Y = "Destination north-south offset (km)"; // role: target_y

// Data: replace this block with your own records
const data: Array<Record<string, string | number>> = [
  { [ROUTE_ID]: "R10", [ROUTE_TYPE]: "Regional", [DEP_TIME]: "07:05", [ARR_TIME]: "07:12", [SOURCE]: "CTR", [TARGET]: "NJC", [SOURCE_X]: 0, [SOURCE_Y]: 0, [TARGET_X]: 0, [TARGET_Y]: 2.4 },
  { [ROUTE_ID]: "R11", [ROUTE_TYPE]: "Regional", [DEP_TIME]: "07:20", [ARR_TIME]: "07:27", [SOURCE]: "NJC", [TARGET]: "CTR", [SOURCE_X]: 0, [SOURCE_Y]: 2.4, [TARGET_X]: 0, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "R20", [ROUTE_TYPE]: "Regional", [DEP_TIME]: "07:00", [ARR_TIME]: "07:14", [SOURCE]: "CTR", [TARGET]: "EPT", [SOURCE_X]: 0, [SOURCE_Y]: 0, [TARGET_X]: 2.8, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "R21", [ROUTE_TYPE]: "Regional", [DEP_TIME]: "07:20", [ARR_TIME]: "07:34", [SOURCE]: "EPT", [TARGET]: "CTR", [SOURCE_X]: 2.8, [SOURCE_Y]: 0, [TARGET_X]: 0, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "R30", [ROUTE_TYPE]: "Regional", [DEP_TIME]: "07:05", [ARR_TIME]: "07:17", [SOURCE]: "CTR", [TARGET]: "WFD", [SOURCE_X]: 0, [SOURCE_Y]: 0, [TARGET_X]: -2.8, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "R31", [ROUTE_TYPE]: "Regional", [DEP_TIME]: "07:25", [ARR_TIME]: "07:37", [SOURCE]: "WFD", [TARGET]: "CTR", [SOURCE_X]: -2.8, [SOURCE_Y]: 0, [TARGET_X]: 0, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "R40", [ROUTE_TYPE]: "Regional", [DEP_TIME]: "07:10", [ARR_TIME]: "07:19", [SOURCE]: "CTR", [TARGET]: "SGT", [SOURCE_X]: 0, [SOURCE_Y]: 0, [TARGET_X]: 0, [TARGET_Y]: -2.6 },
  { [ROUTE_ID]: "R41", [ROUTE_TYPE]: "Regional", [DEP_TIME]: "07:25", [ARR_TIME]: "07:34", [SOURCE]: "SGT", [TARGET]: "CTR", [SOURCE_X]: 0, [SOURCE_Y]: -2.6, [TARGET_X]: 0, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "L12", [ROUTE_TYPE]: "Local", [DEP_TIME]: "07:15", [ARR_TIME]: "07:26", [SOURCE]: "NJC", [TARGET]: "UPT", [SOURCE_X]: 0, [SOURCE_Y]: 2.4, [TARGET_X]: 0.9, [TARGET_Y]: 4.6 },
  { [ROUTE_ID]: "L13", [ROUTE_TYPE]: "Local", [DEP_TIME]: "07:35", [ARR_TIME]: "07:46", [SOURCE]: "UPT", [TARGET]: "NJC", [SOURCE_X]: 0.9, [SOURCE_Y]: 4.6, [TARGET_X]: 0, [TARGET_Y]: 2.4 },
  { [ROUTE_ID]: "L22", [ROUTE_TYPE]: "Local", [DEP_TIME]: "07:18", [ARR_TIME]: "07:33", [SOURCE]: "EPT", [TARGET]: "HBS", [SOURCE_X]: 2.8, [SOURCE_Y]: 0, [TARGET_X]: 5.6, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "L23", [ROUTE_TYPE]: "Local", [DEP_TIME]: "07:40", [ARR_TIME]: "07:55", [SOURCE]: "HBS", [TARGET]: "EPT", [SOURCE_X]: 5.6, [SOURCE_Y]: 0, [TARGET_X]: 2.8, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "L32", [ROUTE_TYPE]: "Local", [DEP_TIME]: "07:20", [ARR_TIME]: "07:34", [SOURCE]: "WFD", [TARGET]: "WBK", [SOURCE_X]: -2.8, [SOURCE_Y]: 0, [TARGET_X]: -5.4, [TARGET_Y]: 0.9 },
  { [ROUTE_ID]: "L33", [ROUTE_TYPE]: "Local", [DEP_TIME]: "07:42", [ARR_TIME]: "07:56", [SOURCE]: "WBK", [TARGET]: "WFD", [SOURCE_X]: -5.4, [SOURCE_Y]: 0.9, [TARGET_X]: -2.8, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "L42", [ROUTE_TYPE]: "Local", [DEP_TIME]: "07:22", [ARR_TIME]: "07:38", [SOURCE]: "SGT", [TARGET]: "SPK", [SOURCE_X]: 0, [SOURCE_Y]: -2.6, [TARGET_X]: 0.7, [TARGET_Y]: -5.0 },
  { [ROUTE_ID]: "L43", [ROUTE_TYPE]: "Local", [DEP_TIME]: "07:45", [ARR_TIME]: "08:01", [SOURCE]: "SPK", [TARGET]: "SGT", [SOURCE_X]: 0.7, [SOURCE_Y]: -5.0, [TARGET_X]: 0, [TARGET_Y]: -2.6 },
  { [ROUTE_ID]: "EX1", [ROUTE_TYPE]: "Express", [DEP_TIME]: "07:00", [ARR_TIME]: "07:14", [SOURCE]: "CTR", [TARGET]: "HBS", [SOURCE_X]: 0, [SOURCE_Y]: 0, [TARGET_X]: 5.6, [TARGET_Y]: 0 },
  { [ROUTE_ID]: "EX2", [ROUTE_TYPE]: "Express", [DEP_TIME]: "07:35", [ARR_TIME]: "07:49", [SOURCE]: "HBS", [TARGET]: "CTR", [SOURCE_X]: 5.6, [SOURCE_Y]: 0, [TARGET_X]: 0, [TARGET_Y]: 0 },
];

// Plot: reads only data and the constants above
const routeTypes = [...new Set(data.map((d) => d[ROUTE_TYPE]))];
const typeColorMap: Record<string, string> = Object.fromEntries(
  routeTypes.map((rt, i) => [rt, t.palette[i]]),
);

interface StationInfo {
  id: string;
  label: string;
  x: number;
  y: number;
  degree: number;
  radius: number;
  isHub: boolean;
  neighbors: string[];
}

const stationById = new Map<string, StationInfo>();
const stationList: StationInfo[] = [];

const addStation = (id: string, x: number, y: number) => {
  if (stationById.has(id)) return;
  const info: StationInfo = {
    id,
    label: STATION_NAMES[id] ?? id,
    x,
    y,
    degree: 0,
    radius: BASE_STATION_RADIUS,
    isHub: false,
    neighbors: [],
  };
  stationById.set(id, info);
  stationList.push(info);
};
for (const row of data) {
  addStation(String(row[SOURCE]), Number(row[SOURCE_X]), Number(row[SOURCE_Y]));
  addStation(String(row[TARGET]), Number(row[TARGET_X]), Number(row[TARGET_Y]));
}

interface RouteInfo {
  routeId: string;
  routeType: string;
  departureTime: string;
  arrivalTime: string;
  sourceId: string;
  targetId: string;
}

const routes: RouteInfo[] = [];
for (const row of data) {
  const sId = String(row[SOURCE]);
  const tId = String(row[TARGET]);
  const sInfo = stationById.get(sId)!;
  const tInfo = stationById.get(tId)!;
  sInfo.degree += 1;
  tInfo.degree += 1;
  if (!sInfo.neighbors.includes(tId)) sInfo.neighbors.push(tId);
  if (!tInfo.neighbors.includes(sId)) tInfo.neighbors.push(sId);
  routes.push({
    routeId: String(row[ROUTE_ID]),
    routeType: String(row[ROUTE_TYPE]),
    departureTime: String(row[DEP_TIME]),
    arrivalTime: String(row[ARR_TIME]),
    sourceId: sId,
    targetId: tId,
  });
}

const maxStationDegree = Math.max(...stationList.map((s) => s.degree));
let hubStation = stationList[0];
for (const station of stationList) {
  station.isHub = station.degree === maxStationDegree;
  if (station.isHub) hubStation = station;
  station.radius = station.isHub
    ? HUB_RADIUS
    : Math.max(
        BASE_STATION_RADIUS + station.degree * DEGREE_RADIUS_STEP,
        (station.id.length * CODE_CHAR_W) / 2 + CODE_CLEARANCE,
      );
}

const xs = stationList.map((s) => s.x);
const ys = stationList.map((s) => s.y);
const xDomain = [Math.min(...xs), Math.max(...xs)];
const yDomain = [Math.min(...ys), Math.max(...ys)];

// One scatter series per marker radius: the library draws every station at its data coordinates
const stationRadii = [...new Set(stationList.map((s) => s.radius))];
const stationSeries = stationRadii.map((radius) => {
  const group = stationList.filter((s) => s.radius === radius);
  return {
    type: "scatter" as const,
    id: `stations-${radius}`,
    label: group.map((s) => s.label).join(", "),
    markerSize: radius,
    color: group.some((s) => s.isHub) ? t.ink : t.elevatedBg,
    data: group.map((s) => ({ x: s.x, y: s.y, id: s.id })),
  };
});

function TransportNetworkOverlay() {
  const xScale = useXScale();
  const yScale = useYScale();

  const edges = routes.map((route) => {
    const source = stationById.get(route.sourceId)!;
    const target = stationById.get(route.targetId)!;
    const sx = Number(xScale(source.x));
    const sy = Number(yScale(source.y));
    const tx = Number(xScale(target.x));
    const ty = Number(yScale(target.y));
    const dx = tx - sx;
    const dy = ty - sy;
    const length = Math.hypot(dx, dy);

    const [aId, bId] =
      route.sourceId < route.targetId
        ? [route.sourceId, route.targetId]
        : [route.targetId, route.sourceId];
    const aStation = stationById.get(aId)!;
    const bStation = stationById.get(bId)!;
    const aPoint = { x: Number(xScale(aStation.x)), y: Number(yScale(aStation.y)) };
    const bPoint = { x: Number(xScale(bStation.x)), y: Number(yScale(bStation.y)) };
    const canonLength = Math.hypot(bPoint.x - aPoint.x, bPoint.y - aPoint.y);
    const perpX = -(bPoint.y - aPoint.y) / canonLength;
    const perpY = (bPoint.x - aPoint.x) / canonLength;
    const sign = route.sourceId === aId ? -1 : 1;

    const rStyle = ROUTE_TYPE_STYLES[route.routeType] ?? DEFAULT_ROUTE_STYLE;
    const offset = rStyle.bowShare !== undefined ? length * rStyle.bowShare : DEFAULT_BOW_PX;
    const startX = sx + (dx / length) * (source.radius + 2);
    const startY = sy + (dy / length) * (source.radius + 2);
    const endX = tx - (dx / length) * (target.radius + 5);
    const endY = ty - (dy / length) * (target.radius + 5);
    const midX = (startX + endX) / 2 + perpX * offset * sign;
    const midY = (startY + endY) / 2 + perpY * offset * sign;

    const lt = rStyle.labelT;
    const curveX = (1 - lt) ** 2 * startX + 2 * (1 - lt) * lt * midX + lt ** 2 * endX;
    const curveY = (1 - lt) ** 2 * startY + 2 * (1 - lt) * lt * midY + lt ** 2 * endY;
    const text = `${route.routeId} ${route.departureTime}→${route.arrivalTime}`;
    const boxW = text.length * 7.4 + 10;

    return {
      route,
      rStyle,
      d: `M ${startX} ${startY} Q ${midX} ${midY} ${endX} ${endY}`,
      text,
      boxW,
      labelX: curveX + perpX * sign * (boxW * 0.5 + 10),
      labelY: curveY + perpY * sign * 22,
      tooltip: `${route.routeId}: ${source.label} → ${target.label} (${route.departureTime} → ${route.arrivalTime}, ${route.routeType})`,
    };
  });

  return (
    <g fontFamily={FONT}>
      <defs>
        {routeTypes.map((type) => (
          <marker
            key={type}
            id={`arrow-${type}`}
            markerWidth="9"
            markerHeight="9"
            refX="6.5"
            refY="3"
            orient="auto"
          >
            <path d="M0,0 L7,3 L0,6 Z" fill={typeColorMap[type]} />
          </marker>
        ))}
      </defs>

      {edges.map(({ route, rStyle, d, tooltip }) => (
        <path
          key={`edge-${route.routeId}`}
          d={d}
          fill="none"
          stroke={typeColorMap[route.routeType]}
          strokeWidth={rStyle.strokeWidth}
          strokeDasharray={rStyle.dashed ? "9 6" : undefined}
          markerEnd={`url(#arrow-${route.routeType})`}
        >
          <title>{tooltip}</title>
        </path>
      ))}

      {edges.map(({ route, text, boxW, labelX, labelY, tooltip }) => (
        <g key={`label-${route.routeId}`}>
          <rect
            x={labelX - boxW / 2}
            y={labelY - 11}
            width={boxW}
            height={20}
            rx={3}
            fill={t.elevatedBg}
            opacity={0.94}
          >
            <title>{tooltip}</title>
          </rect>
          <text
            x={labelX}
            y={labelY}
            fontSize={14}
            fill={t.ink}
            textAnchor="middle"
            dominantBaseline="middle"
          >
            {text}
          </text>
        </g>
      ))}

    </g>
  );
}

function StationLabels() {
  const xScale = useXScale();
  const yScale = useYScale();

  return (
    <g fontFamily={FONT}>
      {stationList.map((station) => {
        const cx = Number(xScale(station.x));
        const cy = Number(yScale(station.y));
        const r = station.radius;
        const codeColor = station.isHub ? t.pageBg : t.ink;

        if (station.isHub) {
          return (
            <g key={station.id}>
              <text
                x={cx}
                y={cy}
                fontSize={18}
                fontWeight={600}
                fill={codeColor}
                textAnchor="middle"
                dominantBaseline="middle"
              >
                {station.label}
              </text>
            </g>
          );
        }

        const edgeAngles = station.neighbors.map((nid) => {
          const nStation = stationById.get(nid)!;
          return Math.atan2(Number(yScale(nStation.y)) - cy, Number(xScale(nStation.x)) - cx);
        });
        let labelAngle = Math.PI / 2;
        if (edgeAngles.length > 0) {
          edgeAngles.sort((a, b) => a - b);
          let bestGap = -1;
          for (let k = 0; k < edgeAngles.length; k += 1) {
            const start = edgeAngles[k];
            const end =
              edgeAngles[(k + 1) % edgeAngles.length] +
              (k === edgeAngles.length - 1 ? 2 * Math.PI : 0);
            const gap = end - start;
            if (gap > bestGap) {
              bestGap = gap;
              labelAngle = start + gap / 2;
            }
          }
        }
        const cosA = Math.cos(labelAngle);
        const textAnchor = cosA > 0.35 ? "start" : cosA < -0.35 ? "end" : "middle";
        const labelDist = r + (textAnchor === "middle" ? 20 : 13);
        const lx = cx + Math.cos(labelAngle) * labelDist;
        const ly = cy + Math.sin(labelAngle) * labelDist;

        return (
          <g key={station.id}>
            <text
              x={cx}
              y={cy}
              fontSize={CODE_FONT_SIZE}
              fontWeight={600}
              fill={codeColor}
              textAnchor="middle"
              dominantBaseline="middle"
            >
              {station.id}
            </text>
            <text
              x={lx}
              y={ly}
              fontSize={15}
              fontWeight={400}
              fill={t.ink}
              textAnchor={textAnchor}
              dominantBaseline="middle"
            >
              {station.label}
            </text>
          </g>
        );
      })}
    </g>
  );
}

export default function Chart() {
  const W = window.ANYPLOT_SIZE.width;
  const H = window.ANYPLOT_SIZE.height;
  const chartH = H - TITLE_H - LEGEND_H - CAPTION_H;

  return (
    <div
      style={{
        width: W,
        height: H,
        backgroundColor: t.pageBg,
        fontFamily: FONT,
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div style={{ height: TITLE_H, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <span style={{ fontSize: 22, fontWeight: 600, color: t.ink }}>{TITLE}</span>
      </div>
      <div
        style={{
          height: LEGEND_H,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: 28,
          fontSize: 14,
          color: t.ink,
        }}
      >
        <span style={{ color: t.inkSoft, fontWeight: 500 }}>{`${ROUTE_TYPE}:`}</span>
        {routeTypes.map((type) => {
          const rStyle = ROUTE_TYPE_STYLES[type] ?? DEFAULT_ROUTE_STYLE;
          return (
            <span key={type} style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
              <svg width={30} height={10}>
                <line
                  x1={0}
                  y1={5}
                  x2={30}
                  y2={5}
                  stroke={typeColorMap[type]}
                  strokeWidth={rStyle.strokeWidth + 0.5}
                  strokeDasharray={rStyle.dashed ? "7 4" : undefined}
                />
              </svg>
              <span>{type}</span>
            </span>
          );
        })}
      </div>
      <ChartsContainer
        width={W}
        height={chartH}
        skipAnimation
        series={stationSeries}
        margin={PLOT_MARGIN}
        sx={{ "& circle": { stroke: t.ink, strokeWidth: 2 } }}
        xAxis={[{ min: xDomain[0], max: xDomain[1], scaleType: "linear", position: "none" }]}
        yAxis={[{ min: yDomain[0], max: yDomain[1], scaleType: "linear", position: "none" }]}
      >
        <TransportNetworkOverlay />
        <ScatterPlot />
        <StationLabels />
      </ChartsContainer>
      <div style={{ height: CAPTION_H, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <span style={{ fontSize: 14, color: t.inkSoft }}>
          {`Arrows show travel direction · labels show ${ROUTE_ID} and scheduled ${DEP_TIME} → ${ARR_TIME} · larger circle marks the ${hubStation.label} interchange`}
        </span>
      </div>
    </div>
  );
}
