"""
Signal Optimization module for AI Traffic Management System.
- Computes optimal green-time allocation for N/S/E/W directions
- Methods: Proportional, Webster's formula, Demand-based
- Green time bounds: 15–90 seconds
- Cycle time: configurable (default 120s)
- NOTE: This is a student prototype — recommendations are simulated,
  NOT connected to real-world traffic infrastructure.
"""

import math
import random
from datetime import datetime
from typing import Dict, List

MIN_GREEN = 15   # seconds
MAX_GREEN = 90   # seconds
MIN_CYCLE = 60
MAX_CYCLE = 240
LOST_TIME_PER_PHASE = 4  # seconds (amber + all-red)
DIRECTIONS = ['north', 'south', 'east', 'west']


# ─── Main optimizer ───────────────────────────────────────────────────────────

def optimize_signals(demand: Dict[str, int], method: str = 'webster',
                     target_cycle: int = 120) -> Dict:
    """
    Compute optimal signal timings for a 4-way intersection.

    Args:
        demand: {'north': n, 'south': n, 'east': n, 'west': n} — vehicle counts
        method: 'proportional' | 'webster' | 'demand'
        target_cycle: total cycle time in seconds

    Returns:
        dict with per-direction green times, cycle metadata, efficiency score
    """
    demand = {d: max(0, demand.get(d, 0)) for d in DIRECTIONS}
    total_demand = sum(demand.values())

    if total_demand == 0:
        demand = {d: 25 for d in DIRECTIONS}
        total_demand = 100

    if method == 'webster':
        timings = _webster_method(demand, target_cycle)
    elif method == 'demand':
        timings = _demand_based(demand, target_cycle)
    else:
        timings = _proportional_method(demand, target_cycle)

    actual_cycle = sum(timings.values()) + len(DIRECTIONS) * LOST_TIME_PER_PHASE
    efficiency = _compute_efficiency(timings, demand)
    throughput = _estimate_throughput(timings, demand)
    avg_wait = _estimate_avg_wait(timings, actual_cycle)

    result = {
        'timestamp': datetime.now().isoformat(),
        'method': method,
        'demand': demand,
        'green_times': timings,
        'cycle_time': actual_cycle,
        'target_cycle': target_cycle,
        'efficiency_score': round(efficiency, 2),
        'estimated_throughput': throughput,
        'avg_wait_seconds': avg_wait,
        'recommendation': _generate_recommendation(demand, timings, efficiency),
        'phases': _build_phases(timings),
        'note': 'SIMULATED signal recommendations — not connected to real infrastructure',
    }
    return result


# ─── Optimization methods ─────────────────────────────────────────────────────

def _proportional_method(demand: Dict, cycle: int) -> Dict:
    """Distribute green time proportionally to vehicle demand."""
    total = sum(demand.values())
    available = cycle - len(DIRECTIONS) * LOST_TIME_PER_PHASE
    available = max(available, len(DIRECTIONS) * MIN_GREEN)
    timings = {}
    for d in DIRECTIONS:
        raw = (demand[d] / total) * available
        timings[d] = int(max(MIN_GREEN, min(MAX_GREEN, raw)))
    return _rebalance(timings, available)


def _webster_method(demand: Dict, cycle: int) -> Dict:
    """
    Webster's optimal cycle formula:
    C_opt = (1.5 * L + 5) / (1 - Y)
    where L = total lost time, Y = sum of critical flow ratios.
    Saturation flow assumed 1800 veh/hr/lane.
    """
    saturation_flow = 1800 / 3600  # veh/sec
    # Convert demand (veh/5-min window) to flow rate (veh/sec)
    flow = {d: demand[d] / 300.0 for d in DIRECTIONS}
    # Critical flow ratios (assume 1 lane each)
    y = {d: min(0.9, flow[d] / saturation_flow) for d in DIRECTIONS}
    Y = sum(y.values())
    L = len(DIRECTIONS) * LOST_TIME_PER_PHASE

    if Y >= 1.0:
        Y = 0.9  # cap to avoid infinity

    C_opt = (1.5 * L + 5) / (1 - Y)
    C_opt = max(MIN_CYCLE, min(MAX_CYCLE, C_opt))

    effective_green = C_opt - L
    timings = {}
    for d in DIRECTIONS:
        if Y > 0:
            g = (y[d] / Y) * effective_green
        else:
            g = effective_green / len(DIRECTIONS)
        timings[d] = int(max(MIN_GREEN, min(MAX_GREEN, g)))

    return _rebalance(timings, effective_green)


def _demand_based(demand: Dict, cycle: int) -> Dict:
    """
    Demand-based allocation with priority weighting.
    High-demand directions get extra green time bonus.
    """
    total = sum(demand.values())
    available = cycle - len(DIRECTIONS) * LOST_TIME_PER_PHASE
    available = max(available, len(DIRECTIONS) * MIN_GREEN)
    max_d = max(demand.values())

    timings = {}
    for d in DIRECTIONS:
        base = (demand[d] / total) * available
        # Priority bonus: top direction gets +20%, bottom gets -10%
        ratio = demand[d] / max_d if max_d else 0.25
        if ratio > 0.8:  base *= 1.2
        elif ratio < 0.3: base *= 0.85
        timings[d] = int(max(MIN_GREEN, min(MAX_GREEN, base)))

    return _rebalance(timings, available)


def _rebalance(timings: Dict, target_sum: int) -> Dict:
    """Adjust timings so they sum close to target_sum while respecting bounds."""
    current_sum = sum(timings.values())
    diff = int(target_sum) - current_sum
    if diff == 0:
        return timings
    # Distribute diff across directions starting from highest demand
    dirs_sorted = sorted(timings, key=lambda d: timings[d], reverse=diff > 0)
    for d in dirs_sorted:
        if diff == 0:
            break
        adjustment = min(abs(diff), 5) * (1 if diff > 0 else -1)
        new_val = timings[d] + adjustment
        if MIN_GREEN <= new_val <= MAX_GREEN:
            timings[d] = new_val
            diff -= adjustment
    return timings


# ─── Metrics ──────────────────────────────────────────────────────────────────

def _compute_efficiency(timings: Dict, demand: Dict) -> float:
    """
    Score 0–100: how well green time matches demand proportions.
    100 = perfect alignment.
    """
    total_t = sum(timings.values())
    total_d = sum(demand.values())
    if total_t == 0 or total_d == 0:
        return 50.0
    mismatch = sum(
        abs(timings[d] / total_t - demand[d] / total_d)
        for d in DIRECTIONS
    )
    return round(max(0, 100 - mismatch * 100), 1)


def _estimate_throughput(timings: Dict, demand: Dict) -> Dict:
    """Estimate vehicles that can pass per cycle per direction."""
    throughput = {}
    for d in DIRECTIONS:
        # ~0.5 vehicles per second can discharge at saturation
        throughput[d] = int(timings[d] * 0.5)
    return throughput


def _estimate_avg_wait(timings: Dict, cycle: int) -> float:
    """Approximate average vehicle wait time (seconds)."""
    avg_green = sum(timings.values()) / len(DIRECTIONS)
    red_time = cycle - avg_green
    return round(red_time / 2, 1)


def _generate_recommendation(demand: Dict, timings: Dict, efficiency: float) -> str:
    max_dir = max(demand, key=demand.get)
    min_dir = min(demand, key=demand.get)
    max_v = demand[max_dir]
    min_v = demand[min_dir]
    imbalance = (max_v - min_v) / (max_v + 1) * 100

    lines = []
    if efficiency >= 85:
        lines.append("Signal allocation is well-optimised for current demand.")
    elif efficiency >= 65:
        lines.append("Moderate optimisation — minor adjustments may improve flow.")
    else:
        lines.append("Low efficiency — consider adaptive signal control.")

    if imbalance > 60:
        lines.append(
            f"{max_dir.capitalize()} direction has significantly higher demand "
            f"({max_v} vehicles). Green time extended accordingly."
        )
    if timings[max_dir] >= MAX_GREEN - 5:
        lines.append(
            f"Warning: {max_dir.capitalize()} green time at maximum — "
            f"consider additional lanes or turning restrictions."
        )
    return ' '.join(lines)


def _build_phases(timings: Dict) -> List[Dict]:
    """Build phase sequence for simulation."""
    phases = []
    offset = 0
    for d in DIRECTIONS:
        g = timings[d]
        phases.append({
            'direction': d,
            'green_start': offset,
            'green_duration': g,
            'amber_duration': 3,
            'red_start': offset + g + 3,
        })
        offset += g + LOST_TIME_PER_PHASE
    return phases


# ─── Demo / scenario generators ───────────────────────────────────────────────

def generate_scenario_demand(scenario: str) -> Dict[str, int]:
    """Return synthetic demand for demo scenarios. SYNTHETIC DATA."""
    scenarios = {
        'low': {
            'north': random.randint(10, 30), 'south': random.randint(10, 30),
            'east':  random.randint(10, 30), 'west':  random.randint(10, 30),
        },
        'moderate': {
            'north': random.randint(40, 80), 'south': random.randint(35, 75),
            'east':  random.randint(30, 70), 'west':  random.randint(30, 70),
        },
        'high': {
            'north': random.randint(90, 130), 'south': random.randint(80, 120),
            'east':  random.randint(70, 110), 'west':  random.randint(60, 100),
        },
        'severe': {
            'north': random.randint(140, 180), 'south': random.randint(130, 170),
            'east':  random.randint(120, 160), 'west':  random.randint(100, 150),
        },
        'peak': {
            'north': random.randint(155, 200), 'south': random.randint(140, 190),
            'east':  random.randint(100, 150), 'west':  random.randint(80, 130),
        },
    }
    return scenarios.get(scenario.lower(), scenarios['moderate'])


def run_demo_optimization(scenario: str = 'moderate') -> Dict:
    """Full demo pipeline: generate demand → optimize → return result."""
    demand = generate_scenario_demand(scenario)
    result = optimize_signals(demand, method='webster')
    result['scenario'] = scenario
    result['note'] = 'SYNTHETIC/DEMO data — not real-world signal control'
    return result
