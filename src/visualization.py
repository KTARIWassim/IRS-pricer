import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from pathlib import Path


class IRSVisualizer:

    COLORS = {
        "primary": "#0a1628",
        "accent": "#00d4aa",
        "secondary": "#1e3a5f",
        "warn": "#ff6b6b",
        "gold": "#ffd93d",
        "bg": "#0a1220",
        "text": "#d4e0ed",
        "grid": "#1a2d44"
    }

    def __init__(self, output_dir="outputs"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self._setup_style()

    def _setup_style(self):
        plt.rcParams.update({
            "figure.facecolor": self.COLORS["bg"],
            "axes.facecolor": self.COLORS["bg"],
            "axes.edgecolor": self.COLORS["grid"],
            "axes.labelcolor": self.COLORS["text"],
            "text.color": self.COLORS["text"],
            "xtick.color": self.COLORS["text"],
            "ytick.color": self.COLORS["text"],
            "grid.color": self.COLORS["grid"],
            "grid.alpha": 0.3,
            "font.family": "monospace",
            "font.size": 10
        })

    def plot_yield_curve(self, curve_data, title="TND Yield Curve", save=True):
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        ax1.plot(curve_data["tenor"], curve_data["zero_rate"] * 100,
                 color=self.COLORS["accent"], linewidth=2, label="Zero Rate")
        ax1.plot(curve_data["tenor"], curve_data["instantaneous_forward"] * 100,
                 color=self.COLORS["gold"], linewidth=1.5, linestyle="--", label="Forward Rate")
        ax1.set_title("Rate Curves", fontsize=12, fontweight="bold")
        ax1.set_xlabel("Tenor (Years)")
        ax1.set_ylabel("Rate (%)")
        ax1.legend(framealpha=0.8)
        ax1.grid(alpha=0.2)
        ax2.plot(curve_data["tenor"], curve_data["discount_factor"],
                 color=self.COLORS["accent"], linewidth=2)
        ax2.fill_between(curve_data["tenor"], 0, curve_data["discount_factor"],
                        alpha=0.1, color=self.COLORS["accent"])
        ax2.set_title("Discount Factors", fontsize=12, fontweight="bold")
        ax2.set_xlabel("Tenor (Years)")
        ax2.set_ylabel("DF")
        ax2.grid(alpha=0.2)
        fig.suptitle(title, fontsize=14, fontweight="bold", y=1.02)
        plt.tight_layout()
        if save:
            fig.savefig(self.output_dir / "yield_curve.png", dpi=150, bbox_inches="tight")
        return fig

    def plot_cashflows(self, schedule, title="Swap Cash Flows", save=True):
        fig, ax = plt.subplots(figsize=(12, 6))
        x = range(len(schedule))
        width = 0.35
        ax.bar([i - width/2 for i in x], schedule["fixed_cf"] / 1000,
               width, color=self.COLORS["warn"], alpha=0.8, label="Fixed Leg")
        ax.bar([i + width/2 for i in x], schedule["floating_cf"] / 1000,
               width, color=self.COLORS["accent"], alpha=0.8, label="Floating Leg")
        ax.plot(x, schedule["net_cf"].cumsum() / 1000,
                color=self.COLORS["gold"], linewidth=2, marker="o", markersize=4,
                label="Cumulative Net")
        ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
        ax.set_xlabel("Period")
        ax.set_ylabel("Cash Flow (K TND)")
        ax.set_xticks(x)
        ax.set_xticklabels(schedule["period"])
        ax.legend(framealpha=0.8)
        ax.grid(axis="y", alpha=0.2)
        ax.axhline(0, color=self.COLORS["text"], linewidth=0.5)
        plt.tight_layout()
        if save:
            fig.savefig(self.output_dir / "cashflows.png", dpi=150, bbox_inches="tight")
        return fig

    def plot_scenario_pnl(self, scenario_df, title="Scenario P&L Impact", save=True):
        fig, ax = plt.subplots(figsize=(10, 6))
        scenarios = scenario_df["scenario"]
        pnls = scenario_df["pnl"]
        colors = [self.COLORS["accent"] if p >= 0 else self.COLORS["warn"] for p in pnls]
        bars = ax.barh(scenarios, pnls / 1000, color=colors, edgecolor="white", linewidth=0.5)
        for bar, val in zip(bars, pnls):
            offset = max(abs(pnls).max() / 1000 * 0.03, 0.5)
            x_pos = bar.get_width() + (offset if val >= 0 else -offset)
            ax.text(x_pos, bar.get_y() + bar.get_height()/2,
                    f"{val:,.0f}", va="center", fontsize=9, fontweight="bold",
                    ha="left" if val >= 0 else "right")
        ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
        ax.set_xlabel("P&L (K TND)")
        ax.axvline(0, color=self.COLORS["text"], linewidth=0.5)
        ax.grid(axis="x", alpha=0.2)
        plt.tight_layout()
        if save:
            fig.savefig(self.output_dir / "scenario_pnl.png", dpi=150, bbox_inches="tight")
        return fig

    def plot_key_rate_durations(self, krd_df, title="Key Rate Durations", save=True):
        fig, ax = plt.subplots(figsize=(10, 5))
        colors = [self.COLORS["accent"] if v >= 0 else self.COLORS["warn"] for v in krd_df["krd"]]
        ax.bar(krd_df["key_tenor"].astype(str) + "Y", krd_df["krd"],
               color=colors, edgecolor="white", linewidth=0.5)
        ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
        ax.set_xlabel("Tenor")
        ax.set_ylabel("KRD (TND/bp)")
        ax.axhline(0, color=self.COLORS["text"], linewidth=0.5)
        ax.grid(axis="y", alpha=0.2)
        plt.tight_layout()
        if save:
            fig.savefig(self.output_dir / "key_rate_durations.png", dpi=150, bbox_inches="tight")
        return fig

    def plot_par_rate_curve(self, par_df, title="Par Swap Rate Curve", save=True):
        fig, ax = plt.subplots(figsize=(10, 5))
        ax.plot(par_df["tenor"], par_df["par_swap_rate"] * 100,
                color=self.COLORS["accent"], linewidth=2, marker="s", markersize=6)
        ax.fill_between(par_df["tenor"], 0, par_df["par_swap_rate"] * 100,
                        alpha=0.1, color=self.COLORS["accent"])
        ax.set_title(title, fontsize=14, fontweight="bold", pad=15)
        ax.set_xlabel("Tenor (Years)")
        ax.set_ylabel("Par Rate (%)")
        ax.grid(alpha=0.2)
        plt.tight_layout()
        if save:
            fig.savefig(self.output_dir / "par_rate_curve.png", dpi=150, bbox_inches="tight")
        return fig
