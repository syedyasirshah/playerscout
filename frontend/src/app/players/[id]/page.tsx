"use client";

import { useState, useEffect, useCallback } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import type { Player, Tag, PlayerDashboard, DashboardFilters } from "@/types";
import DashboardFiltersBar from "@/components/players/DashboardFilters";
import PerformanceChart from "@/components/charts/PerformanceChart";
import PlayerMetrics from "@/components/players/PlayerMetrics";
import MatchHistory from "@/components/players/MatchHistory";
import PerformancePredictionCard from "@/components/players/PerformancePredictionCard";
import { SkeletonProfile, SkeletonChart, SkeletonMetrics, SkeletonTable } from "@/components/ui/Skeleton";
import { useToast } from "@/components/ui/Toast";

function formatValue(value: number): string {
  if (value >= 1_000_000) return `€${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `€${(value / 1_000).toFixed(0)}K`;
  return `€${value}`;
}

export default function PlayerDetailPage() {
  const params = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const playerId = Number(params.id);

  const [player, setPlayer] = useState<Player | null>(null);
  const [allTags, setAllTags] = useState<Tag[]>([]);
  const [dashboard, setDashboard] = useState<PlayerDashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [dashboardLoading, setDashboardLoading] = useState(true);
  const [error, setError] = useState("");

  const [filters, setFilters] = useState<DashboardFilters>({
    competition: searchParams.get("competition") || "",
    dateFrom: searchParams.get("from") || "",
    dateTo: searchParams.get("to") || "",
  });

  const { toast } = useToast();

  // Sync filters to URL
  useEffect(() => {
    const p = new URLSearchParams();
    if (filters.competition) p.set("competition", filters.competition);
    if (filters.dateFrom) p.set("from", filters.dateFrom);
    if (filters.dateTo) p.set("to", filters.dateTo);
    const qs = p.toString();
    router.replace(`/players/${playerId}${qs ? `?${qs}` : ""}`, { scroll: false });
  }, [filters, playerId, router]);

  useEffect(() => {
    setLoading(true);
    setDashboardLoading(true);
    Promise.all([
      api.getPlayerDashboard(playerId),
      api.getTags(),
    ])
      .then(([dash, tagsRes]) => {
        setDashboard(dash);
        setPlayer(dash.player);
        setAllTags(tagsRes.items);
      })
      .catch(() => setError("Player not found"))
      .finally(() => {
        setLoading(false);
        setDashboardLoading(false);
      });
  }, [playerId]);

  const loadDashboard = useCallback(() => {
    setDashboardLoading(true);
    api
      .getPlayerDashboard(playerId, {
        competition: filters.competition || undefined,
        date_from: filters.dateFrom || undefined,
        date_to: filters.dateTo || undefined,
      })
      .then((dash) => {
        setDashboard(dash);
        setPlayer(dash.player);
      })
      .catch(() => setDashboard(null))
      .finally(() => setDashboardLoading(false));
  }, [playerId, filters.competition, filters.dateFrom, filters.dateTo]);

  useEffect(() => {
    if (!loading) {
      loadDashboard();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters.competition, filters.dateFrom, filters.dateTo]);

  const handleTrackToggle = async () => {
    if (!player) return;
    const updated = player.is_tracked
      ? await api.untrackPlayer(player.id)
      : await api.trackPlayer(player.id);
    setPlayer(updated);
    toast(updated.is_tracked ? `${updated.name} is now tracked` : `${updated.name} untracked`);
  };

  const handleDelete = async () => {
    if (!confirm("Remove this player?")) return;
    await api.deletePlayer(playerId);
    router.push("/players");
  };

  const handleTagToggle = async (tagId: number) => {
    if (!player) return;
    const has = player.tags.some((t) => t.id === tagId);
    let updated: Player;
    const tag = allTags.find((t) => t.id === tagId);
    if (has) {
      updated = await api.removeTag(player.id, tagId);
      toast(tag ? `Removed tag "${tag.name}"` : "Tag removed");
    } else {
      const newIds = [...player.tags.map((t) => t.id), tagId];
      updated = await api.assignTags(player.id, newIds);
      toast(tag ? `Added tag "${tag.name}"` : "Tag added");
    }
    setPlayer(updated);
  };

  if (loading) return (
    <div className="space-y-6">
      <SkeletonProfile />
      <SkeletonChart />
      <SkeletonMetrics />
      <SkeletonTable rows={5} />
    </div>
  );
  if (error || !player) return <div className="text-center py-12 text-red-500">{error || "Not found"}</div>;

  return (
    <div className="space-y-6">
      <button onClick={() => router.push("/players")} className="text-sm text-blue-600 dark:text-blue-400 hover:underline block">
        &larr; Back to Players
      </button>

      {/* Player Profile Card */}
      <div className="bg-white dark:bg-gray-800 rounded-xl p-6 shadow-sm border border-gray-100 dark:border-gray-700">
        <div className="flex items-start gap-5">
          <div className="w-16 h-16 rounded-full bg-blue-100 dark:bg-blue-900/40 flex items-center justify-center text-2xl font-bold text-blue-600 dark:text-blue-400 shrink-0">
            {player.name.charAt(0)}
          </div>
          <div className="flex-1">
            <div className="flex items-center gap-3 mb-1">
              <h2 className="text-2xl font-bold">{player.name}</h2>
              {player.is_tracked && (
                <span className="text-xs bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400 px-2 py-1 rounded-full">Tracked</span>
              )}
            </div>
            <p className="text-gray-500 dark:text-gray-400">{player.position} · {player.current_club}</p>
            {player.league && <p className="text-sm text-gray-400 dark:text-gray-500">{player.league}</p>}
          </div>
          <div className="flex gap-2 shrink-0">
            <button onClick={handleTrackToggle}
              className={`px-4 py-2 text-sm rounded-lg transition-colors ${
                player.is_tracked
                  ? "bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-600"
                  : "bg-blue-600 text-white hover:bg-blue-700"
              }`}>
              {player.is_tracked ? "Untrack" : "Track"}
            </button>
            <button onClick={handleDelete}
              className="px-4 py-2 text-sm rounded-lg bg-red-50 dark:bg-red-900/30 text-red-600 dark:text-red-400 hover:bg-red-100 dark:hover:bg-red-900/50 transition-colors">
              Remove
            </button>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mt-6 pt-5 border-t border-gray-100 dark:border-gray-700">
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Age</p>
            <p className="text-sm font-medium">{player.age}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Nationality</p>
            <p className="text-sm font-medium">{player.nationality}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Position</p>
            <p className="text-sm font-medium">{player.position}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Market Value</p>
            <p className="text-sm font-medium">{formatValue(player.market_value)}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500 dark:text-gray-400">Contract End</p>
            <p className="text-sm font-medium">{player.contract_end || "N/A"}</p>
          </div>
        </div>

        <div className="mt-5 pt-5 border-t border-gray-100 dark:border-gray-700">
          <p className="text-xs font-medium text-gray-500 dark:text-gray-400 mb-2">Tags</p>
          <div className="flex flex-wrap gap-2">
            {allTags.map((tag) => {
              const active = player.tags.some((t) => t.id === tag.id);
              return (
                <button
                  key={tag.id}
                  onClick={() => handleTagToggle(tag.id)}
                  className={`text-xs px-3 py-1 rounded-full border transition-colors ${
                    active ? "text-white border-transparent" : "text-gray-600 dark:text-gray-400 border-gray-300 dark:border-gray-600 hover:border-gray-400 dark:hover:border-gray-500"
                  }`}
                  style={active ? { backgroundColor: tag.color } : {}}
                >
                  {tag.name}
                </button>
              );
            })}
            {allTags.length === 0 && (
              <span className="text-xs text-gray-400">No tags created yet — manage tags from the Players page</span>
            )}
          </div>
        </div>
      </div>

      <DashboardFiltersBar
        playerId={playerId}
        filters={filters}
        onFiltersChange={setFilters}
      />

      <PerformanceChart
        data={dashboard?.trend.points ?? []}
        loading={dashboardLoading}
      />

      <PlayerMetrics
        playerId={playerId}
        competition={filters.competition || undefined}
        dateFrom={filters.dateFrom || undefined}
        dateTo={filters.dateTo || undefined}
        data={dashboard?.metrics}
      />

      <MatchHistory
        playerId={playerId}
        globalCompetition={filters.competition || undefined}
        globalDateFrom={filters.dateFrom || undefined}
        globalDateTo={filters.dateTo || undefined}
      />

      <PerformancePredictionCard
        playerId={playerId}
        data={dashboard?.prediction}
      />
    </div>
  );
}
