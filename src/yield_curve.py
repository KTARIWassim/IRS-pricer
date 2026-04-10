import numpy as np
import pandas as pd
from scipy.interpolate import interp1d
from pathlib import Path


class YieldCurve:

    def __init__(self, tenors=None, zero_rates=None):
        self.tenors = np.array(tenors) if tenors is not None else None
        self.zero_rates = np.array(zero_rates) if zero_rates is not None else None
        self._interpolator = None
        if self.tenors is not None and self.zero_rates is not None:
            self._build_interpolator()

    def _build_interpolator(self):
        self._interpolator = interp1d(
            self.tenors, self.zero_rates,
            kind="linear", fill_value="extrapolate"
        )

    @classmethod
    def from_market_data(cls, filepath="data/market_rates.csv"):
        df = pd.read_csv(filepath)
        tenors = []
        zero_rates = []

        deposits = df[df["type"] == "deposit"].sort_values("tenor_years")
        for _, row in deposits.iterrows():
            tenors.append(row["tenor_years"])
            zero_rates.append(row["rate"])

        fras = df[df["type"] == "fra"].sort_values("tenor_years")
        for _, row in fras.iterrows():
            tenors.append(row["tenor_years"])
            zero_rates.append(row["rate"])

        swaps = df[df["type"] == "swap"].sort_values("tenor_years")
        for _, row in swaps.iterrows():
            tenors.append(row["tenor_years"])
            swap_rate = row["rate"]
            t = row["tenor_years"]
            pv_coupons = 0
            for i, prev_t in enumerate(tenors[:-1]):
                if prev_t <= t:
                    df_prev = np.exp(-zero_rates[i] * prev_t)
                    pv_coupons += swap_rate * df_prev
            implied_zero = -np.log((1 - pv_coupons) / (1 + swap_rate)) / t
            implied_zero = max(implied_zero, swap_rate * 0.95)
            zero_rates.append(implied_zero)

        return cls(tenors, zero_rates)

    def zero_rate(self, t):
        if self._interpolator is None:
            raise ValueError("Curve not initialized")
        return float(self._interpolator(t))

    def discount_factor(self, t):
        return np.exp(-self.zero_rate(t) * t)

    def forward_rate(self, t1, t2):
        df1 = self.discount_factor(t1)
        df2 = self.discount_factor(t2)
        return (np.log(df1 / df2)) / (t2 - t1)

    def par_swap_rate(self, tenor, frequency=2):
        dt = 1.0 / frequency
        n_periods = int(tenor * frequency)
        payment_times = [(i + 1) * dt for i in range(n_periods)]
        annuity = sum(self.discount_factor(t) * dt for t in payment_times)
        df_start = 1.0
        df_end = self.discount_factor(tenor)
        return (df_start - df_end) / annuity

    def get_curve_data(self, max_tenor=None, n_points=100):
        if max_tenor is None:
            max_tenor = self.tenors[-1]
        t_grid = np.linspace(0.01, max_tenor, n_points)
        zeros = [self.zero_rate(t) for t in t_grid]
        dfs = [self.discount_factor(t) for t in t_grid]
        fwds = [self.forward_rate(max(t - 0.01, 0.001), t) for t in t_grid]
        return pd.DataFrame({
            "tenor": t_grid,
            "zero_rate": zeros,
            "discount_factor": dfs,
            "instantaneous_forward": fwds
        })

    def shift(self, basis_points):
        shifted_rates = self.zero_rates + basis_points / 10000
        return YieldCurve(self.tenors.copy(), shifted_rates)

    def key_rate_shift(self, target_tenor, basis_points, width=1.0):
        shifted_rates = self.zero_rates.copy()
        for i, t in enumerate(self.tenors):
            distance = abs(t - target_tenor)
            if distance <= width:
                weight = 1 - distance / width
                shifted_rates[i] += (basis_points / 10000) * weight
        return YieldCurve(self.tenors.copy(), shifted_rates)


if __name__ == "__main__":
    curve = YieldCurve.from_market_data()
    print("Yield Curve Summary:")
    print(f"{'Tenor':>8} {'Zero Rate':>10} {'DF':>10} {'Par Swap':>10}")
    for t in [0.25, 0.5, 1, 2, 3, 5, 7, 10]:
        zr = curve.zero_rate(t)
        df = curve.discount_factor(t)
        ps = curve.par_swap_rate(t)
        print(f"{t:>8.2f} {zr:>10.4%} {df:>10.6f} {ps:>10.4%}")
