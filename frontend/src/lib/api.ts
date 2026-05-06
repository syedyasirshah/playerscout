import type {
  Player,
  PlayerCreate,
  PlayerUpdate,
  PlayerSeasonSummary,
  PlayerDashboard,
  Tag,
  Team,
  Competition,
  Match,
  PaginatedResponse,
  BreakoutAlert,
  DashboardStats,
  IngestionLog,
  MatchStats,
  MatchTrendResponse,
  PlayerMetrics,
  PerformanceTrend,
  ValuePrediction,
  PerformancePrediction,
  PredictionListItem,
  SimilarPlayer,
} from "@/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!res.ok) {
    const body = await res.text();
    throw new ApiError(res.status, body || res.statusText);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  // Players
  getPlayers: (params?: {
    page?: number;
    size?: number;
    position?: string;
    tracked?: boolean;
    q?: string;
  }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    if (params?.position) p.set("position", params.position);
    if (params?.tracked) p.set("tracked", "true");
    if (params?.q) p.set("q", params.q);
    return request<PaginatedResponse<Player>>(`/players?${p.toString()}`);
  },

  getPlayer: (id: number) => request<Player>(`/players/${id}`),

  getPlayerDashboard: (id: number, params?: {
    competition?: string;
    date_from?: string;
    date_to?: string;
  }) => {
    const p = new URLSearchParams();
    if (params?.competition) p.set("competition", params.competition);
    if (params?.date_from) p.set("date_from", params.date_from);
    if (params?.date_to) p.set("date_to", params.date_to);
    return request<PlayerDashboard>(`/players/${id}/dashboard?${p.toString()}`);
  },

  createPlayer: (data: PlayerCreate) =>
    request<Player>("/players", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  updatePlayer: (id: number, data: PlayerUpdate) =>
    request<Player>(`/players/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),

  deletePlayer: (id: number) =>
    request<void>(`/players/${id}`, { method: "DELETE" }),

  trackPlayer: (id: number) =>
    request<Player>(`/players/${id}/track`, { method: "POST" }),

  untrackPlayer: (id: number) =>
    request<Player>(`/players/${id}/untrack`, { method: "POST" }),

  assignTags: (playerId: number, tagIds: number[]) =>
    request<Player>(`/players/${playerId}/tags`, {
      method: "PUT",
      body: JSON.stringify(tagIds),
    }),

  removeTag: (playerId: number, tagId: number) =>
    request<Player>(`/players/${playerId}/tags/${tagId}`, { method: "DELETE" }),

  searchPlayers: (query: string, params?: { page?: number; size?: number }) => {
    const p = new URLSearchParams();
    p.set("q", query);
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    return request<PaginatedResponse<Player>>(`/players/search?${p.toString()}`);
  },

  // Tags
  getTags: (params?: { page?: number; size?: number }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    return request<PaginatedResponse<Tag>>(`/tags?${p.toString()}`);
  },

  createTag: (data: { name: string; color: string }) =>
    request<Tag>("/tags", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  deleteTag: (id: number) =>
    request<void>(`/tags/${id}`, { method: "DELETE" }),

  // Match Stats
  getPlayerMatches: (playerId: number, params?: {
    page?: number;
    size?: number;
    competition?: string;
    opponent?: string;
    date_from?: string;
    date_to?: string;
    venue?: string;
  }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    if (params?.competition) p.set("competition", params.competition);
    if (params?.opponent) p.set("opponent", params.opponent);
    if (params?.date_from) p.set("date_from", params.date_from);
    if (params?.date_to) p.set("date_to", params.date_to);
    if (params?.venue) p.set("venue", params.venue);
    return request<PaginatedResponse<MatchStats>>(`/players/${playerId}/matches?${p.toString()}`);
  },

  getPlayerMatchSummary: (playerId: number, params?: {
    competition?: string;
    date_from?: string;
    date_to?: string;
  }) => {
    const p = new URLSearchParams();
    if (params?.competition) p.set("competition", params.competition);
    if (params?.date_from) p.set("date_from", params.date_from);
    if (params?.date_to) p.set("date_to", params.date_to);
    return request<PlayerSeasonSummary>(`/players/${playerId}/matches/summary?${p.toString()}`);
  },

  getPlayerCompetitions: (playerId: number) =>
    request<string[]>(`/players/${playerId}/matches/competitions`),

  getPlayerOpponents: (playerId: number) =>
    request<string[]>(`/players/${playerId}/matches/opponents`),

  getPlayerMetrics: (playerId: number, params?: {
    competition?: string;
    date_from?: string;
    date_to?: string;
  }) => {
    const p = new URLSearchParams();
    if (params?.competition) p.set("competition", params.competition);
    if (params?.date_from) p.set("date_from", params.date_from);
    if (params?.date_to) p.set("date_to", params.date_to);
    return request<PlayerMetrics>(`/players/${playerId}/matches/metrics?${p.toString()}`);
  },

  getPlayerTrend: (playerId: number, params?: {
    competition?: string;
    date_from?: string;
    date_to?: string;
  }) => {
    const p = new URLSearchParams();
    if (params?.competition) p.set("competition", params.competition);
    if (params?.date_from) p.set("date_from", params.date_from);
    if (params?.date_to) p.set("date_to", params.date_to);
    return request<MatchTrendResponse>(`/players/${playerId}/matches/trend?${p.toString()}`);
  },

  // Performance Trends (legacy stub)
  getPerformanceTrend: (playerId: number) =>
    request<PerformanceTrend[]>(`/players/${playerId}/trend`),

  // Value Predictions (future)
  getValuePrediction: (playerId: number) =>
    request<ValuePrediction>(`/players/${playerId}/predictions`),

  // Alerts
  getAlerts: (page = 1, size = 20) =>
    request<PaginatedResponse<BreakoutAlert>>(`/alerts?page=${page}&size=${size}`),

  getRecentAlerts: () =>
    request<BreakoutAlert[]>("/alerts/recent"),

  getUnreadAlertCount: () =>
    request<{ count: number }>("/alerts/unread-count"),

  markAlertRead: (id: number) =>
    request<BreakoutAlert>(`/alerts/${id}/read`, { method: "POST" }),

  triggerAlertScan: () =>
    request<{ task_id: string; status: string }>("/alerts/scan", { method: "POST" }),

  // Dashboard
  getDashboardStats: () => request<DashboardStats>("/dashboard/stats"),

  // Ingestion
  triggerCompetitionIngestion: (competition_code: string) =>
    request<{ task_id: string; status: string }>("/ingestion/competition", {
      method: "POST",
      body: JSON.stringify({ competition_code }),
    }),

  triggerAllIngestion: () =>
    request<{ task_id: string; status: string }>("/ingestion/all", {
      method: "POST",
    }),

  triggerTeamSquadIngestion: (team_id: number) =>
    request<{ task_id: string; status: string }>("/ingestion/team-squad", {
      method: "POST",
      body: JSON.stringify({ team_id }),
    }),

  getIngestionTaskStatus: (taskId: string) =>
    request<{ task_id: string; status: string }>(`/ingestion/status/${taskId}`),

  getIngestionLogs: (params?: { page?: number; size?: number; status?: string; job_type?: string }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    if (params?.status) p.set("status", params.status);
    if (params?.job_type) p.set("job_type", params.job_type);
    return request<PaginatedResponse<IngestionLog>>(`/ingestion/logs?${p.toString()}`);
  },

  // Performance Predictions
  getPerformancePredictions: (params?: { page?: number; size?: number }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    return request<PaginatedResponse<PredictionListItem>>(`/predictions?${p.toString()}`);
  },

  getPlayerPerformancePrediction: (playerId: number) =>
    request<PerformancePrediction>(`/players/${playerId}/predictions`),

  getSimilarPlayers: (playerId: number, params?: { page?: number; size?: number }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    return request<PaginatedResponse<SimilarPlayer>>(`/players/${playerId}/similar?${p.toString()}`);
  },

  triggerMLTraining: () =>
    request<{ task_id: string; status: string }>("/predictions/train", { method: "POST" }),

  triggerBatchPrediction: () =>
    request<{ task_id: string; status: string }>("/predictions/predict", { method: "POST" }),

  // Teams
  getTeams: (params?: { page?: number; size?: number; search?: string; country?: string }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    if (params?.search) p.set("search", params.search);
    if (params?.country) p.set("country", params.country);
    return request<PaginatedResponse<Team>>(`/teams?${p.toString()}`);
  },

  getTeam: (id: number) => request<Team>(`/teams/${id}`),

  // Competitions
  getCompetitions: (params?: { page?: number; size?: number; search?: string; country?: string; type?: string }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    if (params?.search) p.set("search", params.search);
    if (params?.country) p.set("country", params.country);
    if (params?.type) p.set("type", params.type);
    return request<PaginatedResponse<Competition>>(`/competitions?${p.toString()}`);
  },

  getCompetition: (id: number) => request<Competition>(`/competitions/${id}`),

  // Matches
  getMatches: (params?: {
    page?: number;
    size?: number;
    competition_id?: number;
    team_id?: number;
    date_from?: string;
    date_to?: string;
  }) => {
    const p = new URLSearchParams();
    if (params?.page) p.set("page", String(params.page));
    if (params?.size) p.set("size", String(params.size));
    if (params?.competition_id) p.set("competition_id", String(params.competition_id));
    if (params?.team_id) p.set("team_id", String(params.team_id));
    if (params?.date_from) p.set("date_from", params.date_from);
    if (params?.date_to) p.set("date_to", params.date_to);
    return request<PaginatedResponse<Match>>(`/matches?${p.toString()}`);
  },

  getMatch: (id: number) => request<Match>(`/matches/${id}`),
};
