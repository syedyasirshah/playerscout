"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { SkeletonTable } from "@/components/ui/Skeleton";
import { useToast } from "@/components/ui/Toast";
import type { PredictionListItem } from "@/types";

const trendStyles: Record<string, string> = {
  Rising: "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400",
  Stable: "bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300",
  Declining: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400",
};

export default function PredictionsPage() {
  const [predictions, setPredictions] = useState<PredictionListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [training, setTraining] = useState(false);
  const [predicting, setPredicting] = useState(false);
  const { toast } = useToast();

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getPerformancePredictions({ page, size: 20 });
      setPredictions(res.items);
      setTotal(res.total);
      setPages(res.pages);
    } catch {
      setPredictions([]);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    load();
  }, [load]);

  const handleTrain = async () => {
    setTraining(true);
    try {
      await api.triggerMLTraining();
      toast("Model training started", "info");
    } catch {
      toast("Failed to start training", "error");
    } finally {
      setTraining(false);
    }
  };

  const handlePredict = async () => {
    setPredicting(true);
    try {
      await api.triggerBatchPrediction();
      toast("Batch prediction started", "info");
      setTimeout(() => load(), 5000);
    } catch {
      toast("Failed to start predictions", "error");
    } finally {
      setPredicting(false);
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold">Performance Predictions</h2>
          {total > 0 && (
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">{total} prediction{total !== 1 ? "s" : ""}</p>
          )}
        </div>
        <div className="flex gap-2">
          <button
            onClick={handleTrain}
            disabled={training}
            className="px-4 py-2 text-sm rounded-lg border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700 disabled:opacity-50 transition-colors"
          >
            {training ? "Training..." : "Train Models"}
          </button>
          <button
            onClick={handlePredict}
            disabled={predicting}
            className="px-4 py-2 text-sm rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            {predicting ? "Running..." : "Run Predictions"}
          </button>
        </div>
      </div>

      {loading ? (
        <SkeletonTable rows={8} />
      ) : predictions.length === 0 ? (
        <div className="bg-white dark:bg-gray-800 rounded-xl p-8 shadow-sm border border-gray-100 dark:border-gray-700 text-center">
          <p className="text-gray-400 text-sm mb-2">No predictions yet.</p>
          <p className="text-gray-400 text-xs">
            Train models first, then run predictions to generate results for tracked players.
          </p>
        </div>
      ) : (
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-sm border border-gray-100 dark:border-gray-700 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200 dark:border-gray-700 text-left bg-gray-50 dark:bg-gray-700/50">
                  <th className="px-4 py-3 font-medium text-gray-500 dark:text-gray-400">Player</th>
                  <th className="px-4 py-3 font-medium text-gray-500 dark:text-gray-400">Position</th>
                  <th className="px-4 py-3 font-medium text-gray-500 dark:text-gray-400">Club</th>
                  <th className="px-4 py-3 font-medium text-gray-500 dark:text-gray-400 text-center">Predicted Rating</th>
                  <th className="px-4 py-3 font-medium text-gray-500 dark:text-gray-400 text-center">Trend</th>
                  <th className="px-4 py-3 font-medium text-gray-500 dark:text-gray-400 text-center">Confidence</th>
                  <th className="px-4 py-3 font-medium text-gray-500 dark:text-gray-400">Last Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100 dark:divide-gray-700">
                {predictions.map((pred) => (
                  <tr key={pred.player_id} className="hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
                    <td className="px-4 py-3">
                      <Link
                        href={`/players/${pred.player_id}`}
                        className="font-medium text-gray-900 dark:text-gray-100 hover:text-blue-600 dark:hover:text-blue-400"
                      >
                        {pred.player_name}
                      </Link>
                    </td>
                    <td className="px-4 py-3 text-gray-600 dark:text-gray-400">{pred.position}</td>
                    <td className="px-4 py-3 text-gray-600 dark:text-gray-400">{pred.current_club}</td>
                    <td className="px-4 py-3 text-center">
                      <span className="font-semibold">{pred.predicted_rating.toFixed(1)}</span>
                    </td>
                    <td className="px-4 py-3 text-center">
                      <span
                        className={`text-xs font-medium px-2 py-1 rounded-full ${
                          trendStyles[pred.trend] || trendStyles.Stable
                        }`}
                      >
                        {pred.trend}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-center">
                      <div className="flex items-center justify-center gap-2">
                        <div className="w-16 bg-gray-100 dark:bg-gray-700 rounded-full h-1.5">
                          <div
                            className="h-1.5 rounded-full bg-blue-500"
                            style={{ width: `${pred.confidence * 100}%` }}
                          />
                        </div>
                        <span className="text-xs text-gray-500 dark:text-gray-400">
                          {(pred.confidence * 100).toFixed(0)}%
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-400">
                      {new Date(pred.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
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
