export type UserRole = "student" | "driver" | "admin";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Stop {
  id: number;
  code: string;
  name: string;
  zone: string;
  latitude: number;
  longitude: number;
  wheelchair_accessible: boolean;
}

export interface RouteStop {
  stop_order: number;
  minutes_from_start: number;
  stop: Stop;
}

export interface Shuttle {
  id: number;
  vehicle_code: string;
  capacity: number;
  current_occupancy: number;
  wheelchair_accessible: boolean;
  status: string;
}

export interface RouteItem {
  id: number;
  code: string;
  name: string;
  description: string;
  headway_minutes: number;
  is_active: boolean;
  wheelchair_accessible: boolean;
  stops: RouteStop[];
  shuttles: Shuttle[];
  active_delay_minutes: number;
}

export interface RideRequest {
  id: number;
  rider_id: number;
  origin_stop: Stop;
  destination_stop: Stop;
  assigned_route_code: string | null;
  assigned_shuttle_code: string | null;
  requires_wheelchair: boolean;
  status: "pending" | "assigned" | "in_progress" | "completed" | "cancelled";
  estimated_wait_minutes: number | null;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface Incident {
  id: number;
  route_id: number | null;
  reported_by_id: number;
  severity: "low" | "medium" | "high";
  title: string;
  description: string;
  delay_minutes: number;
  is_active: boolean;
  created_at: string;
}

export interface AICitation {
  source_title: string;
  category: string;
  relevance_score: number;
  excerpt: string;
}

export interface AIToolTrace {
  tool_name: string;
  arguments: Record<string, unknown>;
  summary: string;
}

export interface AIRecommendedAction {
  label: string;
  action_type: string;
  origin_stop_id?: number | null;
  destination_stop_id?: number | null;
  route_code?: string | null;
  requires_wheelchair: boolean;
}

export interface AITripPlan {
  route_code: string;
  route_name: string;
  boarding_stop: string;
  destination_stop: string;
  estimated_wait_minutes: number;
  total_eta_minutes: number;
  wheelchair_accessible: boolean;
  active_delay_minutes: number;
}

export interface AIQueryResponse {
  answer: string;
  guardrail_status: string;
  guardrail_reason: string;
  confidence_score: number;
  latency_ms: number;
  provider_used: string;
  trip_plan?: AITripPlan | null;
  reasoning_steps: string[];
  tools_called: AIToolTrace[];
  citations: AICitation[];
  recommended_actions: AIRecommendedAction[];
}

export interface AnalyticsSummary {
  total_users: number;
  total_rides: number;
  completed_rides: number;
  active_rides: number;
  completion_rate: number;
  avg_estimated_wait_minutes: number;
  active_incidents: number;
  total_ai_queries: number;
  ai_guardrail_block_rate: number;
  ai_avg_confidence: number;
  ai_avg_latency_ms: number;
}

export interface AuditLog {
  id: number;
  actor_id: number | null;
  actor_role: string;
  action: string;
  resource_type: string;
  resource_id: string;
  status: string;
  request_id: string;
  details: Record<string, unknown>;
  created_at: string;
}

export interface AIEvalCaseResult {
  case_id: string;
  category: string;
  query: string;
  expected_guardrail: string;
  actual_guardrail: string;
  grounding_score: number;
  latency_ms: number;
  passed: boolean;
}

export interface AIEvalRun {
  id: number;
  total_cases: number;
  passed_cases: number;
  pass_rate: number;
  avg_grounding_score: number;
  guardrail_accuracy: number;
  avg_latency_ms: number;
  results: AIEvalCaseResult[];
  created_at: string;
}
