import numpy as np
import pandas as pd
from .yield_curve import YieldCurve
from .swap_pricer import SwapPricer


class ScenarioEngine:

    PRESETS = {
        "parallel_up_50": {"name": "+50bp Parallel", "type": "parallel", "shift": 50},
        "parallel_up_100": {"name": "+100bp Parallel", "type": "parallel", "shift": 100},
        "parallel_up_200": {"name": "+200bp Parallel", "type": "parallel", "shift": 200},
        "parallel_down_50": {"name": "-50bp Parallel", "type": "parallel", "shift": -50},
        "parallel_down_100": {"name": "-100bp Parallel", "type": "parallel", "shift": -100},
        "bear_steepener": {
            "name": "Bear Steepener",
            "type": "twist",
            "short_shift": 0,
            "long_shift": 100,
            "pivot_tenor": 3.0
        },
        "bull_flattener": {
            "name": "Bull Flattener",
            "type": "twist",
            "short_shift": 0,
            "long_shift": -75,
            "pivot_tenor": 3.0
        },
        "bear_flattener": {
            "name": "Bear Flattener",
            "type": "twist",
            "short_shift": 100,
            "long_shift": 25,
            "pivot_tenor": 3.0
        },
        "bull_steepener": {
            "name": "Bull Steepener",
            "type": "twist",
            "short_shift": -100,
            "long_shift": -25,
            "pivot_tenor": 3.0
        }
    }

    def __init__(self, base_curve):
        self.base_curve = base_curve
        self.base_pricer = SwapPricer(base_curve)

    def _apply_twist(self, short_shift, long_shift, pivot_tenor):
        shifted_rates = self.base_curve.zero_rates.copy()
        for i, t in enumerate(self.base_curve.tenors):
            if t <= pivot_tenor:
                weight = (pivot_tenor - t) / pivot_tenor
                shift = short_shift * weight / 10000
            else:
                max_t = self.base_curve.tenors[-1]
                weight = (t - pivot_tenor) / (max_t - pivot_tenor)
                shift = long_shift * weight / 10000
            shifted_rates[i] += shift
        return YieldCurve(self.base_curve.tenors.copy(), shifted_rates)

    def apply_scenario(self, scenario_name):
        if scenario_name not in self.PRESETS:
            raise ValueError(f"Unknown scenario: {scenario_name}")
        scenario = self.PRESETS[scenario_name]
        if scenario["type"] == "parallel":
            return self.base_curve.shift(scenario["shift"])
        elif scenario["type"] == "twist":
            return self._apply_twist(
                scenario["short_shift"],
                scenario["long_shift"],
                scenario["pivot_tenor"]
            )

    def scenario_pnl(self, scenario_name, notional, fixed_rate, tenor,
                     frequency="semi_annual", floating_spread=0.0, direction="pay_fixed"):
        base = self.base_pricer.price_swap(notional, fixed_rate, tenor,
                                            frequency, floating_spread, direction)
        shocked_curve = self.apply_scenario(scenario_name)
        shocked_pricer = SwapPricer(shocked_curve)
        shocked = shocked_pricer.price_swap(notional, fixed_rate, tenor,
                                             frequency, floating_spread, direction)
        return {
            "scenario": self.PRESETS[scenario_name]["name"],
            "base_npv": base["npv"],
            "shocked_npv": shocked["npv"],
            "pnl": round(shocked["npv"] - base["npv"], 2)
        }

    def run_all_scenarios(self, notional, fixed_rate, tenor,
                          frequency="semi_annual", floating_spread=0.0,
                          direction="pay_fixed"):
        results = []
        for name in self.PRESETS:
            result = self.scenario_pnl(name, notional, fixed_rate, tenor,
                                        frequency, floating_spread, direction)
            results.append(result)
        return pd.DataFrame(results).sort_values("pnl")

    def portfolio_scenario(self, portfolio_df, scenario_name):
        shocked_curve = self.apply_scenario(scenario_name)
        shocked_pricer = SwapPricer(shocked_curve)
        results = []
        for _, row in portfolio_df.iterrows():
            base = self.base_pricer.price_swap(
                row["notional"], row["fixed_rate"], row["tenor_years"],
                row["pay_frequency"], row["floating_spread"], row["direction"]
            )
            shocked = shocked_pricer.price_swap(
                row["notional"], row["fixed_rate"], row["tenor_years"],
                row["pay_frequency"], row["floating_spread"], row["direction"]
            )
            results.append({
                "swap_id": row["swap_id"],
                "base_npv": base["npv"],
                "shocked_npv": shocked["npv"],
                "pnl": round(shocked["npv"] - base["npv"], 2)
            })
        df = pd.DataFrame(results)
        df.loc[len(df)] = {
            "swap_id": "TOTAL",
            "base_npv": df["base_npv"].sum(),
            "shocked_npv": df["shocked_npv"].sum(),
            "pnl": df["pnl"].sum()
        }
        return df

    def custom_scenario(self, tenor_shifts):
        shifted_rates = self.base_curve.zero_rates.copy()
        for tenor, shift_bp in tenor_shifts.items():
            for i, t in enumerate(self.base_curve.tenors):
                if abs(t - tenor) < 0.01:
                    shifted_rates[i] += shift_bp / 10000
        return YieldCurve(self.base_curve.tenors.copy(), shifted_rates)


if __name__ == "__main__":
    curve = YieldCurve.from_market_data()
    engine = ScenarioEngine(curve)
    print("Scenario Analysis — 5Y Swap, 5M TND, 8.75% Fixed:")
    results = engine.run_all_scenarios(5000000, 0.0875, 5)
    print(results.to_string(index=False))
