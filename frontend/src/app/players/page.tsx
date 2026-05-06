"use client";

import { useState, useEffect, useCallback, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { Player } from "@/types";
import PlayerCard from "@/components/players/PlayerCard";
import AddPlayerModal from "@/components/players/AddPlayerModal";
import TagManager from "@/components/players/TagManager";
import { SkeletonCard } from "@/components/ui/Skeleton";

export default function PlayersPage() {
  return (
    <Suspense fallback={<div className="text-center py-12 text-gray-400">Loading...</div>}>
      <PlayersContent />
    </Suspense>
  );
}

function PlayersContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const queryParam = searchParams.get("q") || "";
  const posParam = searchParams.get("position") || "";
  const trackedParam = searchParams.get("tracked") === "true";
  const pageParam = parseInt(searchParams.get("page") || "1", 10);

  const [players, setPlayers] = useState<Player[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(pageParam);
  const [pages, setPages] = useState(1);
  const [position, setPosition] = useState(posParam);
  const [trackedOnly, setTrackedOnly] = useState(trackedParam);
  const [search, setSearch] = useState(queryParam);
  const [loading, setLoading] = useState(true);
  const [addOpen, setAddOpen] = useState(false);
  const [tagsOpen, setTagsOpen] = useState(false);
  const [ratings, setRatings] = useState<Map<number, number>>(new Map());

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.getPlayers({
        page,
        size: 20,
        position: position || undefined,
        tracked: trackedOnly || undefined,
        q: search || undefined,
      });
      setPlayers(res.items);
      setTotal(res.total);
      setPages(res.pages);
    } catch {
      setPlayers([]);
    } finally {
      setLoading(false);
    }
  }, [page, position, trackedOnly, search]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    if (players.length === 0) return;
    const fetchRatings = async () => {
      const results = await Promise.allSettled(
        players.map((p) => api.getPlayerMetrics(p.id))
      );
      const map = new Map<number, number>();
      results.forEach((r, i) => {
        if (r.status === "fulfilled" && r.value?.composite_rating?.overall) {
          map.set(players[i].id, r.value.composite_rating.overall);
        }
      });
      setRatings(map);
    };
    fetchRatings();
  }, [players]);

  useEffect(() => {
    setSearch(queryParam);
    setPosition(posParam);
    setTrackedOnly(trackedParam);
    setPage(pageParam || 1);
  }, [queryParam, posParam, trackedParam, pageParam]);

  // Sync filters to URL
  useEffect(() => {
    const params = new URLSearchParams();
    if (search) params.set("q", search);
    if (position) params.set("position", position);
    if (trackedOnly) params.set("tracked", "true");
    if (page > 1) params.set("page", String(page));
    const qs = params.toString();
    router.replace(qs ? `?${qs}` : "/players", { scroll: false });
  }, [search, position, trackedOnly, page, router]);

  const handleTrack = async (id: number) => {
    await api.trackPlayer(id);
    load();
  };

  const handleUntrack = async (id: number) => {
    await api.untrackPlayer(id);
    load();
  };

  const handleDelete = async (id: number) => {
    if (!confirm("Remove this player?")) return;
    await api.deletePlayer(id);
    load();
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    load();
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold">Players</h2>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">{total} player{total !== 1 ? "s" : ""}</p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setTagsOpen(true)}
            className="px-4 py-2 text-sm rounded-lg border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-700 transition-colors">
            Manage Tags
          </button>
          <button onClick={() => setAddOpen(true)}
            className="px-4 py-2 text-sm rounded-lg bg-blue-600 text-white hover:bg-blue-700 transition-colors">
            + Add Player
          </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-3 mb-6">
        <form onSubmit={handleSearch} className="flex-1 min-w-[200px]">
          <input
            type="text"
            placeholder="Search by name, club, nationality..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full px-4 py-2 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 placeholder-gray-400 dark:placeholder-gray-500 text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </form>
        <select value={position} onChange={(e) => { setPosition(e.target.value); setPage(1); }}
          className="px-3 py-2 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-gray-100 text-sm">
          <option value="">All Positions</option>
          {["GK","CB","LB","RB","CDM","CM","CAM","LW","RW","ST"].map((p) => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
        <button
          onClick={() => { setTrackedOnly(!trackedOnly); setPage(1); }}
          className={`px-3 py-2 rounded-lg border text-sm transition-colors ${
            trackedOnly ? "bg-blue-50 dark:bg-blue-900/30 border-blue-300 dark:border-blue-700 text-blue-700 dark:text-blue-400" : "border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400"
          }`}
        >
          Tracked Only
        </button>
      </div>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      ) : players.length === 0 ? (
        <div className="text-center py-12">
          <p className="text-gray-400 mb-2">No players found</p>
          <button onClick={() => setAddOpen(true)} className="text-sm text-blue-600 dark:text-blue-400 hover:underline">
            Add your first player
          </button>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {players.map((player) => (
              <PlayerCard
                key={player.id}
                player={player}
                rating={ratings.get(player.id)}
                onTrack={handleTrack}
                onUntrack={handleUntrack}
                onDelete={handleDelete}
              />
            ))}
          </div>

          {pages > 1 && (
            <div className="flex justify-center gap-2 mt-6">
              <button disabled={page <= 1} onClick={() => setPage(page - 1)}
                className="px-3 py-1 text-sm rounded border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 disabled:opacity-40">
                Prev
              </button>
              <span className="px-3 py-1 text-sm text-gray-600 dark:text-gray-400">
                Page {page} of {pages}
              </span>
              <button disabled={page >= pages} onClick={() => setPage(page + 1)}
                className="px-3 py-1 text-sm rounded border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 disabled:opacity-40">
                Next
              </button>
            </div>
          )}
        </>
      )}

      <AddPlayerModal open={addOpen} onClose={() => setAddOpen(false)} onCreated={load} />
      <TagManager open={tagsOpen} onClose={() => setTagsOpen(false)} />
    </div>
  );
}
