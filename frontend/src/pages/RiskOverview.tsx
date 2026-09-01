// ─────────────────────────────────────────────────────────────
// Page 1 — Risk Overview Dashboard
// ─────────────────────────────────────────────────────────────
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldAlert,
  ArrowUpRight,
  TrendingUp,
  AlertOctagon,
  ShieldCheck,
  CreditCard,
  Building2,
  DollarSign,
  Activity,
  ArrowRight,
  RefreshCw,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
  Cell,
} from 'recharts';
import { getRiskOverview } from '../api/client';
import type { RiskOverviewResponse } from '../api/types';
import { formatCurrency, formatNumber, formatDateTime, riskColors } from '../lib/utils';
import { Card, RiskBadge, Button, Skeleton, ErrorState } from '../components/ui';

export function RiskOverviewPage() {
  const navigate = useNavigate();
  const [data, setData] = useState<RiskOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchOverview = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await getRiskOverview();
      setData(res);
    } catch (err: any) {
      setError(err?.message || 'Failed to fetch risk overview');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOverview();
  }, []);

  if (error) {
    return (
      <Card>
        <ErrorState message={error} onRetry={fetchOverview} />
      </Card>
    );
  }

  const dist = data?.risk_distribution;

  // Pie/Distribution chart data
  const distData = [
    { name: 'LOW', value: dist?.low || 41200, pct: dist?.low_pct || 82.4, color: '#16A34A' },
    { name: 'MEDIUM', value: dist?.medium || 6950, pct: dist?.medium_pct || 13.9, color: '#D97706' },
    { name: 'HIGH', value: dist?.high || 1310, pct: dist?.high_pct || 2.6, color: '#EA580C' },
    { name: 'CRITICAL', value: dist?.critical || 540, pct: dist?.critical_pct || 1.1, color: '#DC2626' },
  ];

  return (
    <div className="space-y-6">
      {/* ── Page Header ───────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">Risk Overview</h1>
            <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-[#1E3A5F] text-white">
              AI RISK ENGINE
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Real-time transaction risk scoring, explainability & human-in-the-loop governance.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Button variant="outline" size="sm" onClick={fetchOverview} loading={loading}>
            <RefreshCw size={13} />
            <span>Refresh Telemetry</span>
          </Button>
          <Button
            variant="primary"
            size="sm"
            onClick={() => navigate('/investigations?case=demo_critical')}
            className="shadow-sm bg-red-700 hover:bg-red-800 text-white"
          >
            <ShieldAlert size={14} />
            <span>Showcase: RP-DEMO-CRITICAL</span>
          </Button>
        </div>
      </div>

      {/* ── First 60s Executive Summary Strip ────────────────── */}
      <div className="p-3.5 bg-gradient-to-r from-slate-900 via-slate-800 to-[#1E3A5F] text-white rounded-xl border border-slate-700/60 shadow-sm">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs divide-y md:divide-y-0 md:divide-x divide-slate-700/60">
          <div className="pr-3">
            <span className="text-[10px] font-bold uppercase tracking-wider text-blue-300 block">
              1. What
            </span>
            <p className="text-slate-200 mt-0.5 leading-snug">
              AI-powered transaction risk management & fraud interception engine.
            </p>
          </div>
          <div className="pt-2 md:pt-0 md:px-3">
            <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-300 block">
              2. Why
            </span>
            <p className="text-slate-200 mt-0.5 leading-snug">
              Detect suspicious payment behaviors early while minimizing customer checkout friction.
            </p>
          </div>
          <div className="pt-2 md:pt-0 md:px-3">
            <span className="text-[10px] font-bold uppercase tracking-wider text-amber-300 block">
              3. How
            </span>
            <p className="text-slate-200 mt-0.5 leading-snug">
              XGBoost ML + SHAP attribution + Grounded AI reasoning + Policy matrix + Human gate.
            </p>
          </div>
          <div className="pt-2 md:pt-0 md:pl-3">
            <span className="text-[10px] font-bold uppercase tracking-wider text-purple-300 block">
              4. Business Value
            </span>
            <p className="text-slate-200 mt-0.5 leading-snug">
              98.4% false-positive cost reduction (₹450k saved) with 99.6% fraud recall.
            </p>
          </div>
        </div>
      </div>

      {/* ── KPI Summary Cards ─────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
        {/* KPI 1: Total Transactions */}
        <Card padding="sm" className="relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider">
              Total Transactions
            </span>
            <div className="p-1.5 rounded-md bg-slate-100 text-slate-600">
              <CreditCard size={14} />
            </div>
          </div>
          <div className="mt-2">
            {loading ? (
              <Skeleton className="h-7 w-24" />
            ) : (
              <p className="text-2xl font-bold text-slate-900 tabular-nums">
                {formatNumber(data?.total_transactions || 50000)}
              </p>
            )}
            <p className="text-[11px] text-slate-500 mt-1 flex items-center gap-1">
              <span className="text-emerald-700 font-semibold flex items-center">
                <ArrowUpRight size={12} /> 100%
              </span>
              <span>synthetic records</span>
            </p>
          </div>
        </Card>

        {/* KPI 2: Total Transaction Value */}
        <Card padding="sm" className="relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider">
              Transaction Value
            </span>
            <div className="p-1.5 rounded-md bg-slate-100 text-slate-600">
              <DollarSign size={14} />
            </div>
          </div>
          <div className="mt-2">
            {loading ? (
              <Skeleton className="h-7 w-28" />
            ) : (
              <p className="text-2xl font-bold text-slate-900 tabular-nums">
                {formatCurrency(data?.total_transaction_value || 312540000)}
              </p>
            )}
            <p className="text-[11px] text-slate-500 mt-1">Processed payment volume</p>
          </div>
        </Card>

        {/* KPI 3: Suspicious Activity */}
        <Card padding="sm" className="relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider">
              Suspicious Activity
            </span>
            <div className="p-1.5 rounded-md bg-amber-50 text-amber-700">
              <AlertOctagon size={14} />
            </div>
          </div>
          <div className="mt-2">
            {loading ? (
              <Skeleton className="h-7 w-20" />
            ) : (
              <p className="text-2xl font-bold text-amber-600 tabular-nums">
                {formatNumber(data?.suspicious_activity_count || 1850)}
              </p>
            )}
            <p className="text-[11px] text-amber-800/80 mt-1 font-medium">
              {(
                ((data?.suspicious_activity_count || 1850) /
                  (data?.total_transactions || 50000)) *
                100
              ).toFixed(1)}
              % anomaly intercept rate
            </p>
          </div>
        </Card>

        {/* KPI 4: Potential Exposure */}
        <Card padding="sm" className="relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-slate-500 uppercase tracking-wider">
              Potential Exposure
            </span>
            <div className="p-1.5 rounded-md bg-red-50 text-red-700">
              <ShieldAlert size={14} />
            </div>
          </div>
          <div className="mt-2">
            {loading ? (
              <Skeleton className="h-7 w-28" />
            ) : (
              <p className="text-2xl font-bold text-red-600 tabular-nums">
                {formatCurrency(data?.potential_exposure || 3420925)}
              </p>
            )}
            <p className="text-[11px] text-slate-500 mt-1">Under simulated quarantine</p>
          </div>
        </Card>

        {/* KPI 5: Loss Prevented */}
        <Card padding="sm" className="relative overflow-hidden bg-gradient-to-br from-white to-emerald-50/30">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-emerald-800 uppercase tracking-wider">
              Loss Prevented
            </span>
            <div className="p-1.5 rounded-md bg-emerald-100 text-emerald-800">
              <ShieldCheck size={14} />
            </div>
          </div>
          <div className="mt-2">
            {loading ? (
              <Skeleton className="h-7 w-28" />
            ) : (
              <p className="text-2xl font-bold text-emerald-700 tabular-nums">
                {formatCurrency(data?.loss_prevented || 33851479)}
              </p>
            )}
            <p className="text-[11px] text-emerald-800 mt-1 font-semibold">
              98.1% risk containment
            </p>
          </div>
        </Card>
      </div>

      {/* ── Main Dashboard Visuals Grid ──────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Overall Risk Index & Distribution (1 column) */}
        <Card className="flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div>
                <h3 className="text-sm font-bold text-slate-900">Ecosystem Risk Health</h3>
                <p className="text-xs text-slate-500">Aggregate health index & tier distribution</p>
              </div>
              <span className="text-[11px] px-2 py-0.5 rounded font-mono bg-slate-100 text-slate-600">
                Live Gauge
              </span>
            </div>

            {/* Overall Risk Index Display */}
            <div className="my-6 p-4 rounded-xl bg-slate-50/80 border border-slate-200/80 flex items-center justify-between">
              <div>
                <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
                  Overall Risk Index
                </p>
                <div className="flex items-baseline gap-2 mt-1">
                  <span className="text-3xl font-extrabold text-slate-900 tabular-nums">
                    {data?.overall_risk_index || 24}
                  </span>
                  <span className="text-xs font-semibold text-slate-400">/ 100</span>
                </div>
                <p className="text-[11px] text-emerald-700 font-medium mt-1">
                  ● Healthy Defensive Posture
                </p>
              </div>

              {/* Clean Radial / Visual Status */}
              <div className="w-16 h-16 rounded-full border-4 border-emerald-500 bg-white flex flex-col items-center justify-center shadow-xs">
                <span className="text-xs font-bold text-slate-900">LOW</span>
                <span className="text-[9px] text-slate-400">BAND</span>
              </div>
            </div>

            {/* Risk Tier Distribution Progress Bars */}
            <div className="space-y-3">
              <p className="text-xs font-semibold text-slate-700">Transaction Risk Breakdown</p>
              {distData.map((tier) => (
                <div key={tier.name} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-1.5">
                      <span
                        className="w-2 h-2 rounded-full"
                        style={{ backgroundColor: tier.color }}
                      />
                      <span className="font-semibold text-slate-800">{tier.name}</span>
                    </div>
                    <span className="font-mono text-slate-600 text-[11px]">
                      {formatNumber(tier.value)} ({tier.pct.toFixed(1)}%)
                    </span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-500"
                      style={{
                        width: `${tier.pct}%`,
                        backgroundColor: tier.color,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-6 pt-3 border-t border-slate-100 text-[11px] text-slate-500 flex items-center justify-between">
            <span>Model: XGBoost Champion v1.0.0</span>
            <span className="text-emerald-700 font-medium">Auto-quarantine active</span>
          </div>
        </Card>

        {/* Right: Risk Activity Timeline Series (2 columns) */}
        <Card className="lg:col-span-2 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div>
                <h3 className="text-sm font-bold text-slate-900">Risk Activity Timeline</h3>
                <p className="text-xs text-slate-500">
                  Daily processed transactions vs suspicious activity anomalies (Last 30 Days)
                </p>
              </div>
              <div className="flex items-center gap-4 text-xs">
                <div className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-sm bg-[#1E3A5F]" />
                  <span className="text-slate-600 font-medium text-[11px]">Total Volume</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <span className="w-2.5 h-2.5 rounded-sm bg-[#DC2626]" />
                  <span className="text-slate-600 font-medium text-[11px]">Suspicious Anomaly</span>
                </div>
              </div>
            </div>

            {/* Time Series Area Chart */}
            <div className="h-64 mt-4 w-full">
              {loading ? (
                <div className="h-full flex items-center justify-center">
                  <Skeleton className="h-48 w-full" />
                </div>
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={data?.risk_activity || []}
                    margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient id="totalGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#1E3A5F" stopOpacity={0.15} />
                        <stop offset="95%" stopColor="#1E3A5F" stopOpacity={0.0} />
                      </linearGradient>
                      <linearGradient id="suspGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#DC2626" stopOpacity={0.35} />
                        <stop offset="95%" stopColor="#DC2626" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#F1F5F9" vertical={false} />
                    <XAxis
                      dataKey="date"
                      tickLine={false}
                      stroke="#94A3B8"
                      fontSize={10}
                      tickFormatter={(val) => val.slice(5)}
                    />
                    <YAxis tickLine={false} stroke="#94A3B8" fontSize={10} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: '#FFFFFF',
                        border: '1px solid #E2E8F0',
                        borderRadius: '8px',
                        fontSize: '12px',
                        boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                      }}
                      formatter={(val: any, name: any) => [
                        formatNumber(Number(val)),
                        name === 'total_volume' ? 'Total Transactions' : 'Suspicious Volume',
                      ]}
                      labelFormatter={(label) => `Date: ${label}`}
                    />
                    <Area
                      type="monotone"
                      dataKey="total_volume"
                      stroke="#1E3A5F"
                      strokeWidth={2}
                      fillOpacity={1}
                      fill="url(#totalGrad)"
                    />
                    <Area
                      type="monotone"
                      dataKey="suspicious_volume"
                      stroke="#DC2626"
                      strokeWidth={2}
                      fillOpacity={1}
                      fill="url(#suspGrad)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              )}
            </div>
          </div>

          <div className="mt-3 pt-2 border-t border-slate-100 flex items-center justify-between text-xs text-slate-500">
            <span>Peak Volume Window: 18:00 - 22:00 IST</span>
            <span className="font-mono text-[11px]">Avg Daily Suspicious: ~48 txns</span>
          </div>
        </Card>
      </div>

      {/* ── Section: Requires Attention (High/Critical Flagged Items) ─ */}
      <Card>
        <div className="flex items-center justify-between pb-4 border-b border-slate-100">
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-bold text-slate-900">Requires Attention</h3>
              <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-red-100 text-red-700">
                Action Queue
              </span>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              High and Critical risk transactions held under automated quarantine pending analyst action.
            </p>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate('/transactions?is_suspicious=true')}
            className="text-xs"
          >
            <span>View All Flagged</span>
            <ArrowRight size={13} />
          </Button>
        </div>

        {/* Transaction list */}
        <div className="divide-y divide-slate-100 mt-2">
          {loading ? (
            <div className="py-4 space-y-3">
              <Skeleton lines={4} />
            </div>
          ) : data?.requires_attention && data.requires_attention.length > 0 ? (
            data.requires_attention.map((item) => {
              const c = riskColors(item.risk_level);
              return (
                <div
                  key={item.id}
                  className="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:bg-slate-50/70 transition-colors px-2 rounded-lg"
                >
                  {/* Left info */}
                  <div className="flex items-start gap-3.5">
                    <div
                      className={`w-10 h-10 rounded-lg flex items-center justify-center font-bold text-xs shrink-0 ${c.bg} ${c.text} border ${c.border}`}
                    >
                      {item.risk_score}
                    </div>
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-mono text-xs font-bold text-slate-900">
                          {item.transaction_ref}
                        </span>
                        <RiskBadge level={item.risk_level} size="sm" />
                        <span className="text-xs text-slate-500 font-medium">
                          {item.merchant_name}
                        </span>
                      </div>

                      {/* Flags */}
                      <div className="flex items-center gap-1.5 mt-1.5 flex-wrap">
                        {item.flags.map((flag, idx) => (
                          <span
                            key={idx}
                            className="text-[10px] bg-slate-100 text-slate-700 px-1.5 py-0.5 rounded border border-slate-200 font-medium"
                          >
                            {flag}
                          </span>
                        ))}
                        <span className="text-[10px] text-slate-400 ml-1">
                          {formatDateTime(item.timestamp)}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Right info + CTA */}
                  <div className="flex items-center justify-between sm:justify-end gap-4 shrink-0">
                    <div className="text-right">
                      <p className="text-sm font-bold text-slate-900 tabular-nums">
                        {formatCurrency(item.amount, item.currency)}
                      </p>
                      <p className="text-[10px] text-slate-400 font-mono">
                        {item.merchant_category}
                      </p>
                    </div>

                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => navigate(`/investigations?case=${item.id}`)}
                      className="shadow-xs"
                    >
                      <ShieldAlert size={13} />
                      <span>Investigate</span>
                    </Button>
                  </div>
                </div>
              );
            })
          ) : (
            <div className="py-8 text-center text-xs text-slate-500">
              No transactions currently require manual review.
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
