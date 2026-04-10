import numpy as np
import pandas as pd
from .yield_curve import YieldCurve
from .swap_pricer import SwapPricer


class RiskAnalytics:

    def __init__(self, curve, pricer=None):
        self.curve = curve
        self.pricer = pricer or SwapPricer(curve)

    def dv01(self, notional, fixed_rate, tenor, frequency="semi_annual",
             floating_spread=0.0, direction="pay_fixed", bump=1):
        base = self.pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                       floating_spread, direction=direction)
        up_curve = self.curve.shift(bump)
        up_pricer = SwapPricer(up_curve)
        up = up_pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                   floating_spread, direction=direction)

        down_curve = self.curve.shift(-bump)
        down_pricer = SwapPricer(down_curve)
        down = down_pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                       floating_spread, direction=direction)

        dv01_val = (up["npv"] - down["npv"]) / (2 * bump)

        return {
            "dv01": round(dv01_val, 2),
            "base_npv": base["npv"],
            "up_npv": up["npv"],
            "down_npv": down["npv"],
            "bump_bp": bump
        }

    def pv01(self, notional, fixed_rate, tenor, frequency="semi_annual",
             floating_spread=0.0, direction="pay_fixed"):
        result = self.dv01(notional, fixed_rate, tenor, frequency,
                           floating_spread, direction)
        return round(abs(result["dv01"]), 2)

    def modified_duration(self, notional, fixed_rate, tenor, frequency="semi_annual",
                          floating_spread=0.0, direction="pay_fixed"):
        base = self.pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                       floating_spread, direction=direction)
        dv01_result = self.dv01(notional, fixed_rate, tenor, frequency,
                                floating_spread, direction)
        if abs(base["npv"]) < 1:
            return 0.0
        return round(abs(dv01_result["dv01"]) * 10000 / abs(base["npv"]), 4)

    def convexity(self, notional, fixed_rate, tenor, frequency="semi_annual",
                  floating_spread=0.0, direction="pay_fixed", bump=10):
        base = self.pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                       floating_spread, direction=direction)
        up_curve = self.curve.shift(bump)
        up_pricer = SwapPricer(up_curve)
        up = up_pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                   floating_spread, direction=direction)

        down_curve = self.curve.shift(-bump)
        down_pricer = SwapPricer(down_curve)
        down = down_pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                       floating_spread, direction=direction)

        if abs(base["npv"]) < 1:
            return 0.0

        dy = bump / 10000
        conv = (up["npv"] + down["npv"] - 2 * base["npv"]) / (base["npv"] * dy ** 2)
        return round(conv, 2)

    def key_rate_durations(self, notional, fixed_rate, tenor, frequency="semi_annual",
                           floating_spread=0.0, direction="pay_fixed",
                           key_tenors=None, bump=1):
        if key_tenors is None:
            key_tenors = [0.5, 1, 2, 3, 5, 7, 10]

        base = self.pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                       floating_spread, direction=direction)
        results = []

        for kt in key_tenors:
            up_curve = self.curve.key_rate_shift(kt, bump)
            up_pricer = SwapPricer(up_curve)
            up = up_pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                       floating_spread, direction=direction)

            down_curve = self.curve.key_rate_shift(kt, -bump)
            down_pricer = SwapPricer(down_curve)
            down = down_pricer.price_swap(notional, fixed_rate, tenor, frequency,
                                           floating_spread, direction=direction)

            krd = (up["npv"] - down["npv"]) / (2 * bump)
            results.append({
                "key_tenor": kt,
                "krd": round(krd, 2),
                "krd_pct": round(krd / notional * 10000, 4) if notional != 0 else 0
            })

        return pd.DataFrame(results)

    def portfolio_risk(self, portfolio_df):
        results = []
        for _, row in portfolio_df.iterrows():
            dv01_res = self.dv01(
                row["notional"], row["fixed_rate"], row["tenor_years"],
                row["pay_frequency"], row["floating_spread"], row["direction"]
            )
            pv01_val = self.pv01(
                row["notional"], row["fixed_rate"], row["tenor_years"],
                row["pay_frequency"], row["floating_spread"], row["direction"]
            )
            results.append({
                "swap_id": row["swap_id"],
                "notional": row["notional"],
                "tenor": row["tenor_years"],
                "dv01": dv01_res["dv01"],
                "pv01": pv01_val,
                "base_npv": dv01_res["base_npv"]
            })
        df = pd.DataFrame(results)
        df.loc[len(df)] = {
            "swap_id": "TOTAL",
            "notional": df["notional"].sum(),
            "tenor": None,
            "dv01": df["dv01"].sum(),
            "pv01": df["pv01"].sum(),
            "base_npv": df["base_npv"].sum()
        }
        return df


if __name__ == "__main__":
    curve = YieldCurve.from_market_data()
    analytics = RiskAnalytics(curve)

    print("Risk Analytics — IRS 5Y, 5M TND, 8.75% Fixed:")
    dv01 = analytics.dv01(5000000, 0.0875, 5)
    print(f"  DV01: {dv01['dv01']:,.2f} TND/bp")
    print(f"  PV01: {analytics.pv01(5000000, 0.0875, 5):,.2f} TND/bp")
    print(f"  Modified Duration: {analytics.modified_duration(5000000, 0.0875, 5):.4f}")
    print(f"  Convexity: {analytics.convexity(5000000, 0.0875, 5):.2f}")
    print("\nKey Rate Durations:")
    print(analytics.key_rate_durations(5000000, 0.0875, 5).to_string(index=False))
