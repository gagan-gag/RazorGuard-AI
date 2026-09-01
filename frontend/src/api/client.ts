// ─────────────────────────────────────────────────────────────
// RazorGuard AI — API Client
// ─────────────────────────────────────────────────────────────
import type {
  RiskOverviewResponse,
  PaginatedTransactionsResponse,
  TransactionResponse,
  RiskPredictResponse,
  AIInvestigationResponse,
  HumanDecisionRequest,
  HumanDecisionResponse,
  MerchantResponse,
  ModelMetricsResponse,
  PaginatedAuditLogsResponse,
  DemoCasesResponse,
} from './types';

const BASE_URL = '';  // Using Vite proxy — requests go to /api -> http://localhost:8000/api

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API error ${res.status}: ${err}`);
  }
  return res.json() as Promise<T>;
}

// ── Overview ───────────────────────────────────────────────────
export const getRiskOverview = (): Promise<RiskOverviewResponse> =>
  request('/api/risk/overview');

// ── Transactions ──────────────────────────────────────────────
export interface TransactionListParams {
  page?: number;
  page_size?: number;
  is_suspicious?: boolean;
  status?: string;
  merchant_id?: string;
}

export const getTransactions = (params: TransactionListParams = {}): Promise<PaginatedTransactionsResponse> => {
  const q = new URLSearchParams();
  if (params.page) q.set('page', String(params.page));
  if (params.page_size) q.set('page_size', String(params.page_size));
  if (params.is_suspicious !== undefined) q.set('is_suspicious', String(params.is_suspicious));
  if (params.status) q.set('status', params.status);
  if (params.merchant_id) q.set('merchant_id', params.merchant_id);
  return request(`/api/transactions?${q.toString()}`);
};

export const getTransaction = (id: string): Promise<TransactionResponse> =>
  request(`/api/transactions/${id}`);

export const getTransactionRisk = (id: string): Promise<RiskPredictResponse> =>
  request(`/api/transactions/${id}/risk`);

// ── Risk ──────────────────────────────────────────────────────
export const getDemoCases = (): Promise<DemoCasesResponse> =>
  request('/api/risk/demo-cases');

export const predictRisk = (payload: Record<string, unknown>): Promise<RiskPredictResponse> =>
  request('/api/risk/predict', { method: 'POST', body: JSON.stringify(payload) });

export const runInvestigation = (payload: Record<string, unknown>): Promise<AIInvestigationResponse> =>
  request('/api/risk/investigate', { method: 'POST', body: JSON.stringify(payload) });

export const recordDecision = (payload: HumanDecisionRequest): Promise<HumanDecisionResponse> =>
  request('/api/risk/decision', { method: 'POST', body: JSON.stringify(payload) });

// ── Merchants ─────────────────────────────────────────────────
export const getMerchants = (params: { category?: string; risk_tier?: string; is_flagged?: boolean } = {}): Promise<MerchantResponse[]> => {
  const q = new URLSearchParams();
  if (params.category) q.set('category', params.category);
  if (params.risk_tier) q.set('risk_tier', params.risk_tier);
  if (params.is_flagged !== undefined) q.set('is_flagged', String(params.is_flagged));
  return request(`/api/merchants?${q.toString()}`);
};

// ── Model Metrics ─────────────────────────────────────────────
export const getModelMetrics = (): Promise<ModelMetricsResponse> =>
  request('/api/model/metrics');

// ── Audit Logs ────────────────────────────────────────────────
export interface AuditLogsParams {
  page?: number;
  page_size?: number;
  event_type?: string;
  actor_type?: string;
  transaction_id?: string;
}

export const getAuditLogs = (params: AuditLogsParams = {}): Promise<PaginatedAuditLogsResponse> => {
  const q = new URLSearchParams();
  if (params.page) q.set('page', String(params.page));
  if (params.page_size) q.set('page_size', String(params.page_size));
  if (params.event_type) q.set('event_type', params.event_type);
  if (params.actor_type) q.set('actor_type', params.actor_type);
  if (params.transaction_id) q.set('transaction_id', params.transaction_id);
  return request(`/api/audit-logs?${q.toString()}`);
};
