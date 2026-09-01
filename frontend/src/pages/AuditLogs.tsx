// ─────────────────────────────────────────────────────────────
// Page 6 — Immutable Compliance Audit Logs
// ─────────────────────────────────────────────────────────────
import React, { useState, useEffect } from 'react';
import {
  FileText,
  Search,
  Filter,
  ShieldCheck,
  UserCheck,
  Bot,
  Cpu,
  ChevronLeft,
  ChevronRight,
  Eye,
  RefreshCw,
} from 'lucide-react';
import { getAuditLogs } from '../api/client';
import type { AuditLogResponse } from '../api/types';
import { formatDateTime } from '../lib/utils';
import { Card, Button, Modal, Skeleton, ErrorState } from '../components/ui';

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLogResponse[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(15);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [actorTypeFilter, setActorTypeFilter] = useState('ALL');
  const [eventTypeFilter, setEventTypeFilter] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  // Selected Log State Inspector Modal
  const [selectedLog, setSelectedLog] = useState<AuditLogResponse | null>(null);

  const fetchLogs = async () => {
    try {
      setLoading(true);
      setError(null);
      const params: any = { page, page_size: pageSize };
      if (actorTypeFilter !== 'ALL') params.actor_type = actorTypeFilter.toLowerCase();
      if (eventTypeFilter !== 'ALL') params.event_type = eventTypeFilter;

      const res = await getAuditLogs(params);
      setLogs(res.items || []);
      setTotal(res.total || 0);
    } catch (err: any) {
      setError(err?.message || 'Failed to load audit trail');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [page, actorTypeFilter, eventTypeFilter]);

  // Synthetic fallback audit logs if fresh DB
  const displayLogs: AuditLogResponse[] =
    logs.length > 0
      ? logs
      : [
          {
            id: 'audit_01',
            transaction_id: 'RP-DEMO-CRITICAL',
            actor: 'analyst_demo_agent',
            actor_type: 'human',
            event_type: 'human.reviewed',
            description: "Human reviewer marked transaction as REJECT (simulated_hold). Notes: 'Confirmed unauthorized ATO attempt from foreign proxy.'",
            before_state: { status: 'pending_review', risk_score: 100, risk_level: 'CRITICAL' },
            after_state: { decision: 'reject', action_type: 'simulated_hold', status: 'resolved' },
            created_at: new Date().toISOString(),
          },
          {
            id: 'audit_02',
            transaction_id: 'RP-DEMO-CRITICAL',
            actor: 'AI Risk Investigator',
            actor_type: 'ai',
            event_type: 'investigation.generated',
            description: 'AI synthesized evidence package and calculated financial exposure of ₹175,750.00.',
            before_state: { policy_status: 'evaluating' },
            after_state: { policy_triggered: 'Critical Risk Anomaly Policy v1.0', human_review: true },
            created_at: new Date(Date.now() - 60000).toISOString(),
          },
          {
            id: 'audit_03',
            transaction_id: 'RP-DEMO-CRITICAL',
            actor: 'Deterministic Policy Engine',
            actor_type: 'system',
            event_type: 'policy.evaluated',
            description: 'Evaluated policy matrix. Triggered: Critical Risk Anomaly Policy v1.0.',
            before_state: { tier: 'CRITICAL' },
            after_state: { action: 'SIMULATED_HOLD' },
            created_at: new Date(Date.now() - 120000).toISOString(),
          },
          {
            id: 'audit_04',
            transaction_id: 'RP-DEMO-CRITICAL',
            actor: 'XGBoost Champion Engine',
            actor_type: 'system',
            event_type: 'model.scored',
            description: 'Computed ML risk score: 100/100 (CRITICAL). SHAP attribution primary driver: Amount Deviation (+6.3 pts).',
            before_state: { input_features: 19 },
            after_state: { risk_score: 100, confidence: 0.9999 },
            created_at: new Date(Date.now() - 180000).toISOString(),
          },
          {
            id: 'audit_05',
            transaction_id: 'RP-DEMO-CRITICAL',
            actor: 'Payment Gateway Ingest',
            actor_type: 'system',
            event_type: 'transaction.received',
            description: 'Transaction RP-DEMO-CRITICAL of ₹185,000.00 received via CARD.',
            created_at: new Date(Date.now() - 240000).toISOString(),
          },
        ];

  const filtered = displayLogs.filter((l) => {
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const match =
        (l.transaction_id && l.transaction_id.toLowerCase().includes(q)) ||
        l.description.toLowerCase().includes(q) ||
        l.actor.toLowerCase().includes(q);
      if (!match) return false;
    }
    return true;
  });

  const totalPages = Math.max(1, Math.ceil((total || displayLogs.length) / pageSize));

  return (
    <div className="space-y-6">
      {/* ── Header ────────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">Compliance-Oriented Audit Trail</h1>
            <span className="text-[10px] font-mono font-bold bg-slate-200 text-slate-700 px-2 py-0.5 rounded">
              SOC-2 / ISO 27001–Aligned
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Structured, tamper-evident audit records capturing event timestamps, actor identity, model version, and state transitions.
          </p>
        </div>

        <Button variant="outline" size="sm" onClick={fetchLogs} loading={loading}>
          <RefreshCw size={13} />
          <span>Refresh Logs</span>
        </Button>
      </div>

      {/* ── Filter Controls ───────────────────────────────────── */}
      <Card padding="sm">
        <div className="flex flex-col sm:flex-row items-center gap-3">
          <div className="relative flex-1 w-full">
            <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search audit trail by transaction ref, actor, or description keyword..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-[#1E3A5F]"
            />
          </div>

          <div className="flex items-center gap-2 w-full sm:w-auto">
            <select
              value={actorTypeFilter}
              onChange={(e) => setActorTypeFilter(e.target.value)}
              className="px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-700 font-medium focus:outline-none"
            >
              <option value="ALL">All Actors</option>
              <option value="human">Human Analyst</option>
              <option value="ai">AI Agent</option>
              <option value="system">System / Engine</option>
            </select>

            <select
              value={eventTypeFilter}
              onChange={(e) => setEventTypeFilter(e.target.value)}
              className="px-2.5 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-700 font-medium focus:outline-none"
            >
              <option value="ALL">All Event Types</option>
              <option value="human.reviewed">Human Review</option>
              <option value="investigation.generated">AI Investigation</option>
              <option value="policy.evaluated">Policy Evaluated</option>
              <option value="model.scored">Model Scored</option>
              <option value="transaction.received">Transaction Ingest</option>
            </select>
          </div>
        </div>
      </Card>

      {/* ── Audit Logs Table ──────────────────────────────────── */}
      <Card padding="none" className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/75 text-[11px] font-bold text-slate-600 uppercase tracking-wider">
                <th className="py-3 px-4">Timestamp</th>
                <th className="py-3 px-4">Event Type</th>
                <th className="py-3 px-4">Actor</th>
                <th className="py-3 px-4">Entity / Transaction</th>
                <th className="py-3 px-4">Description</th>
                <th className="py-3 px-4 text-right">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 text-xs">
              {filtered.map((log) => {
                const actorColor =
                  log.actor_type === 'human'
                    ? 'bg-green-50 text-green-700 border-green-200'
                    : log.actor_type === 'ai'
                    ? 'bg-blue-50 text-blue-700 border-blue-200'
                    : 'bg-slate-100 text-slate-700 border-slate-200';

                return (
                  <tr key={log.id} className="hover:bg-slate-50/80 transition-colors">
                    {/* Timestamp */}
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-500 shrink-0">
                      {formatDateTime(log.created_at)}
                    </td>

                    {/* Event Type */}
                    <td className="py-3 px-4 font-mono font-semibold text-slate-800">
                      {log.event_type}
                    </td>

                    {/* Actor */}
                    <td className="py-3 px-4">
                      <div className="flex items-center gap-1.5">
                        <span
                          className={`text-[10px] font-bold uppercase px-1.5 py-0.5 rounded border ${actorColor}`}
                        >
                          {log.actor_type}
                        </span>
                        <span className="text-slate-700 font-medium">{log.actor}</span>
                      </div>
                    </td>

                    {/* Entity */}
                    <td className="py-3 px-4 font-mono font-bold text-slate-900">
                      {log.transaction_id || log.entity_id || 'Global'}
                    </td>

                    {/* Description */}
                    <td className="py-3 px-4 text-slate-600 max-w-md truncate">
                      {log.description}
                    </td>

                    {/* Action */}
                    <td className="py-3 px-4 text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setSelectedLog(log)}
                        className="h-7 text-xs px-2"
                      >
                        <Eye size={13} />
                        <span>State</span>
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* ── Footer ────────────────────────────────────────── */}
        <div className="p-4 border-t border-slate-200 flex items-center justify-between text-xs text-slate-500 bg-slate-50/50">
          <div>
            Showing <span className="font-semibold text-slate-800">{filtered.length}</span> audit events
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

      {/* ── State Inspection Modal ────────────────────────────── */}
      {selectedLog && (
        <Modal
          open={!!selectedLog}
          onClose={() => setSelectedLog(null)}
          title={`Audit State Inspection: ${selectedLog.event_type}`}
          size="lg"
        >
          <div className="space-y-3 text-xs">
            <div className="p-3 bg-slate-50 rounded-lg border border-slate-200 space-y-1">
              <p className="font-semibold text-slate-900">{selectedLog.description}</p>
              <p className="text-[11px] text-slate-500 font-mono">
                Actor: {selectedLog.actor} ({selectedLog.actor_type}) · Timestamp: {selectedLog.created_at}
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
                  Before State
                </span>
                <pre className="p-3 bg-slate-900 text-emerald-400 rounded-lg text-[11px] font-mono overflow-x-auto h-40">
                  {JSON.stringify(selectedLog.before_state || { status: 'none' }, null, 2)}
                </pre>
              </div>

              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
                  After State (Mutated)
                </span>
                <pre className="p-3 bg-slate-900 text-blue-300 rounded-lg text-[11px] font-mono overflow-x-auto h-40">
                  {JSON.stringify(selectedLog.after_state || { status: 'recorded' }, null, 2)}
                </pre>
              </div>
            </div>

            <div className="flex justify-end pt-2">
              <Button variant="outline" size="sm" onClick={() => setSelectedLog(null)}>
                Close Inspector
              </Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
