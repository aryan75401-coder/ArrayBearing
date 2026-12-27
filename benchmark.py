"""Regenerate trial data, group metrics and the README figure."""
import csv
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt

from bearing import angle_error, estimate, simulate

ROOT = Path(__file__).resolve().parent
LEVELS = [-15, -10, -5, 0, 5, 10]
METHODS = {"xcorr": "Cross-correlation", "phat": "GCC-PHAT"}


def run():
    rng = np.random.default_rng(42)
    rows = []
    for level in LEVELS:
        for angle in range(0, 360, 15):
            for repetition in range(4):
                samples = simulate(angle, level, rng)
                for method in METHODS:
                    try:
                        result = estimate(samples, method=method)
                    except ValueError as exc:
                        if "No resolvable" not in str(exc):
                            raise
                        prediction, residual, error = None, None, 180.0
                    else:
                        prediction = result["angle_deg"]
                        residual = result["fit_rms_samples"]
                        error = angle_error(prediction, angle)
                    rows.append([level, angle, repetition, method, prediction, residual, error])
    with (ROOT / "trials.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow("snr_db actual_deg repetition method predicted_deg fit_rms_samples error_deg".split())
        writer.writerows(rows)
    fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
    for method, color in zip(METHODS, ["#00796b", "#ad4d27"]):
        rates = []
        for level in LEVELS:
            errors = np.array([r[-1] for r in rows if r[0] == level and r[3] == method])
            rates.append(100 * np.mean(errors <= 5))
            print(method, level, "median %.2f | p95 %.2f | within 5° %.1f%%" %
                  (*np.percentile(errors, [50, 95]), rates[-1]))
        ax.plot(LEVELS, rates, "o-", lw=3, color=color, label=METHODS[method])
    ax.set(ylim=(-3, 105), xticks=LEVELS, xlabel="Signal-to-noise ratio (dB)",
           ylabel="Estimates within 5° (%)")
    ax.spines[["right", "top"]].set_visible(False)
    ax.grid(axis="y", alpha=.2)
    ax.legend(loc="lower right")
    ax.set_title("ArrayBearing  /  576 simulated scenes per method", loc="left", pad=16, weight="bold")
    fig.savefig(ROOT / "comparison.png", dpi=150)


if __name__ == "__main__":
    run()
