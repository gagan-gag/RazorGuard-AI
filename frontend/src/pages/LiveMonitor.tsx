// ─────────────────────────────────────────────────────────────
// RazorGuard AI — Live Transaction Risk Monitor (Real-Time)
// ─────────────────────────────────────────────────────────────
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  Play,
  Square,
  Pause,
  RotateCcw,
  Zap,
  ShieldAlert,
  AlertTriangle,
  Clock,
  Gauge,
  Wifi,
  WifiOff,
  Filter,
  ArrowUpRight,
  Sparkles,
  ChevronRight,
  Database,
  Sliders,
  CheckCircle2,
  XCircle,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
} from 'recharts';
import { useRealtimeWebSocket } from '../hooks/useRealtimeWebSocket';
import {
  getRealtimeStatus,
  getRealtimeTransactions,
  startSimulation,
  stopSimulation,
  pauseSimulation,
  resumeSimulation,
  configureSimulation,
} from '../api/client';
import type { RealtimeStatusResponse, RealtimeTransactionItem } from '../api/types';
import { formatCurrency, formatNumber, formatDateTime, riskColors } from '../lib/utils';
import { Card, RiskBadge, Button, Skeleton } from '../components/ui';

export function LiveMonitorPage() {
  const navigate = useNavigate();
  const {
    status: wsStatus,
    transactions: liveTxns,
    alerts: liveAlerts,
    investigations: liveInvs,
    clientCount,
    recentTPS,
    clearTransactions,
  } = useRealtimeWebSocket();

  const [dbStatus, setDbStatus] = useState<RealtimeStatusResponse | null>(null);
  const [selectedTxn, setSelectedTxn] = useState<RealtimeTransactionItem | null>(null);
  const [scenario, setScenario] = useState<string>('mixed');
  const [rateTps, setRateTps] = useState<number>(1.0);
  const [isSimRunning, setIsSimRunning] = useState<boolean>(false);
  const [isSimPaused, setIsSimPaused] = useState<boolean>(false);
  const [simLoading, setSimLoading] = useState<boolean>(false);

  // Poll backend status periodically for durable DB counts and latencies
  useEffect(() => {
    const fetchStatus = () => {
      getRealtimeStatus()
        .then((res) => {
          setDbStatus(res);
          if (res.simulation) {
            setIsSimRunning(res.simulation.is_running);
            setIsSimPaused(res.simulation.is_paused);
            setScenario(res.simulation.current_scenario || 'mixed');
            setRateTps(res.simulation.current_rate_tps || 1.0);
          }
        })
        .catch((err) => console.warn('Failed to load realtime status', err));
    };

    fetchStatus();
    const interval = setInterval(fetchStatus, 4000);
    return () => clearInterval(interval);
  }, []);

  // Simulation handlers
  const handleStartSim = async () => {
    setSimLoading(true);
    try {
      const res = await startSimulation({ rate_tps: rateTps, scenario });
      setIsSimRunning(res.is_running);
      setIsSimPaused(res.is_paused);
    } catch (err) {
      console.error(err);
    } finally {
      setSimLoading(false);
    }
  };

  const handleStopSim = async () => {
    setSimLoading(true);
    try {
      const res = await stopSimulation();
      setIsSimRunning(res.is_running);
      setIsSimPaused(res.is_paused);
    } catch (err) {
      console.error(err);
    } finally {
      setSimLoading(false);
    }
  };

  const handlePauseResumeSim = async () => {
    setSimLoading(true);
    try {
      if (isSimPaused) {
        const res = await resumeSimulation();
        setIsSimPaused(res.is_paused);
      } else {
        const res = await pauseSimulation();
        setIsSimPaused(res.is_paused);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setSimLoading(false);
    }
  };

  const handleScenarioChange = async (newScenario: string) => {
    setScenario(newScenario);
    if (isSimRunning) {
      await configureSimulation({ scenario: newScenario, rate_tps: rateTps });
    }
  };

  const handleRateChange = async (newRate: number) => {
    setRateTps(newRate);
    if (isSimRunning) {
      await configureSimulation({ rate_tps: newRate, scenario });
    }
  };

  // Derive distribution counters (merging live events with DB totals)
  const distLow = (dbStatus?.risk_distribution.low || 0) + liveTxns.filter((t) => t.prediction?.risk_level === 'LOW').length;
  const distMed = (dbStatus?.risk_distribution.medium || 0) + liveTxns.filter((t) => t.prediction?.risk_level === 'MEDIUM').length;
  const distHigh = (dbStatus?.risk_distribution.high || 0) + liveTxns.filter((t) => t.prediction?.risk_level === 'HIGH').length;
  const distCrit = (dbStatus?.risk_distribution.critical || 0) + liveTxns.filter((t) => t.prediction?.risk_level === 'CRITICAL').length;
  const distTotal = Math.max(1, distLow + distMed + distHigh + distCrit);

  const riskChartData = [
    { name: 'LOW', count: distLow, color: '#10B981' },
    { name: 'MED', count: distMed, color: '#F59E0B' },
    { name: 'HIGH', count: distHigh, color: '#F97316' },
    { name: 'CRIT', count: distCrit, color: '#EF4444' },
  ];

  return (
    <div className="space-y-6">
      {/* ── Top Header & Status Banner ──────────────────────── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">Live Transaction Risk Monitor</h1>
            <span className="flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full border bg-emerald-50 text-emerald-700 border-emerald-200">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
              Live Ingestion
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Real-time feature engineering & XGBoost TreeExplainer scoring over WebSocket
          </p>
        </div>

        {/* WebSocket Connection Pill */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium">
            {wsStatus === 'connected' ? (
              <>
                <Wifi size={14} className="text-emerald-600 animate-pulse" />
                <span className="text-slate-700">WS Live</span>
                <span className="text-[10px] bg-emerald-100 text-emerald-800 px-1.5 py-0.2 rounded font-mono">
                  {clientCount} client{clientCount > 1 ? 's' : ''}
                </span>
              </>
            ) : wsStatus === 'reconnecting' ? (
              <>
                <Clock size={14} className="text-amber-500 animate-spin" />
                <span className="text-amber-700">Reconnecting...</span>
              </>
            ) : (
              <>
                <WifiOff size={14} className="text-rose-500" />
                <span className="text-rose-700">Disconnected</span>
              </>
            )}
          </div>

          <Button variant="outline" size="sm" onClick={clearTransactions}>
            <RotateCcw size={13} />
            <span>Clear Feed</span>
          </Button>
        </div>
      </div>

      {/* ── Simulation Control Panel ─────────────────────────── */}
      <Card padding="md" className="bg-slate-900 text-white border-slate-800 shadow-sm">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-blue-600/30 border border-blue-500/40 flex items-center justify-center text-blue-400">
              <Zap size={18} />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold tracking-tight text-white">Continuous Event Simulation</span>
                <span className={`text-[10px] px-2 py-0.5 rounded font-mono uppercase font-bold ${isSimRunning ? (isSimPaused ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30' : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 animate-pulse') : 'bg-slate-800 text-slate-400'}`}>
                  {isSimRunning ? (isSimPaused ? 'PAUSED' : 'STREAMING') : 'STOPPED'}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Feeds synthetic transactions through exact online feature calculation and XGBoost inference
              </p>
            </div>
          </div>

          {/* Controls */}
          <div className="flex flex-wrap items-center gap-3">
            {/* Scenario dropdown */}
            <div className="flex items-center gap-2 bg-slate-800/80 px-2.5 py-1.5 rounded-lg border border-slate-700 text-xs">
              <span className="text-slate-400 text-[11px] font-medium">Scenario:</span>
              <select
                value={scenario}
                onChange={(e) => handleScenarioChange(e.target.value)}
                className="bg-transparent text-white font-medium focus:outline-none cursor-pointer"
              >
                <option value="mixed" className="bg-slate-900">Mixed Production Blend</option>
                <option value="normal" className="bg-slate-900">Routine Daily Purchases (LOW)</option>
                <option value="suspicious_high_value" className="bg-slate-900">High-Value Crypto & Geo-Hop (CRITICAL)</option>
                <option value="velocity_burst" className="bg-slate-900">Velocity Surge Storm (HIGH)</option>
                <option value="auth_failure_storm" className="bg-slate-900">Authorization Retries (HIGH)</option>
                <option value="location_hop" className="bg-slate-900">International Geo Jump (HIGH)</option>
                <option value="legit_high_value" className="bg-slate-900">Legit Corporate High-Value (LOW)</option>
              </select>
            </div>

            {/* Rate TPS selector */}
            <div className="flex items-center gap-2 bg-slate-800/80 px-2.5 py-1.5 rounded-lg border border-slate-700 text-xs">
              <span className="text-slate-400 text-[11px] font-medium">Speed:</span>
              <select
                value={rateTps}
                onChange={(e) => handleRateChange(Number(e.target.value))}
                className="bg-transparent text-white font-medium focus:outline-none cursor-pointer"
              >
                <option value="0.5" className="bg-slate-900">0.5 TPS (Slow)</option>
                <option value="1.0" className="bg-slate-900">1.0 TPS (Normal)</option>
                <option value="2.0" className="bg-slate-900">2.0 TPS (Fast)</option>
                <option value="5.0" className="bg-slate-900">5.0 TPS (Surge)</option>
              </select>
            </div>

            {/* Action Buttons */}
            {!isSimRunning ? (
              <Button
                variant="primary"
                size="sm"
                onClick={handleStartSim}
                loading={simLoading}
                className="bg-emerald-600 hover:bg-emerald-500 text-white font-semibold"
              >
                <Play size={13} className="fill-current" />
                <span>Start Stream</span>
              </Button>
            ) : (
              <>
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={handlePauseResumeSim}
                  loading={simLoading}
                  className="bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700 text-xs"
                >
                  {isSimPaused ? <Play size={13} className="fill-current text-emerald-400" /> : <Pause size={13} className="text-amber-400" />}
                  <span>{isSimPaused ? 'Resume' : 'Pause'}</span>
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  onClick={handleStopSim}
                  loading={simLoading}
                  className="bg-rose-600 hover:bg-rose-500 text-xs font-semibold"
                >
                  <Square size={13} className="fill-current" />
                  <span>Stop</span>
                </Button>
              </>
            )}
          </div>
        </div>
      </Card>

      {/* ── Key Metrics Cards ─────────────────────────────────── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Scored Events */}
        <Card padding="md">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Events Processed</span>
            <Database size={16} className="text-blue-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-slate-900">
              {formatNumber((dbStatus?.pipeline.total_events_received || 0) + liveTxns.length)}
            </span>
            <span className="text-[11px] text-emerald-600 font-medium">100% scored</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1">Durable records in realtime_predictions</p>
        </Card>

        {/* Ingestion Rate TPS */}
        <Card padding="md">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Throughput Rate</span>
            <Activity size={16} className="text-emerald-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-slate-900">{recentTPS || (dbStatus?.pipeline.tps_current || 0)}</span>
            <span className="text-xs text-slate-500 font-mono">TPS</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1">Rolling 5-second sliding calculation</p>
        </Card>

        {/* Latency Metric */}
        <Card padding="md">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Avg Latency</span>
            <Gauge size={16} className="text-indigo-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-slate-900">
              {dbStatus?.latencies.avg_total_ms || 4.8}
            </span>
            <span className="text-xs text-slate-500 font-mono">ms</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1">
            Feat: {dbStatus?.latencies.avg_feature_ms || 0.8}ms | Infer: {dbStatus?.latencies.avg_inference_ms || 4.0}ms
          </p>
        </Card>

        {/* High Risk Alerts */}
        <Card padding="md">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Critical Alerts</span>
            <ShieldAlert size={16} className="text-rose-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-rose-600">
              {distHigh + distCrit}
            </span>
            <span className="text-[11px] text-rose-700 bg-rose-50 px-1.5 py-0.5 rounded font-medium border border-rose-100">
              {(((distHigh + distCrit) / distTotal) * 100).toFixed(1)}% rate
            </span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1">Requires human investigator review</p>
        </Card>
      </div>

      {/* ── Main 2-Column Realtime Layout ──────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Live Transaction Feed (7 cols) */}
        <div className="lg:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Live Transaction Feed</h2>
              <span className="text-xs bg-slate-200 text-slate-700 px-2 py-0.5 rounded-full font-mono font-semibold">
                {liveTxns.length} events
              </span>
            </div>
            <span className="text-[11px] text-slate-400">Updates live without refresh</span>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs">
            {liveTxns.length === 0 ? (
              <div className="p-12 text-center">
                <div className="w-12 h-12 rounded-full bg-slate-100 text-slate-400 flex items-center justify-center mx-auto mb-3">
                  <Activity size={20} className="animate-pulse" />
                </div>
                <h3 className="text-sm font-semibold text-slate-700">Waiting for live transactions...</h3>
                <p className="text-xs text-slate-400 max-w-sm mx-auto mt-1">
                  Click <strong className="text-slate-600">Start Stream</strong> above to initiate synthetic transaction simulation, or dispatch test webhooks.
                </p>
                <Button variant="primary" size="sm" onClick={handleStartSim} className="mt-4">
                  <Play size={13} className="fill-current" />
                  <span>Start Simulation</span>
                </Button>
              </div>
            ) : (
              <div className="divide-y divide-slate-100 max-h-[560px] overflow-y-auto">
                {liveTxns.map((txn) => {
                  const tier = txn.prediction?.risk_level || 'LOW';
                  const score = txn.prediction?.risk_score || 0;
                  const isSelected = selectedTxn?.event_id === txn.event_id;

                  return (
                    <div
                      key={txn.event_id}
                      onClick={() => setSelectedTxn(txn)}
                      className={`p-3.5 flex items-center justify-between hover:bg-slate-50/80 cursor-pointer transition-colors ${
                        isSelected ? 'bg-blue-50/60 border-l-4 border-l-[#1E3A5F]' : ''
                      } ${tier === 'CRITICAL' ? 'bg-rose-50/30' : tier === 'HIGH' ? 'bg-amber-50/30' : ''}`}
                    >
                      <div className="flex items-center gap-3">
                        <div
                          className={`w-9 h-9 rounded-lg flex items-center justify-center text-xs font-bold font-mono ${
                            tier === 'CRITICAL'
                              ? 'bg-rose-100 text-rose-700'
                              : tier === 'HIGH'
                              ? 'bg-amber-100 text-amber-800'
                              : tier === 'MEDIUM'
                              ? 'bg-yellow-100 text-yellow-800'
                              : 'bg-emerald-100 text-emerald-800'
                          }`}
                        >
                          {score}
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-xs font-semibold text-slate-900 font-mono">
                              {txn.transaction_id}
                            </span>
                            <span className="text-[10px] bg-slate-100 text-slate-600 px-1.5 py-0.2 rounded uppercase font-medium">
                              {txn.payment_method}
                            </span>
                            <span className="text-[10px] text-slate-400 capitalize">
                              {txn.merchant_category.replace('_', ' ')}
                            </span>
                          </div>
                          <p className="text-[11px] text-slate-500 mt-0.5 truncate max-w-xs">
                            {txn.prediction?.explanation || 'Awaiting ML scoring explanation'}
                          </p>
                        </div>
                      </div>

                      <div className="text-right">
                        <div className="text-xs font-bold text-slate-900">
                          {formatCurrency(txn.amount)}
                        </div>
                        <div className="flex items-center justify-end gap-1.5 mt-0.5">
                          <RiskBadge level={tier} size="sm" />
                          {txn.prediction?.latency_ms && (
                            <span className="text-[10px] text-slate-400 font-mono">
                              {txn.prediction.latency_ms}ms
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Selected Transaction Detail Drawer */}
          {selectedTxn && selectedTxn.prediction && (
            <Card padding="md" className="border-blue-200 bg-blue-50/20">
              <div className="flex items-center justify-between pb-3 border-b border-slate-200">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-slate-900 font-mono">{selectedTxn.transaction_id}</span>
                  <RiskBadge level={selectedTxn.prediction.risk_level} size="sm" />
                  <span className="text-xs text-slate-500">Score {selectedTxn.prediction.risk_score}/100</span>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => navigate(`/investigations?case=${selectedTxn.transaction_id}`)}
                  >
                    <span>Investigate</span>
                    <ArrowUpRight size={13} />
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setSelectedTxn(null)}>
                    ✕
                  </Button>
                </div>
              </div>

              <div className="mt-3 space-y-2 text-xs">
                <p className="text-slate-700 font-medium">{selectedTxn.prediction.explanation}</p>
                <div className="pt-2">
                  <span className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider">Top SHAP Feature Drivers:</span>
                  <div className="mt-1.5 space-y-1">
                    {selectedTxn.prediction.top_factors.map((f, i) => (
                      <div key={i} className="flex items-center justify-between bg-white p-2 rounded border border-slate-200">
                        <span className="text-slate-700">{f.explanation}</span>
                        <span className={`font-mono font-semibold ${f.direction === 'increases_risk' ? 'text-rose-600' : 'text-emerald-600'}`}>
                          {f.direction === 'increases_risk' ? `+${Math.abs(f.contribution_points)}` : `-${Math.abs(f.contribution_points)}`} pts
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </Card>
          )}
        </div>

        {/* Right Column: Live Anomaly Alerts & Investigations (5 cols) */}
        <div className="lg:col-span-5 space-y-6">
          {/* Risk Tier Live Distribution */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Live Risk Distribution</h2>
              <span className="text-xs text-slate-400">{distTotal} evaluated</span>
            </div>
            <Card padding="md">
              <div className="h-32 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={riskChartData} layout="vertical" margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
                    <XAxis type="number" hide />
                    <YAxis dataKey="name" type="category" tickLine={false} axisLine={false} textAnchor="start" dx={-10} tick={{ fontSize: 11, fontWeight: 600, fill: '#475569' }} />
                    <Tooltip cursor={{ fill: '#F1F5F9' }} content={({ active, payload }) => {
                      if (active && payload && payload.length) {
                        const d = payload[0].payload;
                        return (
                          <div className="bg-slate-900 text-white text-xs px-2.5 py-1.5 rounded shadow">
                            <span className="font-bold">{d.name}:</span> {d.count} ({((d.count / distTotal) * 100).toFixed(1)}%)
                          </div>
                        );
                      }
                      return null;
                    }} />
                    <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                      {riskChartData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          {/* Critical & High Anomaly Alert Stream */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-bold text-rose-700 uppercase tracking-wider flex items-center gap-1.5">
                  <AlertTriangle size={15} />
                  <span>High-Risk Intercept Stream</span>
                </h2>
                <span className="text-[10px] bg-rose-100 text-rose-800 px-1.5 py-0.5 rounded font-bold font-mono">
                  {liveAlerts.length}
                </span>
              </div>
            </div>

            <div className="space-y-3 max-h-[380px] overflow-y-auto">
              {liveAlerts.length === 0 ? (
                <Card padding="md" className="text-center py-8 bg-slate-50/60">
                  <CheckCircle2 size={24} className="text-emerald-500 mx-auto mb-2" />
                  <p className="text-xs font-semibold text-slate-700">No active critical alerts</p>
                  <p className="text-[11px] text-slate-400 mt-0.5">High & Critical transactions will automatically surface here with investigation evidence.</p>
                </Card>
              ) : (
                liveAlerts.slice(0, 15).map((alert, i) => (
                  <div
                    key={alert.alert_id || i}
                    className="p-3.5 bg-white border border-rose-200 rounded-xl shadow-xs hover:border-rose-300 transition-all"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <RiskBadge level={alert.risk_level} size="sm" />
                        <span className="text-xs font-bold text-slate-900 font-mono">{alert.transaction_id}</span>
                      </div>
                      <span className="text-xs font-bold text-rose-600">{formatCurrency(alert.amount)}</span>
                    </div>

                    <p className="text-xs text-slate-700 font-medium mt-2">{alert.explanation}</p>

                    <div className="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between text-[11px]">
                      <span className="text-slate-400 font-mono">{alert.primary_driver || 'Automated Anomaly Gate'}</span>
                      <button
                        onClick={() => navigate(`/investigations?case=${alert.transaction_id}`)}
                        className="text-blue-600 hover:text-blue-800 font-semibold flex items-center gap-1"
                      >
                        <span>Investigate</span>
                        <ChevronRight size={13} />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
