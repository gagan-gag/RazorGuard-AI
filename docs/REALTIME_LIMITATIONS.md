# RazorGuard AI 2.0 — Architectural Boundaries & Limitations

> **"Intelligent Risk. Explainable Decisions."**  
> Transparent documentation of engineering trade-offs, system boundaries, and production roadmap.

---

## 1. Prototype Scope & Architectural Boundaries

RazorGuard AI 2.0 is designed as an enterprise-grade real-time risk intelligence platform prototype. While fully operational, production deployment requires awareness of the following intentional engineering boundaries:

### 1.1 In-Memory Sliding Window Caching
- **Current Behavior**: `OnlineFeatureStore` maintains customer transaction history in an in-memory sliding deque for sub-millisecond velocity calculation ($<8\text{ ms}$). Cold-start queries pull initial historical aggregates from the database.
- **Limitation**: In-memory window buffers reset upon application restart (though historical aggregates are persisted in the database).
- **Production Recommendation**: Transition sliding window buffers to a distributed Redis Cluster using Sorted Sets (`ZADD` with millisecond Unix epoch scores and `ZREMRANGEBYSCORE` for eviction).

### 1.2 Single-Node WebSocket Registry
- **Current Behavior**: `WebSocketManager` manages active client connections in-memory within the FastAPI application instance using an `asyncio.Lock`.
- **Limitation**: Connected browsers receive broadcasts only from the specific backend instance they are attached to.
- **Production Recommendation**: Introduce a lightweight Redis Pub/Sub message broker or RabbitMQ exchange to synchronize WebSocket events across horizontally scaled container instances behind a load balancer.

### 1.3 Synthetic Dataset Disclaimer
- **Dataset Context**: The ML champion model was trained and evaluated on 50,000 synthetic transaction records designed to simulate realistic payment behaviors (UPI, Netbanking, Cards, Wallets) in the Indian fintech ecosystem.
- **Held-Out Evaluation**: On held-out synthetic test data, the model achieved 99.35% F1-score, 99.08% precision, and 99.63% recall.
- **Production Disclaimer**: These metrics demonstrate algorithmic and pipeline capability under structured anomaly conditions. Real-world financial production deployment requires retraining and continuous calibration against actual merchant chargeback records, card network settlement disputes, and live fraud labels.

### 1.4 Defensive Simulated Enforcement
- **Simulation Boundary**: Recommended actions (`SIMULATED_HOLD`, `CHALLENGE_AUTH`, `FLAG_INVESTIGATION`) are strictly advisory and simulated.
- **Human-in-the-Loop Gate**: RazorGuard AI 2.0 enforces that sensitive actions (e.g. merchant account freezes or transaction chargeback reversals) require explicit human investigator sign-off through the Human Approval Gate.
- **Funds Safety**: No live banking funds, payment gateway balances, or customer accounts are locked or modified autonomously.

---

## 2. Production Evolution Roadmap

```mermaid
flowchart LR
    A["Current State: Single-Node Prototype"] --> B["Phase 1: Distributed Cache (Redis)"]
    B --> C["Phase 2: Event Bus (Kafka / Redpanda)"]
    C --> D["Phase 3: Production Retraining Pipeline"]
```

1. **Distributed Caching**: Redis-backed velocity windows and distributed rate-limiting.
2. **Distributed Messaging**: Kafka / Redpanda event ingestion pipeline for scale $>10,000\text{ TPS}$.
3. **Continuous Retraining**: Drift detection pipeline monitoring feature distributions and triggering automated champion/challenger re-evaluations.
