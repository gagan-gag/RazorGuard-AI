// ─────────────────────────────────────────────────────────────
// RazorGuard AI — TypeScript Types for API Contract
// ─────────────────────────────────────────────────────────────

export interface RiskFactor {
  feature: string;
  value: number | boolean | string;
  shap_value: number;
  contribution_points: number;
  direction: 'increases_risk' | 'decreases_risk';
  explanation: string;
}

export interface RiskPredictResponse {
  transaction_id: string | null;
  probability: number;
  risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  model_version: string;
  requires_investigation: boolean;
  auto_declined: boolean;
  confidence: number;
  top_factors: RiskFactor[];
  shap_values: Record<string, number>;
  explanation: string;
  raw_features?: Record<string, unknown>;
}

export interface RiskDistribution {
  low: number;
  medium: number;
  high: number;
  critical: number;
  low_pct: number;
  medium_pct: number;
  high_pct: number;
  critical_pct: number;
}

export interface RiskActivityPoint {
  date: string;
  total_volume: number;
  suspicious_volume: number;
  total_amount: number;
  avg_risk_score: number;
}

export interface RequiresAttentionItem {
  id: string;
  transaction_ref: string;
  merchant_name: string;
  merchant_category: string;
  amount: number;
  currency: string;
  risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  flags: string[];
  timestamp: string;
  customer_id?: string;
  payload?: Record<string, unknown>;
}

export interface RiskOverviewResponse {
  total_transactions: number;
  total_transaction_value: number;
  suspicious_activity_count: number;
  suspicious_activity_value: number;
  potential_exposure: number;
  loss_prevented: number;
  overall_risk_index: number;
  risk_distribution: RiskDistribution;
  risk_activity: RiskActivityPoint[];
  requires_attention: RequiresAttentionItem[];
}

export interface TransactionResponse {
  id: string;
  transaction_ref: string;
  merchant_id: string;
  customer_id: string;
  amount: number;
  currency: string;
  payment_method: string;
  status: string;
  timestamp: string;
  device_id?: string;
  ip_address?: string;
  country?: string;
  city?: string;
  merchant_category?: string;
  customer_age_days: number;
  previous_transaction_count: number;
  previous_transaction_amount: number;
  refund_count: number;
  chargeback_count: number;
  failed_attempts: number;
  velocity_5m: number;
  velocity_1h: number;
  velocity_24h: number;
  device_change: boolean;
  location_change: boolean;
  amount_deviation: number;
  account_age: number;
  historical_risk_score: number;
  is_suspicious: boolean;
  suspicious_reason?: string;
  created_at: string;
  updated_at: string;
  risk_score?: {
    id: string;
    risk_score: number;
    risk_level: string;
    confidence: number;
    explanation?: string;
  };
}

export interface PaginatedTransactionsResponse {
  total: number;
  page: number;
  page_size: number;
  items: TransactionResponse[];
}

export interface MerchantResponse {
  id: string;
  name: string;
  category: string;
  country: string;
  city?: string;
  email: string;
  phone?: string;
  website?: string;
  risk_tier: string;
  monthly_volume: number;
  avg_transaction_value: number;
  chargeback_rate: number;
  refund_rate: number;
  total_transactions: number;
  is_active: boolean;
  is_flagged: boolean;
  flagged_reason?: string;
  created_at: string;
  updated_at: string;
}

export interface ConfusionMatrix {
  true_negatives: number;
  false_positives: number;
  false_negatives: number;
  true_positives: number;
}

export interface ModelMetricsResponse {
  version: string;
  model_type: string;
  description?: string;
  is_active: boolean;
  is_champion: boolean;
  auc_roc: number;
  precision: number;
  recall: number;
  f1_score: number;
  false_positive_rate: number;
  false_negative_rate: number;
  accuracy: number;
  training_dataset_size: number;
  feature_list?: string[];
  confusion_matrix?: ConfusionMatrix;
  false_positives?: number;
  false_negatives?: number;
  false_positive_cost?: number;
  avg_false_positive_amount?: number;
  max_false_positive_amount?: number;
  false_negative_exposure?: number;
  true_positive_detected_value?: number;
  dataset_disclaimer?: string;
  deployed_at?: string;
  created_at?: string;
}

export interface AuditLogResponse {
  id: string;
  transaction_id?: string;
  actor: string;
  actor_type: string;
  event_type: string;
  entity_type?: string;
  entity_id?: string;
  description: string;
  before_state?: Record<string, unknown>;
  after_state?: Record<string, unknown>;
  metadata?: Record<string, unknown>;
  ip_address?: string;
  created_at: string;
}

export interface PaginatedAuditLogsResponse {
  total: number;
  page: number;
  page_size: number;
  items: AuditLogResponse[];
}

export interface DemoCase {
  id: string;
  name: string;
  description: string;
  payload: Record<string, unknown>;
}

export interface DemoCasesResponse {
  demo_cases: DemoCase[];
}

export interface InvestigationEvidence {
  id: string;
  title: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  category: string;
  observation: string;
  data_source: string;
  impact_points: number;
}

export interface InvestigationRiskFactor {
  category: string;
  title: string;
  severity: string;
  description: string;
  detected_value: unknown;
  baseline_value: unknown;
}

export interface PolicyChainStep {
  step: number;
  title: string;
  detail: string;
  status: 'passed' | 'triggered' | 'action_required';
  rule?: string;
}

export interface TimelineEventItem {
  timestamp: string;
  event: string;
  actor: string;
  actor_type: string;
  description: string;
  status: string;
}

export interface AIInvestigationResponse {
  transaction_ref: string;
  risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  confidence: number;
  model_version: string;
  assessment: string;
  evidence: InvestigationEvidence[];
  risk_factors: InvestigationRiskFactor[];
  policy_chain: PolicyChainStep[];
  recommendation: string;
  recommended_action: string;
  policy_triggered: string;
  estimated_exposure: number;
  requires_human_review: boolean;
  audit_timeline: TimelineEventItem[];
  top_shap_factors: RiskFactor[];
  raw_features?: Record<string, unknown>;
}

export interface HumanDecisionRequest {
  transaction_id: string;
  decision: 'approve' | 'reject' | 'escalate' | 'false_positive';
  action_type: string;
  notes?: string;
  reviewer?: string;
  risk_score?: number;
  risk_level?: string;
}

export interface HumanDecisionResponse {
  success: boolean;
  transaction_id: string;
  decision: string;
  action_type: string;
  status: string;
  audit_log_id: string;
  recorded_at: string;
  message: string;
}

export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

export interface RealtimeTransactionItem {
  event_id: string;
  transaction_id: string;
  source: string;
  is_synthetic: boolean;
  scenario_name?: string;
  amount: number;
  currency: string;
  payment_method: string;
  merchant_category: string;
  country?: string;
  event_timestamp: string;
  received_at: string;
  processing_status: string;
  prediction?: {
    risk_score: number;
    risk_level: RiskLevel;
    probability: number;
    confidence: number;
    requires_investigation: boolean;
    auto_declined: boolean;
    top_factors: RiskFactor[];
    explanation: string;
    latency_ms?: number;
    scored_at?: string;
  };
}

export interface RealtimeAlertItem {
  alert_id?: string;
  event_id: string;
  transaction_id: string;
  risk_score: number;
  risk_level: RiskLevel;
  amount: number;
  currency: string;
  explanation: string;
  primary_driver?: string;
  evidence?: Array<{ title: string; severity: string; observation: string }>;
  timestamp?: string;
  scored_at?: string;
  source?: string;
}

export interface SimulationStatusResponse {
  is_running: boolean;
  is_paused: boolean;
  current_rate_tps: number;
  current_scenario: string;
  total_generated: number;
  events_by_tier: {
    LOW: number;
    MEDIUM: number;
    HIGH: number;
    CRITICAL: number;
  };
  uptime_seconds: number;
  available_scenarios: Record<string, string>;
}

export interface RealtimeStatusResponse {
  websocket: {
    connected_clients: number;
    endpoint: string;
  };
  pipeline: {
    total_events_received: number;
    events_processed: number;
    events_failed: number;
    events_last_60s: number;
    tps_current: number;
  };
  latencies: {
    avg_feature_ms: number;
    avg_inference_ms: number;
    avg_total_ms: number;
  };
  risk_distribution: {
    low: number;
    medium: number;
    high: number;
    critical: number;
    total: number;
  };
  simulation: SimulationStatusResponse;
  server_time: string;
  version: string;
}

