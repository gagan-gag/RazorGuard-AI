# ⚡ RazorGuard AI — Executive Project Summary (One-Pager)

> **Track**: AI Risk Manager | **Platform**: RazorGuard AI  
> **Tagline**: *"Intelligent Risk. Explainable Decisions. Human Governance."*  
> **Reading Time**: < 2 Minutes

---

### 📌 Problem & Strategic Value
Payment gateways process massive transaction volumes where risk systems face a critical tradeoff: **stopping fraudulent attacks without causing false-positive friction for legitimate high-value customers**. Traditional rules and black-box ML models lead to high false-alarm rates, analyst fatigue, and customer churn.

### 💡 Solution & 5-Layer Architecture
RazorGuard AI is an enterprise AI transaction risk platform that couples low-latency ML classification with transparent explainability, grounded AI investigation, deterministic policy, and human governance:

1. **Layer 1: ML Risk Engine**: Evaluates 19 backward-looking behavioral features using an XGBoost Champion Model (`v1.0.0-xgb-champion`) producing a calibrated 0–100 Risk Score.
2. **Layer 2: SHAP Explainability**: Deconstructs every score into exact mathematical feature attributions (+/- points), proving *why* a transaction was flagged.
3. **Layer 3: AI Risk Investigator**: Synthesizes verified telemetry into an operational incident assessment with zero hallucinated facts.
4. **Layer 4: Deterministic Policy Engine**: Enforces declarative business rules (e.g., *Critical Risk Anomaly Policy v1.0*) requiring simulated holds.
5. **Layer 5: Human Analyst Gate**: Enforces mandatory 4-eyes analyst review before any simulated quarantine or decline is executed.

---

### 📊 Canonical Benchmarks & Financial Impact
*(Evaluated on 50,000 synthetic transactions with a strict 70/15/15 temporal split; Test set $N = 7,500$)*

* **Model Performance**:
  * **ROC-AUC**: **0.99998** | **PR-AUC**: **0.99977**
  * **Precision**: **99.08%** (True Positive purity)
  * **Recall**: **99.63%** (Fraud intercepted: 539 of 541 attacks)
  * **F1-Score**: **0.9935** | **Accuracy**: **99.91%**
  * **False Positive Rate**: **0.07%** (only 5 false positives in 6,959 clean payments)
* **Confusion Matrix ($N = 7,500$)**:
  * **True Negatives**: 6,954 | **False Positives**: 5 | **False Negatives**: 2 | **True Positives**: 539
* **False-Positive Cost Reduction**:
  * Baseline Cost: ₹458,244.73 $\rightarrow$ Champion Cost: **₹7,447.39**
  * **₹450,797.34 Saved (98.4% Cost Reduction)**.

---

### 🎯 Primary Interactive Showcase Cases
* **🔴 Primary Anomaly (`RP-DEMO-CRITICAL`)**: ₹185,000 | Score: **100/100 (CRITICAL, p=0.9999)**. Driven by a 14.5x amount surge, Moscow/RU IP jump, new device, 6 failed auth retries, and velocity burst. Policy triggers **Simulated Hold & Mandatory Analyst Review**.
* **💎 False-Positive Prevention (`RP-DEMO-LEGIT-HIGH-VALUE`)**: ₹85,000 | Score: **2/100 (LOW)**. Cleared seamlessly because 800-day verified account history, 60 past clean purchases, zero dispute flags, and trusted device outweigh basket size. *High amount alone does not imply fraud.*

---

### 🔒 Safety, Ethics & Limitations
* **Synthetic Evaluation**: Evaluated on 50,000 synthetic transactions structured to model identifiable payment-risk behaviors. Real-world deployment requires continuous retraining with live feedback.
* **Simulated Financial Enforcement**: All account actions, holds, and declines are strictly simulated; no live banking APIs or customer bank accounts are altered.
* **Compliance-Oriented Controls**: Implements audit controls aligned with SOC-2 Type II and ISO 27001 standards.

---

### 🛠️ Tech Stack & Verification
* **Frontend**: React 18, TypeScript, Tailwind CSS, Lucide Icons, Recharts, Vite.
* **Backend**: FastAPI, Python 3.14 / 3.11+, Pydantic v2, SQLAlchemy 2.0 ORM, PostgreSQL / SQLite.
* **ML**: XGBoost, Scikit-Learn, SHAP TreeExplainer, Joblib.
* **Test Suite**: **32 / 32 Pytest tests passing (100%)**; TypeScript build 0 errors.
