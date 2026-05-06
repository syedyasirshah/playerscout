export interface Tag {
  id: number;
  name: string;
  color: string;
  created_at: string;
}

export interface Player {
  id: number;
  name: string;
  age: number;
  nationality: string;
  position: string;
  team_id: number | null;
  team_name: string | null;
  current_club: string;
  league: string;
  market_value: number;
  contract_end: string | null;
  photo_url: string | null;
  is_tracked: boolean;
  tags: Tag[];
  created_at: string;
  updated_at: string;
}

export interface PlayerCreate {
  name: string;
  age: number;
  nationality: string;
  position: string;
  current_club: string;
  league: string;
  market_value?: number;
  contract_end?: string | null;
  photo_url?: string | null;
  tag_ids?: number[];
}

export interface PlayerUpdate {
  name?: string;
  age?: number;
  nationality?: string;
  position?: string;
  current_club?: string;
  league?: string;
  market_value?: number;
  contract_end?: string | null;
  photo_url?: string | null;
}

export interface Team {
  id: number;
  external_id: number | null;
  name: string;
  short_name: string | null;
  country: string | null;
  crest_url: string | null;
  created_at: string;
  updated_at: string;
}

export interface Competition {
  id: number;
  external_id: number | null;
  name: string;
  code: string | null;
  country: string | null;
  type: string | null;
  created_at: string;
}

export interface Match {
  id: number;
  external_id: number | null;
  competition_id: number | null;
  competition_name: string | null;
  home_team_id: number | null;
  home_team_name: string | null;
  away_team_id: number | null;
  away_team_name: string | null;
  match_date: string | null;
  matchday: number | null;
  status: string;
  home_score: number | null;
  away_score: number | null;
  created_at: string;
}

export interface MatchStats {
  id: number;
  player_id: number;
  match_id: number | null;
  external_match_id: string | null;
  match_date: string;
  opponent: string;
  competition: string;
  venue: string;
  result: string;
  is_starter: boolean;
  minutes_played: number;
  goals: number;
  assists: number;
  xg: number | null;
  xa: number | null;
  shots: number;
  shots_on_target: number;
  passes_completed: number;
  passes_attempted: number;
  pass_accuracy: number;
  key_passes: number;
  crosses: number;
  long_balls: number;
  dribbles_completed: number;
  dribbles_attempted: number;
  touches: number;
  fouls_drawn: number;
  tackles: number;
  interceptions: number;
  clearances: number;
  blocks: number;
  aerial_duels_won: number;
  aerial_duels_lost: number;
  yellow_cards: number;
  red_cards: number;
  fouls_committed: number;
  rating: number;
  created_at: string;
}

export interface PlayerSeasonSummary {
  player_id: number;
  player_name: string;
  competition: string | null;
  matches_played: number;
  total_minutes: number;
  total_goals: number;
  total_assists: number;
  avg_xg: number | null;
  avg_xa: number | null;
  avg_rating: number;
  total_yellow_cards: number;
  total_red_cards: number;
  avg_pass_accuracy: number;
  total_tackles: number;
  total_interceptions: number;
}

export interface PerformanceTrend {
  date: string;
  rating: number;
  goals: number;
  assists: number;
  minutes_played: number;
}

export interface ValuePrediction {
  player_id: number;
  current_value: number;
  predicted_value_3m: number;
  predicted_value_6m: number;
  predicted_value_12m: number;
  confidence: number;
  trend: "rising" | "stable" | "declining";
}

export interface Per90Stats {
  goals: number;
  assists: number;
  xg: number;
  xa: number;
  shots: number;
  shots_on_target: number;
  key_passes: number;
  crosses: number;
  long_balls: number;
  dribbles_completed: number;
  tackles: number;
  interceptions: number;
  clearances: number;
  blocks: number;
  aerial_duels_won: number;
  fouls_drawn: number;
  fouls_committed: number;
  passes_completed: number;
  total_minutes: number;
  matches_used: number;
}

export interface RollingAverages {
  goals: number;
  assists: number;
  xg: number | null;
  xa: number | null;
  shots: number;
  key_passes: number;
  tackles: number;
  interceptions: number;
  pass_accuracy: number;
  rating: number;
  minutes_played: number;
  matches_in_window: number;
}

export interface FormIndex {
  score: number;
  trend: "rising" | "stable" | "declining";
  matches_used: number;
}

export interface PositionNormalized {
  position: string;
  stats: Record<string, number>;
}

export interface CompositeRating {
  overall: number;
  attack_score: number;
  creativity_score: number;
  defense_score: number;
  attack_weight: number;
  creativity_weight: number;
  defense_weight: number;
}

export interface PlayerMetrics {
  player_id: number;
  player_name: string;
  position: string;
  competition: string | null;
  per90: Per90Stats;
  rolling_averages: RollingAverages;
  form_index: FormIndex;
  position_normalized: PositionNormalized;
  composite_rating: CompositeRating;
}

export interface MatchTrendPoint {
  match_date: string;
  opponent: string;
  competition: string;
  minutes_played: number;
  goals: number;
  assists: number;
  xg: number | null;
  xa: number | null;
  shots: number;
  key_passes: number;
  rating: number;
}

export interface MatchTrendResponse {
  player_id: number;
  points: MatchTrendPoint[];
  total_matches: number;
}

export interface DashboardFilters {
  competition: string;
  dateFrom: string;
  dateTo: string;
}

export interface BreakoutAlert {
  id: number;
  player_id: number;
  player_name: string;
  alert_type: "breakout" | "form_drop" | "top_form" | "metric_spike" | "injury_risk" | "value_spike";
  message: string;
  severity: "low" | "medium" | "high";
  created_at: string;
  is_read: boolean;
}

export interface DashboardStats {
  total_tracked_players: number;
  breakout_alerts: number;
  matches_analyzed: number;
  avg_prediction_accuracy: number;
}

export interface IngestionLog {
  id: number;
  job_type: string;
  status: string;
  source: string;
  records_fetched: number;
  records_created: number;
  records_updated: number;
  error_message: string | null;
  started_at: string;
  finished_at: string | null;
}

export interface SimilarPlayer {
  id: number;
  name: string;
  position: string;
  current_club: string;
  similarity_score: number;
}

export interface PerformancePrediction {
  player_id: number;
  player_name: string;
  predicted_rating: number;
  predicted_rating_low: number;
  predicted_rating_high: number;
  trend: "Rising" | "Stable" | "Declining";
  confidence: number;
  model_used: string;
  similar_players: SimilarPlayer[];
  matches_analyzed: number;
  created_at: string;
}

export interface PredictionListItem {
  player_id: number;
  player_name: string;
  position: string;
  current_club: string;
  predicted_rating: number;
  trend: string;
  confidence: number;
  created_at: string;
}

export interface PlayerDashboard {
  player: Player;
  metrics: PlayerMetrics | null;
  summary: PlayerSeasonSummary | null;
  trend: MatchTrendResponse;
  competitions: string[];
  prediction: PerformancePrediction | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}
