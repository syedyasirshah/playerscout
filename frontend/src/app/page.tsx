"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { DashboardStats, BreakoutAlert } from "@/types";
import StatsCard from "@/components/dashboard/StatsCard";
import IngestionPanel from "@/components/dashboard/IngestionPanel";
import { SkeletonStatsGrid, Skeleton } from "@/components/ui/Skeleton";

const severityStyles: Record<string, string> = {
  high: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400",
  medium: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400",
  low: "bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300",
};

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentAlerts, setRecentAlerts] = useState<BreakoutAlert[]>([]);
  const [loadingStats, setLoadingStats] = useState(true);
  const [loadingAlerts, setLoadingAlerts] = useState(true);

  useEffect(() => {
    api
      .getDashboardStats()
      .then(setStats)
      .catch(() => {})
      .finally(() => setLoadingStats(false));

    api
      .getRecentAlerts()
      .then(setRecentAlerts)
      .catch(() => {})
      .finally(() => setLoadingAlerts(false));
  }, []);

  const statCards = stats
    ? [
        { title: "Tracked Players", value: stats.total_tracked_players, icon: "⚽" },
        { title: "Breakout Alerts", value: stats.breakout_alerts, icon: "🔔" },
        { title: "Matches Analyzed", value: stats.matches_analyzed, icon: "📋" },
        { title: "Prediction Accuracy", value: stats.avg_prediction_accuracy > 0 ? `${stats.avg_prediction_accuracy}%` : "N/A", icon: "🎯" },
      ]
    : [
        { title: "Tracked Players", value: loadingStats ? "..." : 0, icon: "⚽" },
        { title: "Breakout Alerts", value: loadingStats ? "..." : 0, icon: "🔔" },
        { title: "Matches Analyzed", value: loadingStats ? "..." : 0, icon: "📋" },
        { title: "Prediction Accuracy", value: "N/A", icon: "🎯" },
      ];

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">Dashboard</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {statCards.map((stat) => (
          <StatsCard key={stat.title} {...stat} />
        ))}
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700 h-80">
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-4">Alert Overview</h3>
          {recentAlerts.length === 0 ? (
            <div className="h-[240px] flex items-center justify-center text-sm text-gray-400">
              No alerts to display yet
            </div>
          ) : (
            <div className="space-y-3">
              {(() => {
                const typeCounts: Record<string, { count: number; high: number; medium: number; low: number }> = {};
                recentAlerts.forEach((a) => {
                  if (!typeCounts[a.alert_type]) typeCounts[a.alert_type] = { count: 0, high: 0, medium: 0, low: 0 };
                  typeCounts[a.alert_type].count++;
                  typeCounts[a.alert_type][a.severity as "high" | "medium" | "low"]++;
                });
                const maxCount = Math.max(...Object.values(typeCounts).map((v) => v.count), 1);
                const typeLabels: Record<string, string> = {
                  breakout: "Breakout", form_drop: "Form Drop", top_form: "Top Form",
                  metric_spike: "Metric Spike", injury_risk: "Injury Risk", value_spike: "Value Spike",
                };
                return Object.entries(typeCounts).map(([type, data]) => (
                  <div key={type}>
                    <div className="flex items-center justify-between text-xs mb-1">
                      <span className="text-gray-600 dark:text-gray-400 font-medium">{typeLabels[type] || type}</span>
                      <span className="text-gray-400">{data.count}</span>
                    </div>
                    <div className="w-full bg-gray-100 dark:bg-gray-700 rounded-full h-3 flex overflow-hidden">
                      {data.high > 0 && (
                        <div className="h-3 bg-red-500" style={{ width: `${(data.high / maxCount) * 100}%` }} />
                      )}
                      {data.medium > 0 && (
                        <div className="h-3 bg-yellow-500" style={{ width: `${(data.medium / maxCount) * 100}%` }} />
                      )}
                      {data.low > 0 && (
                        <div className="h-3 bg-gray-400" style={{ width: `${(data.low / maxCount) * 100}%` }} />
                      )}
                    </div>
                  </div>
                ));
              })()}
              <div className="flex items-center gap-4 text-[10px] text-gray-400 pt-2">
                <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-red-500" /> High</span>
                <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-yellow-500" /> Medium</span>
                <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-gray-400" /> Low</span>
              </div>
            </div>
          )}
        </div>
        <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700 h-80">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">Recent Alerts</h3>
            <Link href="/alerts" className="text-xs text-blue-600 dark:text-blue-400 hover:underline">
              View all
            </Link>
          </div>
          {loadingAlerts ? (
            <div className="space-y-3 py-2">
              {Array.from({ length: 3 }).map((_, i) => (
                <div key={i} className="flex items-start gap-3 p-3 rounded-lg bg-gray-50 dark:bg-gray-700/50">
                  <Skeleton className="h-5 w-12 rounded" />
                  <div className="flex-1 space-y-1.5">
                    <Skeleton className="h-3 w-24" />
                    <Skeleton className="h-3 w-full" />
                  </div>
                </div>
              ))}
            </div>
          ) : recentAlerts.length === 0 ? (
            <p className="text-sm text-gray-400 text-center py-8">No recent alerts</p>
          ) : (
            <div className="space-y-3 overflow-y-auto max-h-[250px]">
              {recentAlerts.map((alert) => (
                <div key={alert.id} className="flex items-start gap-3 p-3 rounded-lg bg-gray-50 dark:bg-gray-700/50">
                  <span
                    className={`text-[10px] font-medium px-1.5 py-0.5 rounded ${
                      severityStyles[alert.severity] || severityStyles.low
                    }`}
                  >
                    {alert.severity.toUpperCase()}
                  </span>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-semibold text-gray-900 dark:text-gray-100 truncate">{alert.player_name}</p>
                    <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5 line-clamp-2">{alert.message}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      <IngestionPanel />
    </div>
  );
}
