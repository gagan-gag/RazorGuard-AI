// ─────────────────────────────────────────────────────────────
// RazorGuard AI 2.0 — Live Transaction Risk Monitor
// Fully interactive real-time dashboard
// ─────────────────────────────────────────────────────────────
import React, { useState, useEffect, useRef, useCallback } from 'react';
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
  ArrowUpRight,
  ChevronRight,
  Database,
  CheckCircle2,
  TrendingUp,
  RefreshCw,
  X,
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

// ── Types ─────────────────────────────────────────────────────
type WSStatus = 'connecting' | 'connected' | 'reconnecting' | 'disconnected';
type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';

interface TopFactor {
  feature?: string;
  explanation?: string;
  direction?: 'increases_risk' | 'decreases_risk';
  contribution_points?: number;
}

interface LiveTransaction {
  event_id: string;
  transaction_id: string;
  amount: number;
  currency: string;
  payment_method: string;
  merchant_category: string;
  country: string;
  risk_score: number;
  risk_level: RiskLevel;
  explanation: string;
  top_factors: TopFactor[];
  latency_ms: number;
  scored_at: string;
  source: string;
  is_synthetic?: boolean;
  scenario_name?: string;
  requires_investigation?: boolean;
}

interface LiveAlert {
  alert_id: string;
  event_id: string;
  transaction_id: string;
  risk_score: number;
  risk_level: RiskLevel;
  amount: number;
  currency: string;
  explanation: string;
  primary_driver: string;
  timestamp: string;
}

interface StatusData {
  pipeline?: { total_events_received?: number; tps_current?: number };
  latencies?: { avg_total_ms?: number; avg_feature_ms?: number; avg_inference_ms?: number };
  risk_distribution?: { low?: number; medium?: number; high?: number; critical?: number };
  simulation?: { is_running?: boolean; is_paused?: boolean; current_scenario?: string; current_rate_tps?: number };
  websocket?: { connected_clients?: number };
}

// ── Helpers ───────────────────────────────────────────────────
const RISK_COLOR: Record<RiskLevel, { bg: string; text: string; border: string; badge: string }> = {
  LOW:      { bg: 'bg-emerald-50',  text: 'text-emerald-800', border: 'border-emerald-200', badge: 'bg-emerald-100 text-emerald-800' },
  MEDIUM:   { bg: 'bg-yellow-50',   text: 'text-yellow-800',  border: 'border-yellow-200',  badge: 'bg-yellow-100 text-yellow-800' },
  HIGH:     { bg: 'bg-orange-50',   text: 'text-orange-800',  border: 'border-orange-200',  badge: 'bg-orange-100 text-orange-800' },
  CRITICAL: { bg: 'bg-rose-50',     text: 'text-rose-800',    border: 'border-rose-200',    badge: 'bg-rose-100 text-rose-800' },
};

const SCENARIOS = [
  { value: 'mixed',                label: 'Mixed Blend',           desc: '85% low, 10% med, 5% high/crit' },
  { value: 'normal',               label: 'Normal Daily',          desc: 'Routine LOW risk purchases' },
  { value: 'suspicious_high_value',label: 'High-Value Anomaly',    desc: 'CRITICAL risk transactions' },
  { value: 'velocity_burst',       label: 'Velocity Burst',        desc: 'Rapid surge storm — HIGH' },
  { value: 'auth_failure_storm',   label: 'Auth Failure Storm',    desc: 'Repeated failures — HIGH' },
  { value: 'location_hop',         label: 'Geo Hop',               desc: 'International jump — HIGH' },
  { value: 'legit_high_value',     label: 'Legit Corporate',       desc: 'False-positive demo — LOW' },
];

const TPS_PRESETS = [0.5, 1, 2, 5, 10];

function fmt(n: number) {
  if (n >= 1_00_000) return `₹${(n / 1_00_000).toFixed(1)}L`;
  if (n >= 1000) return `₹${(n / 1000).toFixed(1)}K`;
  return `₹${n.toFixed(0)}`;
}

function RiskBadge({ level, score }: { level: RiskLevel; score?: number }) {
  const c = RISK_COLOR[level] || RISK_COLOR.LOW;
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-bold ${c.badge}`}>
      {level}
      {score !== undefined && <span className="font-mono opacity-70">·{score}</span>}
    </span>
  );
}

// ── WebSocket Hook ─────────────────────────────────────────────
function useWS() {
  const [wsStatus, setWsStatus] = useState<WSStatus>('connecting');
  const [transactions, setTransactions] = useState<LiveTransaction[]>([]);
  const [alerts, setAlerts] = useState<LiveAlert[]>([]);
  const [clientCount, setClientCount] = useState(1);
  const [recentTPS, setRecentTPS] = useState(0);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnTimeout = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pingInterval = useRef<ReturnType<typeof setInterval> | null>(null);
  const backoff = useRef(1500);
  const seen = useRef<Set<string>>(new Set());
  const tpsWindow = useRef<number[]>([]);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    setWsStatus(backoff.current > 1500 ? 'reconnecting' : 'connecting');

    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${proto}//${window.location.host}/api/realtime/ws`);
    wsRef.current = ws;

    ws.onopen = () => {
      setWsStatus('connected');
      backoff.current = 1500;
      if (pingInterval.current) clearInterval(pingInterval.current);
      pingInterval.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: 'ping' }));
      }, 25000);
    };

    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        const { event_type, data } = msg;

        if (event_type === 'system.status') {
          if (data?.connected_clients) setClientCount(Number(data.connected_clients));
          return;
        }

        if (event_type === 'transaction.scored') {
          const id = String(data.event_id || msg.event_id);
          if (seen.current.has(id)) return;
          seen.current.add(id);

          const now = Date.now();
          tpsWindow.current = [...tpsWindow.current.filter(t => now - t < 5000), now];
          setRecentTPS(Number((tpsWindow.current.length / 5).toFixed(1)));

          const txn: LiveTransaction = {
            event_id: id,
            transaction_id: data.transaction_id || `RT-${id.slice(0, 8)}`,
            amount: Number(data.amount || 0),
            currency: data.currency || 'INR',
            payment_method: data.payment_method || 'upi',
            merchant_category: data.merchant_category || 'e-commerce',
            country: data.country || 'IN',
            risk_score: Number(data.risk_score || 0),
            risk_level: (data.risk_level as RiskLevel) || 'LOW',
            explanation: data.explanation || '',
            top_factors: data.top_factors || [],
            latency_ms: data.latencies?.total_ms || 0,
            scored_at: data.scored_at || msg.timestamp,
            source: data.source || 'SIMULATION',
            is_synthetic: data.is_synthetic,
            scenario_name: data.scenario_name,
            requires_investigation: data.requires_investigation,
          };
          setTransactions(prev => [txn, ...prev.slice(0, 149)]);
        }

        if (event_type === 'transaction.alert') {
          setAlerts(prev => [data as LiveAlert, ...prev.slice(0, 49)]);
        }
      } catch { /* ignore parse errors */ }
    };

    ws.onclose = () => {
      setWsStatus('disconnected');
      if (pingInterval.current) clearInterval(pingInterval.current);
      const delay = Math.min(backoff.current * 1.5, 15000);
      backoff.current = delay;
      reconnTimeout.current = setTimeout(connect, delay);
    };

    ws.onerror = () => ws.close();
  }, []);

  useEffect(() => {
    connect();

    // Hydrate existing recent transactions from DB on initial load
    fetch('/api/realtime/transactions?page_size=30')
      .then(res => res.json())
      .then(data => {
        if (data.items && data.items.length > 0) {
          const loaded: LiveTransaction[] = data.items.map((item: any) => ({
            event_id: item.event_id,
            transaction_id: item.transaction_id,
            amount: item.amount,
            currency: item.currency || 'INR',
            payment_method: item.payment_method || 'upi',
            merchant_category: item.merchant_category || 'e-commerce',
            country: item.country || 'IN',
            risk_score: item.prediction?.risk_score || 0,
            risk_level: (item.prediction?.risk_level as RiskLevel) || 'LOW',
            explanation: item.prediction?.explanation || '',
            top_factors: item.prediction?.top_factors || [],
            latency_ms: item.prediction?.latency_ms || 0,
            scored_at: item.received_at || item.event_timestamp || new Date().toISOString(),
            source: item.source || 'DATABASE',
            is_synthetic: item.is_synthetic,
            scenario_name: item.scenario_name,
            requires_investigation: item.prediction?.requires_investigation,
          }));
          setTransactions(prev => {
            if (prev.length === 0) {
              loaded.forEach(t => seen.current.add(t.event_id));
              return loaded;
            }
            return prev;
          });
        }
      })
      .catch(() => {});

    // Hydrate recent alerts
    fetch('/api/realtime/alerts?limit=10')
      .then(res => res.json())
      .then(data => {
        if (data.items && data.items.length > 0) {
          const loadedAlerts: LiveAlert[] = data.items.map((a: any) => ({
            alert_id: `ALT-${a.event_id.slice(0, 8).toUpperCase()}`,
            event_id: a.event_id,
            transaction_id: a.transaction_id,
            risk_score: a.risk_score,
            risk_level: (a.risk_level as RiskLevel) || 'HIGH',
            amount: a.amount || 0,
            currency: a.currency || 'INR',
            explanation: a.explanation || '',
            primary_driver: a.top_factors?.[0]?.explanation || 'High risk pattern',
            timestamp: a.scored_at || new Date().toISOString(),
          }));
          setAlerts(prev => (prev.length === 0 ? loadedAlerts : prev));
        }
      })
      .catch(() => {});

    return () => {
      wsRef.current?.close();
      if (reconnTimeout.current) clearTimeout(reconnTimeout.current);
      if (pingInterval.current) clearInterval(pingInterval.current);
    };
  }, [connect]);

  const clear = () => { setTransactions([]); seen.current.clear(); };

  return { wsStatus, transactions, alerts, clientCount, recentTPS, clear };
}

// ── Main Page ─────────────────────────────────────────────────
export function LiveMonitorPage() {
  const navigate = useNavigate();
  const { wsStatus, transactions, alerts, clientCount, recentTPS, clear } = useWS();

  // ── Simulation State ───────────────────────────────────────
  const [scenario, setScenario] = useState('mixed');
  const [tps, setTps] = useState(1.0);
  const [isRunning, setIsRunning] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [loading, setLoading] = useState(false);
  const [dbStatus, setDbStatus] = useState<StatusData | null>(null);
  const [selected, setSelected] = useState<LiveTransaction | null>(null);
  const [error, setError] = useState<string | null>(null);

  // ── API helpers ────────────────────────────────────────────
  const api = async (path: string, method = 'GET', body?: object) => {
    const res = await fetch(path, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) {
      const txt = await res.text();
      throw new Error(`${res.status}: ${txt}`);
    }
    return res.json();
  };

  // ── Poll status every 3 s ──────────────────────────────────
  useEffect(() => {
    const poll = async () => {
      try {
        const s = await api('/api/realtime/status');
        setDbStatus(s);
        if (s.simulation) {
          setIsRunning(!!s.simulation.is_running);
          setIsPaused(!!s.simulation.is_paused);
          if (s.simulation.current_scenario) setScenario(s.simulation.current_scenario);
          if (s.simulation.current_rate_tps) setTps(s.simulation.current_rate_tps);
        }
      } catch { /* silent */ }
    };
    poll();
    const id = setInterval(poll, 3000);
    return () => clearInterval(id);
  }, []);

  // ── Simulation controls ────────────────────────────────────
  const start = async () => {
    setLoading(true); setError(null);
    try {
      await api('/api/realtime/simulation/start', 'POST', { rate_tps: tps, scenario });
      setIsRunning(true); setIsPaused(false);
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  };

  const stop = async () => {
    setLoading(true); setError(null);
    try {
      await api('/api/realtime/simulation/stop', 'POST');
      setIsRunning(false); setIsPaused(false);
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  };

  const togglePause = async () => {
    setLoading(true); setError(null);
    try {
      const path = isPaused ? '/api/realtime/simulation/resume' : '/api/realtime/simulation/pause';
      await api(path, 'POST');
      setIsPaused(p => !p);
    } catch (e: any) { setError(e.message); }
    finally { setLoading(false); }
  };

  const applyConfig = async (newTps: number, newScenario: string) => {
    if (!isRunning) return;
    try {
      await api('/api/realtime/simulation/config', 'POST', { rate_tps: newTps, scenario: newScenario });
    } catch { /* silent — user will see updated state on next poll */ }
  };

  const handleTpsChange = (val: number) => {
    setTps(val);
    applyConfig(val, scenario);
  };

  const handleScenarioChange = (val: string) => {
    setScenario(val);
    applyConfig(tps, val);
  };

  // ── Derived chart data ─────────────────────────────────────
  const low  = (dbStatus?.risk_distribution?.low  || 0) + transactions.filter(t => t.risk_level === 'LOW').length;
  const med  = (dbStatus?.risk_distribution?.medium || 0) + transactions.filter(t => t.risk_level === 'MEDIUM').length;
  const high = (dbStatus?.risk_distribution?.high || 0) + transactions.filter(t => t.risk_level === 'HIGH').length;
  const crit = (dbStatus?.risk_distribution?.critical || 0) + transactions.filter(t => t.risk_level === 'CRITICAL').length;
  const total = Math.max(1, low + med + high + crit);

  const chartData = [
    { name: 'LOW',  count: low,  color: '#10B981', pct: ((low / total) * 100).toFixed(0) },
    { name: 'MED',  count: med,  color: '#F59E0B', pct: ((med / total) * 100).toFixed(0) },
    { name: 'HIGH', count: high, color: '#F97316', pct: ((high / total) * 100).toFixed(0) },
    { name: 'CRIT', count: crit, color: '#EF4444', pct: ((crit / total) * 100).toFixed(0) },
  ];

  const dbTotal   = dbStatus?.pipeline?.total_events_received || 0;
  const avgMs     = dbStatus?.latencies?.avg_total_ms || 0;
  const featMs    = dbStatus?.latencies?.avg_feature_ms || 0;
  const inferMs   = dbStatus?.latencies?.avg_inference_ms || 0;
  const alertCount = transactions.filter(t => t.risk_level === 'HIGH' || t.risk_level === 'CRITICAL').length
                   + (dbStatus?.risk_distribution?.high || 0)
                   + (dbStatus?.risk_distribution?.critical || 0);

  const simBadgeClass = isRunning
    ? isPaused
      ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
      : 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 animate-pulse'
    : 'bg-slate-700 text-slate-400 border border-slate-600';

  return (
    <div className="space-y-5">

      {/* ── Error banner ──────────────────────────────────── */}
      {error && (
        <div className="flex items-center justify-between gap-3 px-4 py-3 bg-rose-50 border border-rose-200 rounded-lg text-sm text-rose-700">
          <span>⚠ {error}</span>
          <button onClick={() => setError(null)} className="text-rose-400 hover:text-rose-700"><X size={14}/></button>
        </div>
      )}

      {/* ── Header ────────────────────────────────────────── */}
      <div className="flex items-center justify-between flex-wrap gap-3 bg-white p-4 rounded-xl border border-slate-200 shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-lg font-bold text-slate-900">Live Transaction Risk Monitor</h1>
            {wsStatus === 'connected' && (
              <span className="flex items-center gap-1 text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-700 border border-emerald-200">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                LIVE
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 mt-0.5">Sub-30ms XGBoost scoring · SHAP explainability · Multi-client WebSocket</p>
        </div>
        <div className="flex items-center gap-2">
          {/* WS status pill */}
          <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs font-medium ${
            wsStatus === 'connected'    ? 'bg-emerald-50 border-emerald-200 text-emerald-700' :
            wsStatus === 'reconnecting' ? 'bg-amber-50 border-amber-200 text-amber-700' :
                                          'bg-rose-50 border-rose-200 text-rose-700'
          }`}>
            {wsStatus === 'connected'    ? <Wifi size={13} className="animate-pulse" /> :
             wsStatus === 'reconnecting' ? <RefreshCw size={13} className="animate-spin" /> :
                                           <WifiOff size={13} />}
            {wsStatus === 'connected' ? `WS Live · ${clientCount} client${clientCount > 1 ? 's' : ''}` :
             wsStatus === 'reconnecting' ? 'Reconnecting…' : 'Disconnected'}
          </div>
          <button
            onClick={clear}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 text-xs text-slate-600 hover:bg-slate-50 transition-colors"
          >
            <RotateCcw size={12} /> Clear
          </button>
        </div>
      </div>

      {/* ── Simulation Control Panel ──────────────────────── */}
      <div className="bg-slate-900 rounded-xl border border-slate-800 p-4 shadow-sm space-y-4">
        {/* Top row: label + status + action buttons */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-600/30 border border-blue-500/40 flex items-center justify-center">
              <Zap size={16} className="text-blue-400" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-semibold text-white">Continuous Event Simulation</span>
                <span className={`text-[10px] px-2 py-0.5 rounded font-mono font-bold ${simBadgeClass}`}>
                  {isRunning ? (isPaused ? 'PAUSED' : 'STREAMING') : 'STOPPED'}
                </span>
              </div>
              <p className="text-[11px] text-slate-400">Synthetic transactions → online features → XGBoost → WebSocket broadcast</p>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-2">
            {!isRunning ? (
              <button
                onClick={start}
                disabled={loading || wsStatus !== 'connected'}
                className="flex items-center gap-1.5 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-lg transition-colors"
              >
                {loading ? <RefreshCw size={14} className="animate-spin" /> : <Play size={14} className="fill-current" />}
                Start Stream
              </button>
            ) : (
              <>
                <button
                  onClick={togglePause}
                  disabled={loading}
                  className="flex items-center gap-1.5 px-3 py-2 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 text-slate-200 text-sm font-medium rounded-lg transition-colors border border-slate-600"
                >
                  {isPaused
                    ? <><Play size={13} className="text-emerald-400 fill-current" /> Resume</>
                    : <><Pause size={13} className="text-amber-400" /> Pause</>}
                </button>
                <button
                  onClick={stop}
                  disabled={loading}
                  className="flex items-center gap-1.5 px-3 py-2 bg-rose-600 hover:bg-rose-500 disabled:opacity-50 text-white text-sm font-semibold rounded-lg transition-colors"
                >
                  <Square size={13} className="fill-current" /> Stop
                </button>
              </>
            )}
          </div>
        </div>

        {/* Controls row: scenario + TPS slider */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-3 border-t border-slate-800">

          {/* Scenario Selector */}
          <div className="space-y-1.5">
            <label className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Scenario</label>
            <div className="grid grid-cols-1 gap-1.5">
              <select
                value={scenario}
                onChange={e => handleScenarioChange(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 text-white text-sm rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
              >
                {SCENARIOS.map(s => (
                  <option key={s.value} value={s.value} className="bg-slate-900">
                    {s.label} — {s.desc}
                  </option>
                ))}
              </select>
              <div className="flex flex-wrap gap-1.5">
                {SCENARIOS.slice(0, 4).map(s => (
                  <button
                    key={s.value}
                    onClick={() => handleScenarioChange(s.value)}
                    className={`text-[10px] px-2 py-1 rounded-md font-medium border transition-colors ${
                      scenario === s.value
                        ? 'bg-blue-600 text-white border-blue-500'
                        : 'bg-slate-800 text-slate-400 border-slate-700 hover:border-slate-500 hover:text-slate-200'
                    }`}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* TPS Slider */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <label className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Speed — Transactions / Second</label>
              <span className="text-lg font-bold font-mono text-white">
                {tps.toFixed(1)} <span className="text-xs text-slate-400">TPS</span>
              </span>
            </div>

            {/* Range slider */}
            <input
              type="range"
              min="0.5"
              max="10"
              step="0.5"
              value={tps}
              onChange={e => handleTpsChange(Number(e.target.value))}
              className="w-full h-2 rounded-full appearance-none cursor-pointer accent-blue-500"
              style={{ background: `linear-gradient(to right, #3B82F6 ${((tps - 0.5) / 9.5) * 100}%, #334155 ${((tps - 0.5) / 9.5) * 100}%)` }}
            />
            <div className="flex justify-between text-[10px] text-slate-500 font-mono">
              <span>0.5 Slow</span>
              <span>2.5</span>
              <span>5.0</span>
              <span>7.5</span>
              <span>10 Fast</span>
            </div>

            {/* Quick presets */}
            <div className="flex gap-1.5 pt-1">
              {TPS_PRESETS.map(p => (
                <button
                  key={p}
                  onClick={() => handleTpsChange(p)}
                  className={`flex-1 text-[10px] py-1 rounded-md font-mono font-bold border transition-colors ${
                    tps === p
                      ? 'bg-blue-600 text-white border-blue-500'
                      : 'bg-slate-800 text-slate-400 border-slate-700 hover:border-slate-500 hover:text-white'
                  }`}
                >
                  {p}×
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* ── KPI Cards ──────────────────────────────────────── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Events Processed</span>
            <Database size={15} className="text-blue-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-bold text-slate-900">{(dbTotal + transactions.length).toLocaleString()}</span>
          </div>
          <p className="text-[10px] text-slate-400 mt-1">DB + live WebSocket events</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Live TPS</span>
            <Activity size={15} className="text-emerald-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-bold text-slate-900">{recentTPS}</span>
            <span className="text-xs text-slate-400 font-mono">/ sec</span>
          </div>
          <p className="text-[10px] text-slate-400 mt-1">5-second rolling window</p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Avg Latency</span>
            <Gauge size={15} className="text-indigo-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-bold text-slate-900">{avgMs > 0 ? avgMs.toFixed(1) : '—'}</span>
            <span className="text-xs text-slate-400 font-mono">ms</span>
          </div>
          <p className="text-[10px] text-slate-400 mt-1">
            {featMs > 0 ? `Feat: ${featMs}ms · Infer: ${inferMs}ms` : 'Start simulation to measure'}
          </p>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">High-Risk Alerts</span>
            <ShieldAlert size={15} className="text-rose-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-bold text-rose-600">{alertCount}</span>
            <span className="text-[11px] font-semibold text-rose-600 bg-rose-50 px-1.5 py-0.5 rounded border border-rose-100">
              {total > 1 ? (((high + crit) / total) * 100).toFixed(1) : '0.0'}%
            </span>
          </div>
          <p className="text-[10px] text-slate-400 mt-1">HIGH + CRITICAL tier</p>
        </div>
      </div>

      {/* ── Main 2-Column Layout ───────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">

        {/* ── Left: Live Feed (7 cols) ──────────────────────── */}
        <div className="lg:col-span-7 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Live Transaction Feed</h2>
              <span className="text-xs bg-slate-200 text-slate-700 px-2 py-0.5 rounded-full font-mono font-semibold">
                {transactions.length}
              </span>
            </div>
            <span className="text-[11px] text-slate-400 flex items-center gap-1">
              <TrendingUp size={11} /> Updates live · no refresh needed
            </span>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm">
            {transactions.length === 0 ? (
              /* Empty state */
              <div className="py-16 px-8 text-center">
                <div className="w-14 h-14 rounded-full bg-slate-100 text-slate-400 flex items-center justify-center mx-auto mb-4">
                  <Activity size={22} className={isRunning && !isPaused ? 'animate-pulse' : ''} />
                </div>
                {wsStatus !== 'connected' ? (
                  <>
                    <h3 className="text-sm font-semibold text-slate-700">WebSocket not connected</h3>
                    <p className="text-xs text-slate-400 mt-1 max-w-xs mx-auto">
                      Make sure the backend is running on port 8000.
                      Current status: <strong>{wsStatus}</strong>
                    </p>
                  </>
                ) : isRunning && !isPaused ? (
                  <>
                    <h3 className="text-sm font-semibold text-slate-700">Simulation running — waiting for first event…</h3>
                    <p className="text-xs text-slate-400 mt-1">
                      At {tps} TPS, the first event should appear in ~{Math.ceil(1 / tps)}s
                    </p>
                  </>
                ) : (
                  <>
                    <h3 className="text-sm font-semibold text-slate-700">Start the simulation to see live transactions</h3>
                    <p className="text-xs text-slate-400 mt-1 max-w-sm mx-auto">
                      Choose a scenario and speed above, then click <strong>Start Stream</strong>.
                    </p>
                    <button
                      onClick={start}
                      disabled={loading || wsStatus !== 'connected'}
                      className="mt-4 inline-flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-semibold rounded-lg transition-colors"
                    >
                      <Play size={14} className="fill-current" /> Start Simulation
                    </button>
                  </>
                )}
              </div>
            ) : (
              <div className="divide-y divide-slate-100 max-h-[600px] overflow-y-auto">
                {transactions.map(txn => {
                  const c = RISK_COLOR[txn.risk_level] || RISK_COLOR.LOW;
                  const isActive = selected?.event_id === txn.event_id;
                  return (
                    <div
                      key={txn.event_id}
                      onClick={() => setSelected(isActive ? null : txn)}
                      className={`flex items-center justify-between gap-3 px-4 py-3 cursor-pointer transition-colors hover:bg-slate-50 ${
                        isActive ? 'bg-blue-50 border-l-4 border-l-blue-600' : ''
                      } ${txn.risk_level === 'CRITICAL' ? 'bg-rose-50/40' : txn.risk_level === 'HIGH' ? 'bg-orange-50/30' : ''}`}
                    >
                      {/* Score circle */}
                      <div className={`w-10 h-10 shrink-0 rounded-lg flex items-center justify-center text-xs font-bold font-mono border ${c.bg} ${c.text} ${c.border}`}>
                        {txn.risk_score}
                      </div>

                      {/* Info */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-1.5 flex-wrap">
                          <span className="text-xs font-bold text-slate-900 font-mono truncate">{txn.transaction_id}</span>
                          <span className="text-[10px] bg-slate-100 text-slate-600 px-1.5 py-0.5 rounded uppercase font-semibold">{txn.payment_method}</span>
                          <span className="text-[10px] text-slate-400 capitalize">{txn.merchant_category.replace(/_/g, ' ')}</span>
                          {txn.country !== 'IN' && (
                            <span className="text-[10px] bg-orange-100 text-orange-700 px-1.5 py-0.5 rounded font-semibold">{txn.country}</span>
                          )}
                        </div>
                        <p className="text-[11px] text-slate-500 mt-0.5 truncate">
                          {txn.explanation || 'Scored by XGBoost champion model'}
                        </p>
                      </div>

                      {/* Amount + badge */}
                      <div className="text-right shrink-0">
                        <div className="text-sm font-bold text-slate-900">{fmt(txn.amount)}</div>
                        <div className="mt-0.5 flex items-center justify-end gap-1">
                          <RiskBadge level={txn.risk_level} />
                          {txn.latency_ms > 0 && (
                            <span className="text-[10px] text-slate-400 font-mono">{txn.latency_ms.toFixed(0)}ms</span>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Selected Transaction Detail */}
          {selected && (
            <div className="bg-white border-2 border-blue-200 rounded-xl p-4 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-xs font-bold font-mono text-slate-900">{selected.transaction_id}</span>
                  <RiskBadge level={selected.risk_level} score={selected.risk_score} />
                  <span className="text-xs text-slate-500">{fmt(selected.amount)}</span>
                  <span className="text-xs text-slate-400 uppercase font-mono">{selected.payment_method}</span>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => navigate(`/investigations?case=${selected.transaction_id}`)}
                    className="flex items-center gap-1 px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold rounded-lg transition-colors"
                  >
                    Investigate <ArrowUpRight size={12} />
                  </button>
                  <button onClick={() => setSelected(null)} className="text-slate-400 hover:text-slate-700 p-1">
                    <X size={14} />
                  </button>
                </div>
              </div>

              {selected.explanation && (
                <p className="text-xs text-slate-700 bg-slate-50 px-3 py-2 rounded-lg border border-slate-200">
                  {selected.explanation}
                </p>
              )}

              {selected.top_factors.length > 0 && (
                <div>
                  <p className="text-[11px] font-semibold text-slate-500 uppercase tracking-wider mb-2">SHAP Feature Drivers</p>
                  <div className="space-y-1.5">
                    {selected.top_factors.slice(0, 5).map((f, i) => (
                      <div key={i} className="flex items-center justify-between bg-slate-50 border border-slate-200 rounded-lg px-3 py-2 text-xs">
                        <span className="text-slate-700">{f.explanation || f.feature || `Factor ${i + 1}`}</span>
                        <span className={`font-mono font-bold ${f.direction === 'increases_risk' ? 'text-rose-600' : 'text-emerald-600'}`}>
                          {f.direction === 'increases_risk' ? '+' : '-'}{Math.abs(f.contribution_points || 0).toFixed(1)} pts
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* ── Right: Risk Chart + Alerts (5 cols) ──────────── */}
        <div className="lg:col-span-5 space-y-5">

          {/* Risk Distribution Chart */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <h2 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Live Risk Distribution</h2>
              <span className="text-xs text-slate-400">{(low + med + high + crit).toLocaleString()} evaluated</span>
            </div>
            <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm">
              <div className="h-36">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} layout="vertical" margin={{ top: 2, right: 40, left: 4, bottom: 2 }}>
                    <XAxis type="number" hide />
                    <YAxis
                      dataKey="name"
                      type="category"
                      tickLine={false}
                      axisLine={false}
                      tick={{ fontSize: 11, fontWeight: 700, fill: '#475569' }}
                      width={34}
                    />
                    <Tooltip
                      cursor={{ fill: '#F8FAFC' }}
                      content={({ active, payload }) =>
                        active && payload?.length ? (
                          <div className="bg-slate-900 text-white text-xs px-3 py-2 rounded-lg shadow-lg">
                            <span className="font-bold">{payload[0].payload.name}:</span>{' '}
                            {payload[0].payload.count} ({payload[0].payload.pct}%)
                          </div>
                        ) : null
                      }
                    />
                    <Bar dataKey="count" radius={[0, 5, 5, 0]}>
                      {chartData.map((entry, i) => (
                        <Cell key={i} fill={entry.color} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              {/* Legend row */}
              <div className="flex justify-around mt-2 pt-2 border-t border-slate-100">
                {chartData.map(d => (
                  <div key={d.name} className="text-center">
                    <div className="text-base font-bold" style={{ color: d.color }}>{d.count}</div>
                    <div className="text-[10px] text-slate-400 font-semibold">{d.name}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* High-Risk Alert Stream */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <h2 className="text-sm font-bold text-rose-700 uppercase tracking-wider flex items-center gap-1.5">
                <AlertTriangle size={14} /> High-Risk Intercept Stream
              </h2>
              <span className="text-[10px] bg-rose-100 text-rose-800 px-1.5 py-0.5 rounded font-bold font-mono">
                {alerts.length}
              </span>
            </div>

            <div className="space-y-2.5 max-h-[400px] overflow-y-auto">
              {alerts.length === 0 ? (
                <div className="bg-white border border-slate-200 rounded-xl p-8 text-center">
                  <CheckCircle2 size={22} className="text-emerald-500 mx-auto mb-2" />
                  <p className="text-xs font-semibold text-slate-700">No active critical alerts</p>
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    HIGH & CRITICAL transactions surface here automatically.
                  </p>
                </div>
              ) : (
                alerts.slice(0, 20).map((alert, i) => {
                  const c = RISK_COLOR[alert.risk_level] || RISK_COLOR.HIGH;
                  return (
                    <div
                      key={alert.alert_id || i}
                      className={`bg-white border rounded-xl p-3.5 shadow-sm hover:shadow-md transition-shadow ${c.border}`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2 flex-wrap">
                          <RiskBadge level={alert.risk_level} score={alert.risk_score} />
                          <span className="text-xs font-bold font-mono text-slate-900">{alert.transaction_id}</span>
                        </div>
                        <span className="text-sm font-bold text-rose-600">{fmt(alert.amount)}</span>
                      </div>
                      {alert.explanation && (
                        <p className="text-xs text-slate-600 mt-2 leading-relaxed">{alert.explanation}</p>
                      )}
                      <div className="flex items-center justify-between mt-2.5 pt-2 border-t border-slate-100 text-[11px]">
                        <span className="text-slate-400 font-mono truncate max-w-[180px]">
                          {alert.primary_driver || 'Risk anomaly detected'}
                        </span>
                        <button
                          onClick={() => navigate(`/investigations?case=${alert.transaction_id}`)}
                          className="text-blue-600 hover:text-blue-800 font-semibold flex items-center gap-0.5 shrink-0 ml-2"
                        >
                          Investigate <ChevronRight size={12} />
                        </button>
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>

      {/* ── Footer debug bar ──────────────────────────────── */}
      <div className="flex flex-wrap gap-4 text-[11px] text-slate-400 font-mono px-1">
        <span>WS: <strong className={wsStatus === 'connected' ? 'text-emerald-600' : 'text-rose-600'}>{wsStatus}</strong></span>
        <span>Sim: <strong className={isRunning ? 'text-emerald-600' : 'text-slate-500'}>{isRunning ? (isPaused ? 'paused' : 'running') : 'stopped'}</strong></span>
        <span>Scenario: <strong className="text-slate-600">{scenario}</strong></span>
        <span>TPS: <strong className="text-blue-600">{tps}</strong></span>
        <span>Live events: <strong className="text-slate-600">{transactions.length}</strong></span>
        <span>DB total: <strong className="text-slate-600">{dbTotal}</strong></span>
      </div>
    </div>
  );
}
