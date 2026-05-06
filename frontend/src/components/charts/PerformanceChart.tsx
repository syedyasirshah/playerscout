"use client";

import { useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import { useTheme } from "@/components/providers/ThemeProvider";
import { getChartColors } from "@/lib/chart-theme";
import type { MatchTrendPoint } from "@/types";

interface Props {
  data: MatchTrendPoint[];
  loading?: boolean;
}

const METRICS = [
  { key: "rating", name: "Rating", color: "#3b82f6", dashed: false },
  { key: "goals", name: "Goals", color: "#10b981", dashed: false },
  { key: "assists", name: "Assists", color: "#f59e0b", dashed: false },
  { key: "xg", name: "xG", color: "#8b5cf6", dashed: true },
  { key: "xa", name: "xA", color: "#ec4899", dashed: true },
  { key: "shots", name: "Shots", color: "#6366f1", dashed: false },
  { key: "key_passes", name: "Key Passes", color: "#14b8a6", dashed: false },
] as const;

export default function PerformanceChart({ data, loading }: Props) {
  const [hidden, setHidden] = useState<Set<string>>(new Set(["shots", "key_passes"]));
  const { theme } = useTheme();
  const colors = getChartColors(theme === "dark");

  const toggleMetric = (key: string) => {
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  };

  const chartData = data.map((d) => ({
    ...d,
    label: d.match_date.slice(5),
  }));

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
      <h3 className="text-lg font-semibold mb-4">Performance Timeline</h3>

      {loading ? (
        <div className="h-[300px] flex items-center justify-center text-sm text-gray-400">
          Loading chart data...
        </div>
      ) : data.length === 0 ? (
        <div className="h-[300px] flex items-center justify-center text-sm text-gray-400">
          No match data available for charting
        </div>
      ) : (
        <>
          <div className="flex flex-wrap gap-2 mb-3">
            {METRICS.map((m) => (
              <button
                key={m.key}
                onClick={() => toggleMetric(m.key)}
                className={`text-xs px-2.5 py-1 rounded-full border transition-colors ${
                  hidden.has(m.key)
                    ? "border-gray-200 dark:border-gray-600 text-gray-400 bg-gray-50 dark:bg-gray-700"
                    : "border-transparent text-white"
                }`}
                style={!hidden.has(m.key) ? { backgroundColor: m.color } : {}}
              >
                {m.name}
              </button>
            ))}
          </div>

          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke={colors.grid} />
              <XAxis dataKey="label" tick={{ fontSize: 11, fill: colors.axis }} />
              <YAxis tick={{ fontSize: 11, fill: colors.axis }} />
              <Tooltip
                formatter={(value) => (value != null ? Number(value).toFixed(2) : "N/A")}
                labelFormatter={(_label, payload) => {
                  if (payload && payload[0]) {
                    const d = payload[0].payload as MatchTrendPoint;
                    return `${d.match_date} vs ${d.opponent}`;
                  }
                  return "";
                }}
                contentStyle={{
                  fontSize: 12,
                  backgroundColor: colors.tooltip.bg,
                  borderColor: colors.tooltip.border,
                  color: colors.tooltip.text,
                }}
              />
              <Legend />
              {METRICS.map((m) => (
                <Line
                  key={m.key}
                  type="monotone"
                  dataKey={m.key}
                  stroke={m.color}
                  strokeWidth={2}
                  strokeDasharray={m.dashed ? "5 5" : undefined}
                  dot={{ r: 3 }}
                  name={m.name}
                  hide={hidden.has(m.key)}
                  connectNulls
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </>
      )}
    </div>
  );
}
