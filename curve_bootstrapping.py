"""
Yield Curve Bootstrapping with Piecewise Constant Instantaneous Forward Rates
==============================================================================

This module demonstrates how to bootstrap a yield curve from bond prices
using the piecewise constant instantaneous forward rate assumption.

The piecewise constant forward rate means:
- f(t) = f_i for t_{i-1} <= t < t_i
- The discount factor: D(T) = exp(-∫_0^T f(s) ds)

For piecewise constant forward rates:
- D(T_1) = exp(-f_1 * T_1)
- D(T_2) = D(T_1) * exp(-f_2 * (T_2 - T_1))
- D(T_i) = D(T_{i-1}) * exp(-f_i * (T_i - T_{i-1}))
"""

import numpy as np
from scipy.optimize import brentq
from datetime import datetime
from dataclasses import dataclass

# FinancePy imports
from financepy.utils.date import Date
from financepy.utils.frequency import FrequencyTypes
from financepy.utils.day_count import DayCountTypes
from financepy.products.bonds.bond import Bond


# =============================================================================
# Helper Functions
# =============================================================================

def format_date(dt: Date) -> str:
    """Format a FinancePy Date object to YYYY-MM-DD string format."""
    return f"{dt.y:04d}-{dt.m:02d}-{dt.d:02d}"


def year_fraction(start_date: Date, end_date: Date, dc_type: DayCountTypes = DayCountTypes.ACT_365F) -> float:
    """
    Calculate year fraction between two dates.
    
    Args:
        start_date: Start date
        end_date: End date
        dc_type: Day count convention
        
    Returns:
        Year fraction as float
    """
    # Simple ACT/365 calculation for bootstrapping
    days = (datetime(end_date.y, end_date.m, end_date.d) - 
            datetime(start_date.y, start_date.m, start_date.d)).days
    return days / 365.0


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class BondData:
    """Data class to hold bond information for bootstrapping."""
    issue_date: Date
    maturity_date: Date
    coupon_rate: float  # Annual coupon rate (e.g., 0.03 for 3%)
    market_price: float  # Clean price
    freq_type: FrequencyTypes = FrequencyTypes.ANNUAL
    dc_type: DayCountTypes = DayCountTypes.ACT_ACT_ICMA
    face_value: float = 100.0


# =============================================================================
# Piecewise Constant Forward Rate Curve
# =============================================================================

class PiecewiseConstantForwardCurve:
    """
    Yield curve using piecewise constant instantaneous forward rates.
    
    The instantaneous forward rate f(t) is constant between knot points:
    f(t) = f_i for T_{i-1} <= t < T_i
    
    The discount factor is calculated as:
    D(T) = exp(-∫_0^T f(s) ds)
    
    For piecewise constant rates:
    D(T_i) = D(T_{i-1}) * exp(-f_i * (T_i - T_{i-1}))
    """
    
    def __init__(self, valuation_date: Date):
        """
        Initialize the curve.
        
        Args:
            valuation_date: The date from which the curve is calculated
        """
        self.valuation_date = valuation_date
        self.maturities: list[float] = [0.0]  # Time points in years
        self.forward_rates: list[float] = []  # Forward rates between time points
        self.discount_factors: list[float] = [1.0]  # D(0) = 1
        
    def add_point(self, maturity_years: float, forward_rate: float):
        """
        Add a new point to the curve.
        
        Args:
            maturity_years: Time to maturity in years
            forward_rate: Instantaneous forward rate from previous point to this point
        """
        if maturity_years <= self.maturities[-1]:
            raise ValueError("New maturity must be greater than existing maturities")
        
        # Calculate discount factor
        prev_df = self.discount_factors[-1]
        prev_t = self.maturities[-1]
        dt = maturity_years - prev_t
        new_df = prev_df * np.exp(-forward_rate * dt)
        
        self.maturities.append(maturity_years)
        self.forward_rates.append(forward_rate)
        self.discount_factors.append(new_df)
    
    def discount_factor(self, t: float) -> float:
        """
        Get the discount factor for time t.
        
        Args:
            t: Time in years from valuation date
            
        Returns:
            Discount factor D(t)
        """
        if t <= 0:
            return 1.0
        
        if t >= self.maturities[-1]:
            # Flat extrapolation using last forward rate
            last_df = self.discount_factors[-1]
            last_t = self.maturities[-1]
            last_fwd = self.forward_rates[-1] if self.forward_rates else 0.0
            return last_df * np.exp(-last_fwd * (t - last_t))
        
        # Find the interval
        for i in range(1, len(self.maturities)):
            if t <= self.maturities[i]:
                prev_df = self.discount_factors[i-1]
                prev_t = self.maturities[i-1]
                fwd = self.forward_rates[i-1]
                return prev_df * np.exp(-fwd * (t - prev_t))
        
        return self.discount_factors[-1]
    
    def zero_rate(self, t: float) -> float:
        """
        Get the continuously compounded zero rate for time t.
        
        R(t) = -ln(D(t)) / t
        
        Args:
            t: Time in years from valuation date
            
        Returns:
            Zero rate (continuously compounded)
        """
        if t <= 0:
            if self.forward_rates:
                return self.forward_rates[0]
            return 0.0
        
        df = self.discount_factor(t)
        return -np.log(df) / t
    
    def forward_rate_at(self, t: float) -> float:
        """
        Get the instantaneous forward rate at time t (continuously compounded).
        
        Under piecewise constant assumption:
        f(t) = f_i for T_{i-1} <= t < T_i
        
        Args:
            t: Time in years from valuation date
            
        Returns:
            Instantaneous forward rate (continuously compounded)
        """
        if t <= 0:
            if self.forward_rates:
                return self.forward_rates[0]
            return 0.0
        
        if t >= self.maturities[-1]:
            # Flat extrapolation
            return self.forward_rates[-1] if self.forward_rates else 0.0
        
        # Find the interval
        for i in range(1, len(self.maturities)):
            if t <= self.maturities[i]:
                return self.forward_rates[i-1]
        
        return self.forward_rates[-1]
    
    def term_forward_rate(self, t1: float, t2: float) -> float:
        """
        Get the term forward rate between t1 and t2 (continuously compounded).
        
        This is the rate at which you can lock in borrowing/lending 
        from time t1 to t2 today.
        
        Formula: f(t1, t2) = [ln(D(t1)) - ln(D(t2))] / (t2 - t1)
                           = -ln(D(t2)/D(t1)) / (t2 - t1)
        
        Note: Under piecewise constant instantaneous forward rate assumption,
        this equals the weighted average of instantaneous forward rates
        between t1 and t2.
        
        Args:
            t1: Start time in years
            t2: End time in years (must be > t1)
            
        Returns:
            Term forward rate (continuously compounded)
        """
        if t2 <= t1:
            raise ValueError("t2 must be greater than t1")
        
        if t1 <= 0:
            # From time 0 to t2, this is just the zero rate
            return self.zero_rate(t2)
        
        df1 = self.discount_factor(t1)
        df2 = self.discount_factor(t2)
        
        return -np.log(df2 / df1) / (t2 - t1)
    
    def print_curve(self):
        """Print the curve details."""
        print("\n" + "=" * 70)
        print("Piecewise Constant Forward Rate Curve")
        print("(All rates are continuously compounded)")
        print("=" * 70)
        print(f"Valuation Date: {format_date(self.valuation_date)}")
        print(f"\n{'Maturity (yrs)':<15} | {'Inst. Fwd Rate':>14} | {'Zero Rate':>12} | {'Discount Factor':>15}")
        print("-" * 70)
        
        for i, t in enumerate(self.maturities):
            if i == 0:
                fwd_str = "-"
            else:
                fwd_str = f"{self.forward_rates[i-1] * 100:.4f}%"
            
            zero_rate = self.zero_rate(t) if t > 0 else 0.0
            df = self.discount_factors[i]
            
            print(f"{t:<15.2f} | {fwd_str:>14} | {zero_rate * 100:>11.4f}% | {df:>15.6f}")
        
        print("-" * 70)


# =============================================================================
# Bootstrapping Engine
# =============================================================================

class CurveBootstrapper:
    """
    Bootstrap a yield curve from bond prices using piecewise constant forward rates.
    """
    
    def __init__(self, valuation_date: Date):
        """
        Initialize the bootstrapper.
        
        Args:
            valuation_date: Settlement/valuation date
        """
        self.valuation_date = valuation_date
        self.bonds: list[BondData] = []
        self.curve: PiecewiseConstantForwardCurve = None
    
    def add_bond(self, bond_data: BondData):
        """
        Add a bond to be used for bootstrapping.
        
        Args:
            bond_data: BondData object containing bond information
        """
        self.bonds.append(bond_data)
    
    def _get_cash_flows(self, bond_data: BondData) -> list[tuple[float, float]]:
        """
        Get the cash flows of a bond as (time_in_years, amount) tuples.
        
        Args:
            bond_data: Bond data
            
        Returns:
            List of (time, cash_flow) tuples
        """
        # Create FinancePy bond
        bond = Bond(
            bond_data.issue_date,
            bond_data.maturity_date,
            bond_data.coupon_rate,
            bond_data.freq_type,
            bond_data.dc_type
        )
        
        # Get coupon payment frequency
        if bond_data.freq_type == FrequencyTypes.ANNUAL:
            periods_per_year = 1
        elif bond_data.freq_type == FrequencyTypes.SEMI_ANNUAL:
            periods_per_year = 2
        elif bond_data.freq_type == FrequencyTypes.QUARTERLY:
            periods_per_year = 4
        elif bond_data.freq_type == FrequencyTypes.MONTHLY:
            periods_per_year = 12
        else:
            periods_per_year = 1
        
        coupon_payment = bond_data.coupon_rate * bond_data.face_value / periods_per_year
        
        # Calculate cash flow dates
        cash_flows = []
        maturity_years = year_fraction(self.valuation_date, bond_data.maturity_date)
        
        # Generate coupon payment times
        period_length = 1.0 / periods_per_year
        t = period_length
        
        # Adjust for accrued interest - find first coupon after valuation date
        issue_years = year_fraction(bond_data.issue_date, self.valuation_date)
        
        # Start from the first coupon after issue
        first_coupon_t = period_length - (issue_years % period_length)
        if first_coupon_t <= 0:
            first_coupon_t += period_length
        
        t = first_coupon_t
        while t < maturity_years - 0.001:  # Small tolerance
            cash_flows.append((t, coupon_payment))
            t += period_length
        
        # Add final coupon + principal at maturity
        cash_flows.append((maturity_years, coupon_payment + bond_data.face_value))
        
        return cash_flows
    
    def _price_bond_with_curve(self, bond_data: BondData, curve: PiecewiseConstantForwardCurve) -> float:
        """
        Calculate bond price using the current curve.
        
        Args:
            bond_data: Bond data
            curve: Current yield curve
            
        Returns:
            Calculated bond price
        """
        cash_flows = self._get_cash_flows(bond_data)
        price = 0.0
        
        for t, cf in cash_flows:
            df = curve.discount_factor(t)
            price += cf * df
        
        return price
    
    def _price_bond_with_new_forward(self, bond_data: BondData, 
                                      base_curve: PiecewiseConstantForwardCurve,
                                      new_forward: float,
                                      new_maturity: float) -> float:
        """
        Calculate bond price with a new forward rate added.
        
        Args:
            bond_data: Bond data
            base_curve: Existing curve
            new_forward: New forward rate to try
            new_maturity: Maturity for the new forward rate
            
        Returns:
            Calculated bond price
        """
        cash_flows = self._get_cash_flows(bond_data)
        price = 0.0
        
        prev_t = base_curve.maturities[-1]
        prev_df = base_curve.discount_factors[-1]
        
        for t, cf in cash_flows:
            if t <= prev_t:
                # Use existing curve
                df = base_curve.discount_factor(t)
            else:
                # Use new forward rate
                df = prev_df * np.exp(-new_forward * (t - prev_t))
            
            price += cf * df
        
        return price
    
    def bootstrap(self) -> PiecewiseConstantForwardCurve:
        """
        Bootstrap the yield curve from the added bonds.
        
        Returns:
            Bootstrapped PiecewiseConstantForwardCurve
        """
        if not self.bonds:
            raise ValueError("No bonds added for bootstrapping")
        
        # Sort bonds by maturity
        self.bonds.sort(key=lambda b: year_fraction(self.valuation_date, b.maturity_date))
        
        # Initialize curve
        self.curve = PiecewiseConstantForwardCurve(self.valuation_date)
        
        print("\n" + "=" * 70)
        print("Bootstrapping Process")
        print("=" * 70)
        
        for i, bond_data in enumerate(self.bonds):
            maturity = year_fraction(self.valuation_date, bond_data.maturity_date)
            target_price = bond_data.market_price
            
            print(f"\n[Bond {i+1}] Maturity: {maturity:.2f} years")
            print(f"  Coupon Rate: {bond_data.coupon_rate * 100:.2f}%")
            print(f"  Market Price: ${target_price:.4f}")
            
            # Get cash flows
            cash_flows = self._get_cash_flows(bond_data)
            print(f"  Cash Flows:")
            for t, cf in cash_flows:
                print(f"    T={t:.4f} years: ${cf:.4f}")
            
            if i == 0:
                # First bond - solve directly
                def objective(fwd):
                    # Price = sum of discounted cash flows
                    price = 0.0
                    for t, cf in cash_flows:
                        df = np.exp(-fwd * t)
                        price += cf * df
                    return price - target_price
                
                # Find forward rate
                try:
                    forward_rate = brentq(objective, -0.1, 0.5)
                except ValueError:
                    # If bracketing fails, try a wider range
                    forward_rate = brentq(objective, -0.5, 1.0)
                
                self.curve.add_point(maturity, forward_rate)
                
            else:
                # Subsequent bonds - use existing curve for earlier cash flows
                def objective(fwd):
                    price = self._price_bond_with_new_forward(
                        bond_data, self.curve, fwd, maturity
                    )
                    return price - target_price
                
                try:
                    forward_rate = brentq(objective, -0.1, 0.5)
                except ValueError:
                    forward_rate = brentq(objective, -0.5, 1.0)
                
                self.curve.add_point(maturity, forward_rate)
            
            print(f"  Bootstrapped Inst. Forward Rate (CC): {forward_rate * 100:.4f}%")
            print(f"  Implied Zero Rate (CC): {self.curve.zero_rate(maturity) * 100:.4f}%")
            print(f"  Discount Factor: {self.curve.discount_factor(maturity):.6f}")
            
            # Verify
            calc_price = self._price_bond_with_curve(bond_data, self.curve)
            print(f"  Verification - Calculated Price: ${calc_price:.4f}")
            print(f"  Price Error: ${abs(calc_price - target_price):.6f}")
        
        return self.curve


# =============================================================================
# Example Usage
# =============================================================================

def example_bootstrap_from_bonds():
    """
    Example: Bootstrap a curve from 1Y, 2Y, and 3Y bonds.
    """
    print("\n" + "=" * 70)
    print("Yield Curve Bootstrapping from Bond Prices")
    print("Piecewise Constant Instantaneous Forward Rate Assumption")
    print("=" * 70)
    
    # Valuation date
    valuation_date = Date(26, 12, 2024)
    print(f"\nValuation Date: {format_date(valuation_date)}")
    
    # Define bonds from the same issuer (e.g., Korean Treasury)
    # These bonds are trading at given market prices
    
    # 1-Year Bond: Low coupon, trading near par
    bond_1y = BondData(
        issue_date=Date(26, 12, 2024),
        maturity_date=Date(26, 12, 2025),
        coupon_rate=0.030,  # 3.0% annual coupon
        market_price=99.50,  # Trading at slight discount
        freq_type=FrequencyTypes.ANNUAL,
        dc_type=DayCountTypes.ACT_ACT_ICMA,
        face_value=100.0
    )
    
    # 2-Year Bond
    bond_2y = BondData(
        issue_date=Date(26, 12, 2024),
        maturity_date=Date(26, 12, 2026),
        coupon_rate=0.032,  # 3.2% annual coupon
        market_price=99.00,  # Trading at discount
        freq_type=FrequencyTypes.ANNUAL,
        dc_type=DayCountTypes.ACT_ACT_ICMA,
        face_value=100.0
    )
    
    # 3-Year Bond
    bond_3y = BondData(
        issue_date=Date(26, 12, 2024),
        maturity_date=Date(26, 12, 2027),
        coupon_rate=0.035,  # 3.5% annual coupon
        market_price=98.50,  # Trading at larger discount
        freq_type=FrequencyTypes.ANNUAL,
        dc_type=DayCountTypes.ACT_ACT_ICMA,
        face_value=100.0
    )
    
    print("\n" + "-" * 70)
    print("Input Bond Data (Same Issuer)")
    print("-" * 70)
    print(f"{'Maturity':<12} | {'Coupon':>8} | {'Market Price':>12} | {'Frequency':<15}")
    print("-" * 55)
    
    for name, bond in [("1-Year", bond_1y), ("2-Year", bond_2y), ("3-Year", bond_3y)]:
        print(f"{name:<12} | {bond.coupon_rate*100:>7.2f}% | ${bond.market_price:>10.2f} | Annual")
    
    # Create bootstrapper and add bonds
    bootstrapper = CurveBootstrapper(valuation_date)
    bootstrapper.add_bond(bond_1y)
    bootstrapper.add_bond(bond_2y)
    bootstrapper.add_bond(bond_3y)
    
    # Bootstrap the curve
    curve = bootstrapper.bootstrap()
    
    # Print the resulting curve
    curve.print_curve()
    
    # Additional analysis
    print("\n" + "=" * 70)
    print("Curve Analysis")
    print("=" * 70)
    
    # Print rates at various maturities (all continuously compounded)
    print("\n1. Rates at Various Maturities (Continuously Compounded):")
    print(f"{'Time (yrs)':<12} | {'Zero Rate':>12} | {'Inst. Fwd Rate':>14} | {'Discount Factor':>15}")
    print("-" * 65)
    
    for t in [0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0]:
        zero = curve.zero_rate(t)
        fwd = curve.forward_rate_at(t)
        df = curve.discount_factor(t)
        print(f"{t:<12.2f} | {zero*100:>11.4f}% | {fwd*100:>13.4f}% | {df:>15.6f}")
    
    # Forward rates between periods
    print("\n2. Forward Rates Between Periods (Piecewise Constant):")
    for i in range(len(curve.forward_rates)):
        start_t = curve.maturities[i]
        end_t = curve.maturities[i+1]
        fwd = curve.forward_rates[i]
        print(f"  f({start_t:.2f}, {end_t:.2f}) = {fwd*100:.4f}%")
    
    # Term forward rates (all continuously compounded)
    print("\n3. Term Forward Rates (Continuously Compounded):")
    print("   (Rate for borrowing/lending between two future dates)")
    print(f"\n  1Y spot rate R(0,1):           {curve.zero_rate(1.0)*100:.4f}%")
    print(f"  2Y spot rate R(0,2):           {curve.zero_rate(2.0)*100:.4f}%")
    print(f"  3Y spot rate R(0,3):           {curve.zero_rate(3.0)*100:.4f}%")
    
    print(f"\n  1Y term fwd rate f(1,2):       {curve.term_forward_rate(1.0, 2.0)*100:.4f}%")
    print(f"  1Y term fwd rate f(2,3):       {curve.term_forward_rate(2.0, 3.0)*100:.4f}%")
    
    print(f"\n  Instantaneous fwd at t=0.5:    {curve.forward_rate_at(0.5)*100:.4f}%")
    print(f"  Instantaneous fwd at t=1.5:    {curve.forward_rate_at(1.5)*100:.4f}%")
    print(f"  Instantaneous fwd at t=2.5:    {curve.forward_rate_at(2.5)*100:.4f}%")
    
    print("\n  Note: Under piecewise constant assumption,")
    print("        term forward rate f(T1,T2) = instantaneous fwd rate")
    print("        when T1 and T2 are both within the same segment.")
    
    return curve


def example_with_semi_annual_bonds():
    """
    Example: Bootstrap with semi-annual coupon bonds.
    """
    print("\n\n" + "=" * 70)
    print("Bootstrapping with Semi-Annual Coupon Bonds")
    print("=" * 70)
    
    valuation_date = Date(26, 12, 2024)
    
    # Semi-annual coupon bonds
    bond_1y = BondData(
        issue_date=Date(26, 12, 2024),
        maturity_date=Date(26, 12, 2025),
        coupon_rate=0.028,  # 2.8% annual coupon
        market_price=99.75,
        freq_type=FrequencyTypes.SEMI_ANNUAL,
        dc_type=DayCountTypes.ACT_ACT_ICMA,
        face_value=100.0
    )
    
    bond_2y = BondData(
        issue_date=Date(26, 12, 2024),
        maturity_date=Date(26, 12, 2026),
        coupon_rate=0.030,  # 3.0% annual coupon
        market_price=99.20,
        freq_type=FrequencyTypes.SEMI_ANNUAL,
        dc_type=DayCountTypes.ACT_ACT_ICMA,
        face_value=100.0
    )
    
    bond_3y = BondData(
        issue_date=Date(26, 12, 2024),
        maturity_date=Date(26, 12, 2027),
        coupon_rate=0.032,  # 3.2% annual coupon
        market_price=98.60,
        freq_type=FrequencyTypes.SEMI_ANNUAL,
        dc_type=DayCountTypes.ACT_ACT_ICMA,
        face_value=100.0
    )
    
    print(f"\nValuation Date: {format_date(valuation_date)}")
    print("\nInput Bonds (Semi-Annual Coupons):")
    print("-" * 55)
    
    for name, bond in [("1-Year", bond_1y), ("2-Year", bond_2y), ("3-Year", bond_3y)]:
        print(f"  {name}: Coupon={bond.coupon_rate*100:.2f}%, Price=${bond.market_price:.2f}")
    
    bootstrapper = CurveBootstrapper(valuation_date)
    bootstrapper.add_bond(bond_1y)
    bootstrapper.add_bond(bond_2y)
    bootstrapper.add_bond(bond_3y)
    
    curve = bootstrapper.bootstrap()
    curve.print_curve()
    
    return curve


def visualize_curve(curve: PiecewiseConstantForwardCurve):
    """
    Print an ASCII visualization of the curve.
    """
    print("\n" + "=" * 70)
    print("Forward Rate Curve Visualization (ASCII)")
    print("=" * 70)
    
    # Get forward rates
    max_t = curve.maturities[-1]
    times = np.linspace(0.01, max_t, 50)
    forwards = [curve.forward_rate_at(t) * 100 for t in times]
    zeros = [curve.zero_rate(t) * 100 for t in times]
    
    min_rate = min(min(forwards), min(zeros))
    max_rate = max(max(forwards), max(zeros))
    
    height = 15
    width = 50
    
    print(f"\n  Rate (%) ^")
    print(f"  {max_rate:6.2f}% |")
    
    for row in range(height, 0, -1):
        rate_level = min_rate + (max_rate - min_rate) * row / height
        line = "           |"
        for col in range(width):
            t = times[col]
            fwd = forwards[col]
            zero = zeros[col]
            
            fwd_row = int((fwd - min_rate) / (max_rate - min_rate) * height)
            zero_row = int((zero - min_rate) / (max_rate - min_rate) * height)
            
            if fwd_row == row:
                line += "F"
            elif zero_row == row:
                line += "Z"
            else:
                line += " "
        
        print(line)
    
    print(f"  {min_rate:6.2f}% |" + "-" * width + "> Time (years)")
    print(f"           0{' ' * (width//2-1)}~{max_t:.1f}")
    print(f"\n  F = Forward Rate, Z = Zero Rate")


# =============================================================================
# Main Execution
# =============================================================================

def main():
    """Run bootstrapping examples."""
    print("\n" + "=" * 70)
    print("Yield Curve Bootstrapping with Piecewise Constant Forward Rates")
    print("=" * 70)
    
    # Example 1: Annual coupon bonds
    curve1 = example_bootstrap_from_bonds()
    
    # Visualize the curve
    visualize_curve(curve1)
    
    # Example 2: Semi-annual coupon bonds
    curve2 = example_with_semi_annual_bonds()
    
    print("\n" + "=" * 70)
    print("Bootstrapping completed successfully!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()

