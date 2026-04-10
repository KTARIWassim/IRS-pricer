import numpy as np
import pandas as pd
from .yield_curve import YieldCurve


class SwapPricer:

    DAY_COUNT = {
        "ACT_365": 365,
        "ACT_360": 360,
        "THIRTY_360": 360
    }

    FREQ_MAP = {
        "quarterly": 4,
        "semi_annual": 2,
        "annual": 1
    }

    def __init__(self, curve):
        self.curve = curve

    def _year_fraction(self, day_count, dt):
        return dt

    def price_swap(self, notional, fixed_rate, tenor, frequency="semi_annual",
                   floating_spread=0.0, day_count="ACT_365", direction="pay_fixed"):
        freq = self.FREQ_MAP[frequency]
        dt = 1.0 / freq
        n_periods = int(tenor * freq)
        payment_times = [(i + 1) * dt for i in range(n_periods)]

        fixed_leg_pv = 0
        floating_leg_pv = 0

        for i, t in enumerate(payment_times):
            df = self.curve.discount_factor(t)
            fixed_leg_pv += notional * fixed_rate * dt * df

            if i == 0:
                t_prev = 0
            else:
                t_prev = payment_times[i - 1]
            fwd = self.curve.forward_rate(t_prev, t)
            floating_leg_pv += notional * (fwd + floating_spread) * dt * df

        fixed_leg_pv += notional * self.curve.discount_factor(tenor)
        floating_leg_pv += notional * self.curve.discount_factor(tenor)

        if direction == "pay_fixed":
            npv = floating_leg_pv - fixed_leg_pv
        else:
            npv = fixed_leg_pv - floating_leg_pv

        return {
            "npv": round(npv, 2),
            "fixed_leg_pv": round(fixed_leg_pv, 2),
            "floating_leg_pv": round(floating_leg_pv, 2),
            "notional": notional,
            "fixed_rate": fixed_rate,
            "par_rate": round(self.curve.par_swap_rate(tenor, freq), 6),
            "tenor": tenor,
            "direction": direction
        }

    def price_portfolio(self, portfolio_df):
        results = []
        for _, row in portfolio_df.iterrows():
            result = self.price_swap(
                notional=row["notional"],
                fixed_rate=row["fixed_rate"],
                tenor=row["tenor_years"],
                frequency=row["pay_frequency"],
                floating_spread=row["floating_spread"],
                day_count=row["day_count"],
                direction=row["direction"]
            )
            result["swap_id"] = row["swap_id"]
            result["counterparty_a"] = row["counterparty_a"]
            result["counterparty_b"] = row["counterparty_b"]
            results.append(result)
        return pd.DataFrame(results)

    def par_rate(self, tenor, frequency="semi_annual"):
        freq = self.FREQ_MAP[frequency]
        return self.curve.par_swap_rate(tenor, freq)

    def par_rate_curve(self, tenors=None, frequency="semi_annual"):
        if tenors is None:
            tenors = [0.5, 1, 2, 3, 5, 7, 10]
        freq = self.FREQ_MAP[frequency]
        rates = [self.curve.par_swap_rate(t, freq) for t in tenors]
        return pd.DataFrame({"tenor": tenors, "par_swap_rate": rates})

    def breakeven_rate(self, notional, tenor, frequency="semi_annual",
                       floating_spread=0.0, direction="pay_fixed"):
        freq = self.FREQ_MAP[frequency]
        dt = 1.0 / freq
        n_periods = int(tenor * freq)
        payment_times = [(i + 1) * dt for i in range(n_periods)]

        floating_leg_pv = 0
        annuity = 0

        for i, t in enumerate(payment_times):
            df = self.curve.discount_factor(t)
            annuity += dt * df
            t_prev = 0 if i == 0 else payment_times[i - 1]
            fwd = self.curve.forward_rate(t_prev, t)
            floating_leg_pv += (fwd + floating_spread) * dt * df

        return round(floating_leg_pv / annuity, 6)


if __name__ == "__main__":
    curve = YieldCurve.from_market_data()
    pricer = SwapPricer(curve)

    result = pricer.price_swap(
        notional=5000000,
        fixed_rate=0.0875,
        tenor=5,
        frequency="semi_annual",
        floating_spread=0.005,
        direction="pay_fixed"
    )
    print("Swap Pricing Result:")
    for k, v in result.items():
        print(f"  {k}: {v}")

    print("\nPar Swap Rate Curve:")
    print(pricer.par_rate_curve().to_string(index=False))
