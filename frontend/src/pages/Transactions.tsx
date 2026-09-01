// ─────────────────────────────────────────────────────────────
// Page 2 — Transactions Explorer Table
// ─────────────────────────────────────────────────────────────
import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
  Search,
  Filter,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  ShieldAlert,
  Download,
  RefreshCw,
  CheckCircle2,
  XCircle,
  AlertTriangle,
} from 'lucide-react';
import { getTransactions, getDemoCases } from '../api/client';
import type { TransactionResponse, DemoCase } from '../api/types';
import { formatCurrency, formatDateTime, riskColors } from '../lib/utils';
import { Card, RiskBadge, StatusBadge, Button, Skeleton, ErrorState } from '../components/ui';

export function TransactionsPage() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();

  const [transactions, setTransactions] = useState<TransactionResponse[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(15);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [riskFilter, setRiskFilter] = useState<string>('ALL');
  const [statusFilter, setStatusFilter] = useState<string>(
    searchParams.get('is_suspicious') === 'true' ? 'FLAGGED' : 'ALL'
  );
  const [methodFilter, setMethodFilter] = useState<string>('ALL');

  // Fallback demo transactions
  const [demoCases, setDemoCases] = useState<DemoCase[]>([]);

  const fetchTransactionsList = async () => {
    try {
      setLoading(true);
      setError(null);

      const params: any = {
        page,
        page_size: pageSize,
      };

      if (statusFilter === 'FLAGGED' || searchParams.get('is_suspicious') === 'true') {
        params.is_suspicious = true;
      } else if (statusFilter !== 'ALL') {
        params.status = statusFilter.toLowerCase();
      }

      const res = await getTransactions(params);
      setTransactions(res.items || []);
      setTotal(res.total || 0);

      // Also get demo cases for quick reference
      const demoRes = await getDemoCases();
      setDemoCases(demoRes.demo_cases || []);
    } catch (err: any) {
      setError(err?.message || 'Failed to load transactions');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTransactionsList();
  }, [page, statusFilter]);

  // Synthetic local fallback generator if DB is fresh
  const displayItems =
    transactions.length > 0
      ? transactions
      : demoCases.map((d, i) => {
          const p = d.payload;
          const score =
            d.id === 'demo_critical'
              ? 100
              : d.id === 'demo_high'
              ? 80
              : d.id === 'demo_medium'
              ? 46
              : d.id === 'demo_legit_high_value'
              ? 2
              : 0;
          const level =
            d.id === 'demo_critical'
              ? 'CRITICAL'
              : d.id === 'demo_high'
              ? 'HIGH'
              : d.id === 'demo_medium'
              ? 'MEDIUM'
              : 'LOW';

          return {
            id: d.id,
            transaction_ref: `RP-${d.id.toUpperCase().replace('_', '-')}`,
            merchant_id: 'm_demo_1',
            customer_id: 'c_demo_1',
            amount: Number(p.amount) || 12000,
            currency: 'INR',
            payment_method: String(p.payment_method || 'card'),
            status: d.id === 'demo_critical' ? 'flagged' : 'approved',
            timestamp: new Date(Date.now() - i * 3600000).toISOString(),
            merchant_category: String(p.merchant_category || 'e-commerce'),
            customer_age_days: Number(p.customer_age_days || 180),
            previous_transaction_count: 10,
            previous_transaction_amount: 50000,
            refund_count: 0,
            chargeback_count: 0,
            failed_attempts: Number(p.failed_attempts || 0),
            velocity_5m: Number(p.velocity_5m || 0),
            velocity_1h: Number(p.velocity_1h || 0),
            velocity_24h: Number(p.velocity_24h || 1),
            device_change: Boolean(p.device_change),
            location_change: Boolean(p.location_change),
            amount_deviation: Number(p.amount_deviation || 1.0),
            account_age: 180,
            historical_risk_score: score / 100,
            is_suspicious: d.id === 'demo_critical' || d.id === 'demo_high',
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
            risk_score: {
              id: 'rs_' + d.id,
              risk_score: score / 100,
              risk_level: level,
              confidence: 0.98,
            },
          } as TransactionResponse;
        });

  // Client search filter
  const filtered = displayItems.filter((t) => {
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const match =
        t.transaction_ref.toLowerCase().includes(q) ||
        (t.merchant_category && t.merchant_category.toLowerCase().includes(q)) ||
        t.payment_method.toLowerCase().includes(q);
      if (!match) return false;
    }

    if (riskFilter !== 'ALL') {
      const level = t.risk_score?.risk_level || (t.is_suspicious ? 'HIGH' : 'LOW');
      if (level.toUpperCase() !== riskFilter.toUpperCase()) return false;
    }

    if (methodFilter !== 'ALL') {
      if (t.payment_method.toLowerCase() !== methodFilter.toLowerCase()) return false;
    }

    return true;
  });

  const totalPages = Math.max(1, Math.ceil((total || displayItems.length) / pageSize));

  return (
    <div className="space-y-6">
      {/* ── Header ────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">Transactions</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Real-time simulated telemetry with automated ML risk scoring.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Button variant="outline" size="sm" onClick={fetchTransactionsList} loading={loading}>
            <RefreshCw size={13} />
            <span>Reload</span>
          </Button>
          <Button variant="secondary" size="sm">
            <Download size={13} />
            <span>Export CSV</span>
          </Button>
        </div>
      </div>

      {/* ── Filters Bar ───────────────────────────────────────── */}
      <Card padding="sm" className="space-y-3">
        <div className="flex flex-col md:flex-row items-center gap-3">
          {/* Search Box */}
          <div className="relative flex-1 w-full">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search by transaction reference (e.g. RP-DEMO-001), method, category..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-[#1E3A5F] focus:bg-white"
            />
          </div>

          {/* Quick Risk Filters */}
          <div className="flex items-center gap-1.5 w-full md:w-auto overflow-x-auto pb-1 md:pb-0">
            <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider shrink-0 mr-1">
              Risk:
            </span>
            {['ALL', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'].map((tier) => (
              <button
                key={tier}
                onClick={() => setRiskFilter(tier)}
                className={`px-2.5 py-1 rounded-md text-xs font-semibold transition-colors shrink-0 ${
                  riskFilter === tier
                    ? 'bg-[#1E3A5F] text-white'
                    : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                }`}
              >
                {tier}
              </button>
            ))}
          </div>

          {/* Status Filter */}
          <div className="flex items-center gap-1.5 w-full md:w-auto">
            <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider shrink-0 mr-1">
              Status:
            </span>
            <select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
              className="px-2.5 py-1 bg-slate-50 border border-slate-200 rounded-md text-xs text-slate-700 font-medium focus:outline-none focus:ring-1 focus:ring-[#1E3A5F]"
            >
              <option value="ALL">All Statuses</option>
              <option value="FLAGGED">Flagged / Suspicious</option>
              <option value="APPROVED">Approved</option>
              <option value="PENDING">Pending</option>
              <option value="DECLINED">Declined</option>
            </select>
          </div>

          {/* Payment Method Filter */}
          <select
            value={methodFilter}
            onChange={(e) => setMethodFilter(e.target.value)}
            className="px-2.5 py-1 bg-slate-50 border border-slate-200 rounded-md text-xs text-slate-700 font-medium focus:outline-none focus:ring-1 focus:ring-[#1E3A5F] w-full md:w-auto"
          >
            <option value="ALL">All Methods</option>
            <option value="card">Cards</option>
            <option value="upi">UPI</option>
            <option value="netbanking">NetBanking</option>
            <option value="wallet">Wallet</option>
            <option value="bnpl">BNPL</option>
          </select>
        </div>
      </Card>

      {/* ── Data Table ────────────────────────────────────────── */}
      <Card padding="none" className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/75 text-[11px] font-bold text-slate-600 uppercase tracking-wider">
                <th className="py-3 px-4">Transaction</th>
                <th className="py-3 px-4">Category / Merchant</th>
                <th className="py-3 px-4 text-right">Amount</th>
                <th className="py-3 px-4">Method</th>
                <th className="py-3 px-4 text-center">Risk Score</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {loading ? (
                <tr>
                  <td colSpan={8} className="py-8 px-4">
                    <Skeleton lines={5} />
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-12 text-center text-slate-400">
                    No transactions found matching the applied filters.
                  </td>
                </tr>
              ) : (
                filtered.map((txn) => {
                  const riskLevel =
                    txn.risk_score?.risk_level ||
                    (txn.historical_risk_score >= 0.8
                      ? 'CRITICAL'
                      : txn.historical_risk_score >= 0.6
                      ? 'HIGH'
                      : txn.historical_risk_score >= 0.3
                      ? 'MEDIUM'
                      : 'LOW');

                  const scoreVal = txn.risk_score
                    ? Math.round(txn.risk_score.risk_score * 100)
                    : Math.round(txn.historical_risk_score * 100);

                  const isCritical = riskLevel === 'CRITICAL';
                  const isHigh = riskLevel === 'HIGH';

                  return (
                    <tr
                      key={txn.id}
                      className={`hover:bg-slate-50/80 transition-colors ${
                        isCritical
                          ? 'border-l-4 border-l-red-500 bg-red-50/15'
                          : isHigh
                          ? 'border-l-4 border-l-orange-500'
                          : ''
                      }`}
                    >
                      {/* Reference */}
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-slate-900">
                            {txn.transaction_ref}
                          </span>
                        </div>
                        <span className="text-[10px] text-slate-400 font-mono">
                          ID: {txn.id.slice(0, 8)}...
                        </span>
                      </td>

                      {/* Merchant Category */}
                      <td className="py-3 px-4">
                        <p className="font-medium text-slate-800 capitalize">
                          {(txn.merchant_category || 'e-commerce').replace('_', ' ')}
                        </p>
                        <p className="text-[10px] text-slate-400">
                          {txn.city || 'Mumbai'}, {txn.country || 'IN'}
                        </p>
                      </td>

                      {/* Amount */}
                      <td className="py-3 px-4 text-right">
                        <span className="font-bold text-slate-900 tabular-nums">
                          {formatCurrency(txn.amount, txn.currency)}
                        </span>
                        {txn.amount_deviation > 2.0 && (
                          <span className="block text-[10px] text-orange-600 font-semibold">
                            +{txn.amount_deviation.toFixed(1)}x baseline
                          </span>
                        )}
                      </td>

                      {/* Payment Method */}
                      <td className="py-3 px-4">
                        <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[11px] uppercase font-semibold">
                          {txn.payment_method}
                        </span>
                      </td>

                      {/* Risk Score */}
                      <td className="py-3 px-4 text-center">
                        <div className="inline-flex items-center gap-1.5">
                          <span className="font-bold font-mono text-xs tabular-nums text-slate-900">
                            {scoreVal}
                          </span>
                          <RiskBadge level={riskLevel} size="sm" />
                        </div>
                      </td>

                      {/* Status */}
                      <td className="py-3 px-4">
                        <StatusBadge status={txn.status} />
                      </td>

                      {/* Timestamp */}
                      <td className="py-3 px-4 text-slate-500 font-mono text-[11px]">
                        {formatDateTime(txn.timestamp)}
                      </td>

                      {/* Action CTA */}
                      <td className="py-3 px-4 text-right">
                        <Button
                          variant={isCritical || isHigh ? 'primary' : 'outline'}
                          size="sm"
                          onClick={() => {
                            if (txn.id.startsWith('demo_')) {
                              navigate(`/investigations?case=${txn.id}`);
                            } else {
                              navigate(`/investigations?case=demo_critical&ref=${txn.transaction_ref}`);
                            }
                          }}
                          className="h-7 text-xs px-2.5"
                        >
                          <ShieldAlert size={12} />
                          <span>Investigate</span>
                        </Button>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>

        {/* ── Table Pagination Footer ──────────────────────────── */}
        <div className="p-4 border-t border-slate-200 flex items-center justify-between text-xs text-slate-500 bg-slate-50/50">
          <div>
            Showing <span className="font-semibold text-slate-800">{filtered.length}</span> of{' '}
            <span className="font-semibold text-slate-800">{total || displayItems.length}</span> transactions
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="h-7 text-xs"
            >
              <ChevronLeft size={13} />
              <span>Previous</span>
            </Button>
            <span className="text-xs font-semibold text-slate-700 px-2 font-mono">
              Page {page} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="h-7 text-xs"
            >
              <span>Next</span>
              <ChevronRight size={13} />
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
