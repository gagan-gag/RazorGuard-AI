"""
RazorGuard AI — Pydantic Schemas
"""
from datetime import datetime
from typing import Optional, Any, List, Dict
from pydantic import BaseModel, ConfigDict, Field


# ─────────────────────────────────────────────────────────────
# Health & Status Schemas
# ─────────────────────────────────────────────────────────────
class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    environment: str = "development"
    database: str = "connected"
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ─────────────────────────────────────────────────────────────
# Merchant Schemas
# ─────────────────────────────────────────────────────────────
class MerchantBase(BaseModel):
    name: str
    category: str
    country: str
    city: Optional[str] = None
    email: str
    phone: Optional[str] = None
    website: Optional[str] = None
    risk_tier: str = "standard"


class MerchantCreate(MerchantBase):
    pass


class MerchantResponse(MerchantBase):
    id: str
    monthly_volume: float = 0.0
    avg_transaction_value: float = 0.0
    chargeback_rate: float = 0.0
    refund_rate: float = 0.0
    total_transactions: int = 0
    is_active: bool = True
    is_flagged: bool = False
    flagged_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────────────────────
# Customer Schemas
# ─────────────────────────────────────────────────────────────
class CustomerResponse(BaseModel):
    id: str
    customer_hash: str
    country: str
    city: Optional[str] = None
    account_age_days: int = 0
    total_transactions: int = 0
    total_spend: float = 0.0
    avg_transaction_amount: float = 0.0
    refund_count: int = 0
    chargeback_count: int = 0
    failed_attempts: int = 0
    historical_risk_score: float = 0.0
    is_blocked: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────────────────────
# Risk Score & Inference Schemas
# ─────────────────────────────────────────────────────────────
class RiskFactorResponse(BaseModel):
    feature: str
    value: Any
    shap_value: float
    contribution_points: float
    direction: str  # "increases_risk" or "decreases_risk"
    explanation: str


class RiskScoreResponse(BaseModel):
    id: str
    transaction_id: str
    risk_score: float
    risk_level: str
    confidence: float
    feature_importance: Optional[dict[str, Any]] = None
    shap_values: Optional[dict[str, Any]] = None
    explanation: Optional[str] = None
    requires_investigation: bool = False
    auto_declined: bool = False
    scored_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RiskPredictRequest(BaseModel):
    transaction_id: Optional[str] = None
    transaction_ref: Optional[str] = None
    merchant_id: Optional[str] = None
    customer_id: Optional[str] = None
    amount: float
    currency: str = "INR"
    payment_method: str = "upi"
    merchant_category: Optional[str] = "e-commerce"
    merchant_risk_tier: Optional[str] = "standard"
    merchant_chargeback_rate: Optional[float] = 0.005
    merchant_refund_rate: Optional[float] = 0.02
    customer_age_days: Optional[int] = 30
    account_age: Optional[int] = None
    previous_transaction_count: Optional[int] = 5
    previous_transaction_amount: Optional[float] = 5000.0
    historical_transaction_count: Optional[int] = None
    historical_risk_score: Optional[float] = 0.05
    refund_count: Optional[int] = 0
    chargeback_count: Optional[int] = 0
    failed_attempts: Optional[int] = 0
    velocity_5m: Optional[int] = 0
    velocity_1h: Optional[int] = 0
    velocity_24h: Optional[int] = 1
    device_change: Optional[bool] = False
    location_change: Optional[bool] = False
    amount_deviation: Optional[float] = 0.0
    historical_amount_deviation: Optional[float] = None
    device_id: Optional[str] = None
    ip_address: Optional[str] = None
    country: Optional[str] = "IN"
    city: Optional[str] = "Mumbai"
    top_k_factors: Optional[int] = 5


class RiskPredictResponse(BaseModel):
    transaction_id: Optional[str] = None
    probability: float
    risk_score: int
    risk_level: str
    model_version: str
    requires_investigation: bool
    auto_declined: bool
    confidence: float
    top_factors: List[RiskFactorResponse]
    shap_values: Dict[str, float]
    explanation: str
    raw_features: Optional[Dict[str, Any]] = None


# ─────────────────────────────────────────────────────────────
# Transaction Schemas
# ─────────────────────────────────────────────────────────────
class TransactionBase(BaseModel):
    transaction_ref: str
    merchant_id: str
    customer_id: str
    amount: float
    currency: str = "INR"
    payment_method: str
    status: str = "pending"
    timestamp: datetime
    device_id: Optional[str] = None
    ip_address: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    merchant_category: Optional[str] = None


class TransactionCreate(TransactionBase):
    customer_age_days: int = 0
    previous_transaction_count: int = 0
    previous_transaction_amount: float = 0.0
    refund_count: int = 0
    chargeback_count: int = 0
    failed_attempts: int = 0
    velocity_5m: int = 0
    velocity_1h: int = 0
    velocity_24h: int = 0
    device_change: bool = False
    location_change: bool = False
    amount_deviation: float = 0.0
    account_age: int = 0
    historical_risk_score: float = 0.0
    is_suspicious: bool = False
    suspicious_reason: Optional[str] = None


class TransactionResponse(TransactionCreate):
    id: str
    created_at: datetime
    updated_at: datetime
    risk_score: Optional[RiskScoreResponse] = None

    model_config = ConfigDict(from_attributes=True)


class PaginatedTransactionsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[TransactionResponse]


# ─────────────────────────────────────────────────────────────
# Audit Log Schemas
# ─────────────────────────────────────────────────────────────
class AuditLogResponse(BaseModel):
    id: str
    transaction_id: Optional[str] = None
    actor: str
    actor_type: str
    event_type: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    description: str
    before_state: Optional[dict[str, Any]] = None
    after_state: Optional[dict[str, Any]] = None
    metadata_: Optional[dict[str, Any]] = Field(default=None, alias="metadata")
    ip_address: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class PaginatedAuditLogsResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[AuditLogResponse]


# ─────────────────────────────────────────────────────────────
# Model Version & Metrics Schemas
# ─────────────────────────────────────────────────────────────
class ConfusionMatrixSchema(BaseModel):
    true_negatives: int
    false_positives: int
    false_negatives: int
    true_positives: int


class ModelMetricsResponse(BaseModel):
    version: str
    model_type: str
    description: Optional[str] = None
    is_active: bool
    is_champion: bool
    auc_roc: float
    precision: float
    recall: float
    f1_score: float
    false_positive_rate: float
    false_negative_rate: float
    accuracy: float
    training_dataset_size: int
    feature_list: Optional[list[str]] = None
    confusion_matrix: Optional[ConfusionMatrixSchema] = None
    false_positives: Optional[int] = 0
    false_negatives: Optional[int] = 0
    false_positive_cost: Optional[float] = 0.0
    avg_false_positive_amount: Optional[float] = 0.0
    max_false_positive_amount: Optional[float] = 0.0
    false_negative_exposure: Optional[float] = 0.0
    true_positive_detected_value: Optional[float] = 0.0
    dataset_disclaimer: Optional[str] = None
    deployed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ─────────────────────────────────────────────────────────────
# Risk Overview & Dashboard Schemas
# ─────────────────────────────────────────────────────────────
class RiskDistributionSchema(BaseModel):
    low: int
    medium: int
    high: int
    critical: int
    low_pct: float
    medium_pct: float
    high_pct: float
    critical_pct: float


class RiskActivityPoint(BaseModel):
    date: str
    total_volume: int
    suspicious_volume: int
    total_amount: float
    avg_risk_score: float


class RequiresAttentionItem(BaseModel):
    id: str
    transaction_ref: str
    merchant_name: str
    merchant_category: str
    amount: float
    currency: str
    risk_score: int
    risk_level: str
    flags: List[str]
    timestamp: datetime
    customer_id: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None


class RiskOverviewResponse(BaseModel):
    total_transactions: int
    total_transaction_value: float
    suspicious_activity_count: int
    suspicious_activity_value: float
    potential_exposure: float
    loss_prevented: float
    overall_risk_index: int
    risk_distribution: RiskDistributionSchema
    risk_activity: List[RiskActivityPoint]
    requires_attention: List[RequiresAttentionItem]


# ─────────────────────────────────────────────────────────────
# AI Investigation & Human Decision Schemas
# ─────────────────────────────────────────────────────────────
class InvestigationEvidence(BaseModel):
    id: str
    title: str
    severity: str  # low / medium / high / critical
    category: str
    observation: str
    data_source: str
    impact_points: float


class InvestigationRiskFactor(BaseModel):
    category: str
    title: str
    severity: str
    description: str
    detected_value: Any
    baseline_value: Any


class PolicyChainStep(BaseModel):
    step: int
    title: str
    detail: str
    status: str  # passed / triggered / action_required
    rule: Optional[str] = None


class TimelineEventItem(BaseModel):
    timestamp: str
    event: str
    actor: str
    actor_type: str
    description: str
    status: str


class AIInvestigationResponse(BaseModel):
    transaction_ref: str
    risk_score: int
    risk_level: str
    confidence: float
    model_version: str
    assessment: str
    evidence: List[InvestigationEvidence]
    risk_factors: List[InvestigationRiskFactor]
    policy_chain: List[PolicyChainStep]
    recommendation: str
    recommended_action: str
    policy_triggered: str
    estimated_exposure: float
    requires_human_review: bool
    audit_timeline: List[TimelineEventItem]
    top_shap_factors: List[RiskFactorResponse]
    raw_features: Optional[Dict[str, Any]] = None


class HumanDecisionRequest(BaseModel):
    transaction_id: str
    decision: str  # approve / reject / escalate / false_positive
    action_type: str  # simulated_hold / approve / block_customer / escalate
    notes: Optional[str] = None
    reviewer: Optional[str] = "risk_analyst_demo"
    risk_score: Optional[int] = None
    risk_level: Optional[str] = None


class HumanDecisionResponse(BaseModel):
    success: bool
    transaction_id: str
    decision: str
    action_type: str
    status: str
    audit_log_id: str
    recorded_at: datetime
    message: str

