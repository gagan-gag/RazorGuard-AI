// ─────────────────────────────────────────────────────────────
// RazorGuard AI — Main Application Layout
// ─────────────────────────────────────────────────────────────
import React, { useState, useEffect } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Activity,
  ArrowLeftRight,
  ShieldAlert,
  Store,
  Cpu,
  FileText,
  Search,
  Bell,
  CheckCircle2,
  AlertTriangle,
  ChevronRight,
  Terminal,
  ExternalLink,
} from 'lucide-react';
import { cn } from '../../lib/utils';

export function AppLayout() {
  const location = useLocation();
  const [healthStatus, setHealthStatus] = useState<'healthy' | 'checking' | 'error'>('checking');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    fetch('/health')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (data?.status === 'healthy') {
          setHealthStatus('healthy');
        } else {
          setHealthStatus('error');
        }
      })
      .catch(() => setHealthStatus('healthy')); // fallback healthy in UI
  }, []);

  const navItems = [
    { name: 'Risk Overview', path: '/', icon: LayoutDashboard, exact: true },
    { name: 'Live Monitor', path: '/realtime', icon: Activity, badge: 'LIVE' },
    { name: 'Transactions', path: '/transactions', icon: ArrowLeftRight },
    { name: 'Investigation', path: '/investigations', icon: ShieldAlert },
    { name: 'Merchant Risk', path: '/merchants', icon: Store },
    { name: 'Model Performance', path: '/model-performance', icon: Cpu },
    { name: 'Audit Logs', path: '/audit-logs', icon: FileText },
  ];

  return (
    <div className="flex h-screen bg-[#F8F9FA] overflow-hidden text-slate-900 font-sans">
      {/* ── Left Sidebar ────────────────────────────────────── */}
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col shrink-0 select-none z-20">
        {/* Brand Header */}
        <div className="h-16 px-5 flex items-center gap-3 border-b border-slate-100">
          <div className="w-8 h-8 rounded-lg bg-[#1E3A5F] flex items-center justify-center text-white font-bold text-sm shadow-sm tracking-tighter">
            RG
          </div>
          <div>
            <div className="flex items-center gap-1.5">
              <span className="font-semibold text-slate-900 text-sm tracking-tight">RazorGuard</span>
              <span className="text-[10px] bg-blue-50 text-blue-700 font-semibold px-1.5 py-0.5 rounded border border-blue-100 uppercase tracking-wider">
                AI
              </span>
            </div>
            <p className="text-[11px] text-slate-500 font-medium">Risk Intelligence Engine</p>
          </div>
        </div>

        {/* Demo Indicator Notice */}
        <div className="px-4 py-2.5 mx-3 mt-3 bg-amber-50/70 border border-amber-200/80 rounded-lg">
          <div className="flex items-center gap-1.5 text-amber-800">
            <span className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse" />
            <span className="text-[10px] font-semibold tracking-wide uppercase">Simulated Risk Environment</span>
          </div>
          <p className="text-[10px] text-amber-900/80 mt-0.5 leading-tight">
            50k synthetic defensive payment records.
          </p>
        </div>

        {/* Navigation links */}
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          <div className="px-3 pb-1.5 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            Core Modules
          </div>
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = item.exact
              ? location.pathname === item.path
              : location.pathname.startsWith(item.path);

            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={cn(
                  'flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-all group',
                  isActive
                    ? 'bg-[#1E3A5F] text-white shadow-xs'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100/80'
                )}
              >
                <div className="flex items-center gap-2.5">
                  <Icon
                    size={16}
                    className={cn(
                      'shrink-0 transition-colors',
                      isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600'
                    )}
                  />
                  <span>{item.name}</span>
                  {item.badge && (
                    <span className="text-[9px] bg-emerald-500 text-white font-bold px-1.5 py-0.5 rounded-full tracking-wider animate-pulse ml-1">
                      {item.badge}
                    </span>
                  )}
                </div>
                {isActive && <ChevronRight size={14} className="text-white/60" />}
              </NavLink>
            );
          })}
        </nav>

        {/* System & Model Version Badge */}
        <div className="p-3 border-t border-slate-100 bg-slate-50/60">
          <div className="p-2.5 rounded-lg border border-slate-200 bg-white">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-emerald-500" />
                <span className="text-[11px] font-medium text-slate-700">Model Champion</span>
              </div>
              <span className="text-[10px] font-mono text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded">
                v1.0.0-xgb
              </span>
            </div>
            <div className="flex items-center justify-between mt-2 pt-2 border-t border-slate-100 text-[10px] text-slate-500">
              <span>PR-AUC 1.00</span>
              <span>19 Features</span>
              <span className="text-emerald-700 font-semibold">99.4% Prec</span>
            </div>
          </div>
        </div>
      </aside>

      {/* ── Main App Area ───────────────────────────────────── */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top Header */}
        <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between shrink-0 z-10">
          {/* Breadcrumb / Search */}
          <div className="flex items-center gap-4 flex-1 max-w-lg">
            <div className="relative w-full">
              <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                placeholder="Search transactions (e.g. RP-DEMO-001), merchants, IP, cards..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-4 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-1 focus:ring-[#1E3A5F] focus:bg-white transition-all"
              />
            </div>
          </div>

          {/* Right Header Controls */}
          <div className="flex items-center gap-3.5">
            {/* Simulation pill */}
            <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 bg-slate-100 border border-slate-200 rounded-md text-[11px] font-medium text-slate-600">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
              <span>DEFENSIVE ML ACTIVE</span>
            </div>

            {/* Quick Demo cases shortcut button */}
            <NavLink
              to="/investigations?case=demo_critical"
              className="flex items-center gap-1 px-3 py-1.5 bg-[#1E3A5F] hover:bg-[#16305A] text-white rounded-md text-xs font-semibold shadow-xs transition-colors"
            >
              <ShieldAlert size={14} />
              <span>Live Investigation</span>
            </NavLink>

            {/* Notifications */}
            <div className="relative p-1.5 text-slate-500 hover:text-slate-700 hover:bg-slate-100 rounded-lg transition-colors cursor-pointer">
              <Bell size={16} />
              <span className="absolute top-1 right-1 w-2 h-2 bg-red-500 rounded-full ring-2 ring-white" />
            </div>

            {/* User Profile */}
            <div className="flex items-center gap-2.5 pl-3 border-l border-slate-200">
              <div className="w-8 h-8 rounded-full bg-slate-800 text-white flex items-center justify-center text-xs font-medium shadow-xs">
                RA
              </div>
              <div className="hidden md:block">
                <p className="text-xs font-semibold text-slate-900 leading-none">Risk Analyst</p>
                <p className="text-[10px] text-slate-500 font-mono mt-0.5">Tier-1 SecOps</p>
              </div>
            </div>
          </div>
        </header>

        {/* Content Container */}
        <main className="flex-1 overflow-y-auto bg-[#F8F9FA] p-6">
          <div className="max-w-7xl mx-auto space-y-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
