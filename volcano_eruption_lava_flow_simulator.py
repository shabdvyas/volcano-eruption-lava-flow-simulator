"""
Volcano Eruption Lava Flow Simulator: pressure, eruption, lava and ash.
Seeded, non-interactive simulation using only the Python standard library.
"""
import math
import random
import statistics
from dataclasses import dataclass, field


def clamp(value, low=0.0, high=100.0):
    """Keep a simulated quantity inside safe physical bounds."""
    return max(low, min(high, value))


def lerp(start, end, fraction):
    """Linear interpolation used for gradual environmental change."""
    return start + (end - start) * clamp(fraction, 0.0, 1.0)


def moving_average(values, window=5):
    """Return a smoothed series so short spikes do not hide the trend."""
    if not values:
        return []
    smoothed = []
    for index in range(len(values)):
        chunk = values[max(0, index - window + 1):index + 1]
        smoothed.append(sum(chunk) / len(chunk))
    return smoothed


def trend_label(values):
    """Classify the direction of a metric over the whole run."""
    if len(values) < 2:
        return "flat"
    change = values[-1] - values[0]
    if change > 2.0:
        return "rising"
    if change < -2.0:
        return "falling"
    return "stable"


def grade_for(score):
    """Convert a 0-100 health/safety score into a letter grade."""
    if score >= 85:
        return "A (excellent)"
    if score >= 70:
        return "B (good)"
    if score >= 55:
        return "C (watch closely)"
    if score >= 40:
        return "D (stressed)"
    return "F (critical)"


@dataclass
class Snapshot:
    """One recorded tick of the simulation."""
    tick: int
    values: dict
    score: float


@dataclass
class VolcanoSimulator:
    """Stateful simulator; each tick applies the topic-specific physics."""
    seed: int = 42
    state: dict = field(default_factory=lambda: dict({'magma_pressure': 45.0, 'gas': 30.0, 'lava_flow_km': 0.0, 'ash_cm': 0.0, 'vent_temp': 40.0, 'seismic': 20.0}))
    rng: random.Random = field(init=False)
    history: list = field(default_factory=list)
    events: list = field(default_factory=list)
    tick: int = 0

    def __post_init__(self):
        self.rng = random.Random(self.seed)
        self.initial = dict(self.state)

    def reset(self):
        self.state = dict(self.initial)
        self.history.clear()
        self.events.clear()
        self.rng = random.Random(self.seed)
        return self

    def step(self, tick):
        """Advance one tick using the domain rules for this simulator."""
        s = self.state
        self.tick = tick
        s["magma_pressure"] = clamp(s["magma_pressure"] + 2.6 + self.rng.uniform(-0.8, 1.2))
        s["gas"] = clamp(s["gas"] + 1.9 - s["lava_flow_km"] * 0.15)
        s["seismic"] = clamp(0.6 * s["seismic"] + 0.45 * s["magma_pressure"] * 0.5 + self.rng.uniform(-3, 3))
        s["vent_temp"] = clamp(30.0 + s["magma_pressure"] * 0.65 + self.rng.uniform(-2, 2))
        if s["magma_pressure"] > 82.0 and s["gas"] > 45.0:
            intensity = (s["magma_pressure"] - 70.0) / 30.0
            s["lava_flow_km"] = clamp(s["lava_flow_km"] + 1.8 * intensity, 0.0, 30.0)
            s["ash_cm"] = clamp(s["ash_cm"] + 2.4 * intensity, 0.0, 60.0)
            s["magma_pressure"] = clamp(s["magma_pressure"] - 34.0 * intensity)
            s["gas"] = clamp(s["gas"] - 22.0 * intensity)
            self.events.append(f"tick {tick}: ERUPTION intensity {intensity:.2f}, "
                               f"lava now {s['lava_flow_km']:.1f} km, ash {s['ash_cm']:.1f} cm")
        else:
            s["lava_flow_km"] = clamp(s["lava_flow_km"] + (0.25 if s["lava_flow_km"] > 0 else 0.0), 0.0, 30.0)
            s["ash_cm"] = clamp(s["ash_cm"] * 0.97, 0.0, 60.0)   # rain washes ash away
        if s["seismic"] > 55.0:
            self.events.append(f"tick {tick}: volcanic tremor spike, seismic index {s['seismic']:.0f}")
        score = clamp(100.0 - (0.35*s['magma_pressure'] + 1.6*s['lava_flow_km'] + 0.55*s['ash_cm'] + 0.25*s['seismic']))
        snapshot = Snapshot(tick=tick, values=dict(s), score=round(score, 2))
        self.history.append(snapshot)
        return snapshot

    def run(self, ticks=40):
        for tick in range(1, ticks + 1):
            self.step(tick)
        return self.history

    def series(self, key):
        return [snap.values[key] for snap in self.history]

    def scores(self):
        return [snap.score for snap in self.history]

    def summary(self):
        scores = self.scores()
        result = {
            "ticks": len(self.history),
            "final_score": round(scores[-1], 2) if scores else 0.0,
            "mean_score": round(statistics.mean(scores), 2) if scores else 0.0,
            "best_score": round(max(scores), 2) if scores else 0.0,
            "worst_score": round(min(scores), 2) if scores else 0.0,
            "grade": grade_for(scores[-1]) if scores else "n/a",
        }
        for key in self.state:
            values = self.series(key)
            result[key + "_final"] = round(values[-1], 2)
            result[key + "_trend"] = trend_label(values)
        return result

    def alerts(self):
        found = []
        for snap in self.history:
            if snap.score < 40:
                found.append(f"tick {snap.tick}: critical score {snap.score:.1f}")
            elif snap.score < 55:
                found.append(f"tick {snap.tick}: stressed score {snap.score:.1f}")
        return found[:5]

    def report(self):
        print("=" * 64)
        print("Volcano Eruption Lava Flow Simulator")
        print("=" * 64)
        print(f"{'tick':>5} {'score':>7}  state")
        for snap in self.history[::5]:
            state_text = ", ".join(f"{k}={v:.1f}" for k, v in snap.values.items())
            print(f"{snap.tick:>5} {snap.score:>7.1f}  {state_text}")
        last = self.history[-1]
        state_text = ", ".join(f"{k}={v:.1f}" for k, v in last.values.items())
        print(f"{last.tick:>5} {last.score:>7.1f}  {state_text}  <- final")
        print("-" * 64)
        for key, value in self.summary().items():
            print(f"{key:28s} {value}")
        smoothed = moving_average(self.scores())
        print(f"{'smoothed_final_score':28s} {smoothed[-1]:.2f}")
        if self.events:
            print("Key events:")
            for event in self.events[:8]:
                print(f"  - {event}")
        alerts = self.alerts()
        print("Alerts:", "; ".join(alerts) if alerts else "none")
        print(f"Verdict: final score {last.score:.1f}/100 -> {grade_for(last.score)}")


def simulate_scenarios():
    """Compare the baseline against gentler and harsher conditions."""
    print("\nScenario comparison (same seed, scaled starting state):")
    for label, factor in [("gentle x0.85", 0.85), ("baseline x1.00", 1.0), ("harsh x1.15", 1.15)]:
        sim = VolcanoSimulator(seed=7)
        for key in sim.state:
            sim.state[key] = sim.state[key] * factor
        sim.initial = dict(sim.state)
        sim.run(40)
        summary = sim.summary()
        print(f"  {label:16s} final={summary['final_score']:6.2f} "
              f"mean={summary['mean_score']:6.2f} grade={summary['grade']}")


def main():
    sim = VolcanoSimulator(seed=42)
    sim.run(40)
    sim.report()
    simulate_scenarios()


if __name__ == "__main__":
    main()
