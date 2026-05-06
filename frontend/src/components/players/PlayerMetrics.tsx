"use client";

import { useState, useEffect } from "react";
import {
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { api } from "@/lib/api";
import { useTheme } from "@/components/providers/ThemeProvider";
import { getChartColors } from "@/lib/chart-theme";
import { SkeletonMetrics } from "@/components/ui/Skeleton";
import type { PlayerMetrics as PlayerMetricsType } from "@/types";

interface Props {
  playerId: number;
  competition?: string;
  dateFrom?: string;
  dateTo?: string;
  data?: PlayerMetricsType | null;
}

const RADAR_LABELS: Record<string, string> = {
  goals: "Goals",
  assists: "Assists",
  shots_on_target: "Shots OT",
  key_passes: "Key Passes",
  dribbles_completed: "Dribbles",
  tackles: "Tackles",
  interceptions: "Intercept.",
  aerial_duels_won: "Aerials",
};

const PER90_DISPLAY: { label: string; key: string }[] = [
  { label: "Goals", key: "goals" },
  { label: "Assists", key: "assists" },
  { label: "xG", key: "xg" },
  { label: "xA", key: "xa" },
  { label: "Shots", key: "shots" },
  { label: "Shots OT", key: "shots_on_target" },
  { label: "Key Passes", key: "key_passes" },
  { label: "Passes", key: "passes_completed" },
  { label: "Dribbles", key: "dribbles_completed" },
  { label: "Tackles", key: "tackles" },
  { label: "Interceptions", key: "interceptions" },
  { label: "Clearances", key: "clearances" },
];

function trendArrow(trend: string) {
  if (trend === "rising") return "↑";
  if (trend === "declining") return "↓";
  return "→";
}

function trendColor(trend: string) {
  if (trend === "rising") return "text-green-600";
  if (trend === "declining") return "text-red-600";
  return "text-gray-500 dark:text-gray-400";
}

function scoreColor(score: number) {
  if (score >= 7.5) return "bg-green-500";
  if (score >= 6.0) return "bg-amber-500";
  return "bg-red-500";
}

function ratingColor(score: number) {
  if (score >= 75) return "bg-green-500";
  if (score >= 50) return "bg-amber-500";
  return "bg-red-500";
}

function ratingBarColor(score: number) {
  if (score >= 75) return "bg-green-500";
  if (score >= 50) return "bg-amber-500";
  return "bg-red-400";
}

function normColor(value: number): string {
  if (value >= 1.5) return "text-green-600";
  if (value >= 1.0) return "text-blue-600 dark:text-blue-400";
  if (value >= 0.5) return "text-gray-700 dark:text-gray-300";
  return "text-red-500";
}

export default function PlayerMetrics({ playerId, competition, dateFrom, dateTo, data }: Props) {
  const [metrics, setMetrics] = useState<PlayerMetricsType | null>(data ?? null);
  const [loading, setLoading] = useState(!data);
  const { theme } = useTheme();
  const colors = getChartColors(theme === "dark");

  useEffect(() => {
    if (data !== undefined) {
      setMetrics(data);
      setLoading(false);
      return;
    }
    setLoading(true);
    api
      .getPlayerMetrics(playerId, {
        competition: competition || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      })
      .then(setMetrics)
      .catch(() => setMetrics(null))
      .finally(() => setLoading(false));
  }, [playerId, competition, dateFrom, dateTo, data]);

  if (loading) {
    return <SkeletonMetrics />;
  }

  if (!metrics || metrics.per90.matches_used === 0) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700 h-64 flex items-center justify-center text-gray-400 text-sm">
        No match data available for metrics
      </div>
    );
  }

  const radarData = Object.entries(RADAR_LABELS).map(([key, label]) => ({
    stat: label,
    value: Math.min(metrics.position_normalized.stats[key] ?? 0, 3),
    fullMark: 3,
  }));

  const limitedData = metrics.per90.matches_used < 5;

  const cr = metrics.composite_rating;

  return (
    <div className="space-y-6">
      {cr.overall > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700">
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-4">Composite Rating</h3>
          <div className="flex items-center gap-6">
            <div
              className={`w-20 h-20 rounded-full flex items-center justify-center text-white text-2xl font-bold shrink-0 ${ratingColor(cr.overall)}`}
            >
              {cr.overall}
            </div>
            <div className="flex-1 space-y-3">
              {[
                { label: "Attack", score: cr.attack_score, weight: cr.attack_weight },
                { label: "Creativity", score: cr.creativity_score, weight: cr.creativity_weight },
                { label: "Defense", score: cr.defense_score, weight: cr.defense_weight },
              ].map(({ label, score, weight }) => (
                <div key={label}>
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="text-gray-600 dark:text-gray-400 font-medium">{label}</span>
                    <span className="text-gray-400">{score}/100 ({Math.round(weight * 100)}%)</span>
                  </div>
                  <div className="w-full bg-gray-100 dark:bg-gray-700 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full ${ratingBarColor(score)}`}
                      style={{ width: `${score}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
          <p className="text-[10px] text-gray-400 mt-3">
            Rated as {metrics.position} (Attack {Math.round(cr.attack_weight * 100)}%, Creativity {Math.round(cr.creativity_weight * 100)}%, Defense {Math.round(cr.defense_weight * 100)}%)
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="space-y-6">
        <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700">
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">Form Index</h3>
          <div className="flex items-center gap-4">
            <div
              className={`w-16 h-16 rounded-full flex items-center justify-center text-white text-xl font-bold ${scoreColor(metrics.form_index.score)}`}
            >
              {metrics.form_index.score.toFixed(1)}
            </div>
            <div>
              <p className="text-sm text-gray-600 dark:text-gray-400">
                Weighted performance over last {metrics.form_index.matches_used} match
                {metrics.form_index.matches_used !== 1 ? "es" : ""}
              </p>
              <p className={`text-sm font-medium ${trendColor(metrics.form_index.trend)}`}>
                {trendArrow(metrics.form_index.trend)} {metrics.form_index.trend.charAt(0).toUpperCase() + metrics.form_index.trend.slice(1)}
              </p>
            </div>
          </div>
          {limitedData && (
            <p className="text-[10px] text-amber-600 dark:text-amber-400 mt-3 bg-amber-50 dark:bg-amber-900/20 rounded px-2 py-1">
              Limited data — fewer than 5 matches available
            </p>
          )}
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">Per 90 Minutes</h3>
            <span className="text-[10px] text-gray-400">
              {metrics.per90.matches_used} matches · {metrics.per90.total_minutes} min
            </span>
          </div>
          <div className="grid grid-cols-3 md:grid-cols-4 gap-3">
            {PER90_DISPLAY.map(({ label, key }) => {
              const val = metrics.per90[key as keyof typeof metrics.per90] as number;
              const norm = metrics.position_normalized.stats[key];
              return (
                <div key={key} className="text-center">
                  <p className="text-[10px] text-gray-500 dark:text-gray-400">{label}</p>
                  <p className="text-sm font-semibold">{val.toFixed(2)}</p>
                  {norm !== undefined && (
                    <p className={`text-[10px] font-medium ${normColor(norm)}`}>
                      {norm.toFixed(1)}x
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="space-y-6">
        <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700">
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">
            Rolling Averages{" "}
            <span className="font-normal text-gray-400">
              (last {metrics.rolling_averages.matches_in_window} match
              {metrics.rolling_averages.matches_in_window !== 1 ? "es" : ""})
            </span>
          </h3>
          <div className="grid grid-cols-3 md:grid-cols-4 gap-3 text-center">
            <RollingStat label="Goals" value={metrics.rolling_averages.goals} />
            <RollingStat label="Assists" value={metrics.rolling_averages.assists} />
            <RollingStat label="xG" value={metrics.rolling_averages.xg} />
            <RollingStat label="xA" value={metrics.rolling_averages.xa} />
            <RollingStat label="Shots" value={metrics.rolling_averages.shots} />
            <RollingStat label="Key Passes" value={metrics.rolling_averages.key_passes} />
            <RollingStat label="Tackles" value={metrics.rolling_averages.tackles} />
            <RollingStat label="Rating" value={metrics.rolling_averages.rating} highlight />
            <RollingStat label="Pass %" value={metrics.rolling_averages.pass_accuracy} suffix="%" />
            <RollingStat label="Minutes" value={metrics.rolling_averages.minutes_played} decimals={0} />
            <RollingStat label="Intercept." value={metrics.rolling_averages.interceptions} />
          </div>
        </div>

        <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700">
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-1">
            Position Profile{" "}
            <span className="font-normal text-gray-400">
              vs. avg {metrics.position_normalized.position}
            </span>
          </h3>
          <p className="text-[10px] text-gray-400 mb-2">1.0 = position average, 2.0 = double the expected rate</p>
          <ResponsiveContainer width="100%" height={260}>
            <RadarChart data={radarData} outerRadius="75%">
              <PolarGrid stroke={colors.grid} />
              <PolarAngleAxis dataKey="stat" tick={{ fontSize: 10, fill: colors.axis }} />
              <PolarRadiusAxis
                angle={90}
                domain={[0, 3]}
                tick={{ fontSize: 9, fill: colors.axis }}
                tickCount={4}
              />
              <Tooltip
                formatter={(value) => Number(value).toFixed(2) + "x"}
                contentStyle={{
                  fontSize: 12,
                  backgroundColor: colors.tooltip.bg,
                  borderColor: colors.tooltip.border,
                  color: colors.tooltip.text,
                }}
              />
              <Radar
                dataKey="value"
                stroke="#3b82f6"
                fill="#3b82f6"
                fillOpacity={0.2}
                strokeWidth={2}
              />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>
      </div>
    </div>
  );
}

function RollingStat({
  label,
  value,
  highlight,
  suffix,
  decimals = 2,
}: {
  label: string;
  value: number | null;
  highlight?: boolean;
  suffix?: string;
  decimals?: number;
}) {
  const display = value != null ? value.toFixed(decimals) + (suffix || "") : "-";
  return (
    <div>
      <p className="text-[10px] text-gray-500 dark:text-gray-400">{label}</p>
      <p className={`text-sm font-semibold ${highlight ? "text-blue-600 dark:text-blue-400" : ""}`}>{display}</p>
    </div>
  );
}
