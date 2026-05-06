import Link from "next/link";
import { Player } from "@/types";

interface Props {
  player: Player;
  rating?: number;
  onTrack?: (id: number) => void;
  onUntrack?: (id: number) => void;
  onDelete?: (id: number) => void;
}

function formatValue(value: number): string {
  if (value >= 1_000_000) return `€${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `€${(value / 1_000).toFixed(0)}K`;
  return `€${value}`;
}

function ratingBadgeColor(score: number) {
  if (score >= 75) return "bg-green-500";
  if (score >= 50) return "bg-amber-500";
  return "bg-red-400";
}

export default function PlayerCard({ player, rating, onTrack, onUntrack, onDelete }: Props) {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-xl p-5 shadow-sm border border-gray-100 dark:border-gray-700 hover:shadow-md transition-shadow relative">
      {rating != null && rating > 0 && (
        <div
          className={`absolute top-3 right-3 w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold ${ratingBadgeColor(rating)}`}
        >
          {rating}
        </div>
      )}
      <div className="flex items-center gap-4">
        <Link
          href={`/players/${player.id}`}
          className="w-12 h-12 rounded-full bg-blue-100 dark:bg-blue-900/40 flex items-center justify-center text-xl font-bold text-blue-600 dark:text-blue-400 shrink-0"
        >
          {player.name.charAt(0)}
        </Link>
        <div className="flex-1 min-w-0">
          <Link href={`/players/${player.id}`} className="font-semibold text-gray-900 dark:text-gray-100 truncate block hover:text-blue-600 dark:hover:text-blue-400">
            {player.name}
          </Link>
          <p className="text-sm text-gray-500 dark:text-gray-400">
            {player.position} · {player.current_club}
          </p>
          {player.league && (
            <p className="text-xs text-gray-400 dark:text-gray-500">{player.league}</p>
          )}
        </div>
      </div>

      {player.tags.length > 0 && (
        <div className="flex flex-wrap gap-1 mt-3">
          {player.tags.map((tag) => (
            <span
              key={tag.id}
              className="text-[10px] font-medium px-2 py-0.5 rounded-full text-white"
              style={{ backgroundColor: tag.color }}
            >
              {tag.name}
            </span>
          ))}
        </div>
      )}

      <div className="grid grid-cols-3 gap-3 mt-4 text-center">
        <div>
          <p className="text-xs text-gray-500 dark:text-gray-400">Age</p>
          <p className="text-sm font-medium">{player.age}</p>
        </div>
        <div>
          <p className="text-xs text-gray-500 dark:text-gray-400">Nation</p>
          <p className="text-sm font-medium">{player.nationality}</p>
        </div>
        <div>
          <p className="text-xs text-gray-500 dark:text-gray-400">Value</p>
          <p className="text-sm font-medium">{formatValue(player.market_value)}</p>
        </div>
      </div>

      <div className="flex gap-2 mt-4 pt-3 border-t border-gray-100 dark:border-gray-700">
        {player.is_tracked ? (
          <button
            onClick={() => onUntrack?.(player.id)}
            className="flex-1 text-xs py-1.5 rounded-lg bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
          >
            Untrack
          </button>
        ) : (
          <button
            onClick={() => onTrack?.(player.id)}
            className="flex-1 text-xs py-1.5 rounded-lg bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 hover:bg-blue-100 dark:hover:bg-blue-900/50 transition-colors"
          >
            Track
          </button>
        )}
        <button
          onClick={() => onDelete?.(player.id)}
          className="text-xs py-1.5 px-3 rounded-lg bg-red-50 dark:bg-red-900/30 text-red-600 dark:text-red-400 hover:bg-red-100 dark:hover:bg-red-900/50 transition-colors"
        >
          Remove
        </button>
      </div>
    </div>
  );
}
