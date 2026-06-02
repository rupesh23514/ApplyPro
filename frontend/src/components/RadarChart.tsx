"use client";

import { ScoreBreakdown } from "@/types";

interface RadarChartProps {
  breakdown: ScoreBreakdown;
  size?: number;
}

const CATEGORIES = [
  { key: "keyword_match", label: "Keywords" },
  { key: "skills_gap", label: "Skills" },
  { key: "experience_relevance", label: "Experience" },
  { key: "formatting_score", label: "Formatting" },
  { key: "impact_language", label: "Impact" },
] as const;

export default function RadarChart({ breakdown, size = 280 }: RadarChartProps) {
  const center = size / 2;
  const maxRadius = size * 0.38;
  const levels = 4;

  const getPoint = (index: number, value: number) => {
    const angle = (Math.PI * 2 * index) / CATEGORIES.length - Math.PI / 2;
    const r = (value / 100) * maxRadius;
    return {
      x: center + r * Math.cos(angle),
      y: center + r * Math.sin(angle),
    };
  };

  const getLabelPoint = (index: number) => {
    const angle = (Math.PI * 2 * index) / CATEGORIES.length - Math.PI / 2;
    const r = maxRadius + 28;
    return {
      x: center + r * Math.cos(angle),
      y: center + r * Math.sin(angle),
    };
  };

  // Grid lines
  const gridLines = Array.from({ length: levels }, (_, i) => {
    const r = ((i + 1) / levels) * maxRadius;
    return CATEGORIES.map((_, j) => {
      const angle = (Math.PI * 2 * j) / CATEGORIES.length - Math.PI / 2;
      return `${center + r * Math.cos(angle)},${center + r * Math.sin(angle)}`;
    }).join(" ");
  });

  // Data polygon
  const dataPoints = CATEGORIES.map((cat, i) => {
    const value = breakdown[cat.key as keyof ScoreBreakdown];
    const point = getPoint(i, value);
    return `${point.x},${point.y}`;
  }).join(" ");

  return (
    <div style={{ position: "relative" }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        {/* Grid */}
        {gridLines.map((points, i) => (
          <polygon
            key={i}
            points={points}
            fill="none"
            stroke="rgba(255,255,255,0.06)"
            strokeWidth="1"
          />
        ))}

        {/* Axis lines */}
        {CATEGORIES.map((_, i) => {
          const point = getPoint(i, 100);
          return (
            <line
              key={i}
              x1={center}
              y1={center}
              x2={point.x}
              y2={point.y}
              stroke="rgba(255,255,255,0.06)"
              strokeWidth="1"
            />
          );
        })}

        {/* Data polygon */}
        <polygon
          points={dataPoints}
          fill="rgba(124, 58, 237, 0.15)"
          stroke="url(#gradient)"
          strokeWidth="2"
          strokeLinejoin="round"
          style={{ transition: "all 0.6s ease" }}
        />

        {/* Data points */}
        {CATEGORIES.map((cat, i) => {
          const value = breakdown[cat.key as keyof ScoreBreakdown];
          const point = getPoint(i, value);
          return (
            <circle
              key={i}
              cx={point.x}
              cy={point.y}
              r="4"
              fill="var(--accent-primary)"
              stroke="var(--bg-primary)"
              strokeWidth="2"
              style={{ filter: "drop-shadow(0 0 4px rgba(124,58,237,0.5))" }}
            />
          );
        })}

        {/* Labels */}
        {CATEGORIES.map((cat, i) => {
          const point = getLabelPoint(i);
          const value = breakdown[cat.key as keyof ScoreBreakdown];
          return (
            <text
              key={i}
              x={point.x}
              y={point.y}
              textAnchor="middle"
              dominantBaseline="middle"
              fontSize="10"
              fontWeight="500"
              fill="var(--text-secondary)"
              fontFamily="Inter, sans-serif"
            >
              <tspan x={point.x} dy="-6">{cat.label}</tspan>
              <tspan x={point.x} dy="14" fontSize="11" fontWeight="700" fill="var(--text-primary)">
                {Math.round(value)}
              </tspan>
            </text>
          );
        })}

        {/* Gradient definition */}
        <defs>
          <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#7c3aed" />
            <stop offset="100%" stopColor="#06b6d4" />
          </linearGradient>
        </defs>
      </svg>
    </div>
  );
}
