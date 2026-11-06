"""AE203 Group 8 - ramjet cycle analysis (Task 8: M0 and altitude)."""
from .atmosphere import isa
from .cycle import ideal_ramjet, real_ramjet, ram_recovery, ideal_optimum_mach, CycleResult
from .engine_data import RJ43, EngineData, ALTITUDES_KM, MACH_RANGE
from .sweep import sweep, optimum_mach

__all__ = ["isa", "ideal_ramjet", "real_ramjet", "ram_recovery", "ideal_optimum_mach",
           "CycleResult", "RJ43", "EngineData", "ALTITUDES_KM", "MACH_RANGE",
           "sweep", "optimum_mach"]
