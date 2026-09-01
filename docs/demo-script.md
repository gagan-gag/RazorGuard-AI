# 🎬 RazorGuard AI — 4-Minute Hackathon Demo Script

> **Platform**: RazorGuard AI — AI Risk Manager Track (Razorpay AI Buildathon)  
> **Presenter Goal**: Deliver a crisp, confident 4-minute demonstration showcasing real-time ML risk scoring, SHAP explainability, grounded AI investigation, deterministic policy enforcement, human approval gate, and false-positive cost optimization.

---

### ⏱️ Timeline Overview

```
0:00 ── 0:30  |  1. The Core Problem & Value Proposition
0:30 ── 1:00  |  2. Dashboard Overview & 4-Pillar Executive Summary
1:00 ── 1:45  |  3. Primary Anomaly Showcase (RP-DEMO-CRITICAL)
1:45 ── 2:20  |  4. Explainability (SHAP TreeExplainer Attribution)
2:20 ── 2:50  |  5. AI Risk Investigator (Grounded Evidence Reasoning)
2:50 ── 3:20  |  6. Deterministic Policy Engine & Human Decision Gate
3:20 ── 3:45  |  7. False-Positive Prevention (RP-DEMO-LEGIT-HIGH-VALUE)
3:45 ── 4:00  |  8. Verified Model Governance & Final Closing
```

---

### 0:00 – 0:30 | 1. The Core Problem

**Action**: Open screen on `http://localhost:5173`.  
**Verbal Script**:
> "Payment risk management faces a critical, expensive tradeoff: How do you detect sophisticated, fast-moving fraud without creating friction for legitimate high-value customers?
>
> Traditional rule engines and black-box ML models create high false-positive rates, causing customer abandonment and lost revenue.
>
> This is **RazorGuard AI** — an end-to-end AI-powered transaction risk management platform that combines real-time ML risk detection, mathematical SHAP explainability, grounded AI investigation, deterministic policy governance, and an indispensable human-in-the-loop approval gate."

---

### 0:30 – 1:00 | 2. Dashboard & The First 60 Seconds

**Action**: Point to the **4-Pillar Executive Summary** strip and the top KPI summary cards on the Risk Overview page.  
**Verbal Script**:
> "When a risk officer opens the dashboard, the entire risk posture is immediately clear:
> * **1. What**: Real-time AI transaction risk management.
> * **2. Why**: Intercept suspicious payments while minimizing checkout friction.
> * **3. How**: XGBoost scoring + SHAP attribution + Grounded AI + Deterministic Policy + Human Gate.
> * **4. Business Value**: A 98.4% false-positive cost reduction saving over ₹450,000 with 99.6% fraud recall.
>
> The dashboard tracks our overall **Ecosystem Risk Index (24/100)**, our **₹33.85 Million in Loss Prevented**, and prioritizes high-risk anomalies directly in the **Requires Attention** action queue."

---

### 1:00 – 1:45 | 3. Primary Showcase Anomaly (`RP-DEMO-CRITICAL`)

**Action**: Click the **Showcase: RP-DEMO-CRITICAL** button or click **Investigate** on `RP-DEMO-CRITICAL` in the Requires Attention list.  
**Verbal Script**:
> "Let's investigate our primary showcase transaction: **RP-DEMO-CRITICAL**.
>
> Here we see a payment of **₹185,000.00** scored with an unambiguous **Risk Score of 100/100 (CRITICAL tier, p=0.9999)**.
>
> Look at the telemetry gathered across 19 behavioral features:
> * An extreme **14.5× amount surge** above the customer's historical basket.
> * A velocity burst of **12 transactions attempted in 5 minutes**.
> * An unrecognized **new hardware device fingerprint**.
> * An international **Moscow, RU IP hop** deviating sharply from domestic history.
> * **6 preceding failed authorization retries**."

---

### 1:45 – 2:20 | 4. Layer 2: SHAP Explainability

**Action**: Scroll to the **Layer 2: SHAP Explainability** card and point to the attribution bar chart.  
**Verbal Script**:
> "The model doesn't simply label the transaction as risky — it mathematically proves *why*.
>
> Using SHAP TreeExplainer, every decision is broken down into exact attribution points:
> * **Amount Deviation**: contributes **+6.3 impact points** to the risk score.
> * **Device Fingerprint Mismatch**: adds **+4.2 impact points**.
> * **5-Minute Velocity Surge**: adds **+3.8 impact points**.
>
> This eliminates black-box guesswork and provides analysts with transparent, auditable justification for every score."

---

### 2:20 – 2:50 | 5. Layer 3: AI Risk Investigator

**Action**: Click the `[ Run Investigation ]` button. Watch the live telemetry analysis progress animation complete.  
**Verbal Script**:
> "Now, we invoke the **AI Risk Investigator**.
>
> The AI investigator synthesizes the raw telemetry and SHAP drivers into an operational incident brief.
>
> Notice what makes this enterprise-grade:
> * **Zero Hallucination**: Every evidence card is grounded strictly in actual telemetry — verified IP geolocations, auth retries, and velocity counts.
> * It computes the **Estimated Financial Exposure (₹175,750.00)**.
> * It explicitly enforces **Human Review Required: YES**."

---

### 2:50 – 3:20 | 6. Policy Engine & Human Approval Gate

**Action**: Show the **Deterministic Policy Chain** (Layer 4) and click `[ Reject ]` in the **Analyst Human Gate** (Layer 5). Enter note *"Confirmed unauthorized ATO jump"* and click `[ Confirm & Log Decision ]`.  
**Verbal Script**:
> "Next, our **Deterministic Policy Engine** evaluates rule matrix `POL-CRIT-001` (*Critical Risk Anomaly Policy v1.0*). It triggers a **Simulated Hold** and escalates to the analyst.
>
> Crucially: **The AI recommends, the deterministic policy governs, but the human retains final authority.**
>
> As the analyst, I click **Reject (Simulated Hold & Decline)**, confirm the decision modal with my audit note, and log it.
>
> Notice the instant success toast and the new entry recorded on the **Compliance-Oriented Audit Trail**."

---

### 3:20 – 3:45 | 7. False-Positive Story (`RP-DEMO-LEGIT-HIGH-VALUE`)

**Action**: Click `💎 LEGIT HIGH VALUE` in the top scenario picker bar.  
**Verbal Script**:
> "Now, let's look at the other side of risk management: **False Positive Prevention**.
>
> Here is transaction **RP-DEMO-LEGIT-HIGH-VALUE** for **₹85,000.00**.
>
> A naive rule engine might block this solely based on size. But RazorGuard AI scores it as **Risk Score 2 / 100 (LOW)**.
>
> Why? Because our model weighs the counterbalancing behavioral context: an **800-day verified account tenure**, **60 clean historical transactions**, **zero chargebacks**, a **recognized device**, and **standard domestic IP routing**.
>
> *High transaction amount alone does not imply fraud.* Legitimate high-tier spenders experience zero checkout friction."

---

### 3:45 – 4:00 | 8. Proof, Governance & Closing

**Action**: Click **Model Performance** in the sidebar.  
**Verbal Script**:
> "Finally, on our Model Governance console evaluated on 7,500 held-out test transactions:
> * **99.08% Precision** and **99.63% Recall** (F1 = 99.35%).
> * A **0.07% False Positive Rate** (only 5 false alarms out of 6,959 legitimate payments).
> * **₹7,447.39 False-Positive Cost** — representing a **98.4% reduction (₹450,797 saved)** compared to baseline.
>
> RazorGuard AI detects risk, explains it with SHAP, investigates it with grounded AI, enforces policy, keeps humans in control, and maintains an immutable compliance audit trail.
>
> Thank you."
