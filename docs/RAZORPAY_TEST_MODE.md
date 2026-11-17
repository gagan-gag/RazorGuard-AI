# RazorGuard AI 2.0 — Razorpay Test Mode Webhook Integration Guide

> **"Intelligent Risk. Explainable Decisions."**  
> Complete operational manual for receiving and verifying live Razorpay Test Mode payment events.

---

## 1. Overview

RazorGuard AI 2.0 features a production-grade webhook ingestion gateway at `POST /api/webhook/razorpay`. It enables merchants to stream real transaction events directly from the **Razorpay Dashboard (Test Mode)** into the real-time AI risk intelligence engine.

---

## 2. Security Architecture

### 2.1 Cryptographic Signature Verification
Every incoming webhook must carry the `X-Razorpay-Signature` HTTP header.
- **Algorithm**: HMAC-SHA256 computed over the raw request payload bytes using the configured secret key.
- **Constant-Time Verification**: Uses `hmac.compare_digest()` to eliminate timing attack vectors.
- **Missing or Invalid Signature**: Returns `401 Unauthorized` immediately; invalid requests are rejected before reaching feature calculation or inference.

### 2.2 Currency & Amount Normalization
Razorpay delivers all currency amounts in the smallest currency unit (**paise** for INR).  
RazorGuard AI automatically converts paise to full INR (e.g. `1250000 paise` $\rightarrow$ `₹12,500.00`).

### 2.3 Delivery Idempotency
Razorpay may retry webhook deliveries if network acknowledgment is delayed. RazorGuard AI tracks every delivery in the `webhook_event_receipts` table. Duplicate delivery attempts return `200 OK` with `{"status": "ignored", "is_duplicate": true}` without reprocessing or duplicate alerting.

---

## 3. Configuring Razorpay Dashboard

1. Log in to the [Razorpay Dashboard](https://dashboard.razorpay.com/) and toggle **Test Mode** (top-right banner).
2. Navigate to **Settings** $\rightarrow$ **Webhooks** $\rightarrow$ **Add New Webhook**.
3. **Webhook URL**:
   - For local development, expose port 8000 using a secure tunnel:
     ```bash
     ngrok http 8000
     ```
   - Enter your public webhook URL: `https://<your-tunnel-id>.ngrok.app/api/webhook/razorpay`
4. **Secret**: Enter a strong secret (e.g. `test_razorpay_secret_key_2026`).
5. Set the matching environment variable in your `.env` file:
   ```ini
   RAZORPAY_WEBHOOK_SECRET=test_razorpay_secret_key_2026
   ```
6. **Active Events**: Select:
   - `payment.authorized`
   - `payment.captured`
   - `payment.failed`
   - `refund.created`
7. Save the webhook configuration.

---

## 4. Local Testing & Verification

You can simulate real Razorpay deliveries locally using Python, cURL, or PowerShell.

### 4.1 Testing with Python Script
```python
import hmac
import hashlib
import json
import requests

SECRET = "test_secret_123"
URL = "http://localhost:8000/api/webhook/razorpay"

payload = {
    "entity": "event",
    "account_id": "acc_test_demo",
    "event": "payment.authorized",
    "contains": ["payment"],
    "payload": {
        "payment": {
            "entity": {
                "id": "pay_TEST998877",
                "amount": 2500000, # 25,000 INR
                "currency": "INR",
                "status": "authorized",
                "order_id": "order_TEST112233",
                "method": "upi",
                "vpa": "suspicious_user@okhdfcbank",
                "email": "user@example.com",
                "contact": "+919876543210",
                "created_at": 1795000000
            }
        }
    },
    "created_at": 1795000000
}

payload_bytes = json.dumps(payload).encode("utf-8")
signature = hmac.new(SECRET.encode("utf-8"), payload_bytes, hashlib.sha256).hexdigest()

headers = {
    "Content-Type": "application/json",
    "X-Razorpay-Signature": signature
}

res = requests.post(URL, data=payload_bytes, headers=headers)
print("Status:", res.status_code)
print("Response:", res.json())
```

### 4.2 Testing with PowerShell
```powershell
$secret = "test_secret_123"
$body = '{"entity":"event","event":"payment.authorized","payload":{"payment":{"entity":{"id":"pay_PS01","amount":500000,"currency":"INR","status":"authorized","method":"card"}}}}'

# Compute HMAC-SHA256
$hmac = New-Object System.Security.Cryptography.HMACSHA256
$hmac.Key = [System.Text.Encoding]::UTF8.GetBytes($secret)
$hash = $hmac.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($body))
$signature = [BitConverter]::ToString($hash).Replace("-", "").ToLower()

# Send Request
Invoke-RestMethod -Uri "http://localhost:8000/api/webhook/razorpay" `
  -Method Post `
  -Headers @{ "Content-Type" = "application/json"; "X-Razorpay-Signature" = $signature } `
  -Body $body
```

---

## 5. End-to-End Flow in RazorGuard AI 2.0

When Razorpay triggers a `payment.authorized` event:
1. `POST /api/webhook/razorpay` verifies the HMAC-SHA256 signature against the raw body bytes.
2. The payload is checked for idempotency against `webhook_event_receipts`.
3. The payment is transformed into a `TransactionEvent` and routed to `EventProcessor`.
4. The **Online Feature Engine** computes customer sliding window velocity (5m, 1h, 24h) and deviation.
5. The **XGBoost Champion Model** predicts risk score (0–100) and SHAP tree factor attributions.
6. The transaction is persisted in `realtime_events` and `realtime_predictions`.
7. A WebSocket notification (`transaction.scored`) is published immediately to all active browsers on the **Live Monitor** dashboard.
