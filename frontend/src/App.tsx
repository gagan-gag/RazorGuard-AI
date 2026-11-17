// ─────────────────────────────────────────────────────────────
// RazorGuard AI — Main Router Entrypoint
// ─────────────────────────────────────────────────────────────
import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ToastProvider } from './contexts/ToastContext';
import { AppLayout } from './components/layout/AppLayout';

import { RiskOverviewPage } from './pages/RiskOverview';
import { LiveMonitorPage } from './pages/LiveMonitor';
import { TransactionsPage } from './pages/Transactions';
import { InvestigationPage } from './pages/Investigation';
import { MerchantsPage } from './pages/Merchants';
import { ModelPerformancePage } from './pages/ModelPerformance';
import { AuditLogsPage } from './pages/AuditLogs';

export function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<AppLayout />}>
            <Route path="/" element={<RiskOverviewPage />} />
            <Route path="/realtime" element={<LiveMonitorPage />} />
            <Route path="/transactions" element={<TransactionsPage />} />
            <Route path="/investigations" element={<InvestigationPage />} />
            <Route path="/investigations/:id" element={<InvestigationPage />} />
            <Route path="/merchants" element={<MerchantsPage />} />
            <Route path="/model-performance" element={<ModelPerformancePage />} />
            <Route path="/audit-logs" element={<AuditLogsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  );
}

export default App;
