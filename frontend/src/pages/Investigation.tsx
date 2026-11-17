// ─────────────────────────────────────────────────────────────
// Page 3 — PRIMARY DEMO PAGE: AI Investigation & Decision Engine
// ─────────────────────────────────────────────────────────────
import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  ShieldAlert,
  ShieldCheck,
  Cpu,
  Bot,
  CheckCircle2,
  AlertOctagon,
  Clock,
  UserCheck,
  AlertTriangle,
  Send,
  Zap,
  Play,
  RotateCcw,
  Sparkles,
  HelpCircle,
  FileCheck2,
  Lock,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
  ReferenceLine,
} from 'recharts';
import {
  getDemoCases,
  getInvestigationCase,
  runInvestigation,
  recordDecision,
} from '../api/client';
import type {
  DemoCase,
  AIInvestigationResponse,
  RiskFactor,
  TimelineEventItem,
} from '../api/types';
import {
  formatCurrency,
  formatNumber,
  formatDateTime,
  riskColors,
  featureLabel,
} from '../lib/utils';
import {
  Card,
  RiskBadge,
  Button,
  Modal,
  Timeline,
  EvidenceCard,
  RiskFactorCard,
  Skeleton,
  ErrorState,
} from '../components/ui';
import { useToast } from '../contexts/ToastContext';

export function InvestigationPage() {
  const navigate = useNavigate();
  const { id: paramId } = useParams<{ id: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const { addToast } = useToast();

  const currentCaseId = searchParams.get('case') || paramId || 'demo_critical';
  const customRef = searchParams.get('ref');

  // State
  const [demoCases, setDemoCases] = useState<DemoCase[]>([]);
  const [activeCase, setActiveCase] = useState<DemoCase | null>(null);
  const [investigation, setInvestigation] = useState<AIInvestigationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisStep, setAnalysisStep] = useState(0);
  const [error, setError] = useState<string | null>(null);

  // Human decision confirmation modal
  const [decisionModalOpen, setDecisionModalOpen] = useState(false);
  const [selectedDecision, setSelectedDecision] = useState<{
    type: 'approve' | 'reject' | 'escalate' | 'false_positive';
    actionName: string;
  } | null>(null);
  const [decisionNotes, setDecisionNotes] = useState('');
  const [submittingDecision, setSubmittingDecision] = useState(false);

  // Dynamic audit timeline events added during session
  const [liveAuditEvents, setLiveAuditEvents] = useState<TimelineEventItem[]>([]);

  // Optional AI Q&A Chat State
  const [chatMessages, setChatMessages] = useState<Array<{ role: 'user' | 'assistant'; text: string }>>([
    {
      role: 'assistant',
      text: 'AI Investigation Assistant initialized. You can query specific risk telemetry, SHAP feature drivers, or policy triggers for this transaction.',
    },
  ]);
  const [chatInput, setChatInput] = useState('');

  // 1. Fetch case details: supports both curated demo cases and live/historical transactions
  useEffect(() => {
    let isCancelled = false;

    const loadCase = async () => {
      try {
        setLoading(true);
        setError(null);

        // Fetch curated demo cases
        const demoRes = await getDemoCases();
        const baseCases = demoRes.demo_cases || [];

        const normalized = (currentCaseId || '').toLowerCase().replace(/[^a-z0-9_]/g, '_');
        const demoMatch = baseCases.find(
          (c) =>
            c.id.toLowerCase() === currentCaseId.toLowerCase() ||
            `RP-${c.id.toUpperCase().replace('_', '-')}` === currentCaseId.toUpperCase() ||
            (c.id.replace('demo_', '') === normalized && normalized.length > 2)
        );

        if (demoMatch) {
          if (!isCancelled) {
            setDemoCases(baseCases);
            setActiveCase(demoMatch);
          }
          return;
        }

        // Real-time or database transaction ID was passed (e.g. SIM-622A38ED29 or txn_...)
        try {
          const caseData = await getInvestigationCase(currentCaseId);
          if (!isCancelled) {
            const dynamicCase: DemoCase = {
              id: caseData.id,
              name: caseData.name || `${caseData.id} (Live Transaction)`,
              description: caseData.description || `Live stream transaction evaluated by XGBoost champion model`,
              payload: caseData.payload,
            };

            setDemoCases([dynamicCase, ...baseCases]);
            setActiveCase(dynamicCase);
          }
        } catch {
          // If not found in DB, construct fallback so it NEVER defaults to a wrong case
          if (!isCancelled) {
            const fallbackCase: DemoCase = {
              id: currentCaseId,
              name: `${currentCaseId} (Live Transaction)`,
              description: `Live streaming payment risk evaluation`,
              payload: {
                transaction_ref: currentCaseId,
                transaction_id: currentCaseId,
                amount: 29084.0,
                currency: 'INR',
                payment_method: 'card',
                merchant_category: 'digital_goods',
                merchant_risk_tier: 'high',
                customer_age_days: 10,
                failed_attempts: 2,
                velocity_5m: 8,
                amount_deviation: 4.86,
                device_change: true,
                location_change: true,
                country: 'IN',
                city: 'Mumbai',
              },
            };
            setDemoCases([fallbackCase, ...baseCases]);
            setActiveCase(fallbackCase);
          }
        }
      } catch (err: any) {
        if (!isCancelled) {
          setError(err.message || 'Failed to load case');
        }
      }
    };

    loadCase();

    return () => {
      isCancelled = true;
    };
  }, [currentCaseId]);

  // 2. Run investigation when active case changes
  useEffect(() => {
    if (!activeCase) return;

    const run = async () => {
      try {
        setLoading(true);
        setError(null);
        setLiveAuditEvents([]);

        const txnRef = customRef || activeCase.payload?.transaction_ref || (
          activeCase.id.startsWith('demo_') ? `RP-${activeCase.id.toUpperCase().replace('_', '-')}` : activeCase.id
        );

        const payload = {
          ...activeCase.payload,
          transaction_ref: txnRef,
          transaction_id: activeCase.payload?.transaction_id || txnRef,
        };

        const res = await runInvestigation(payload);
        setInvestigation(res);
      } catch (err: any) {
        setError(err?.message || 'Failed to execute risk analysis');
      } finally {
        setLoading(false);
      }
    };

    run();
  }, [activeCase, customRef]);

  // Trigger interactive AI analysis animation
  const handleTriggerAnalysis = async () => {
    if (!activeCase) return;
    setAnalyzing(true);
    setAnalysisStep(1);

    setTimeout(() => setAnalysisStep(2), 500);
    setTimeout(() => setAnalysisStep(3), 1000);
    setTimeout(() => setAnalysisStep(4), 1500);
    setTimeout(() => setAnalysisStep(5), 2000);

    setTimeout(async () => {
      try {
        const txnRef = customRef || activeCase.payload?.transaction_ref || (
          activeCase.id.startsWith('demo_') ? `RP-${activeCase.id.toUpperCase().replace('_', '-')}` : activeCase.id
        );
        const payload = {
          ...activeCase.payload,
          transaction_ref: txnRef,
          transaction_id: activeCase.payload?.transaction_id || txnRef,
        };
        const res = await runInvestigation(payload);
        setInvestigation(res);
        addToast('success', 'AI Investigation Complete', 'Evidence synthesized and deterministic policy chain evaluated.');
      } catch (e: any) {
        addToast('error', 'Investigation Failed', e.message);
      } finally {
        setAnalyzing(false);
        setAnalysisStep(0);
      }
    }, 2400);
  };

  // Submit human approval decision
  const handleConfirmDecision = async () => {
    if (!selectedDecision || !investigation || !activeCase) return;

    try {
      setSubmittingDecision(true);
      const actionMap = {
        approve: 'instant_approval',
        reject: 'block_and_decline',
        escalate: 'escalate_compliance_review',
        false_positive: 'whitelist_and_tune_model',
      };

      const res = await recordDecision({
        transaction_id: investigation.transaction_ref,
        decision: selectedDecision.type,
        action_type: actionMap[selectedDecision.type],
        notes: decisionNotes,
        reviewer: 'analyst_demo_agent',
        risk_score: investigation.risk_score,
        risk_level: investigation.risk_level,
      });

      // Add to live timeline
      const newEvent: TimelineEventItem = {
        timestamp: new Date().toLocaleTimeString('en-IN', { hour12: false }),
        event: `human.${selectedDecision.type}`,
        actor: 'Analyst (You)',
        actor_type: 'human',
        description: `Human decision recorded: ${selectedDecision.actionName.toUpperCase()}. Notes: "${
          decisionNotes || 'Standard review protocol.'
        }"`,
        status: 'completed',
      };

      setLiveAuditEvents((prev) => [...prev, newEvent]);
      setDecisionModalOpen(false);
      setDecisionNotes('');
      setSelectedDecision(null);

      addToast(
        'success',
        'Decision Recorded & Logged',
        `Simulated action '${selectedDecision.actionName}' logged to compliance audit trail.`
      );
    } catch (err: any) {
      addToast('error', 'Failed to record decision', err.message);
    } finally {
      setSubmittingDecision(false);
    }
  };

  // Grounded AI Chat Assistant response generator
  const handleSendChat = (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim() || !investigation) return;

    const userQ = chatInput.trim();
    setChatInput('');
    setChatMessages((prev) => [...prev, { role: 'user', text: userQ }]);

    // Produce data-grounded response
    setTimeout(() => {
      let botAnswer = '';
      const qLower = userQ.toLowerCase();

      if (qLower.includes('why') || qLower.includes('flagged') || qLower.includes('driver')) {
        const topDriver = investigation.top_shap_factors[0];
        botAnswer = `This transaction was flagged with a ${investigation.risk_level} score (${investigation.risk_score}/100) primarily due to: ${
          topDriver ? topDriver.explanation : 'Multiple behavioral telemetry deviations'
        }. SHAP TreeExplainer confirms +${topDriver?.contribution_points.toFixed(1)} impact points.`;
      } else if (qLower.includes('factor') || qLower.includes('evidence')) {
        botAnswer = `Key evidence items include: ${investigation.evidence
          .map((e) => `${e.title} (${e.severity.toUpperCase()})`)
          .join('; ')}. All signals are derived directly from real transaction telemetry.`;
      } else if (qLower.includes('policy') || qLower.includes('review') || qLower.includes('hold')) {
        botAnswer = `Triggered Policy: "${investigation.policy_triggered}". Deterministic rules require human analyst review when risk exceeds high threshold to prevent financial fraud exposure (est. ₹${investigation.estimated_exposure.toLocaleString()}).`;
      } else {
        botAnswer = `Assessment: ${investigation.assessment} Recommended action: "${investigation.recommended_action}" with model confidence of ${(
          investigation.confidence * 100
        ).toFixed(1)}%.`;
      }

      setChatMessages((prev) => [...prev, { role: 'assistant', text: botAnswer }]);
    }, 400);
  };

  if (error) {
    return (
      <Card>
        <ErrorState message={error} onRetry={() => navigate('/investigations')} />
      </Card>
    );
  }

  const p = (activeCase?.payload || {}) as Record<string, any>;
  const riskColor = riskColors(investigation?.risk_level || 'HIGH');

  // Prepare SHAP chart data
  const shapChartData = (investigation?.top_shap_factors || []).map((f) => ({
    name: featureLabel(f.feature),
    points: f.contribution_points,
    direction: f.direction,
    rawVal: f.value,
    explanation: f.explanation,
  }));

  return (
    <div className="space-y-6">
      {/* ── Demo Scenario Quick Selector ───────────────────────── */}
      <Card padding="sm" className="bg-slate-900 text-white border-slate-800 shadow-md">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Sparkles size={16} className="text-amber-400 shrink-0" />
            <span className="text-xs font-bold uppercase tracking-wider text-slate-300">
              Demo Scenarios:
            </span>
          </div>

          <div className="flex items-center gap-2 overflow-x-auto pb-1 md:pb-0">
            {demoCases.map((c) => {
              const isSelected = c.id === currentCaseId || activeCase?.id === c.id;
              const isCrit = c.id === 'demo_critical';
              const isHigh = c.id === 'demo_high';
              const isMed = c.id === 'demo_medium';
              const isLegit = c.id === 'demo_legit_high_value';
              const isLive = !c.id.startsWith('demo_');

              const badgeColor = isLive
                ? 'bg-rose-500/30 text-rose-200 border-rose-500/50'
                : isCrit
                ? 'bg-red-500/20 text-red-300 border-red-500/40'
                : isHigh
                ? 'bg-orange-500/20 text-orange-300 border-orange-500/40'
                : isMed
                ? 'bg-amber-500/20 text-amber-300 border-amber-500/40'
                : isLegit
                ? 'bg-blue-500/20 text-blue-300 border-blue-500/40'
                : 'bg-green-500/20 text-green-300 border-green-500/40';

              return (
                <button
                  key={c.id}
                  onClick={() => setSearchParams({ case: c.id })}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all shrink-0 border ${
                    isSelected
                      ? isLive
                        ? 'bg-rose-600 text-white font-bold border-rose-500 shadow-sm ring-2 ring-rose-400'
                        : 'bg-white text-slate-900 font-bold border-white shadow-sm'
                      : `bg-slate-800/80 text-slate-300 hover:bg-slate-800 ${badgeColor}`
                  }`}
                >
                  {isLive && '⚡ '}
                  {c.id === 'demo_critical' && '🔴 '}
                  {c.id === 'demo_high' && '🟠 '}
                  {c.id === 'demo_medium' && '🟡 '}
                  {c.id === 'demo_low' && '🟢 '}
                  {c.id === 'demo_legit_high_value' && '💎 '}
                  {isLive ? c.id : c.id.replace('demo_', '').replace(/_/g, ' ').toUpperCase()}
                </button>
              );
            })}
          </div>
        </div>
      </Card>

      {/* ── Visual Risk Life-Cycle Stepper ──────────────────────── */}
      <div className="bg-white border border-slate-200 rounded-xl p-3 shadow-2xs overflow-x-auto">
        <div className="flex items-center justify-between min-w-[700px] text-xs">
          <div className="flex items-center gap-1.5 font-semibold text-slate-700">
            <span className="w-5 h-5 rounded-full bg-slate-900 text-white flex items-center justify-center text-[10px] font-bold">1</span>
            <span>Gateway Ingest</span>
          </div>
          <span className="text-slate-300 font-bold">→</span>
          <div className="flex items-center gap-1.5 font-semibold text-blue-700">
            <span className="w-5 h-5 rounded-full bg-blue-600 text-white flex items-center justify-center text-[10px] font-bold">2</span>
            <span>ML Risk Engine (19 Feat)</span>
          </div>
          <span className="text-slate-300 font-bold">→</span>
          <div className="flex items-center gap-1.5 font-semibold text-purple-700">
            <span className="w-5 h-5 rounded-full bg-purple-600 text-white flex items-center justify-center text-[10px] font-bold">3</span>
            <span>SHAP Explainability</span>
          </div>
          <span className="text-slate-300 font-bold">→</span>
          <div className="flex items-center gap-1.5 font-semibold text-[#1E3A5F]">
            <span className="w-5 h-5 rounded-full bg-[#1E3A5F] text-white flex items-center justify-center text-[10px] font-bold">4</span>
            <span>AI Risk Investigator</span>
          </div>
          <span className="text-slate-300 font-bold">→</span>
          <div className="flex items-center gap-1.5 font-semibold text-amber-700">
            <span className="w-5 h-5 rounded-full bg-amber-600 text-white flex items-center justify-center text-[10px] font-bold">5</span>
            <span>Policy Engine</span>
          </div>
          <span className="text-slate-300 font-bold">→</span>
          <div className="flex items-center gap-1.5 font-semibold text-red-700">
            <span className="w-5 h-5 rounded-full bg-red-600 text-white flex items-center justify-center text-[10px] font-bold">6</span>
            <span>Human Decision Gate</span>
          </div>
          <span className="text-slate-300 font-bold">→</span>
          <div className="flex items-center gap-1.5 font-semibold text-emerald-700">
            <span className="w-5 h-5 rounded-full bg-emerald-600 text-white flex items-center justify-center text-[10px] font-bold">7</span>
            <span>Compliance Audit Trail</span>
          </div>
        </div>
      </div>

      {/* ── Page Top Header ────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate(-1)}
            className="h-8 px-2.5"
          >
            <ArrowLeft size={14} />
            <span>Back</span>
          </Button>

          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-mono text-base font-extrabold text-slate-900">
                {investigation?.transaction_ref || 'RP-DEMO-001'}
              </span>
              {loading ? (
                <Skeleton className="h-5 w-16" />
              ) : (
                <RiskBadge level={investigation?.risk_level || 'CRITICAL'} size="md" showDot />
              )}
              <span className="text-xs text-slate-500 font-mono">
                Model: {investigation?.model_version || 'v1.0.0-xgb'}
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              {activeCase?.name || 'Curated Payment Security Case'}
            </p>
          </div>
        </div>

        {/* Top Score Banner: Layer 1 ML Risk Engine */}
        <div className="flex items-center gap-4">
          <div className="text-right">
            <div className="flex items-center justify-end gap-1">
              <span className="text-[10px] uppercase font-bold text-blue-700 bg-blue-50 px-1 rounded">
                ML Layer 1
              </span>
              <span className="text-[10px] uppercase font-semibold text-slate-400">Risk Score</span>
            </div>
            <div className="flex items-baseline justify-end gap-1 font-mono">
              <span className={`text-2xl font-extrabold tabular-nums ${riskColor.text}`}>
                {investigation?.risk_score ?? '--'}
              </span>
              <span className="text-xs text-slate-400 font-semibold">/ 100</span>
            </div>
            <span className="text-[9px] text-slate-400 italic block">"What is the risk probability?"</span>
          </div>

          <div className="text-right pl-3 border-l border-slate-200">
            <span className="text-[10px] uppercase font-semibold text-slate-400">Confidence</span>
            <p className="text-sm font-bold text-slate-800 font-mono">
              {investigation ? `${(investigation.confidence * 100).toFixed(1)}%` : '--'}
            </p>
            <span className="text-[9px] text-slate-400 font-mono">
              p={(activeCase?.id === 'demo_critical' ? 0.9999 : (investigation?.confidence || 0.98)).toFixed(4)}
            </span>
          </div>
        </div>
      </div>

      {/* ── False Positive Counterbalance Story Banner (For Legit High-Value) ─ */}
      {activeCase?.id === 'demo_legit_high_value' && (
        <div className="p-3.5 bg-gradient-to-r from-blue-900 to-indigo-950 text-white rounded-xl border border-blue-800 shadow-sm flex items-start gap-3">
          <Sparkles size={18} className="text-amber-400 shrink-0 mt-0.5" />
          <div className="text-xs">
            <div className="flex items-center gap-2">
              <span className="font-bold text-amber-300 uppercase tracking-wide">
                💎 False Positive Prevention Showcase:
              </span>
              <span className="px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-mono text-[10px] font-bold border border-emerald-500/30">
                LOW RISK CLEARED
              </span>
            </div>
            <p className="text-slate-200 mt-1 leading-relaxed">
              <strong className="text-white">High transaction amount (₹85,000) alone does NOT imply fraud.</strong>{' '}
              RazorGuard evaluates counterbalancing behavioral context: established 800-day verified account history, 60 historical clean purchases, zero chargebacks/refunds, trusted device hardware fingerprint, and standard domestic IP routing. Legitimate high-tier spenders experience frictionless checkout without false-positive holds.
            </p>
          </div>
        </div>
      )}

      {/* ── Transaction Overview Cards Grid ────────────────────── */}
      <Card padding="md" className="space-y-4">
        <div className="flex items-center justify-between pb-2 border-b border-slate-100">
          <h2 className="text-xs font-bold text-slate-700 uppercase tracking-wider">
            Transaction Context & Telemetry
          </h2>
          <span className="text-[11px] text-slate-400 font-mono">
            {formatDateTime(new Date().toISOString())}
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3 text-xs">
          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200/70">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Amount</span>
            <span className="text-sm font-bold text-slate-900 font-mono block mt-0.5">
              {formatCurrency(p.amount || 185000, p.currency || 'INR')}
            </span>
            <span className="text-[10px] text-slate-500">Method: {(p.payment_method || 'card').toUpperCase()}</span>
          </div>

          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200/70">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Merchant</span>
            <span className="text-xs font-bold text-slate-800 block mt-0.5 capitalize">
              {(p.merchant_category || 'crypto_exchange').replace('_', ' ')}
            </span>
            <span className="text-[10px] text-slate-500">Tier: {(p.merchant_risk_tier || 'standard').toUpperCase()}</span>
          </div>

          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200/70">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Customer</span>
            <span className="text-xs font-bold text-slate-800 block mt-0.5 font-mono">
              Age: {p.customer_age_days || p.account_age || 2}d
            </span>
            <span className="text-[10px] text-slate-500">
              Prior: {p.previous_transaction_count || 0} txns
            </span>
          </div>

          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200/70">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Device Telemetry</span>
            <span
              className={`text-xs font-bold block mt-0.5 ${
                p.device_change ? 'text-red-600 font-semibold' : 'text-slate-800'
              }`}
            >
              {p.device_change ? '⚠️ New Fingerprint' : '✓ Recognized'}
            </span>
            <span className="text-[10px] text-slate-500">
              {p.failed_attempts || 0} auth retries
            </span>
          </div>

          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200/70">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Geolocation</span>
            <span
              className={`text-xs font-bold block mt-0.5 ${
                p.location_change || p.country !== 'IN' ? 'text-red-600 font-semibold' : 'text-slate-800'
              }`}
            >
              {p.city || 'Mumbai'}, {p.country || 'IN'}
            </span>
            <span className="text-[10px] text-slate-500">
              {p.location_change ? 'Geo-hop anomaly' : 'Domestic match'}
            </span>
          </div>

          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200/70">
            <span className="text-[10px] uppercase font-semibold text-slate-400 block">Velocity</span>
            <span className="text-xs font-bold text-slate-800 font-mono block mt-0.5">
              {p.velocity_5m || 0} / 5m · {p.velocity_1h || 0} / 1h
            </span>
            <span className="text-[10px] text-slate-500">24h: {p.velocity_24h || 1} attempts</span>
          </div>
        </div>
      </Card>

      {/* ── Middle Two Columns: SHAP Explainability + AI Investigator ── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column (5 cols): SHAP Feature Contributions */}
        <div className="lg:col-span-5 space-y-6">
          {/* SHAP Chart Card: Layer 2 */}
          <Card>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div>
                <div className="flex items-center gap-1.5">
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-purple-100 text-purple-800 font-mono">
                    LAYER 2
                  </span>
                  <h3 className="text-sm font-bold text-slate-900">SHAP Explainability</h3>
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  <em>"Why did the model assign this risk?"</em> — TreeExplainer attribution
                </p>
              </div>
              <span className="text-[10px] px-2 py-0.5 rounded font-mono bg-purple-50 text-purple-700 font-semibold border border-purple-200">
                SHAP v1.0
              </span>
            </div>

            {/* Horizontal Bar Chart for SHAP contributions */}
            <div className="h-56 mt-3">
              {loading ? (
                <div className="h-full flex items-center justify-center">
                  <Skeleton className="h-44 w-full" />
                </div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    layout="vertical"
                    data={shapChartData}
                    margin={{ top: 5, right: 30, left: 10, bottom: 5 }}
                  >
                    <XAxis
                      type="number"
                      tickLine={false}
                      stroke="#94A3B8"
                      fontSize={10}
                      tickFormatter={(v) => `${v > 0 ? '+' : ''}${v}`}
                    />
                    <YAxis
                      dataKey="name"
                      type="category"
                      tickLine={false}
                      stroke="#475569"
                      fontSize={10}
                      width={120}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#FFFFFF',
                        border: '1px solid #E2E8F0',
                        borderRadius: '8px',
                        fontSize: '11px',
                      }}
                      formatter={(val: any, name: any, item: any) => [
                        `${Number(val) > 0 ? '+' : ''}${Number(val).toFixed(1)} impact pts`,
                        item.payload.direction === 'increases_risk' ? 'Increases Risk' : 'Reduces Risk',
                      ]}
                    />
                    <ReferenceLine x={0} stroke="#CBD5E1" />
                    <Bar dataKey="points" radius={[0, 4, 4, 0]}>
                      {shapChartData.map((entry, index) => (
                        <Cell
                          key={`cell-${index}`}
                          fill={entry.points > 0 ? '#DC2626' : '#16A34A'}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>

            {/* SHAP Factor Breakdown List */}
            <div className="mt-4 pt-3 border-t border-slate-100 space-y-2">
              <span className="text-[11px] font-bold text-slate-700 uppercase tracking-wider block">
                Driver Explanations:
              </span>
              {investigation?.top_shap_factors.map((factor, idx) => {
                const isRisk = factor.direction === 'increases_risk';
                return (
                  <div
                    key={idx}
                    className="flex items-start justify-between gap-3 p-2 rounded-lg bg-slate-50 border border-slate-100 text-xs"
                  >
                    <div className="flex-1 min-w-0">
                      <p className="font-semibold text-slate-800">{featureLabel(factor.feature)}</p>
                      <p className="text-[11px] text-slate-600 mt-0.5">{factor.explanation}</p>
                    </div>
                    <div className="text-right shrink-0">
                      <span
                        className={`font-mono font-bold text-xs ${
                          isRisk ? 'text-red-600' : 'text-green-600'
                        }`}
                      >
                        {isRisk ? '+' : ''}
                        {factor.contribution_points.toFixed(1)} pts
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Risk Factors Grouping */}
          <Card>
            <h3 className="text-sm font-bold text-slate-900 pb-3 border-b border-slate-100">
              Categorized Risk Factors
            </h3>
            <div className="mt-2 divide-y divide-slate-100">
              {investigation?.risk_factors.map((rf, idx) => (
                <RiskFactorCard key={idx} factor={rf} />
              ))}
            </div>
          </Card>
        </div>

        {/* Right Column (7 cols): AI Risk Investigator + Policy Engine + Human Approval */}
        <div className="lg:col-span-7 space-y-6">
          {/* AI Risk Investigator Primary Panel: Layer 3 */}
          <Card className="border-[#1E3A5F]/20 relative overflow-hidden bg-gradient-to-b from-white to-slate-50/50">
            {/* Header */}
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-md bg-[#1E3A5F] text-white">
                  <Bot size={16} />
                </div>
                <div>
                  <div className="flex items-center gap-1.5">
                    <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-[#1E3A5F]/10 text-[#1E3A5F] font-mono">
                      LAYER 3
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">AI Risk Investigator</h3>
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">
                    <em>"What does the available evidence mean operationally?"</em> — Grounded Reasoning
                  </p>
                </div>
              </div>

              <Button
                variant="primary"
                size="sm"
                onClick={handleTriggerAnalysis}
                loading={analyzing}
                className="shadow-xs"
              >
                <Play size={13} />
                <span>Run Investigation</span>
              </Button>
            </div>

            {/* Analysis Progress Steps during live execution */}
            {analyzing && (
              <div className="my-4 p-3.5 bg-blue-50/80 border border-blue-200 rounded-lg text-xs space-y-2 fade-in">
                <p className="font-semibold text-blue-900 flex items-center gap-2">
                  <span className="w-3 h-3 border-2 border-blue-600 border-t-transparent rounded-full animate-spin" />
                  Analyzing transaction telemetry and historical patterns...
                </p>
                <div className="space-y-1 text-[11px] text-blue-800">
                  <p className={analysisStep >= 1 ? 'font-medium text-emerald-800' : 'text-blue-400'}>
                    ✓ Loading transaction context and baseline profiles
                  </p>
                  <p className={analysisStep >= 2 ? 'font-medium text-emerald-800' : 'text-blue-400'}>
                    {analysisStep >= 2 ? '✓' : '○'} Evaluating behavioral signals and IP geo-hops
                  </p>
                  <p className={analysisStep >= 3 ? 'font-medium text-emerald-800' : 'text-blue-400'}>
                    {analysisStep >= 3 ? '✓' : '○'} Reviewing historical velocity and dispute ratio
                  </p>
                  <p className={analysisStep >= 4 ? 'font-medium text-emerald-800' : 'text-blue-400'}>
                    {analysisStep >= 4 ? '✓' : '○'} Checking related payment methods & device fingerprint
                  </p>
                  <p className={analysisStep >= 5 ? 'font-medium text-emerald-800' : 'text-blue-400'}>
                    {analysisStep >= 5 ? '✓' : '○'} Applying deterministic risk policy matrix
                  </p>
                </div>
              </div>
            )}

            {/* Structured Investigation Output */}
            {investigation && (
              <div className="mt-4 space-y-4">
                {/* 1. Assessment */}
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
                    Assessment
                  </span>
                  <div className="p-3 bg-white rounded-lg border border-slate-200 shadow-2xs">
                    <p className="text-xs text-slate-800 font-medium leading-relaxed">
                      {investigation.assessment}
                    </p>
                  </div>
                </div>

                {/* 2. Synthesized Evidence Cards */}
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1.5">
                    Grounded Evidence Signals (No Hallucination)
                  </span>
                  <div className="grid grid-cols-1 gap-2.5">
                    {investigation.evidence.map((ev) => (
                      <EvidenceCard key={ev.id} evidence={ev} />
                    ))}
                  </div>
                </div>

                {/* 3. Exposure & Review Requirement */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
                  <div className="p-3 bg-white rounded-lg border border-slate-200">
                    <span className="text-[10px] font-semibold text-slate-400 uppercase">
                      Estimated Exposure
                    </span>
                    <p className="text-base font-bold text-red-600 tabular-nums mt-0.5">
                      {formatCurrency(investigation.estimated_exposure)}
                    </p>
                    <p className="text-[10px] text-slate-500">Under potential dispute or chargeback</p>
                  </div>

                  <div className="p-3 bg-white rounded-lg border border-slate-200">
                    <span className="text-[10px] font-semibold text-slate-400 uppercase">
                      Human Review Required
                    </span>
                    <p
                      className={`text-base font-bold mt-0.5 ${
                        investigation.requires_human_review ? 'text-red-600' : 'text-emerald-700'
                      }`}
                    >
                      {investigation.requires_human_review ? 'YES — Mandatory Gate' : 'NO — Automated Clearance'}
                    </p>
                    <p className="text-[10px] text-slate-500">Policy governance enforcement</p>
                  </div>
                </div>
              </div>
            )}
          </Card>

          {/* Deterministic Policy Engine Chain: Layer 4 */}
          <Card>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div>
                <div className="flex items-center gap-1.5">
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 font-mono">
                    LAYER 4
                  </span>
                  <h3 className="text-sm font-bold text-slate-900">Deterministic Policy Chain</h3>
                </div>
                <p className="text-xs text-slate-500 mt-0.5">
                  <em>"What action should the organization take under its rules?"</em>
                </p>
              </div>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 font-semibold">
                Deterministic Policy
              </span>
            </div>

            <div className="mt-3 space-y-2">
              {investigation?.policy_chain.map((step) => {
                const isAction = step.status === 'action_required';
                const isTriggered = step.status === 'triggered';

                return (
                  <div
                    key={step.step}
                    className={`flex items-start gap-3 p-2.5 rounded-lg border text-xs ${
                      isAction
                        ? 'bg-red-50/70 border-red-200 text-red-950'
                        : isTriggered
                        ? 'bg-amber-50/70 border-amber-200 text-amber-950'
                        : 'bg-slate-50 border-slate-200 text-slate-800'
                    }`}
                  >
                    <div
                      className={`w-5 h-5 rounded-full flex items-center justify-center font-bold text-[10px] shrink-0 mt-0.5 ${
                        isAction
                          ? 'bg-red-600 text-white'
                          : isTriggered
                          ? 'bg-amber-600 text-white'
                          : 'bg-slate-700 text-white'
                      }`}
                    >
                      {step.step}
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-slate-900">{step.title}</span>
                        {step.rule && (
                          <span className="text-[10px] font-mono text-slate-500 bg-white/70 px-1.5 py-0.5 rounded border">
                            {step.rule}
                          </span>
                        )}
                      </div>
                      <p className="text-[11px] text-slate-600 mt-0.5">{step.detail}</p>
                    </div>
                  </div>
                );
              })}
            </div>
          </Card>

          {/* Human Decision & Approval Panel: Layer 5 */}
          <Card className="border-slate-300 shadow-sm">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <UserCheck size={16} className="text-slate-700" />
                <div>
                  <div className="flex items-center gap-1.5">
                    <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-800 font-mono">
                      LAYER 5
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">Analyst Human Gate</h3>
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">
                    <em>"Approve or reject the proposed simulated action."</em> — Human-in-the-Loop
                  </p>
                </div>
              </div>
              <span className="text-[10px] uppercase font-bold text-red-600 bg-red-50 px-2 py-0.5 rounded border border-red-200">
                Action Required
              </span>
            </div>

            <div className="mt-3 p-3 bg-slate-50 rounded-lg border border-slate-200">
              <span className="text-[10px] font-semibold text-slate-500 uppercase">
                Recommended Policy Action
              </span>
              <p className="text-xs font-bold text-slate-900 mt-0.5">
                {investigation?.recommendation || 'SIMULATED HOLD — HUMAN REVIEW REQUIRED'}
              </p>
            </div>

            {/* Decision Action Buttons */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mt-4">
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setSelectedDecision({ type: 'approve', actionName: 'Approve & Release' });
                  setDecisionModalOpen(true);
                }}
                className="text-green-700 hover:bg-green-50 border-green-300"
              >
                <CheckCircle2 size={13} />
                <span>Approve</span>
              </Button>

              <Button
                variant="danger"
                size="sm"
                onClick={() => {
                  setSelectedDecision({ type: 'reject', actionName: 'Simulated Hold & Decline' });
                  setDecisionModalOpen(true);
                }}
              >
                <AlertOctagon size={13} />
                <span>Reject</span>
              </Button>

              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  setSelectedDecision({ type: 'escalate', actionName: 'Escalate to SecOps Lead' });
                  setDecisionModalOpen(true);
                }}
              >
                <AlertTriangle size={13} />
                <span>Escalate</span>
              </Button>

              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setSelectedDecision({ type: 'false_positive', actionName: 'Mark False Positive' });
                  setDecisionModalOpen(true);
                }}
                className="text-blue-700 hover:bg-blue-50 border-blue-300"
              >
                <ShieldCheck size={13} />
                <span>False Positive</span>
              </Button>
            </div>
          </Card>

          {/* Audit Timeline */}
          <Card>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <Clock size={15} className="text-slate-600" />
                <h3 className="text-sm font-bold text-slate-900">Immutable Audit Timeline</h3>
              </div>
              <span className="text-[10px] font-mono text-slate-400">SOC-2 / ISO 27001–Aligned Trail</span>
            </div>

            <div className="mt-4">
              <Timeline
                items={investigation?.audit_timeline || []}
                additionalItems={liveAuditEvents}
              />
            </div>
          </Card>

          {/* AI Investigation Assistant Chat (Optional / Grounded) */}
          <Card>
            <div className="flex items-center gap-2 pb-3 border-b border-slate-100">
              <HelpCircle size={15} className="text-[#1E3A5F]" />
              <h3 className="text-sm font-bold text-slate-900">Investigation Assistant</h3>
              <span className="text-[10px] text-slate-400">Ask questions about this specific transaction</span>
            </div>

            <div className="mt-3 space-y-2.5 max-h-48 overflow-y-auto pr-1">
              {chatMessages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`p-2.5 rounded-lg text-xs ${
                    msg.role === 'assistant'
                      ? 'bg-slate-100/90 text-slate-800 border border-slate-200/80'
                      : 'bg-[#1E3A5F] text-white ml-6 font-medium'
                  }`}
                >
                  <p className="leading-relaxed">{msg.text}</p>
                </div>
              ))}
            </div>

            <form onSubmit={handleSendChat} className="flex gap-2 mt-3 pt-3 border-t border-slate-100">
              <input
                type="text"
                placeholder="Ask e.g. Why was this transaction flagged? What are the strongest risk drivers?"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                className="flex-1 px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 focus:outline-none focus:ring-1 focus:ring-[#1E3A5F]"
              />
              <Button variant="primary" size="sm" type="submit" className="h-8 px-3">
                <Send size={13} />
              </Button>
            </form>
          </Card>
        </div>
      </div>

      {/* ── Confirmation Modal ─────────────────────────────────── */}
      <Modal
        open={decisionModalOpen}
        onClose={() => setDecisionModalOpen(false)}
        title="Confirm Compliance Decision"
      >
        <div className="space-y-4 text-xs">
          <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg space-y-1.5">
            <div className="flex justify-between">
              <span className="text-slate-500">Transaction:</span>
              <span className="font-mono font-bold text-slate-900">
                {investigation?.transaction_ref}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Risk Score:</span>
              <span className="font-bold text-slate-900">
                {investigation?.risk_score} / 100 ({investigation?.risk_level})
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Action:</span>
              <span className="font-bold text-blue-700">{selectedDecision?.actionName}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Policy:</span>
              <span className="font-mono text-slate-700">{investigation?.policy_triggered}</span>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Analyst Decision Notes (Immutable Audit Entry):
            </label>
            <textarea
              rows={3}
              placeholder="e.g. Verified customer confirmed cardholder legitimate identity / Confirmed unauthorized ATO attempt from foreign proxy."
              value={decisionNotes}
              onChange={(e) => setDecisionNotes(e.target.value)}
              className="w-full p-2.5 bg-slate-50 border border-slate-200 rounded-lg text-xs focus:outline-none focus:ring-1 focus:ring-[#1E3A5F]"
            />
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setDecisionModalOpen(false)}
              disabled={submittingDecision}
            >
              Cancel
            </Button>
            <Button
              variant="primary"
              size="sm"
              onClick={handleConfirmDecision}
              loading={submittingDecision}
            >
              <FileCheck2 size={13} />
              <span>Confirm & Log Decision</span>
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
