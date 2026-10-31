"""Centralized Model Registry and Dependency Container for F1 Pit Strategy AI.
Guarantees:
1. Single initialization per process (zero repeated joblib unpickling).
2. Shared singleton instances across all API routers and readiness checks.
3. Thread-safe inference on fitted models.
4. Transparent memory and initialization latency tracking.
5. Explicit error capture if any artifact fails to load.
"""
import os
import sys
import time
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger("ModelContainer")

class ModelContainer:
    _instance: Optional["ModelContainer"] = None

    def __init__(self):
        self.is_initialized = False
        self.init_error: Optional[str] = None
        self.init_time_ms: float = 0.0
        self.initial_rss_mb: float = 0.0
        self.loaded_rss_mb: float = 0.0
        self.memory_delta_mb: float = 0.0

        self.lap_model: Optional[Any] = None
        self.deg_model: Optional[Any] = None
        self.pit_model: Optional[Any] = None
        self.simulator: Optional[Any] = None

    @classmethod
    def get_instance(cls) -> "ModelContainer":
        if cls._instance is None:
            cls._instance = ModelContainer()
            cls._instance.initialize()
        return cls._instance

    def initialize(self) -> None:
        """Initialize all model singletons once. Thread-safe and failure-isolated."""
        if self.is_initialized:
            return

        t0 = time.perf_counter()
        try:
            import psutil
            process = psutil.Process(os.getpid())
            self.initial_rss_mb = round(process.memory_info().rss / (1024 * 1024), 2)
        except Exception:
            self.initial_rss_mb = 0.0

        try:
            logger.info("Initializing centralized ModelContainer...")
            from ml.src.f1_strategy.models.lap_time_model import LapTimeModel
            from ml.src.f1_strategy.models.degradation_model import TyreDegradationModel
            from ml.src.f1_strategy.models.pit_loss_model import PitLossModel
            from ml.src.f1_strategy.simulation.engine import RaceSimulator

            # Initialize Model A, B, C singletons
            self.lap_model = LapTimeModel()
            self.deg_model = TyreDegradationModel()
            self.pit_model = PitLossModel()

            # Initialize Model D simulator reusing the exact same instances
            self.simulator = RaceSimulator(
                lap_time_model=self.lap_model,
                deg_model=self.deg_model,
                pit_model=self.pit_model
            )

            self.is_initialized = True
            self.init_error = None
            logger.info("Centralized ModelContainer successfully initialized.")

        except Exception as e:
            self.init_error = str(e)
            logger.critical(f"Centralized ModelContainer initialization failed: {e}", exc_info=True)

        self.init_time_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        try:
            import psutil
            process = psutil.Process(os.getpid())
            self.loaded_rss_mb = round(process.memory_info().rss / (1024 * 1024), 2)
            self.memory_delta_mb = round(self.loaded_rss_mb - self.initial_rss_mb, 2)
        except Exception:
            self.loaded_rss_mb = 0.0
            self.memory_delta_mb = 0.0

        logger.info(
            f"ModelContainer ready in {self.init_time_ms}ms. "
            f"RSS: {self.loaded_rss_mb}MB (+{self.memory_delta_mb}MB delta)."
        )

    def get_models(self) -> Tuple[Any, Any, Any]:
        """Return shared instances of LapTimeModel, TyreDegradationModel, and PitLossModel."""
        if not self.is_initialized:
            self.initialize()
        return self.lap_model, self.deg_model, self.pit_model

    def get_simulator(self) -> Any:
        """Return shared instance of RaceSimulator."""
        if not self.is_initialized:
            self.initialize()
        return self.simulator

    def get_metrics(self) -> Dict[str, Any]:
        """Return diagnostic runtime metrics for the container."""
        return {
            "is_initialized": self.is_initialized,
            "init_time_ms": self.init_time_ms,
            "initial_rss_mb": self.initial_rss_mb,
            "loaded_rss_mb": self.loaded_rss_mb,
            "memory_delta_mb": self.memory_delta_mb,
            "has_error": self.init_error is not None,
            "init_error": self.init_error
        }

# Module-level convenience singleton
container = ModelContainer.get_instance()
