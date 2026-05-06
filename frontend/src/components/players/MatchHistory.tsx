"use client";

import { useState, useEffect, useCallback } from "react";
import { api } from "@/lib/api";
import { SkeletonTable } from "@/components/ui/Skeleton";
import type { MatchStats, PlayerSeasonSummary } from "@/types";

interface Props {
  playerId: number;
  globalCompetition?: string;
  globalDateFrom?: string;
  globalDateTo?: string;
}

type StatTab = "attacking" | "passing" | "defensive" | "discipline";

export default function MatchHistory({ playerId, globalCompetition, globalDateFrom, globalDateTo }: Props) {
  const [matches, setMatches] = useState<MatchStats[]>([]);
  const [summary, setSummary] = useState<PlayerSeasonSummary | null>(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<StatTab>("attacking");

  const [opponent, setOpponent] = useState("");
  const [venue, setVenue] = useState("");

  const effComp = globalCompetition || "";
  const effDateFrom = globalDateFrom || "";
  const effDateTo = globalDateTo || "";

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [matchRes, summaryRes] = await Promise.all([
        api.getPlayerMatches(playerId, {
          page,
          size: 15,
          competition: effComp || undefined,
          opponent: opponent || undefined,
          date_from: effDateFrom || undefined,
          date_to: effDateTo || undefined,
          venue: venue || undefined,
        }),
        api.getPlayerMatchSummary(playerId, {
          competition: effComp || undefined,
          date_from: effDateFrom || undefined,
          date_to: effDateTo || undefined,
        }),
      ]);
      setMatches(matchRes.items);
      setTotal(matchRes.total);
      setPages(matchRes.pages);
      setSummary(summaryRes);
    } catch {
      setMatches([]);
    } finally {
      setLoading(false);
    }
  }, [playerId, page, effComp, opponent, effDateFrom, effDateTo, venue]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    setPage(1);
  }, [effComp, opponent, effDateFrom, effDateTo, venue]);

  const tabs: { key: StatTab; label: string }[] = [
    { key: "attacking", label: "Attacking" },
    { key: "passing", label: "Passing" },
    { key: "defensive", label: "Defensive" },
    { key: "discipline", label: "Discipline" },
  ];

  return (
    <div className="space-y-6">
      {summary && summary.matches_played > 0 && (
        <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700">
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">
            Season Summary {effComp && `— ${effComp}`}
          </h3>
          <div className="grid grid-cols-3 md:grid-cols-7 gap-3 text-center">
            <StatBox label="Matches" value={summary.matches_played} />
            <StatBox label="Minutes" value={summary.total_minutes} />
            <StatBox label="Goals" value={summary.total_goals} />
            <StatBox label="Assists" value={summary.total_assists} />
            <StatBox label="Avg Rating" value={summary.avg_rating || "-"} />
            <StatBox label="Avg xG" value={summary.avg_xg ?? "-"} />
            <StatBox label="Pass %" value={summary.avg_pass_accuracy ? `${summary.avg_pass_accuracy}%` : "-"} />
          </div>
        </div>
      )}

      <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700">
        <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">
          Match History ({total} match{total !== 1 ? "es" : ""})
        </h3>
        <div className="flex flex-wrap gap-3 mb-4">
          <input
            type="text"
            placeholder="Opponent..."
            value={opponent}
            onChange={(e) => setOpponent(e.target.value)}
            className="px-3 py-1.5 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 placeholder-gray-400 dark:placeholder-gray-500 text-xs w-36"
          />
          <select
            value={venue}
            onChange={(e) => setVenue(e.target.value)}
            className="px-3 py-1.5 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 text-xs"
          >
            <option value="">All Venues</option>
            <option value="HOME">Home</option>
            <option value="AWAY">Away</option>
          </select>
          {(opponent || venue) && (
            <button
              onClick={() => { setOpponent(""); setVenue(""); }}
              className="text-xs text-blue-600 dark:text-blue-400 hover:underline"
            >
              Clear filters
            </button>
          )}
        </div>

        <div className="flex gap-1 mb-3 border-b border-gray-100 dark:border-gray-700">
          {tabs.map((t) => (
            <button
              key={t.key}
              onClick={() => setActiveTab(t.key)}
              className={`px-3 py-2 text-xs font-medium transition-colors border-b-2 -mb-px ${
                activeTab === t.key
                  ? "border-blue-600 text-blue-600 dark:text-blue-400 dark:border-blue-400"
                  : "border-transparent text-gray-500 dark:text-gray-400 hover:text-gray-700 dark:hover:text-gray-300"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        {loading ? (
          <SkeletonTable rows={5} />
        ) : matches.length === 0 ? (
          <p className="text-sm text-gray-400 py-4 text-center">No match data available</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-gray-200 dark:border-gray-700 text-left text-gray-500 dark:text-gray-400">
                  <th className="pb-2 pr-3 font-medium">Date</th>
                  <th className="pb-2 pr-3 font-medium">Opponent</th>
                  <th className="pb-2 pr-3 font-medium">Comp</th>
                  <th className="pb-2 pr-2 font-medium">V</th>
                  <th className="pb-2 pr-2 font-medium">Result</th>
                  <th className="pb-2 pr-2 font-medium">Min</th>
                  {activeTab === "attacking" && (
                    <>
                      <th className="pb-2 pr-2 font-medium">G</th>
                      <th className="pb-2 pr-2 font-medium">A</th>
                      <th className="pb-2 pr-2 font-medium">xG</th>
                      <th className="pb-2 pr-2 font-medium">xA</th>
                      <th className="pb-2 pr-2 font-medium">Shots</th>
                      <th className="pb-2 pr-2 font-medium">SoT</th>
                      <th className="pb-2 pr-2 font-medium">Drb</th>
                    </>
                  )}
                  {activeTab === "passing" && (
                    <>
                      <th className="pb-2 pr-2 font-medium">Pass%</th>
                      <th className="pb-2 pr-2 font-medium">Cmp/Att</th>
                      <th className="pb-2 pr-2 font-medium">KP</th>
                      <th className="pb-2 pr-2 font-medium">Crs</th>
                      <th className="pb-2 pr-2 font-medium">LB</th>
                      <th className="pb-2 pr-2 font-medium">Tch</th>
                    </>
                  )}
                  {activeTab === "defensive" && (
                    <>
                      <th className="pb-2 pr-2 font-medium">Tkl</th>
                      <th className="pb-2 pr-2 font-medium">Int</th>
                      <th className="pb-2 pr-2 font-medium">Clr</th>
                      <th className="pb-2 pr-2 font-medium">Blk</th>
                      <th className="pb-2 pr-2 font-medium">AerW</th>
                      <th className="pb-2 pr-2 font-medium">AerL</th>
                    </>
                  )}
                  {activeTab === "discipline" && (
                    <>
                      <th className="pb-2 pr-2 font-medium">YC</th>
                      <th className="pb-2 pr-2 font-medium">RC</th>
                      <th className="pb-2 pr-2 font-medium">Fls</th>
                      <th className="pb-2 pr-2 font-medium">FD</th>
                    </>
                  )}
                  <th className="pb-2 font-medium">Rtg</th>
                </tr>
              </thead>
              <tbody>
                {matches.map((m) => (
                  <tr key={m.id} className="border-b border-gray-50 dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-700/50">
                    <td className="py-2 pr-3 text-gray-600 dark:text-gray-400 whitespace-nowrap">{m.match_date}</td>
                    <td className="py-2 pr-3 font-medium text-gray-800 dark:text-gray-200 whitespace-nowrap max-w-[140px] truncate">{m.opponent}</td>
                    <td className="py-2 pr-3 text-gray-500 dark:text-gray-400 whitespace-nowrap max-w-[120px] truncate">{m.competition}</td>
                    <td className="py-2 pr-2 text-gray-500 dark:text-gray-400">{m.venue === "HOME" ? "H" : m.venue === "AWAY" ? "A" : "-"}</td>
                    <td className="py-2 pr-2 font-medium">{m.result || "-"}</td>
                    <td className="py-2 pr-2">{m.minutes_played}</td>
                    {activeTab === "attacking" && (
                      <>
                        <td className="py-2 pr-2 font-medium">{m.goals || "-"}</td>
                        <td className="py-2 pr-2 font-medium">{m.assists || "-"}</td>
                        <td className="py-2 pr-2">{m.xg != null ? m.xg.toFixed(2) : "-"}</td>
                        <td className="py-2 pr-2">{m.xa != null ? m.xa.toFixed(2) : "-"}</td>
                        <td className="py-2 pr-2">{m.shots || "-"}</td>
                        <td className="py-2 pr-2">{m.shots_on_target || "-"}</td>
                        <td className="py-2 pr-2">{m.dribbles_completed || "-"}</td>
                      </>
                    )}
                    {activeTab === "passing" && (
                      <>
                        <td className="py-2 pr-2">{m.pass_accuracy ? `${m.pass_accuracy}%` : "-"}</td>
                        <td className="py-2 pr-2">{m.passes_attempted ? `${m.passes_completed}/${m.passes_attempted}` : "-"}</td>
                        <td className="py-2 pr-2">{m.key_passes || "-"}</td>
                        <td className="py-2 pr-2">{m.crosses || "-"}</td>
                        <td className="py-2 pr-2">{m.long_balls || "-"}</td>
                        <td className="py-2 pr-2">{m.touches || "-"}</td>
                      </>
                    )}
                    {activeTab === "defensive" && (
                      <>
                        <td className="py-2 pr-2">{m.tackles || "-"}</td>
                        <td className="py-2 pr-2">{m.interceptions || "-"}</td>
                        <td className="py-2 pr-2">{m.clearances || "-"}</td>
                        <td className="py-2 pr-2">{m.blocks || "-"}</td>
                        <td className="py-2 pr-2">{m.aerial_duels_won || "-"}</td>
                        <td className="py-2 pr-2">{m.aerial_duels_lost || "-"}</td>
                      </>
                    )}
                    {activeTab === "discipline" && (
                      <>
                        <td className="py-2 pr-2">{m.yellow_cards ? <span className="inline-block w-3 h-4 bg-yellow-400 rounded-sm" /> : "-"}</td>
                        <td className="py-2 pr-2">{m.red_cards ? <span className="inline-block w-3 h-4 bg-red-500 rounded-sm" /> : "-"}</td>
                        <td className="py-2 pr-2">{m.fouls_committed || "-"}</td>
                        <td className="py-2 pr-2">{m.fouls_drawn || "-"}</td>
                      </>
                    )}
                    <td className="py-2">
                      {m.rating > 0 ? (
                        <span className={`font-medium ${m.rating >= 7.5 ? "text-green-600" : m.rating >= 6.0 ? "text-gray-800 dark:text-gray-200" : "text-red-600"}`}>
                          {m.rating.toFixed(1)}
                        </span>
                      ) : "-"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {pages > 1 && (
          <div className="flex justify-center gap-2 mt-4 pt-3 border-t border-gray-100 dark:border-gray-700">
            <button disabled={page <= 1} onClick={() => setPage(page - 1)}
              className="px-3 py-1 text-xs rounded border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 disabled:opacity-40">
              Prev
            </button>
            <span className="px-3 py-1 text-xs text-gray-600 dark:text-gray-400">
              Page {page} of {pages}
            </span>
            <button disabled={page >= pages} onClick={() => setPage(page + 1)}
              className="px-3 py-1 text-xs rounded border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-400 disabled:opacity-40">
              Next
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function StatBox({ label, value }: { label: string; value: string | number }) {
  return (
    <div>
      <p className="text-[10px] text-gray-500 dark:text-gray-400">{label}</p>
      <p className="text-sm font-semibold">{value}</p>
    </div>
  );
}
