// ─────────────────────────────────────────────────────────────
// RazorGuard AI — Core UI Components
// ─────────────────────────────────────────────────────────────
import React from 'react';
import { cn, riskColors } from '../../lib/utils';
import type { RiskLevel } from '../../api/types';

// ── Button ────────────────────────────────────────────────────
interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
  children: React.ReactNode;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading,
  children,
  className,
  disabled,
  ...props
}: ButtonProps) {
  const base = 'inline-flex items-center justify-center gap-2 font-medium rounded-md transition-all focus:outline-none focus:ring-2 focus:ring-offset-1 focus:ring-slate-400 disabled:opacity-50 disabled:cursor-not-allowed';

  const variants = {
    primary: 'bg-[#1E3A5F] text-white hover:bg-[#16305A] active:bg-[#122848]',
    secondary: 'bg-slate-100 text-slate-700 hover:bg-slate-200 border border-slate-200',
    ghost: 'text-slate-600 hover:bg-slate-100 hover:text-slate-900',
    danger: 'bg-red-600 text-white hover:bg-red-700 active:bg-red-800',
    outline: 'border border-slate-300 text-slate-700 hover:border-slate-400 hover:bg-slate-50',
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-sm',
  };

  return (
    <button
      className={cn(base, variants[variant], sizes[size], className)}
      disabled={disabled || loading}
      {...props}
    >
      {loading && (
        <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
      )}
      {children}
    </button>
  );
}

// ── Card ──────────────────────────────────────────────────────
interface CardProps {
  children: React.ReactNode;
  className?: string;
  padding?: 'none' | 'sm' | 'md' | 'lg';
}

export function Card({ children, className, padding = 'md' }: CardProps) {
  const paddings = { none: '', sm: 'p-4', md: 'p-5', lg: 'p-6' };
  return (
    <div className={cn('bg-white border border-slate-200 rounded-xl', paddings[padding], className)}>
      {children}
    </div>
  );
}

// ── RiskBadge ─────────────────────────────────────────────────
interface RiskBadgeProps {
  level: RiskLevel | string;
  size?: 'sm' | 'md' | 'lg';
  showDot?: boolean;
}

export function RiskBadge({ level, size = 'md', showDot = false }: RiskBadgeProps) {
  const c = riskColors(level);
  const sizes = {
    sm: 'text-[10px] px-1.5 py-0.5 font-semibold tracking-wide',
    md: 'text-xs px-2 py-1 font-semibold tracking-wide',
    lg: 'text-sm px-3 py-1.5 font-semibold tracking-wide',
  };

  return (
    <span className={cn('inline-flex items-center gap-1.5 rounded-md border', c.text, c.bg, c.border, sizes[size])}>
      {showDot && <span className={cn('w-1.5 h-1.5 rounded-full', c.dot)} />}
      {level.toUpperCase()}
    </span>
  );
}

// ── StatusBadge ───────────────────────────────────────────────
interface StatusBadgeProps {
  status: string;
}

export function StatusBadge({ status }: StatusBadgeProps) {
  const styles: Record<string, string> = {
    approved: 'bg-green-50 text-green-700 border-green-200',
    pending: 'bg-slate-50 text-slate-600 border-slate-200',
    declined: 'bg-red-50 text-red-600 border-red-200',
    flagged: 'bg-amber-50 text-amber-700 border-amber-200',
    reversed: 'bg-purple-50 text-purple-700 border-purple-200',
    open: 'bg-blue-50 text-blue-700 border-blue-200',
    resolved: 'bg-green-50 text-green-700 border-green-200',
  };

  const style = styles[status.toLowerCase()] ?? 'bg-slate-50 text-slate-600 border-slate-200';

  return (
    <span className={cn('inline-flex items-center text-xs px-2 py-0.5 rounded-md border font-medium', style)}>
      {status.charAt(0).toUpperCase() + status.slice(1)}
    </span>
  );
}

// ── Skeleton ──────────────────────────────────────────────────
interface SkeletonProps {
  className?: string;
  lines?: number;
}

export function Skeleton({ className, lines = 1 }: SkeletonProps) {
  if (lines === 1) {
    return <div className={cn('skeleton h-4', className)} />;
  }
  return (
    <div className="space-y-2">
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className={cn('skeleton h-4', i === lines - 1 ? 'w-3/4' : 'w-full', className)} />
      ))}
    </div>
  );
}

// ── EmptyState ────────────────────────────────────────────────
interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description?: string;
  action?: React.ReactNode;
}

export function EmptyState({ icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-16 px-4 text-center">
      {icon && <div className="text-slate-300 mb-4">{icon}</div>}
      <h3 className="text-sm font-semibold text-slate-700">{title}</h3>
      {description && <p className="text-sm text-slate-500 mt-1 max-w-sm">{description}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

// ── ErrorState ────────────────────────────────────────────────
interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
}

export function ErrorState({
  title = 'Failed to load data',
  message = 'An error occurred while fetching data from the server.',
  onRetry,
}: ErrorStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center px-4">
      <div className="w-10 h-10 rounded-full bg-red-50 flex items-center justify-center mb-3">
        <span className="text-red-500 text-lg">⚠</span>
      </div>
      <h3 className="text-sm font-semibold text-slate-800">{title}</h3>
      <p className="text-xs text-slate-500 mt-1 max-w-sm">{message}</p>
      {onRetry && (
        <Button variant="outline" size="sm" className="mt-4" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}

// ── Modal ─────────────────────────────────────────────────────
interface ModalProps {
  open: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  size?: 'sm' | 'md' | 'lg';
}

export function Modal({ open, onClose, title, children, size = 'md' }: ModalProps) {
  if (!open) return null;

  const sizes = {
    sm: 'max-w-sm',
    md: 'max-w-md',
    lg: 'max-w-2xl',
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="absolute inset-0 bg-slate-900/40 backdrop-blur-[2px]"
        onClick={onClose}
      />
      <div className={cn('relative bg-white rounded-xl shadow-xl border border-slate-200 w-full fade-in', sizes[size])}>
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <h2 className="text-sm font-semibold text-slate-900">{title}</h2>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 transition-colors p-1 rounded"
          >
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
              <path d="M1 1l12 12M13 1L1 13" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
            </svg>
          </button>
        </div>
        <div className="px-5 py-4">{children}</div>
      </div>
    </div>
  );
}

// ── Timeline ──────────────────────────────────────────────────
interface TimelineItem {
  timestamp: string;
  event: string;
  actor: string;
  actor_type: string;
  description: string;
  status: string;
}

interface TimelineProps {
  items: TimelineItem[];
  additionalItems?: TimelineItem[];
}

export function Timeline({ items, additionalItems = [] }: TimelineProps) {
  const all = [...items, ...additionalItems];

  const actorBg: Record<string, string> = {
    system: 'bg-slate-100 text-slate-600',
    ai: 'bg-blue-50 text-blue-700',
    human: 'bg-green-50 text-green-700',
  };

  return (
    <div className="space-y-0">
      {all.map((item, idx) => (
        <div key={idx} className="flex gap-4">
          <div className="flex flex-col items-center">
            <div className={cn(
              'w-2 h-2 rounded-full mt-1.5 shrink-0 ring-2 ring-white',
              item.actor_type === 'human'
                ? 'bg-green-500'
                : item.actor_type === 'ai'
                ? 'bg-blue-500'
                : 'bg-slate-400'
            )} />
            {idx < all.length - 1 && (
              <div className="w-px flex-1 bg-slate-200 my-1" />
            )}
          </div>
          <div className="pb-4 flex-1 min-w-0">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium text-slate-700 leading-relaxed">{item.description}</p>
                <div className="flex items-center gap-2 mt-1">
                  <span className={cn('text-[10px] px-1.5 py-0.5 rounded font-medium', actorBg[item.actor_type] ?? 'bg-slate-100 text-slate-600')}>
                    {item.actor_type}
                  </span>
                  <span className="text-[10px] text-slate-400">{item.actor}</span>
                </div>
              </div>
              <span className="text-[10px] text-slate-400 font-mono shrink-0 mt-0.5">{item.timestamp}</span>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

// ── EvidenceCard ──────────────────────────────────────────────
import type { InvestigationEvidence } from '../../api/types';

interface EvidenceCardProps {
  evidence: InvestigationEvidence;
}

export function EvidenceCard({ evidence }: EvidenceCardProps) {
  const c = riskColors(evidence.severity);
  const isPositive = evidence.impact_points > 0;

  return (
    <div className={cn('rounded-lg border p-4', c.border, c.bg)}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1.5">
            <span className={cn('text-[10px] font-semibold uppercase tracking-wide px-1.5 py-0.5 rounded border', c.text, c.border, 'bg-white/60')}>
              {evidence.severity}
            </span>
            <span className="text-[10px] text-slate-500">{evidence.category}</span>
          </div>
          <p className="text-sm font-medium text-slate-800">{evidence.title}</p>
          <p className="text-xs text-slate-600 mt-1 leading-relaxed">{evidence.observation}</p>
          <p className="text-[10px] text-slate-400 mt-1.5">Source: {evidence.data_source}</p>
        </div>
        <div className={cn('shrink-0 text-right')}>
          <span className={cn(
            'text-sm font-bold tabular-nums',
            isPositive ? 'text-red-600' : 'text-green-600'
          )}>
            {isPositive ? '+' : ''}{evidence.impact_points.toFixed(1)}
          </span>
          <p className="text-[10px] text-slate-400">impact pts</p>
        </div>
      </div>
    </div>
  );
}

// ── RiskFactorCard ────────────────────────────────────────────
import type { InvestigationRiskFactor } from '../../api/types';

interface RiskFactorCardProps {
  factor: InvestigationRiskFactor;
}

export function RiskFactorCard({ factor }: RiskFactorCardProps) {
  const c = riskColors(factor.severity);
  return (
    <div className="flex items-start gap-3 py-3 border-b border-slate-100 last:border-0">
      <div className={cn('mt-0.5 w-1.5 h-1.5 rounded-full shrink-0', c.dot)} />
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-medium text-slate-800">{factor.title}</p>
            <p className="text-[10px] text-slate-500 mt-0.5">{factor.category}</p>
          </div>
          <div className="text-right shrink-0">
            <p className={cn('text-xs font-semibold tabular-nums', c.text)}>{String(factor.detected_value)}</p>
            <p className="text-[10px] text-slate-400">baseline: {String(factor.baseline_value)}</p>
          </div>
        </div>
        <p className="text-[11px] text-slate-500 mt-1">{factor.description}</p>
      </div>
    </div>
  );
}
