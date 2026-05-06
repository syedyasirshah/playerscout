"use client";

import { useState, useEffect } from "react";
import { api } from "@/lib/api";
import type { DashboardFilters as Filters } from "@/types";

interface Props {
  playerId: number;
  filters: Filters;
  onFiltersChange: (filters: Filters) => void;
}

export default function DashboardFilters({ playerId, filters, onFiltersChange }: Props) {
  const [competitions, setCompetitions] = useState<string[]>([]);

  useEffect(() => {
    api.getPlayerCompetitions(playerId).then(setCompetitions).catch(() => {});
  }, [playerId]);

  const hasFilters = filters.competition || filters.dateFrom || filters.dateTo;

  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl p-4 shadow-sm border border-gray-100 dark:border-gray-700">
      <div className="flex items-center flex-wrap gap-3">
        <span className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide">Filters</span>
        <select
          value={filters.competition}
          onChange={(e) => onFiltersChange({ ...filters, competition: e.target.value })}
          className="px-3 py-1.5 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 text-xs"
        >
          <option value="">All Competitions</option>
          {competitions.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
        <div className="flex items-center gap-1.5">
          <span className="text-xs text-gray-400">From</span>
          <input
            type="date"
            value={filters.dateFrom}
            onChange={(e) => onFiltersChange({ ...filters, dateFrom: e.target.value })}
            className="px-3 py-1.5 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 text-xs"
          />
        </div>
        <div className="flex items-center gap-1.5">
          <span className="text-xs text-gray-400">To</span>
          <input
            type="date"
            value={filters.dateTo}
            onChange={(e) => onFiltersChange({ ...filters, dateTo: e.target.value })}
            className="px-3 py-1.5 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 text-xs"
          />
        </div>
        {hasFilters && (
          <button
            onClick={() => onFiltersChange({ competition: "", dateFrom: "", dateTo: "" })}
            className="text-xs text-blue-600 dark:text-blue-400 hover:underline"
          >
            Clear all
          </button>
        )}
      </div>
    </div>
  );
}
