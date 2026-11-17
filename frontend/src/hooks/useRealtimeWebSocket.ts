// ─────────────────────────────────────────────────────────────
// RazorGuard AI — Real-Time WebSocket Hook with Auto-Reconnect
// ─────────────────────────────────────────────────────────────
import { useState, useEffect, useRef, useCallback } from 'react';
import type { RealtimeTransactionItem, RealtimeAlertItem } from '../api/types';

export type WSConnectionStatus = 'connected' | 'connecting' | 'reconnecting' | 'disconnected';

export interface WSMessageEnvelope {
  event_id: string;
  event_type: string;
  timestamp: string;
  data: Record<string, unknown>;
}

export function useRealtimeWebSocket() {
  const [status, setStatus] = useState<WSConnectionStatus>('connecting');
  const [transactions, setTransactions] = useState<RealtimeTransactionItem[]>([]);
  const [alerts, setAlerts] = useState<RealtimeAlertItem[]>([]);
  const [investigations, setInvestigations] = useState<any[]>([]);
  const [clientCount, setClientCount] = useState<number>(1);
  const [recentTPS, setRecentTPS] = useState<number>(0);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const pingIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const backoffRef = useRef<number>(1000);
  const seenEventIdsRef = useRef<Set<string>>(new Set());
  const tpsWindowRef = useRef<number[]>([]);

  const connect = useCallback(() => {
    // Determine WS protocol based on window.location
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const host = window.location.host;
    const wsUrl = `${protocol}//${host}/api/realtime/ws`;

    if (wsRef.current) {
      wsRef.current.close();
    }

    setStatus(backoffRef.current > 1000 ? 'reconnecting' : 'connecting');
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      setStatus('connected');
      backoffRef.current = 1000; // Reset backoff upon successful connection

      // Setup ping every 25s
      if (pingIntervalRef.current) clearInterval(pingIntervalRef.current);
      pingIntervalRef.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'ping' }));
        }
      }, 25000);
    };

    ws.onmessage = (event) => {
      try {
        const msg: WSMessageEnvelope = JSON.parse(event.data);

        if (msg.event_type === 'system.status') {
          if (msg.data.connected_clients) {
            setClientCount(Number(msg.data.connected_clients));
          }
        } else if (msg.event_type === 'transaction.scored') {
          const data = msg.data as any;
          const eventId = String(data.event_id || msg.event_id);

          // Idempotency: Prevent rendering duplicate transactions
          if (seenEventIdsRef.current.has(eventId)) {
            return;
          }
          seenEventIdsRef.current.add(eventId);

          // Update rolling TPS window
          const now = Date.now();
          tpsWindowRef.current.push(now);
          tpsWindowRef.current = tpsWindowRef.current.filter((t) => now - t < 5000);
          setRecentTPS(Number((tpsWindowRef.current.length / 5).toFixed(1)));

          const item: RealtimeTransactionItem = {
            event_id: eventId,
            transaction_id: data.transaction_id || `RT-${eventId.slice(0, 8)}`,
            source: data.source || 'SIMULATION',
            is_synthetic: true,
            amount: Number(data.amount || 0),
            currency: data.currency || 'INR',
            payment_method: data.payment_method || 'upi',
            merchant_category: data.merchant_category || 'e-commerce',
            country: data.country || 'IN',
            event_timestamp: msg.timestamp,
            received_at: data.scored_at || msg.timestamp,
            processing_status: 'scored',
            prediction: {
              risk_score: Number(data.risk_score || 0),
              risk_level: data.risk_level || 'LOW',
              probability: Number(data.probability || 0),
              confidence: Number(data.confidence || 0.95),
              requires_investigation: Boolean(data.requires_investigation),
              auto_declined: Boolean(data.auto_declined),
              top_factors: data.top_factors || [],
              explanation: data.explanation || '',
              latency_ms: data.latencies?.total_ms,
              scored_at: data.scored_at,
            },
          };

          setTransactions((prev) => [item, ...prev.slice(0, 99)]);
        } else if (msg.event_type === 'transaction.alert') {
          const alertData = msg.data as any;
          setAlerts((prev) => [alertData as RealtimeAlertItem, ...prev.slice(0, 49)]);
        } else if (msg.event_type === 'investigation.created') {
          const invData = msg.data as any;
          setInvestigations((prev) => [invData, ...prev.slice(0, 49)]);
        }
      } catch (err) {
        console.warn('[WS] Failed to parse message', err);
      }
    };

    ws.onclose = () => {
      setStatus('disconnected');
      if (pingIntervalRef.current) clearInterval(pingIntervalRef.current);

      // Reconnect with exponential backoff (1s, 2s, 4s, up to 10s)
      const nextDelay = Math.min(backoffRef.current * 1.5, 10000);
      backoffRef.current = nextDelay;
      reconnectTimeoutRef.current = setTimeout(connect, nextDelay);
    };

    ws.onerror = () => {
      ws.close();
    };
  }, []);

  useEffect(() => {
    connect();
    return () => {
      if (wsRef.current) wsRef.current.close();
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (pingIntervalRef.current) clearInterval(pingIntervalRef.current);
    };
  }, [connect]);

  return {
    status,
    transactions,
    alerts,
    investigations,
    clientCount,
    recentTPS,
    clearTransactions: () => {
      setTransactions([]);
      seenEventIdsRef.current.clear();
    },
    clearAlerts: () => setAlerts([]),
  };
}
