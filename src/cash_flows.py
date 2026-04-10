import numpy as np
import pandas as pd
from .yield_curve import YieldCurve


class CashFlowEngine:

    FREQ_MAP = {
        "quarterly": 4,
        "semi_annual": 2,
        "annual": 1
    }

    def __init__(self, curve):
        self.curve = curve

    def generate_schedule(self, notional, fixed_rate, tenor, frequency="semi_annual",
                          floating_spread=0.0, direction="pay_fixed", start_date=None):
        freq = self.FREQ_MAP[frequency]
        dt = 1.0 / freq
        n_periods = int(tenor * freq)

        if start_date:
            start = pd.Timestamp(start_date)
        else:
            start = pd.Timestamp("2024-01-01")

        rows = []
        for i in range(n_periods):
            t_start = i * dt
            t_end = (i + 1) * dt
            payment_date = start + pd.DateOffset(months=int(12 * t_end))

            fwd = self.curve.forward_rate(t_start, t_end)
            floating_rate = fwd + floating_spread

            fixed_cf = notional * fixed_rate * dt
            floating_cf = notional * floating_rate * dt

            if direction == "pay_fixed":
                net_cf = floating_cf - fixed_cf
            else:
                net_cf = fixed_cf - floating_cf

            df = self.curve.discount_factor(t_end)

            rows.append({
                "period": i + 1,
                "payment_date": payment_date.strftime("%Y-%m-%d"),
                "year_frac": round(t_end, 4),
                "forward_rate": round(fwd, 6),
                "floating_rate": round(floating_rate, 6),
                "fixed_rate": fixed_rate,
                "fixed_cf": round(fixed_cf, 2),
                "floating_cf": round(floating_cf, 2),
                "net_cf": round(net_cf, 2),
                "discount_factor": round(df, 6),
                "pv_net_cf": round(net_cf * df, 2)
            })

        schedule = pd.DataFrame(rows)
        return schedule

    def amortizing_schedule(self, initial_notional, fixed_rate, tenor,
                            frequency="semi_annual", floating_spread=0.0,
                            amortization_type="linear", direction="pay_fixed"):
        freq = self.FREQ_MAP[frequency]
        dt = 1.0 / freq
        n_periods = int(tenor * freq)
        amort_per_period = initial_notional / n_periods

        rows = []
        outstanding = initial_notional

        for i in range(n_periods):
            t_start = i * dt
            t_end = (i + 1) * dt

            if amortization_type == "linear":
                principal_payment = amort_per_period
            else:
                principal_payment = 0 if i < n_periods - 1 else outstanding

            fwd = self.curve.forward_rate(t_start, t_end)
            floating_rate = fwd + floating_spread

            fixed_cf = outstanding * fixed_rate * dt
            floating_cf = outstanding * floating_rate * dt

            if direction == "pay_fixed":
                net_interest = floating_cf - fixed_cf
            else:
                net_interest = fixed_cf - floating_cf

            df = self.curve.discount_factor(t_end)

            rows.append({
                "period": i + 1,
                "year_frac": round(t_end, 4),
                "outstanding_notional": round(outstanding, 2),
                "principal_payment": round(principal_payment, 2),
                "fixed_cf": round(fixed_cf, 2),
                "floating_cf": round(floating_cf, 2),
                "net_interest": round(net_interest, 2),
                "total_cf": round(net_interest + principal_payment, 2),
                "discount_factor": round(df, 6),
                "pv_total": round((net_interest + principal_payment) * df, 2)
            })

            outstanding -= principal_payment

        return pd.DataFrame(rows)

    def cumulative_cashflows(self, schedule):
        result = schedule.copy()
        result["cumulative_fixed"] = result["fixed_cf"].cumsum()
        result["cumulative_floating"] = result["floating_cf"].cumsum()
        result["cumulative_net"] = result["net_cf"].cumsum()
        result["cumulative_pv"] = result["pv_net_cf"].cumsum()
        return result

    def summary(self, schedule):
        return {
            "total_fixed_cf": round(schedule["fixed_cf"].sum(), 2),
            "total_floating_cf": round(schedule["floating_cf"].sum(), 2),
            "total_net_cf": round(schedule["net_cf"].sum(), 2),
            "total_pv_net": round(schedule["pv_net_cf"].sum(), 2),
            "avg_forward_rate": round(schedule["forward_rate"].mean(), 6),
            "num_periods": len(schedule)
        }


if __name__ == "__main__":
    curve = YieldCurve.from_market_data()
    cf_engine = CashFlowEngine(curve)

    print("Cash Flow Schedule — 5Y Swap, 5M TND, 8.75% Fixed:")
    schedule = cf_engine.generate_schedule(5000000, 0.0875, 5, "semi_annual", 0.005)
    print(schedule[["period", "payment_date", "fixed_cf", "floating_cf", "net_cf", "pv_net_cf"]].to_string(index=False))
    print("\nSummary:")
    for k, v in cf_engine.summary(schedule).items():
        print(f"  {k}: {v}")
