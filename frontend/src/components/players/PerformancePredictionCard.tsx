"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { Skeleton } from "@/components/ui/Skeleton";
import type { PerformancePrediction } from "@/types";

interface Props {
  playerId: number;
  data?: PerformancePrediction | null;
}

function ratingColor(rating: number) {
  if (rating >= 7.5) return "bg-green-500";
  if (rating >= 6.0) return "bg-amber-500";
  return "bg-red-500";
}

function trendIcon(trend: string) {
  if (trend === "Rising") return "↑";
  if (trend === "Declining") return "↓";
  return "→";
}

function trendStyle(trend: string) {
  if (trend === "Rising") return "bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-400";
  if (trend === "Declining") return "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400";
  return "bg-gray-100 text-gray-700 dark:bg-gray-700 dark:text-gray-300";
}

export default function PerformancePredictionCard({ playerId, data }: Props) {
  const [prediction, setPrediction] = useState<PerformancePrediction | null>(data ?? null);
  const [loading, setLoading] = useState(!data && data !== null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    if (data !== undefined) {
      setPrediction(data);
      setLoading(false);
      setNotFound(!data);
      return;
    }
    setLoading(true);
    setNotFound(false);
    api
      .getPlayerPerformancePrediction(playerId)
      .then(setPrediction)
      .catch((err) => {
        if (err.status === 404) setNotFound(true);
        setPrediction(null);
      })
      .finally(() => setLoading(false));
  }, [playerId, data]);

  if (loading) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700 space-y-4">
        <Skeleton className="h-4 w-40" />
        <div className="flex items-start gap-6">
          <Skeleton className="w-20 h-20 rounded-full shrink-0" />
          <div className="flex-1 space-y-3">
            <Skeleton className="h-6 w-24 rounded-full" />
            <Skeleton className="h-2 w-full" />
            <Skeleton className="h-3 w-48" />
          </div>
        </div>
      </div>
    );
  }

  if (notFound || !prediction) {
    return (
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700 text-center">
        <p className="text-gray-400 text-sm">
          Insufficient match data for prediction. Train models and ensure the player has 10+ rated matches.
        </p>
      </div>
    );
  }

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
      <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-4">Performance Prediction</h3>

      <div className="flex items-start gap-6">
        <div className="text-center shrink-0">
          <div
            className={`w-20 h-20 rounded-full flex items-center justify-center text-white text-2xl font-bold ${ratingColor(prediction.predicted_rating)}`}
          >
            {prediction.predicted_rating.toFixed(1)}
          </div>
          <p className="text-[10px] text-gray-400 mt-1">Predicted Rating</p>
        </div>

        <div className="flex-1 space-y-3">
          <div className="flex items-center gap-3">
            <span
              className={`text-xs font-medium px-2 py-1 rounded-full ${trendStyle(prediction.trend)}`}
            >
              {trendIcon(prediction.trend)} {prediction.trend}
            </span>
            <span className="text-xs text-gray-400">
              Range: {prediction.predicted_rating_low.toFixed(1)} – {prediction.predicted_rating_high.toFixed(1)}
            </span>
          </div>

          <div>
            <div className="flex items-center justify-between text-xs mb-1">
              <span className="text-gray-600 dark:text-gray-400">Confidence</span>
              <span className="text-gray-400">{(prediction.confidence * 100).toFixed(0)}%</span>
            </div>
            <div className="w-full bg-gray-100 dark:bg-gray-700 rounded-full h-2">
              <div
                className="h-2 rounded-full bg-blue-500"
                style={{ width: `${prediction.confidence * 100}%` }}
              />
            </div>
          </div>

          <p className="text-[10px] text-gray-400">
            Model: {prediction.model_used} | Based on {prediction.matches_analyzed} matches
          </p>
        </div>
      </div>

      {prediction.similar_players.length > 0 && (
        <div className="mt-4 pt-4 border-t border-gray-100 dark:border-gray-700">
          <h4 className="text-xs font-semibold text-gray-600 dark:text-gray-400 mb-2">Similar Players</h4>
          <div className="flex flex-wrap gap-2">
            {prediction.similar_players.map((sp) => (
              <Link
                key={sp.id}
                href={`/players/${sp.id}`}
                className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-gray-50 dark:bg-gray-700/50 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors text-xs"
              >
                <span className="font-medium text-gray-900 dark:text-gray-100">{sp.name}</span>
                <span className="text-gray-400">{sp.position}</span>
                <span className="text-blue-500 dark:text-blue-400">{(sp.similarity_score * 100).toFixed(0)}%</span>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
