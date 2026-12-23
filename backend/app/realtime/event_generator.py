"""
RazorGuard AI — Continuous Synthetic Transaction Generator
Simulates real-time payment streams with diverse behavioral scenarios.

Key Capabilities:
1. Multi-scenario simulation:
   - normal: Routine grocery, food delivery, e-commerce purchases (LOW risk)
   - suspicious_high_value: Critical magnitude, high-risk merchant, device/geo jump (CRITICAL risk)
   - velocity_burst: Rapid payments within 5-minute window (HIGH/CRITICAL risk)
   - new_device: Unknown hardware fingerprint (MEDIUM/HIGH risk)
   - location_hop: Geographic jump (e.g., IN -> RU/US) (HIGH/CRITICAL risk)
   - auth_failure_storm: Repeated auth retries (HIGH risk)
   - legit_high_value: ₹85,000 corporate purchase with trusted history (LOW risk false-positive demo)
   - mixed: Realistic distribution matching live payment gateway traffic
2. Interactive controls: start, stop, pause, resume, adjust rate (TPS), scenario selection.
3. Deterministic repeatability: Supports fixed random seeds for automated test suites.
4. Non-fabricating: Every synthetic event flows through the real online feature engine
   and XGBoost champion model.
"""
import asyncio
import logging
import random
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.database.engine import SessionLocal
from app.realtime.event_processor import EventProcessor
from app.realtime.event_schema import (
    EventSource,
    TransactionEvent,
    TransactionEventPayload,
)

logger = logging.getLogger(__name__)


SCENARIOS = {
    "normal": "Routine legitimate transactions (LOW risk)",
    "suspicious_high_value": "Massive amounts with high-risk merchant and geo-hop (CRITICAL risk)",
    "velocity_burst": "Rapid multi-attempt payment surges (HIGH/CRITICAL risk)",
    "new_device": "Sudden new hardware fingerprint anomaly (MEDIUM/HIGH risk)",
    "location_hop": "Abrupt geographical IP discrepancy (HIGH/CRITICAL risk)",
    "auth_failure_storm": "Multiple failed card authorizations (HIGH risk)",
    "legit_high_value": "Legitimate enterprise high-value spending (False Positive Handling, LOW risk)",
    "mixed": "Production realistic blend (85% LOW, 10% MED, 3% HIGH, 2% CRIT)",
}


class TransactionGenerator:
    """
    Thread-safe continuous transaction event generator.
    """
    _instance: Optional["TransactionGenerator"] = None
    _lock = threading.Lock()

    def __init__(self):
        self.is_running: bool = False
        self.is_paused: bool = False
        self.rate_tps: float = 1.0  # Transactions per second
        self.scenario: str = "mixed"
        self.total_generated: int = 0
        self.events_by_tier: Dict[str, int] = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}
        self.start_time: Optional[float] = None
        self._worker_task: Optional[Any] = None
        self._generator_lock = threading.Lock()
        self._fixed_seed: Optional[int] = None
        self._main_loop: Optional[asyncio.AbstractEventLoop] = None

    @classmethod
    def get_instance(cls) -> "TransactionGenerator":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    def set_loop(self, loop: asyncio.AbstractEventLoop):
        """Register the primary application asyncio event loop."""
        self._main_loop = loop

    def set_seed(self, seed: Optional[int]):
        """Set a fixed seed for deterministic test executions."""
        self._fixed_seed = seed
        if seed is not None:
            random.seed(seed)

    def generate_single_payload(self, scenario: Optional[str] = None) -> Dict[str, Any]:
        """
        Creates a synthetic transaction event payload tailored to the chosen scenario.
        """
        sc = scenario or self.scenario

        if sc == "mixed":
            roll = random.random()
            if roll < 0.82:
                sc = "normal"
            elif roll < 0.90:
                sc = "legit_high_value"
            elif roll < 0.95:
                sc = "new_device"
            elif roll < 0.98:
                sc = "auth_failure_storm"
            else:
                sc = "suspicious_high_value"

        # Unique synthetic customer & merchant identifiers
        cust_id = f"cust_sim_{random.randint(100, 999)}"
        txn_ref = f"SIM-{uuid.uuid4().hex[:10].upper()}"

        if sc == "suspicious_high_value":
            return {
                "amount": float(random.randint(120000, 195000)),
                "currency": "INR",
                "payment_method": "card",
                "merchant_category": "crypto_exchange",
                "merchant_risk_tier": "high",
                "merchant_chargeback_rate": 0.035,
                "merchant_refund_rate": 0.065,
                "customer_age_days": random.randint(1, 5),
                "account_age": random.randint(1, 5),
                "previous_transaction_count": random.randint(1, 3),
                "previous_transaction_amount": 2500.0,
                "historical_transaction_count": random.randint(1, 3),
                "historical_risk_score": 0.88,
                "failed_attempts": random.randint(3, 7),
                "refund_count": random.randint(2, 5),
                "chargeback_count": random.randint(1, 4),
                "velocity_5m": random.randint(6, 15),
                "velocity_1h": random.randint(15, 40),
                "velocity_24h": random.randint(40, 100),
                "device_change": True,
                "location_change": True,
                "amount_deviation": round(random.uniform(8.0, 16.0), 2),
                "country": "RU",
                "city": "Moscow",
                "device_id": f"dev_untrusted_{random.randint(1000, 9999)}",
                "scenario_name": "suspicious_high_value",
            }

        elif sc == "velocity_burst":
            return {
                "amount": float(random.randint(15000, 45000)),
                "currency": "INR",
                "payment_method": "card",
                "merchant_category": "digital_goods",
                "merchant_risk_tier": "high",
                "merchant_chargeback_rate": 0.025,
                "merchant_refund_rate": 0.045,
                "customer_age_days": random.randint(10, 45),
                "account_age": random.randint(10, 45),
                "previous_transaction_count": 8,
                "previous_transaction_amount": 12000.0,
                "historical_transaction_count": 8,
                "historical_risk_score": 0.45,
                "failed_attempts": random.randint(1, 3),
                "refund_count": 0,
                "chargeback_count": 0,
                "velocity_5m": random.randint(8, 18),
                "velocity_1h": random.randint(20, 45),
                "velocity_24h": random.randint(30, 60),
                "device_change": False,
                "location_change": True,
                "amount_deviation": round(random.uniform(3.5, 7.0), 2),
                "country": "IN",
                "city": "Mumbai",
                "scenario_name": "velocity_burst",
            }

        elif sc == "legit_high_value":
            return {
                "amount": float(random.randint(75000, 95000)),
                "currency": "INR",
                "payment_method": "netbanking",
                "merchant_category": "saas",
                "merchant_risk_tier": "low",
                "merchant_chargeback_rate": 0.001,
                "merchant_refund_rate": 0.008,
                "customer_age_days": random.randint(600, 1200),
                "account_age": random.randint(600, 1200),
                "previous_transaction_count": random.randint(50, 120),
                "previous_transaction_amount": 5400000.0,
                "historical_transaction_count": random.randint(50, 120),
                "historical_risk_score": 0.015,
                "failed_attempts": 0,
                "refund_count": 0,
                "chargeback_count": 0,
                "velocity_5m": 0,
                "velocity_1h": 0,
                "velocity_24h": 1,
                "device_change": False,
                "location_change": False,
                "amount_deviation": round(random.uniform(0.02, 0.15), 2),
                "country": "IN",
                "city": "Bengaluru",
                "scenario_name": "legit_high_value",
            }

        elif sc == "auth_failure_storm":
            return {
                "amount": float(random.randint(12000, 35000)),
                "currency": "INR",
                "payment_method": "card",
                "merchant_category": "gaming",
                "merchant_risk_tier": "high",
                "merchant_chargeback_rate": 0.02,
                "merchant_refund_rate": 0.03,
                "customer_age_days": random.randint(20, 90),
                "account_age": random.randint(20, 90),
                "previous_transaction_count": 12,
                "previous_transaction_amount": 28000.0,
                "historical_transaction_count": 12,
                "historical_risk_score": 0.35,
                "failed_attempts": random.randint(4, 9),
                "refund_count": 1,
                "chargeback_count": 0,
                "velocity_5m": 2,
                "velocity_1h": 5,
                "velocity_24h": 8,
                "device_change": True,
                "location_change": False,
                "amount_deviation": round(random.uniform(1.8, 3.5), 2),
                "country": "IN",
                "city": "Delhi",
                "scenario_name": "auth_failure_storm",
            }

        elif sc == "location_hop":
            return {
                "amount": float(random.randint(15000, 48000)),
                "currency": "INR",
                "payment_method": "upi",
                "merchant_category": "travel",
                "merchant_risk_tier": "standard",
                "merchant_chargeback_rate": 0.012,
                "merchant_refund_rate": 0.025,
                "customer_age_days": random.randint(100, 400),
                "account_age": random.randint(100, 400),
                "previous_transaction_count": 35,
                "previous_transaction_amount": 140000.0,
                "historical_transaction_count": 35,
                "historical_risk_score": 0.08,
                "failed_attempts": 1,
                "refund_count": 0,
                "chargeback_count": 0,
                "velocity_5m": 1,
                "velocity_1h": 3,
                "velocity_24h": 6,
                "device_change": False,
                "location_change": True,
                "amount_deviation": round(random.uniform(2.5, 4.5), 2),
                "country": "AE",
                "city": "Dubai",
                "scenario_name": "location_hop",
            }

        else:
            # Default "normal" legitimate daily transaction
            categories = ["food_delivery", "utilities", "e-commerce"]
            methods = ["upi", "upi", "card", "netbanking", "wallet"]
            cities = ["Mumbai", "Bengaluru", "Delhi", "Hyderabad", "Chennai", "Pune"]
            return {
                "amount": round(random.uniform(150.0, 3200.0), 2),
                "currency": "INR",
                "payment_method": random.choice(methods),
                "merchant_category": random.choice(categories),
                "merchant_risk_tier": "low" if random.random() < 0.7 else "standard",
                "merchant_chargeback_rate": 0.002,
                "merchant_refund_rate": 0.012,
                "customer_age_days": random.randint(90, 750),
                "account_age": random.randint(90, 750),
                "previous_transaction_count": random.randint(25, 95),
                "previous_transaction_amount": random.uniform(45000.0, 180000.0),
                "historical_transaction_count": random.randint(25, 95),
                "historical_risk_score": round(random.uniform(0.01, 0.08), 3),
                "failed_attempts": 0 if random.random() < 0.95 else 1,
                "refund_count": 0,
                "chargeback_count": 0,
                "velocity_5m": 0,
                "velocity_1h": random.randint(0, 1),
                "velocity_24h": random.randint(1, 4),
                "device_change": False,
                "location_change": False,
                "amount_deviation": round(random.uniform(-0.4, 0.35), 2),
                "country": "IN",
                "city": random.choice(cities),
                "scenario_name": "normal",
            }

    async def _run_loop(self):
        """Asynchronous generation worker running in event loop."""
        logger.info(f"[Generator] Started stream with scenario='{self.scenario}', rate={self.rate_tps} TPS")
        while self.is_running:
            if not self.is_paused:
                try:
                    payload_dict = self.generate_single_payload()
                    scenario_name = payload_dict.pop("scenario_name", self.scenario)
                    
                    event = TransactionEvent(
                        event_id=str(uuid.uuid4()),
                        transaction_id=f"SIM-{uuid.uuid4().hex[:10].upper()}",
                        event_timestamp=datetime.now(timezone.utc),
                        source=EventSource.SIMULATION,
                        is_synthetic=True,
                        scenario_name=scenario_name,
                        payload=TransactionEventPayload(**payload_dict),
                    )

                    db = SessionLocal()
                    try:
                        _, pred = await EventProcessor.process_event(db, event, broadcast=True)
                        if pred:
                            self.total_generated += 1
                            tier = pred.get("risk_level", "LOW")
                            self.events_by_tier[tier] = self.events_by_tier.get(tier, 0) + 1
                    finally:
                        db.close()

                except Exception as exc:
                    logger.error(f"[Generator] Error producing synthetic event: {exc}")

            # Sleep inversely proportional to configured TPS
            delay = 1.0 / max(0.1, min(20.0, self.rate_tps))
            await asyncio.sleep(delay)

    def start(self, rate_tps: Optional[float] = None, scenario: Optional[str] = None, loop: Optional[asyncio.AbstractEventLoop] = None) -> Dict[str, Any]:
        """Start the background simulation loop."""
        with self._generator_lock:
            if rate_tps is not None:
                self.rate_tps = max(0.1, min(20.0, float(rate_tps)))
            if scenario and scenario in SCENARIOS:
                self.scenario = scenario

            is_task_alive = False
            if self._worker_task is not None:
                if hasattr(self._worker_task, "done"):
                    is_task_alive = not self._worker_task.done()

            if not self.is_running or not is_task_alive:
                self.is_running = True
                self.is_paused = False
                self.start_time = time.time()

                target_loop = loop or self._main_loop
                if target_loop is None:
                    try:
                        target_loop = asyncio.get_running_loop()
                    except RuntimeError:
                        pass

                if target_loop and target_loop.is_running():
                    try:
                        # Schedule task directly if we are on the loop, or threadsafe if on another thread
                        try:
                            current_loop = asyncio.get_running_loop()
                        except RuntimeError:
                            current_loop = None

                        if current_loop is target_loop:
                            self._worker_task = target_loop.create_task(self._run_loop())
                        else:
                            self._worker_task = asyncio.run_coroutine_threadsafe(self._run_loop(), target_loop)
                        logger.info(f"[Generator] Started simulation worker task on event loop {target_loop}")
                    except Exception as e:
                        logger.error(f"[Generator] Failed to schedule worker task: {e}")
                else:
                    logger.error("[Generator] Cannot start simulation: No active asyncio event loop registered")

            return self.get_status()

    def stop(self) -> Dict[str, Any]:
        """Stop synthetic generation."""
        with self._generator_lock:
            self.is_running = False
            self.is_paused = False
            if self._worker_task:
                try:
                    if hasattr(self._worker_task, "cancel"):
                        self._worker_task.cancel()
                except Exception:
                    pass
                self._worker_task = None
            return self.get_status()

    def pause(self) -> Dict[str, Any]:
        """Pause generation without tearing down the worker."""
        with self._generator_lock:
            self.is_paused = True
            return self.get_status()

    def resume(self) -> Dict[str, Any]:
        """Resume paused generation."""
        with self._generator_lock:
            self.is_paused = False
            return self.get_status()

    def configure(self, rate_tps: Optional[float] = None, scenario: Optional[str] = None) -> Dict[str, Any]:
        """Dynamically reconfigure simulation rate or scenario."""
        with self._generator_lock:
            if rate_tps is not None:
                self.rate_tps = max(0.1, min(20.0, float(rate_tps)))
            if scenario is not None and scenario in SCENARIOS:
                self.scenario = scenario
            return self.get_status()

    def get_status(self) -> Dict[str, Any]:
        """Returns live simulation telemetry."""
        uptime = round(time.time() - self.start_time, 1) if (self.start_time and self.is_running) else 0.0
        return {
            "is_running": self.is_running,
            "is_paused": self.is_paused,
            "current_rate_tps": self.rate_tps,
            "current_scenario": self.scenario,
            "total_generated": self.total_generated,
            "events_by_tier": dict(self.events_by_tier),
            "uptime_seconds": uptime,
            "available_scenarios": SCENARIOS,
        }
