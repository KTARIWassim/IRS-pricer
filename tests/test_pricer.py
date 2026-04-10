import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
import pandas as pd
from src.yield_curve import YieldCurve
from src.swap_pricer import SwapPricer
from src.risk_analytics import RiskAnalytics
from src.cash_flows import CashFlowEngine
from src.scenario_engine import ScenarioEngine


def test_yield_curve():
    curve = YieldCurve.from_market_data()
    assert curve.tenors is not None
    assert len(curve.tenors) > 0
    zr = curve.zero_rate(1.0)
    assert 0 < zr < 0.20
    df = curve.discount_factor(1.0)
    assert 0 < df < 1
    fwd = curve.forward_rate(1.0, 2.0)
    assert fwd > 0
    par = curve.par_swap_rate(5.0)
    assert 0 < par < 0.20
    curve_data = curve.get_curve_data()
    assert len(curve_data) == 100
    shifted = curve.shift(100)
    assert shifted.zero_rate(1.0) > curve.zero_rate(1.0)
    print("[PASS] YieldCurve")


def test_swap_pricer():
    curve = YieldCurve.from_market_data()
    pricer = SwapPricer(curve)
    result = pricer.price_swap(5000000, 0.0875, 5, "semi_annual", 0.005, direction="pay_fixed")
    assert "npv" in result
    assert "fixed_leg_pv" in result
    assert "floating_leg_pv" in result
    assert result["fixed_leg_pv"] > 0
    assert result["floating_leg_pv"] > 0
    par = pricer.par_rate(5)
    assert 0 < par < 0.20
    par_curve = pricer.par_rate_curve()
    assert len(par_curve) > 0
    be = pricer.breakeven_rate(5000000, 5)
    assert 0 < be < 0.20
    print("[PASS] SwapPricer")


def test_risk_analytics():
    curve = YieldCurve.from_market_data()
    analytics = RiskAnalytics(curve)
    dv01 = analytics.dv01(5000000, 0.0875, 5)
    assert "dv01" in dv01
    assert dv01["dv01"] != 0
    pv01 = analytics.pv01(5000000, 0.0875, 5)
    assert pv01 > 0
    krd = analytics.key_rate_durations(5000000, 0.0875, 5)
    assert len(krd) > 0
    assert "key_tenor" in krd.columns
    print("[PASS] RiskAnalytics")


def test_cash_flows():
    curve = YieldCurve.from_market_data()
    cf = CashFlowEngine(curve)
    schedule = cf.generate_schedule(5000000, 0.0875, 5, "semi_annual", 0.005)
    assert len(schedule) == 10
    assert "fixed_cf" in schedule.columns
    assert "floating_cf" in schedule.columns
    assert schedule["fixed_cf"].sum() > 0
    summary = cf.summary(schedule)
    assert "total_fixed_cf" in summary
    amort = cf.amortizing_schedule(5000000, 0.0875, 5)
    assert len(amort) == 10
    assert amort["outstanding_notional"].iloc[-1] < amort["outstanding_notional"].iloc[0]
    cumul = cf.cumulative_cashflows(schedule)
    assert "cumulative_net" in cumul.columns
    print("[PASS] CashFlowEngine")


def test_scenario_engine():
    curve = YieldCurve.from_market_data()
    engine = ScenarioEngine(curve)
    result = engine.scenario_pnl("parallel_up_100", 5000000, 0.0875, 5)
    assert "pnl" in result
    assert result["pnl"] != 0
    all_results = engine.run_all_scenarios(5000000, 0.0875, 5)
    assert len(all_results) == len(ScenarioEngine.PRESETS)
    portfolio = pd.read_csv("data/swap_portfolio.csv")
    port_result = engine.portfolio_scenario(portfolio, "parallel_up_100")
    assert port_result["swap_id"].iloc[-1] == "TOTAL"
    custom_curve = engine.custom_scenario({2.0: 50, 5.0: 100})
    assert custom_curve is not None
    print("[PASS] ScenarioEngine")


if __name__ == "__main__":
    test_yield_curve()
    test_swap_pricer()
    test_risk_analytics()
    test_cash_flows()
    test_scenario_engine()
    print("\n[ALL TESTS PASSED]")
