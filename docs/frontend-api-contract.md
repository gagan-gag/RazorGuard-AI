# RazorGuard AI — Frontend API Contract Documentation

This document defines the stable, type-safe API contracts for the RazorGuard AI backend, designed for consumption by modern web frontends (Next.js / React / Vite).

---

## Base URL & Headers

- **Local Base URL**: `http://localhost:8000`
- **Content-Type**: `application/json`
- **CORS Support**: Enabled for local and staging origins (`http://localhost:3000`, `http://localhost:5173`)

---

## 1. Live Risk Prediction & Explainability

### Endpoint
`POST /api/risk/predict`

### Request Body (`RiskPredictRequest`)
```json
{
  "amount": 12000.0,
  "currency": "INR",
  "payment_method": "card",
  "merchant_category": "e-commerce",
  "merchant_risk_tier": "standard",
  "merchant_chargeback_rate": 0.005,
  "merchant_refund_rate": 0.03,
  "customer_age_days": 180,
  "account_age": 180,
  "previous_transaction_count": 18,
  "previous_transaction_amount": 22000.0,
  "historical_risk_score": 0.12,
  "failed_attempts": 1,
  "refund_count": 1,
  "chargeback_count": 0,
  "velocity_5m": 1,
  "velocity_1h": 2,
  "velocity_24h": 4,
  "device_change": true,
  "location_change": false,
  "amount_deviation": 2.4,
  "historical_amount_deviation": 2.4,
  "country": "IN",
  "city": "Bengaluru",
  "top_k_factors": 5
}
```

### Response Body (`RiskPredictResponse`) — HTTP 200 OK
```json
{
  "transaction_id": null,
  "probability": 0.42,
  "risk_score": 42,
  "risk_level": "MEDIUM",
  "model_version": "v1.0.0-xgb-champion",
  "requires_investigation": false,
  "auto_declined": false,
  "confidence": 0.992,
  "top_factors": [
    {
      "feature": "amount_deviation",
      "value": 2.4,
      "shap_value": 2.14,
      "contribution_points": 21.4,
      "direction": "increases_risk",
      "explanation": "Unusual amount deviation (+2.40x historical baseline, +2.1 risk)"
    },
    {
      "feature": "device_change",
      "value": 1.0,
      "shap_value": 0.85,
      "contribution_points": 8.5,
      "direction": "increases_risk",
      "explanation": "Unrecognized device fingerprint detected (+0.9 risk)"
    },
    {
      "feature": "velocity_5m",
      "value": 1.0,
      "shap_value": -1.77,
      "contribution_points": -17.7,
      "direction": "decreases_risk",
      "explanation": "Normal 5-minute transaction velocity (1)"
    },
    {
      "feature": "location_change",
      "value": 0.0,
      "shap_value": -1.66,
      "contribution_points": -16.6,
      "direction": "decreases_risk",
      "explanation": "Expected geographical location"
    },
    {
      "feature": "chargeback_ratio",
      "value": 0.0,
      "shap_value": -0.61,
      "contribution_points": -6.1,
      "direction": "decreases_risk",
      "explanation": "Clean chargeback history"
    }
  ],
  "shap_values": {
    "amount": 0.02,
    "velocity_5m": -1.77,
    "velocity_1h": -0.01,
    "velocity_24h": -0.02,
    "amount_deviation": 2.14,
    "historical_amount_deviation": 0.15,
    "account_age": -0.01,
    "customer_age_days": -0.01,
    "historical_transaction_count": 0.0,
    "historical_risk_score": 0.04,
    "failed_payment_ratio": 0.02,
    "refund_ratio": -0.47,
    "chargeback_ratio": -0.61,
    "device_change": 0.85,
    "location_change": -1.66,
    "merchant_risk_weight": 0.0,
    "merchant_chargeback_rate": 0.0,
    "merchant_refund_rate": 0.0,
    "payment_method_risk_weight": 0.0
  },
  "explanation": "Risk Score 42/100 (MEDIUM). Primary risk drivers: Unusual amount deviation (+2.40x historical baseline, +2.1 risk); Unrecognized device fingerprint detected (+0.9 risk).",
  "raw_features": {
    "amount": 12000.0,
    "velocity_5m": 1.0,
    "velocity_1h": 2.0,
    "velocity_24h": 4.0,
    "amount_deviation": 2.4,
    "historical_amount_deviation": 2.4,
    "account_age": 180.0,
    "customer_age_days": 180.0,
    "historical_transaction_count": 18.0,
    "historical_risk_score": 0.12,
    "failed_payment_ratio": 0.0526,
    "refund_ratio": 0.0526,
    "chargeback_ratio": 0.0,
    "device_change": 1.0,
    "location_change": 0.0,
    "merchant_risk_weight": 0.45,
    "merchant_chargeback_rate": 0.005,
    "merchant_refund_rate": 0.03,
    "payment_method_risk_weight": 0.5
  }
}
```

---

## 2. Transaction Risk & Evidence Lookup

### Endpoint
`GET /api/transactions/{transaction_id}/risk`

### Path Parameter
- `transaction_id` (string): UUID or `transaction_ref` string.

### Response Body (`RiskPredictResponse`) — HTTP 200 OK
```json
{
  "transaction_id": "d2a6a8e8-7822-4bb3-a3d8-14fc75e921d2",
  "probability": 0.76,
  "risk_score": 76,
  "risk_level": "HIGH",
  "model_version": "v1.0.0-xgb-champion",
  "requires_investigation": true,
  "auto_declined": false,
  "confidence": 0.974,
  "top_factors": [
    {
      "feature": "amount_deviation",
      "value": 1.2,
      "shap_value": 6.32,
      "contribution_points": 63.2,
      "direction": "increases_risk",
      "explanation": "Unusual amount deviation (+1.20x historical baseline, +6.3 risk)"
    }
  ],
  "shap_values": { ... },
  "explanation": "Risk Score 76/100 (HIGH). Primary risk drivers: Unusual amount deviation (+1.20x historical baseline, +6.3 risk)."
}
```

---

## 3. Model Governance & Metrics

### Endpoint
`GET /api/model/metrics`

### Response Body (`ModelMetricsResponse`) — HTTP 200 OK
```json
{
  "version": "v1.0.0-xgb-champion",
  "model_type": "xgboost_classifier",
  "description": "Production XGBoost champion model trained on 50k transactions with SHAP TreeExplainer",
  "is_active": true,
  "is_champion": true,
  "auc_roc": 0.99998,
  "precision": 0.9908,
  "recall": 0.9963,
  "f1_score": 0.9935,
  "false_positive_rate": 0.0007,
  "false_negative_rate": 0.0037,
  "accuracy": 0.9991,
  "training_dataset_size": 50000,
  "feature_list": [
    "amount",
    "velocity_5m",
    "velocity_1h",
    "velocity_24h",
    "amount_deviation",
    "historical_amount_deviation",
    "account_age",
    "customer_age_days",
    "historical_transaction_count",
    "historical_risk_score",
    "failed_payment_ratio",
    "refund_ratio",
    "chargeback_ratio",
    "device_change",
    "location_change",
    "merchant_risk_weight",
    "merchant_chargeback_rate",
    "merchant_refund_rate",
    "payment_method_risk_weight"
  ],
  "confusion_matrix": {
    "true_negatives": 6954,
    "false_positives": 5,
    "false_negatives": 2,
    "true_positives": 539
  },
  "false_positives": 5,
  "false_negatives": 2,
  "false_positive_cost": 7447.39,
  "avg_false_positive_amount": 1489.48,
  "max_false_positive_amount": 2774.50,
  "false_negative_exposure": 21888.93,
  "true_positive_detected_value": 33851479.33,
  "dataset_disclaimer": "The model is evaluated on a temporally held-out synthetic dataset designed to simulate identifiable payment-risk behaviors. These results demonstrate system capability but should not be interpreted as production fraud-detection performance.",
  "deployed_at": "2026-08-29T11:45:00.000000Z",
  "created_at": "2026-08-29T11:45:00.000000Z"
}
```

---

## 4. Curated Demo Scenarios

### Endpoint
`GET /api/risk/demo-cases`

### Response Body — HTTP 200 OK
```json
{
  "demo_cases": [
    {
      "id": "demo_low",
      "name": "Normal Daily Purchase (LOW Risk: 0–30)",
      "description": "Established verified user making routine grocery/ecommerce payment on trusted device.",
      "payload": { ... }
    },
    {
      "id": "demo_medium",
      "name": "First Time New Device (MEDIUM Risk: 31–60)",
      "description": "Moderate amount deviation on a new mobile device, but domestic location and clean history.",
      "payload": { ... }
    },
    {
      "id": "demo_high",
      "name": "Elevated Velocity & Deviation (HIGH Risk: 61–80)",
      "description": "Noticeable amount deviation coupled with moderate velocity uptick in food & utility services.",
      "payload": { ... }
    },
    {
      "id": "demo_critical",
      "name": "Account Takeover & International Geo-Hop (CRITICAL Risk: 81–100)",
      "description": "Brand new foreign IP jump, multiple authorization failures, elevated deviation, critical dispute profile.",
      "payload": { ... }
    },
    {
      "id": "demo_legit_high_value",
      "name": "Legitimate High-Value Spender (False Positive Handling)",
      "description": "Established high-tier customer making regular INR 85,000 corporate purchase with aligned historical volume and zero dispute indicators.",
      "payload": { ... }
    }
  ]
}
```
