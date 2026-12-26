"""Day-ahead battery scheduling for a solar microgrid, solved as a linear programme."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import linprog

T = 24
CAPACITY, POWER, ETA = 40.0, 10.0, 0.95        # kWh, kW, one-way efficiency
hours = np.arange(T)


def profiles(seed):
    """Simulated demand, solar (kW), price (per kWh) and grid carbon (kg/kWh)."""
    rng = np.random.default_rng(seed)
    demand = 12 + 6 * np.exp(-(hours - 8) ** 2 / 6) + 12 * np.exp(-(hours - 19) ** 2 / 8)
    demand *= rng.normal(1, 0.08, T)
    solar = 22 * np.clip(np.sin((hours - 6) / 12 * np.pi), 0, None) * rng.uniform(0.5, 1.1)
    price = np.where((hours >= 17) & (hours < 23), 0.30, np.where(hours < 6, 0.08, 0.16))
    carbon = 0.55 + 0.15 * np.exp(-(hours - 19) ** 2 / 10) - 0.10 * (hours < 6)
    return demand, solar, price, carbon


def optimise(demand, solar, price, carbon, carbon_price=0.0):
    """Variables per hour: grid import g, charge c, discharge d, curtailment s."""
    I, Z = np.eye(T), np.zeros((T, T))
    cost = np.r_[price + carbon_price * carbon, np.full(2 * T, 1e-4), np.zeros(T)]
    balance = np.hstack([I, -I, I, -I])                  # g - c + d - s = demand - solar
    L = np.tril(np.ones((T, T)))
    soc = np.hstack([Z, ETA * L, -L / ETA, Z])           # energy change since midnight
    start = CAPACITY / 2
    A_ub = np.vstack([soc, -soc])
    b_ub = np.r_[np.full(T, CAPACITY - start), np.full(T, start)]
    A_eq = np.vstack([balance, soc[-1]])                 # end the day as charged as we began
    b_eq = np.r_[demand - solar, 0]
    bounds = [(0, None)] * T + [(0, POWER)] * (2 * T) + [(0, None)] * T
    res = linprog(cost, A_ub, b_ub, A_eq, b_eq, bounds, method="highs")
    if not res.success:
        raise RuntimeError(res.message)
    g, c, d, s = res.x.reshape(4, T)
    return {"grid": g, "charge": c, "discharge": d, "curtail": s, "soc": start + soc @ res.x}


def main():
    Path("results").mkdir(exist_ok=True)
    totals = {"no battery": [], "optimised (cost)": [], "optimised (cost + carbon)": []}
    for seed in range(100):
        demand, solar, price, carbon = profiles(seed)
        grids = {
            "no battery": np.maximum(demand - solar, 0),
            "optimised (cost)": optimise(demand, solar, price, carbon)["grid"],
            "optimised (cost + carbon)": optimise(demand, solar, price, carbon, 0.2)["grid"],
        }
        for name, g in grids.items():
            totals[name].append((g @ price, g @ carbon))
    lines = ["| strategy | mean cost per day | mean kg CO2 per day |", "|---|---|---|"]
    for name, v in totals.items():
        cost, co2 = np.mean(v, axis=0)
        lines.append(f"| {name} | {cost:.2f} | {co2:.1f} |")
    Path("results/metrics.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    demand, solar, price, carbon = profiles(0)
    r = optimise(demand, solar, price, carbon)
    fig, (a, b) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    a.plot(hours, demand, label="demand")
    a.plot(hours, solar, label="solar")
    a.plot(hours, r["grid"], label="grid import")
    a.set_ylabel("kW")
    a.legend()
    b.plot(hours, r["soc"], color="green")
    b.set_ylabel("battery (kWh)")
    b.set_xlabel("hour")
    fig.tight_layout()
    fig.savefig("results/schedule.png", dpi=110)


if __name__ == "__main__":
    main()
