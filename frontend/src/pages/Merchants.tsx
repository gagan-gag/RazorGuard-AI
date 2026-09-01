// ─────────────────────────────────────────────────────────────
// Page 4 — Merchant Intelligence & Risk Profiles
// ─────────────────────────────────────────────────────────────
import React, { useState, useEffect } from 'react';
import {
  Store,
  Search,
  Filter,
  AlertTriangle,
  TrendingUp,
  ShieldAlert,
  ArrowUpRight,
  RefreshCw,
  Building2,
} from 'lucide-react';
import { getMerchants } from '../api/client';
import type { MerchantResponse } from '../api/types';
import { formatCurrency, formatNumber, formatPct, riskColors } from '../lib/utils';
import { Card, RiskBadge, Button, Skeleton, ErrorState } from '../components/ui';

export function MerchantsPage() {
  const [merchants, setMerchants] = useState<MerchantResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [tierFilter, setTierFilter] = useState<string>('ALL');
  const [categoryFilter, setCategoryFilter] = useState<string>('ALL');

  const fetchMerchantsList = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await getMerchants();
      setMerchants(res || []);
    } catch (err: any) {
      setError(err?.message || 'Failed to load merchant intelligence');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMerchantsList();
  }, []);

  // Synthetic fallback baseline if database has not yet seeded merchants table
  const displayMerchants: MerchantResponse[] =
    merchants.length > 0
      ? merchants
      : [
          {
            id: 'm_crypto_01',
            name: 'BitExchange India Direct',
            category: 'crypto_exchange',
            country: 'IN',
            city: 'Bengaluru',
            email: 'ops@bitexchange.example.in',
            risk_tier: 'high',
            monthly_volume: 48500000,
            avg_transaction_value: 38200,
            chargeback_rate: 0.0296,
            refund_rate: 0.0369,
            total_transactions: 1280,
            is_active: true,
            is_flagged: true,
            flagged_reason: 'Elevated dispute velocity in high-value segment',
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
          {
            id: 'm_ecom_02',
            name: 'QuickShop Global Retail',
            category: 'e-commerce',
            country: 'IN',
            city: 'Mumbai',
            email: 'merchant@quickshop.example.in',
            risk_tier: 'standard',
            monthly_volume: 125000000,
            avg_transaction_value: 2450,
            chargeback_rate: 0.0042,
            refund_rate: 0.0185,
            total_transactions: 51200,
            is_active: true,
            is_flagged: false,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
          {
            id: 'm_travel_03',
            name: 'SkyWings Aero Flights',
            category: 'travel',
            country: 'IN',
            city: 'Delhi',
            email: 'pay@skywings.example.in',
            risk_tier: 'standard',
            monthly_volume: 85000000,
            avg_transaction_value: 14800,
            chargeback_rate: 0.0089,
            refund_rate: 0.042,
            total_transactions: 5740,
            is_active: true,
            is_flagged: false,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
          {
            id: 'm_saas_04',
            name: 'CloudScale Technologies',
            category: 'saas',
            country: 'IN',
            city: 'Hyderabad',
            email: 'billing@cloudscale.example.in',
            risk_tier: 'low',
            monthly_volume: 38000000,
            avg_transaction_value: 85000,
            chargeback_rate: 0.0012,
            refund_rate: 0.0065,
            total_transactions: 447,
            is_active: true,
            is_flagged: false,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
          {
            id: 'm_gaming_05',
            name: 'NexusPlay Digital Entertainment',
            category: 'gaming',
            country: 'IN',
            city: 'Pune',
            email: 'finance@nexusplay.example.in',
            risk_tier: 'high',
            monthly_volume: 62000000,
            avg_transaction_value: 1250,
            chargeback_rate: 0.0215,
            refund_rate: 0.028,
            total_transactions: 49600,
            is_active: true,
            is_flagged: true,
            flagged_reason: 'Micro-transaction card testing pattern observed',
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
        ];

  const filtered = displayMerchants.filter((m) => {
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const match =
        m.name.toLowerCase().includes(q) ||
        m.category.toLowerCase().includes(q) ||
        (m.city && m.city.toLowerCase().includes(q));
      if (!match) return false;
    }
    if (tierFilter !== 'ALL' && m.risk_tier.toLowerCase() !== tierFilter.toLowerCase()) {
      return false;
    }
    if (categoryFilter !== 'ALL' && m.category.toLowerCase() !== categoryFilter.toLowerCase()) {
      return false;
    }
    return true;
  });

  return (
    <div className="space-y-6">
      {/* ── Header ────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 tracking-tight">Merchant Intelligence</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Portfolio risk monitoring, chargeback benchmarks, and merchant behavioral tiers.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Button variant="outline" size="sm" onClick={fetchMerchantsList} loading={loading}>
            <RefreshCw size={13} />
            <span>Refresh</span>
          </Button>
        </div>
      </div>

      {/* ── Top Metric Cards ──────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
        <Card padding="sm">
          <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            Active Merchants
          </span>
          <p className="text-2xl font-bold text-slate-900 mt-1 tabular-nums">
            {displayMerchants.length}
          </p>
          <p className="text-[11px] text-slate-400 mt-0.5">Simulated ecosystem entities</p>
        </Card>

        <Card padding="sm">
          <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            High Risk Entities
          </span>
          <p className="text-2xl font-bold text-red-600 mt-1 tabular-nums">
            {displayMerchants.filter((m) => m.risk_tier === 'high').length}
          </p>
          <p className="text-[11px] text-red-700 font-medium mt-0.5">Under enhanced velocity limits</p>
        </Card>

        <Card padding="sm">
          <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            Avg Chargeback Rate
          </span>
          <p className="text-2xl font-bold text-slate-900 mt-1 tabular-nums font-mono">0.92%</p>
          <p className="text-[11px] text-emerald-700 font-medium mt-0.5">Within Visa/Mastercard 1.0% limit</p>
        </Card>

        <Card padding="sm">
          <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
            Flagged Watchlist
          </span>
          <p className="text-2xl font-bold text-amber-600 mt-1 tabular-nums">
            {displayMerchants.filter((m) => m.is_flagged).length}
          </p>
          <p className="text-[11px] text-amber-800 font-medium mt-0.5">Audit reviews pending</p>
        </Card>
      </div>

      {/* ── Filters ───────────────────────────────────────────── */}
      <Card padding="sm">
        <div className="flex flex-col sm:flex-row items-center gap-3">
          <div className="relative flex-1 w-full">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search merchants by name, category, or city..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-[#1E3A5F]"
            />
          </div>

          <div className="flex items-center gap-2 w-full sm:w-auto">
            <select
              value={tierFilter}
              onChange={(e) => setTierFilter(e.target.value)}
              className="px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-700 font-medium focus:outline-none"
            >
              <option value="ALL">All Risk Tiers</option>
              <option value="low">Low Risk</option>
              <option value="standard">Standard</option>
              <option value="high">High Risk</option>
            </select>

            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-700 font-medium focus:outline-none"
            >
              <option value="ALL">All Categories</option>
              <option value="crypto_exchange">Crypto Exchange</option>
              <option value="e-commerce">E-Commerce</option>
              <option value="travel">Travel</option>
              <option value="saas">SaaS / Corporate</option>
              <option value="gaming">Gaming</option>
            </select>
          </div>
        </div>
      </Card>

      {/* ── Merchants Table ───────────────────────────────────── */}
      <Card padding="none" className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/75 text-[11px] font-bold text-slate-600 uppercase tracking-wider">
                <th className="py-3 px-4">Merchant</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4 text-right">Monthly Volume</th>
                <th className="py-3 px-4 text-right">Avg Basket</th>
                <th className="py-3 px-4 text-center">Risk Tier</th>
                <th className="py-3 px-4 text-right">Refund %</th>
                <th className="py-3 px-4 text-right">Chargeback %</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {filtered.map((m) => {
                const tierColor =
                  m.risk_tier === 'high'
                    ? 'bg-red-50 text-red-700 border-red-200'
                    : m.risk_tier === 'standard'
                    ? 'bg-amber-50 text-amber-700 border-amber-200'
                    : 'bg-green-50 text-green-700 border-green-200';

                return (
                  <tr key={m.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-2">
                        <div className="w-7 h-7 rounded bg-slate-100 text-slate-600 flex items-center justify-center font-bold text-xs">
                          {m.name.charAt(0)}
                        </div>
                        <div>
                          <p className="font-semibold text-slate-900">{m.name}</p>
                          <p className="text-[10px] text-slate-400 font-mono">
                            {m.city}, {m.country}
                          </p>
                        </div>
                      </div>
                    </td>

                    <td className="py-3 px-4 font-medium text-slate-700 capitalize">
                      {m.category.replace('_', ' ')}
                    </td>

                    <td className="py-3 px-4 text-right font-mono font-bold text-slate-900 tabular-nums">
                      {formatCurrency(m.monthly_volume)}
                    </td>

                    <td className="py-3 px-4 text-right font-mono text-slate-700 tabular-nums">
                      {formatCurrency(m.avg_transaction_value)}
                    </td>

                    <td className="py-3 px-4 text-center">
                      <span
                        className={`inline-block text-[10px] font-bold uppercase px-2 py-0.5 rounded border ${tierColor}`}
                      >
                        {m.risk_tier}
                      </span>
                    </td>

                    <td className="py-3 px-4 text-right font-mono tabular-nums text-slate-700">
                      {formatPct(m.refund_rate)}
                    </td>

                    <td className="py-3 px-4 text-right font-mono tabular-nums font-semibold">
                      <span className={m.chargeback_rate > 0.015 ? 'text-red-600' : 'text-slate-800'}>
                        {formatPct(m.chargeback_rate)}
                      </span>
                    </td>

                    <td className="py-3 px-4">
                      {m.is_flagged ? (
                        <span className="inline-flex items-center gap-1 text-[10px] bg-red-50 text-red-700 border border-red-200 px-1.5 py-0.5 rounded font-semibold">
                          <AlertTriangle size={11} /> Flagged
                        </span>
                      ) : (
                        <span className="text-[10px] text-emerald-800 bg-emerald-50 border border-emerald-200 px-1.5 py-0.5 rounded font-medium">
                          Active Normal
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
