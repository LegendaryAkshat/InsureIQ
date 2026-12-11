"""Worker-local, bounded inference statistics without request or profile storage."""

import math
from bisect import bisect_right
from threading import Lock
from typing import Any

from prometheus_client import CollectorRegistry, Counter, Histogram

from ml.drift import CATEGORIES, NUMERIC, divergence

from .schemas import Prediction, Profile

CHARGES = [5000, 10000, 15000, 20000, 30000, 40000, 50000]
BLOCK = 20
LATENCY = [1.1**i for i in range(150)]


class Telemetry:
    def __init__(self, registry: CollectorRegistry):
        self.lock = Lock()
        self.missing = Counter(
            "insureiq_missing_fields", "Missing input fields", registry=registry
        )
        self.invalid = Counter(
            "insureiq_invalid_requests",
            "Rejected inference payloads",
            registry=registry,
        )
        self.width = Histogram(
            "insureiq_interval_width_usd",
            "Prediction interval width",
            buckets=[2000, 4000, 6000, 8000, 10000, 15000, 20000],
            registry=registry,
        )
        self.latency = [0] * (len(LATENCY) + 1)
        self.features = {k: [0] * (len(v) + 1) for k, v in NUMERIC.items()}
        self.features.update({k: [0] * len(v) for k, v in CATEGORIES.items()})
        self.charges = [0] * (len(CHARGES) + 1)
        self.n = 0
        self.width_sum = 0.0
        self.published: dict[str, Any] | None = None

    def observe(self, profiles: list[Profile], predictions: list[Prediction]) -> None:
        with self.lock:
            for profile, prediction in zip(profiles, predictions, strict=True):
                for name, cuts in NUMERIC.items():
                    self.features[name][bisect_right(cuts, getattr(profile, name))] += 1
                for name, labels in CATEGORIES.items():
                    self.features[name][labels.index(getattr(profile, name))] += 1
                self.charges[bisect_right(CHARGES, prediction.estimated_charges)] += 1
                interval = prediction.prediction_interval
                width = interval.upper - interval.lower
                self.width.observe(width)
                self.width_sum += width
                self.n += 1
                if self.n % BLOCK == 0:
                    self.published = {
                        "profiles": self.n,
                        "mean_width": self.width_sum / self.n,
                        "charge_counts": self.charges.copy(),
                        "inputs": {k: v.copy() for k, v in self.features.items()},
                    }

    def timing(self, ms: float) -> None:
        with self.lock:
            self.latency[bisect_right(LATENCY, ms)] += 1

    def snapshot(self, reference: dict[str, list[int]] | None) -> dict[str, Any]:
        with self.lock:
            n = sum(self.latency)

            def percentile(q: float) -> float | None:
                if not n:
                    return None
                rank = math.ceil(q * n)
                for count, limit in zip(self.latency, LATENCY, strict=False):
                    rank -= count
                    if rank <= 0:
                        return round(limit, 2)
                return None

            drift = {}
            if self.published and reference:
                for name, counts in self.published["inputs"].items():
                    psi, js = divergence(reference[name], counts)
                    if name in NUMERIC:
                        drift[name + "_psi"] = psi
                    else:
                        drift[name + "_js"] = js
            return {
                "requests": n,
                "p50_ms": percentile(0.5),
                "p95_ms": percentile(0.95),
                "block": BLOCK,
                "summary": self.published,
                "charge_cuts": CHARGES,
                "drift": drift,
            }
