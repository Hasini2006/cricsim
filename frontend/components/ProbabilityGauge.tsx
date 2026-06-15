// CricSim Frontend - Win Probability Gauge (Recharts)

"use client";

import {
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

interface Props {
  probability: number; // 0-100
}

function getColor(prob: number): string {
  if (prob >= 70) return "#22d3ee"; // cyan
  if (prob >= 50) return "#a78bfa"; // violet
  if (prob >= 30) return "#fb923c"; // orange
  return "#f87171"; // red
}

export function ProbabilityGauge({ probability }: Props) {
  const clamped = Math.max(0, Math.min(100, probability));
  const remaining = 100 - clamped;
  const color = getColor(clamped);

  const data = [
    { name: "Win", value: clamped },
    { name: "Loss", value: remaining },
  ];

  return (
    <div className="flex flex-col items-center gap-2">
      <div className="relative w-48 h-28 sm:w-56 sm:h-32">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="100%"
              startAngle={180}
              endAngle={0}
              innerRadius="65%"
              outerRadius="100%"
              paddingAngle={2}
              dataKey="value"
              strokeWidth={0}
            >
              <Cell fill={color} />
              <Cell fill="rgba(255,255,255,0.05)" />
            </Pie>
          </PieChart>
        </ResponsiveContainer>

        {/* Centre label */}
        <div className="absolute inset-x-0 bottom-0 flex flex-col items-center pb-1">
          <span
            className="text-3xl sm:text-4xl font-black tabular-nums"
            style={{ color }}
          >
            {clamped.toFixed(1)}%
          </span>
          <span className="text-xs text-slate-400 mt-0.5">Win Probability</span>
        </div>
      </div>

      {/* Scale ticks */}
      <div className="flex justify-between w-48 sm:w-56 text-[10px] text-slate-500 px-1">
        <span>0%</span>
        <span>50%</span>
        <span>100%</span>
      </div>
    </div>
  );
}
