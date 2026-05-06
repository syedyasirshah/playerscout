"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import { Skeleton } from "@/components/ui/Skeleton";
import { useToast } from "@/components/ui/Toast";
import type { IngestionLog } from "@/types";

const COMPETITIONS = [
  { code: "PL", name: "Premier League" },
  { code: "BL1", name: "Bundesliga" },
  { code: "SA", name: "Serie A" },
  { code: "PD", name: "La Liga" },
  { code: "FL1", name: "Ligue 1" },
  { code: "CL", name: "Champions League" },
];

const statusColors: Record<string, string> = {
  completed: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400",
  running: "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400",
  failed: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400",
  queued: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900/30 dark:text-yellow-400",
};

export default function IngestionPanel() {
  const [logs, setLogs] = useState<IngestionLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState<string | null>(null);
  const { toast } = useToast();

  const loadLogs = async () => {
    try {
      const res = await api.getIngestionLogs({ size: 10 });
      setLogs(res.items);
    } catch {
      // API not available
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, []);

  const handleTriggerCompetition = async (code: string) => {
    setTriggering(code);
    try {
      await api.triggerCompetitionIngestion(code);
      toast(`Ingestion started for ${code}`, "info");
      setTimeout(loadLogs, 2000);
    } catch {
      toast("Failed to trigger ingestion", "error");
    } finally {
      setTriggering(null);
    }
  };

  const handleTriggerAll = async () => {
    setTriggering("ALL");
    try {
      await api.triggerAllIngestion();
      toast("Full ingestion started", "info");
      setTimeout(loadLogs, 2000);
    } catch {
      toast("Failed to trigger ingestion", "error");
    } finally {
      setTriggering(null);
    }
  };

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold">Data Ingestion</h3>
        <button
          onClick={handleTriggerAll}
          disabled={triggering !== null}
          className="text-xs px-3 py-1.5 rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {triggering === "ALL" ? "Running..." : "Ingest All"}
        </button>
      </div>

      <div className="flex flex-wrap gap-2 mb-5">
        {COMPETITIONS.map((comp) => (
          <button
            key={comp.code}
            onClick={() => handleTriggerCompetition(comp.code)}
            disabled={triggering !== null}
            className="text-xs px-3 py-1.5 rounded-lg border border-gray-200 dark:border-gray-600 text-gray-600 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50 transition-colors"
          >
            {triggering === comp.code ? "..." : comp.name}
          </button>
        ))}
      </div>

      <div className="border-t border-gray-100 dark:border-gray-700 pt-4">
        <h4 className="text-sm font-medium text-gray-500 dark:text-gray-400 mb-3">Recent Jobs</h4>
        {loading ? (
          <div className="space-y-2">
            {Array.from({ length: 3 }).map((_, i) => (
              <div key={i} className="flex items-center justify-between py-2">
                <div className="flex items-center gap-2">
                  <Skeleton className="h-4 w-16 rounded" />
                  <Skeleton className="h-4 w-32" />
                </div>
                <Skeleton className="h-4 w-24" />
              </div>
            ))}
          </div>
        ) : logs.length === 0 ? (
          <p className="text-sm text-gray-400">No ingestion jobs yet. Trigger one above.</p>
        ) : (
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {logs.map((log) => (
              <div key={log.id} className="flex items-center justify-between text-xs py-2 border-b border-gray-50 dark:border-gray-700 last:border-0">
                <div className="flex items-center gap-2 min-w-0">
                  <span className={`px-1.5 py-0.5 rounded text-[10px] font-medium ${statusColors[log.status] || "bg-gray-100 text-gray-600 dark:bg-gray-700 dark:text-gray-400"}`}>
                    {log.status}
                  </span>
                  <span className="text-gray-700 dark:text-gray-300 font-medium truncate">{log.job_type}</span>
                </div>
                <div className="flex items-center gap-3 text-gray-400 shrink-0">
                  <span>+{log.records_created} / ~{log.records_updated}</span>
                  <span>{new Date(log.started_at).toLocaleString()}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
