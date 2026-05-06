"use client";

import { useState, useEffect, useCallback } from "react";
import { api } from "@/lib/api";
import { Skeleton } from "@/components/ui/Skeleton";
import { useToast } from "@/components/ui/Toast";
import type { BreakoutAlert } from "@/types";

const severityStyles: Record<string, string> = {
  high: "bg-red-100 text-red-700 border-red-200 dark:bg-red-900/30 dark:text-red-400 dark:border-red-800",
  medium: "bg-yellow-100 text-yellow-700 border-yellow-200 dark:bg-yellow-900/30 dark:text-yellow-400 dark:border-yellow-800",
  low: "bg-gray-100 text-gray-700 border-gray-200 dark:bg-gray-700 dark:text-gray-300 dark:border-gray-600",
};

const typeLabels: Record<string, string> = {
  breakout: "Breakout",
  form_drop: "Form Drop",
  top_form: "Top Form",
  metric_spike: "Metric Spike",
  injury_risk: "Injury Risk",
  value_spike: "Value Spike",
};

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<BreakoutAlert[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [scanning, setScanning] = useState(false);
  const { toast } = useToast();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getAlerts(page);
      setAlerts(res.items);
      setTotal(res.total);
      setPages(res.pages);
    } catch {
      setAlerts([]);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    load();
  }, [load]);

  const handleMarkRead = async (id: number) => {
    try {
      const updated = await api.markAlertRead(id);
      setAlerts((prev) =>
        prev.map((a) => (a.id === updated.id ? { ...a, is_read: true } : a))
      );
    } catch {
      // ignore
    }
  };

  const handleScan = async () => {
    setScanning(true);
    try {
      await api.triggerAlertScan();
      toast("Alert scan triggered", "info");
      setTimeout(() => load(), 3000);
    } catch {
      toast("Failed to trigger scan", "error");
    } finally {
      setScanning(false);
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold">
          Alerts {total > 0 && <span className="text-base font-normal text-gray-400">{total}</span>}
        </h2>
        <button
          onClick={handleScan}
          disabled={scanning}
          className="px-4 py-2 text-sm rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {scanning ? "Scanning..." : "Scan Now"}
        </button>
      </div>

      {loading ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="rounded-xl p-5 border border-gray-100 dark:border-gray-700 bg-white dark:bg-gray-800 space-y-3">
              <div className="flex items-center gap-3">
                <Skeleton className="h-6 w-14 rounded-full" />
                <Skeleton className="h-6 w-20 rounded-full" />
              </div>
              <Skeleton className="h-4 w-40" />
              <Skeleton className="h-3 w-full" />
            </div>
          ))}
        </div>
      ) : alerts.length === 0 ? (
        <div className="bg-white dark:bg-gray-800 rounded-xl p-8 shadow-sm border border-gray-100 dark:border-gray-700 text-center">
          <p className="text-gray-400 text-sm">No alerts yet. Alerts will be generated after data ingestion.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {alerts.map((alert) => (
            <div
              key={alert.id}
              onClick={() => !alert.is_read && handleMarkRead(alert.id)}
              className={`rounded-xl p-5 border shadow-sm transition-colors ${
                alert.is_read
                  ? "bg-gray-50 dark:bg-gray-800/50 opacity-60"
                  : "bg-white dark:bg-gray-800 cursor-pointer hover:border-blue-200 dark:hover:border-blue-700"
              } ${alert.is_read ? "border-gray-100 dark:border-gray-700" : "border-gray-100 dark:border-gray-700"}`}
            >
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-3">
                  <span
                    className={`text-xs font-medium px-2 py-1 rounded-full border ${
                      severityStyles[alert.severity] || severityStyles.low
                    }`}
                  >
                    {alert.severity.toUpperCase()}
                  </span>
                  <span className="text-xs font-medium text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/30 px-2 py-1 rounded-full">
                    {typeLabels[alert.alert_type] || alert.alert_type}
                  </span>
                  {!alert.is_read && (
                    <span className="w-2 h-2 rounded-full bg-blue-500" />
                  )}
                </div>
                <span className="text-xs text-gray-400">
                  {new Date(alert.created_at).toLocaleDateString()}
                </span>
              </div>
              <p className="font-semibold text-gray-900 dark:text-gray-100">{alert.player_name}</p>
              <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">{alert.message}</p>
            </div>
          ))}
        </div>
      )}

      {pages > 1 && (
        <div className="flex justify-center gap-2 mt-6">
          <button
            disabled={page <= 1}
            onClick={() => setPage(page - 1)}
            className="px-3 py-1 text-xs rounded border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 disabled:opacity-40"
          >
            Prev
          </button>
          <span className="px-3 py-1 text-xs text-gray-600 dark:text-gray-400">
            Page {page} of {pages}
          </span>
          <button
            disabled={page >= pages}
            onClick={() => setPage(page + 1)}
            className="px-3 py-1 text-xs rounded border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
