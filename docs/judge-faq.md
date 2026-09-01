# ⚖️ RazorGuard AI — Hackathon Judge FAQ & Technical Defense

---

### 1. Why XGBoost?
**Answer**:  
XGBoost is the industry-standard champion for tabular payment transaction data due to:
* **Non-linear Feature Interactions**: Captures complex relationships between velocity spikes, amount deviations, and device/location discrepancies without manual interaction engineering.
* **Low Latency & High Throughput**: Serialized tree evaluations execute in **< 4 milliseconds** per transaction, well within high-throughput gateway SLAs.
* **Robust Imbalance Handling**: Utilizes `scale_pos_weight = 13.37` to natively account for the extreme class imbalance typical in payment risk scenarios (~7% fraud rate).
* **Exact Tree Explanations**: Integrates seamlessly with fast `TreeExplainer` algorithms for mathematical attribution calculations.

---

### 2. Why was SHAP used?
**Answer**:  
SHAP (SHapley Additive exPlanations) is based on cooperative game theory and provides:
* **Local Feature Attribution**: Quantifies the exact mathematical contribution (+/- impact points) of each of the 19 behavioral features toward the final 0–100 risk score for a specific transaction.
* **Consistency & Additivity**: Guarantees that if a model is modified to rely more on a feature, that feature's attribution will never decrease.
* **Human-in-the-Loop Transparency**: Converts raw mathematical probabilities into intuitive explanations for compliance analysts (e.g. *"Amount deviation (+14.5x baseline) adds +6.3 risk points"*).

---

### 3. How was data leakage prevented during ML training?
**Answer**:  
* **Strict Chronological Temporal Split**: Data was partitioned chronologically (70% Train, 15% Validation, 15% Test) rather than using random k-fold shuffling.
* **Backward-Looking Historical Baselines**: Customer velocity (`velocity_5m`, `velocity_1h`, `velocity_24h`), historical average basket sizes, and dispute ratios are computed strictly over past transactions prior to the current timestamp.
* **Zero Target Leakage**: Target labels (`is_suspicious`) were strictly withheld during feature engineering and inference.

---

### 4. Why are the evaluation performance metrics so high (ROC-AUC ~ 0.99998, Precision 99.08%)?
**Answer**:  
The synthetic dataset simulates identifiable, structural fraud vectors (such as extreme velocity bursts, foreign IP hops, account takeovers, and auth retry surges) with distinct feature signatures. In this controlled benchmark environment, gradient-boosted decision trees easily isolate clean vs fraudulent multi-vector boundaries. In actual production with adversarial concept drift, precision and recall typically stabilize between 85%–95%.

---

### 5. What does the synthetic dataset represent?
**Answer**:  
The dataset consists of **50,000 synthetic records** modeling an enterprise merchant ecosystem (100 merchants across 6 categories, 5,000 verified customer profiles). It captures authentic payment behaviors across UPI, Cards, Netbanking, and Wallets, with realistic noise, geographic discrepancies, device fingerprint changes, and a realistic ~7.0% anomaly rate. It serves as a benchmark testbed to prove pipeline architecture, SHAP attribution, policy governance, and UI integration.

---

### 6. How is false-positive cost calculated?
**Answer**:  
In payment processing, false-positive friction represents real lost revenue and customer dissatisfaction. We calculate it strictly on the held-out test split ($N = 7,500$) as:
$$\text{False Positive Cost} = \sum_{i \in \text{False Positives}} \text{Amount}_i$$
* **Baseline Logistic Regression**: 54 false positives = **₹458,244.73**
* **XGBoost Champion Model**: 5 false positives = **₹7,447.39**
* **Net Reduction**: **₹450,797.34 saved (98.4% cost reduction)**.

---

### 7. How does the system prevent unnecessary blocking of legitimate customers?
**Answer**:  
* **Counterbalancing Behavioral Profiling**: Transactions with high amounts (e.g., `RP-DEMO-LEGIT-HIGH-VALUE` for ₹85,000) are evaluated against 800-day verified account history, 60 past clean purchases, and trusted device telemetry.
* **Graduated Risk Tiers**: Minor deviations trigger frictionless step-up verification (OTP) rather than an abrupt decline.
* **Low False Positive Rate (0.07%)**: Only 5 in 6,959 legitimate transactions were flagged in the held-out test set.

---

### 8. What is the role of the LLM / AI Risk Investigator?
**Answer**:  
The LLM / AI Risk Investigator acts as a **structured context synthesis layer**:
* It reads the raw transaction telemetry, customer history, and SHAP attribution drivers.
* It synthesizes these data points into an executive narrative assessment, structured evidence cards, and estimated financial exposure.
* It answers interactive analyst questions regarding specific feature drivers.

---

### 9. Can the LLM execute autonomous financial actions or freeze funds?
**Answer**:  
**NO. Absolutely not.**  
* The LLM operates purely as an **analytical advisor**.
* It has no direct write access to transaction states, banking APIs, or fund disbursement endpoints.
* All state transitions are strictly governed by the **Deterministic Policy Engine** and require explicit **Human Analyst Confirmation**.

---

### 10. How does the Deterministic Policy Engine work?
**Answer**:  
The Policy Engine executes transparent, declarative business rules based on risk tiers and specific telemetry conditions:
* **Rule Matrix**: Evaluates rules such as `POL-CRIT-001` (*Critical Risk Anomaly Policy v1.0*).
* **Action Types**: Maps risk tiers to predefined actions (`AUTO_APPROVE`, `STEP_UP_CHALLENGE`, `SIMULATED_HOLD`, `REQUIRE_MANUAL_REVIEW`).
* **Deterministic Execution**: Given the same input score and features, the policy engine produces the exact same recommendation every time without nondeterministic variance.

---

### 11. What happens when evidence is insufficient or data fields are missing?
**Answer**:  
* The feature pipeline applies deterministic fallback defaults (e.g., historical count defaults to account baseline; deviation defaults to 1.0).
* The AI Risk Investigator explicitly outputs *"Insufficient evidence"* rather than inventing unverified customer history, foreign geolocations, or financial amounts.

---

### 12. How is human oversight implemented?
**Answer**:  
* **Mandatory Human Gate**: When a transaction is placed in `SIMULATED_HOLD` or `REQUIRE_MANUAL_REVIEW`, funds remain in simulated quarantine until an authorized analyst reviews the case.
* **4-Eyes Verification**: Analysts select `Approve`, `Reject`, `Escalate`, or `False Positive`, enter mandatory justification notes, and confirm via modal.
* **Immutable Audit Trail**: Every analyst action is cryptographically timestamped and recorded in the SOC-2 aligned audit log.

---

### 13. How would this platform scale in high-throughput production?
**Answer**:  
* **Sub-5ms Inference**: XGBoost inference and SHAP calculation execute in C++ / Cython runtimes, easily scaling to 10,000+ requests/sec across horizontally distributed worker pods.
* **Asynchronous AI Investigation**: High-throughput gateway authorizations receive instant score evaluations; AI incident narrative generation runs asynchronously via event streams (Kafka/RabbitMQ) for transactions exceeding the review threshold.
* **Distributed Persistence**: Read-heavy dashboard queries run against PostgreSQL read replicas or Redis caches, while writes commit to the primary relational store.

---

### 14. What would be required before live production deployment?
**Answer**:  
1. **Real-time Gateway Integration**: Hooking ingest pipelines into live authorization webhooks.
2. **Continuous Active Learning**: Ingesting verified chargeback and fraud dispute outcomes to trigger automated model retraining.
3. **Adversarial Concept Drift Monitoring**: PSI (Population Stability Index) tracking across input feature distributions.
4. **Formal SOC-2 Type II Certification**: Auditing operational data storage, role-based access control (RBAC), and encryption in transit and at rest.
