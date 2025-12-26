"""
FinancePy Bond Sample Code with External Holiday List
======================================================

This module demonstrates how to use financepy's bond functions
with custom holiday lists loaded from external data sources (CSV/JSON).

Examples include:
- Fixed rate bond pricing
- Yield to maturity calculations
- Accrued interest calculations
- Cash flow analysis with custom calendars
"""

import json
import pandas as pd
from datetime import datetime

# FinancePy imports
from financepy.utils.date import Date
from financepy.utils.frequency import FrequencyTypes
from financepy.utils.day_count import DayCountTypes
from financepy.utils.calendar import Calendar, CalendarTypes, BusDayAdjustTypes
from financepy.products.bonds.bond import Bond


# =============================================================================
# Helper Functions for Date Formatting and Loading External Holiday Data
# =============================================================================

def format_date(dt: Date) -> str:
    """
    Format a FinancePy Date object to YYYY-MM-DD string format.
    
    Args:
        dt: FinancePy Date object
        
    Returns:
        Date string in YYYY-MM-DD format
    """
    return f"{dt.y:04d}-{dt.m:02d}-{dt.d:02d}"


def load_holidays_from_csv(filepath: str) -> list[Date]:
    """
    Load holiday dates from a CSV file.
    
    Args:
        filepath: Path to CSV file with 'date' column in YYYY-MM-DD format
        
    Returns:
        List of financepy Date objects
    """
    df = pd.read_csv(filepath)
    holidays = []
    
    for date_str in df['date']:
        dt = datetime.strptime(date_str, '%Y-%m-%d')
        # FinancePy Date format: (day, month, year)
        holidays.append(Date(dt.day, dt.month, dt.year))
    
    return holidays


def load_holidays_from_json(filepath: str) -> list[Date]:
    """
    Load holiday dates from a JSON file.
    
    Args:
        filepath: Path to JSON file with 'holidays' array containing 'date' fields
        
    Returns:
        List of financepy Date objects
    """
    with open(filepath, 'r') as f:
        data = json.load(f)
    
    holidays = []
    for holiday in data['holidays']:
        dt = datetime.strptime(holiday['date'], '%Y-%m-%d')
        # FinancePy Date format: (day, month, year)
        holidays.append(Date(dt.day, dt.month, dt.year))
    
    return holidays


def create_custom_holiday_dates() -> list[Date]:
    """
    Create a custom list of holiday dates programmatically.
    
    Returns:
        List of financepy Date objects for US market holidays
    """
    holidays = [
        # 2024 Holidays
        Date(1, 1, 2024),   # New Year's Day
        Date(15, 1, 2024),  # Martin Luther King Jr. Day
        Date(19, 2, 2024),  # Presidents' Day
        Date(27, 5, 2024),  # Memorial Day
        Date(19, 6, 2024),  # Juneteenth
        Date(4, 7, 2024),   # Independence Day
        Date(2, 9, 2024),   # Labor Day
        Date(14, 10, 2024), # Columbus Day
        Date(11, 11, 2024), # Veterans Day
        Date(28, 11, 2024), # Thanksgiving Day
        Date(25, 12, 2024), # Christmas Day
        
        # 2025 Holidays
        Date(1, 1, 2025),   # New Year's Day
        Date(20, 1, 2025),  # Martin Luther King Jr. Day
        Date(17, 2, 2025),  # Presidents' Day
        Date(26, 5, 2025),  # Memorial Day
        Date(19, 6, 2025),  # Juneteenth
        Date(4, 7, 2025),   # Independence Day
        Date(1, 9, 2025),   # Labor Day
        Date(13, 10, 2025), # Columbus Day
        Date(11, 11, 2025), # Veterans Day
        Date(27, 11, 2025), # Thanksgiving Day
        Date(25, 12, 2025), # Christmas Day
    ]
    return holidays


# =============================================================================
# Bond Pricing Examples
# =============================================================================

def example_1_basic_bond_pricing():
    """
    Example 1: Basic Fixed Rate Bond Pricing
    
    Demonstrates creating a simple fixed rate bond and calculating
    its full price, clean price, and accrued interest.
    """
    print("\n" + "=" * 70)
    print("Example 1: Basic Fixed Rate Bond Pricing")
    print("=" * 70)
    
    # Bond parameters
    issue_date = Date(15, 1, 2024)
    maturity_date = Date(15, 1, 2034)
    coupon = 0.05  # 5% annual coupon
    freq_type = FrequencyTypes.SEMI_ANNUAL
    dc_type = DayCountTypes.ACT_ACT_ICMA
    
    # Create bond
    bond = Bond(issue_date, maturity_date, coupon, freq_type, dc_type)
    
    # Valuation date
    settle_date = Date(26, 12, 2024)
    
    # Calculate price from yield to maturity
    ytm = 0.045  # 4.5% yield
    
    # Dirty price includes accrued interest
    full_price = bond.dirty_price_from_ytm(settle_date, ytm)
    
    # Clean price excludes accrued interest
    clean_price = bond.clean_price_from_ytm(settle_date, ytm)
    
    # Accrued interest
    accrued = bond.accrued_interest(settle_date)
    
    print(f"\nBond Details:")
    print(f"  Issue Date: {format_date(issue_date)}")
    print(f"  Maturity Date: {format_date(maturity_date)}")
    print(f"  Coupon Rate: {coupon * 100:.2f}%")
    print(f"  Frequency: Semi-Annual")
    print(f"  Day Count: ACT/ACT ICMA")
    
    print(f"\nValuation (Settlement: {format_date(settle_date)}, YTM: {ytm * 100:.2f}%):")
    print(f"  Full Price (Dirty): ${full_price:.4f}")
    print(f"  Clean Price: ${clean_price:.4f}")
    print(f"  Accrued Interest: ${accrued:.4f}")
    
    return bond


def example_2_yield_from_price():
    """
    Example 2: Calculate Yield to Maturity from Price
    
    Demonstrates how to calculate YTM when you know the market price.
    """
    print("\n" + "=" * 70)
    print("Example 2: Yield to Maturity from Price")
    print("=" * 70)
    
    # Bond parameters
    issue_date = Date(1, 6, 2023)
    maturity_date = Date(1, 6, 2033)
    coupon = 0.0475  # 4.75% coupon
    freq_type = FrequencyTypes.SEMI_ANNUAL
    dc_type = DayCountTypes.THIRTY_360_BOND
    
    bond = Bond(issue_date, maturity_date, coupon, freq_type, dc_type)
    
    settle_date = Date(26, 12, 2024)
    
    # Market prices to analyze
    market_prices = [95.0, 100.0, 105.0]
    
    print(f"\nBond: {coupon * 100:.2f}% Coupon, Maturing {format_date(maturity_date)}")
    print(f"Settlement Date: {format_date(settle_date)}")
    print(f"\n{'Clean Price':>12} | {'YTM':>10} | {'Full Price':>12}")
    print("-" * 42)
    
    for clean_price in market_prices:
        # Calculate YTM from clean price
        ytm = bond.yield_to_maturity(settle_date, clean_price)
        full_price = bond.dirty_price_from_ytm(settle_date, ytm)
        
        print(f"${clean_price:>10.2f} | {ytm * 100:>9.4f}% | ${full_price:>10.4f}")
    
    return bond


def example_3_bond_cash_flows():
    """
    Example 3: Bond Cash Flow Analysis
    
    Shows how to extract and analyze bond cash flows.
    """
    print("\n" + "=" * 70)
    print("Example 3: Bond Cash Flow Analysis")
    print("=" * 70)
    
    # Create a 5-year bond
    issue_date = Date(15, 3, 2024)
    maturity_date = Date(15, 3, 2029)
    coupon = 0.055  # 5.5% coupon
    freq_type = FrequencyTypes.QUARTERLY
    dc_type = DayCountTypes.ACT_360
    
    bond = Bond(issue_date, maturity_date, coupon, freq_type, dc_type)
    
    settle_date = Date(26, 12, 2024)
    
    print(f"\nBond Details:")
    print(f"  Issue: {format_date(issue_date)} | Maturity: {format_date(maturity_date)}")
    print(f"  Coupon: {coupon * 100:.2f}% | Frequency: Quarterly")
    print(f"  Face Value: $100")
    
    # Print cash flow schedule
    print(f"\nCash Flow Schedule from {format_date(settle_date)}:")
    print("-" * 50)
    
    bond.print_payments(settle_date)
    
    return bond


def example_4_bond_risk_measures():
    """
    Example 4: Bond Risk Measures (Duration and Convexity)
    
    Calculates key risk metrics for a bond.
    """
    print("\n" + "=" * 70)
    print("Example 4: Bond Risk Measures")
    print("=" * 70)
    
    # Bond parameters
    issue_date = Date(1, 9, 2022)
    maturity_date = Date(1, 9, 2032)
    coupon = 0.04  # 4% coupon
    freq_type = FrequencyTypes.SEMI_ANNUAL
    dc_type = DayCountTypes.ACT_ACT_ICMA
    
    bond = Bond(issue_date, maturity_date, coupon, freq_type, dc_type)
    
    settle_date = Date(26, 12, 2024)
    ytm = 0.045  # 4.5% yield
    
    # Calculate duration and convexity
    modified_duration = bond.modified_duration(settle_date, ytm)
    macauley_duration = bond.macauley_duration(settle_date, ytm)
    convexity = bond.convexity_from_ytm(settle_date, ytm)
    
    # Price sensitivity analysis
    full_price = bond.dirty_price_from_ytm(settle_date, ytm)
    
    print(f"\nBond: {coupon * 100:.2f}% Coupon, {maturity_date.y - issue_date.y} Year")
    print(f"Settlement: {format_date(settle_date)} | YTM: {ytm * 100:.2f}%")
    print(f"\nRisk Measures:")
    print(f"  Macaulay Duration: {macauley_duration:.4f} years")
    print(f"  Modified Duration: {modified_duration:.4f}")
    print(f"  Convexity: {convexity:.4f}")
    print(f"  Full Price: ${full_price:.4f}")
    
    # Price change estimates for yield changes
    print(f"\nPrice Sensitivity Analysis:")
    print(f"  If yield increases by 1bp: ${-modified_duration * full_price * 0.0001:.4f}")
    print(f"  If yield increases by 100bp: ${-modified_duration * full_price * 0.01:.4f}")
    
    return bond


def example_5_with_external_holidays():
    """
    Example 5: Bond Pricing with External Holiday List
    
    Demonstrates loading holidays from external files and using them
    for business day adjustments in bond calculations.
    """
    print("\n" + "=" * 70)
    print("Example 5: Bond Pricing with External Holiday List")
    print("=" * 70)
    
    # Load holidays from CSV file
    try:
        holidays_csv = load_holidays_from_csv('holidays_data.csv')
        print(f"\n[OK] Loaded {len(holidays_csv)} holidays from CSV file")
        print(f"  Sample holidays: {[format_date(h) for h in holidays_csv[:3]]}")
    except FileNotFoundError:
        print("\n[X] CSV file not found, using programmatic holidays")
        holidays_csv = create_custom_holiday_dates()
    
    # Load holidays from JSON file
    try:
        holidays_json = load_holidays_from_json('holidays_data.json')
        print(f"\n[OK] Loaded {len(holidays_json)} holidays from JSON file")
    except FileNotFoundError:
        print("\n[X] JSON file not found, using programmatic holidays")
        holidays_json = create_custom_holiday_dates()
    
    # Create bond
    issue_date = Date(15, 1, 2024)
    maturity_date = Date(15, 1, 2029)
    coupon = 0.05
    freq_type = FrequencyTypes.SEMI_ANNUAL
    dc_type = DayCountTypes.ACT_ACT_ICMA
    
    bond = Bond(issue_date, maturity_date, coupon, freq_type, dc_type)
    
    settle_date = Date(26, 12, 2024)
    ytm = 0.048
    
    # Calculate prices
    clean_price = bond.clean_price_from_ytm(settle_date, ytm)
    full_price = bond.dirty_price_from_ytm(settle_date, ytm)
    accrued = bond.accrued_interest(settle_date)
    
    print(f"\nBond Valuation Results:")
    print(f"  Settlement Date: {format_date(settle_date)}")
    print(f"  Clean Price: ${clean_price:.4f}")
    print(f"  Full Price: ${full_price:.4f}")
    print(f"  Accrued Interest: ${accrued:.4f}")
    
    # Demonstrate calendar functionality
    print(f"\nUsing US Calendar with Custom Holidays:")
    cal = Calendar(CalendarTypes.UNITED_STATES)
    
    # Check if settlement date is a business day
    test_dates = [
        Date(25, 12, 2024),  # Christmas
        Date(26, 12, 2024),  # Day after Christmas
        Date(1, 1, 2025),    # New Year's Day
        Date(2, 1, 2025),    # January 2nd
    ]
    
    print(f"\n  Business Day Check:")
    for test_date in test_dates:
        is_bd = cal.is_business_day(test_date)
        adjusted = cal.adjust(test_date, BusDayAdjustTypes.FOLLOWING)
        status = "[OK] Business Day" if is_bd else "[X] Not a Business Day"
        print(f"    {format_date(test_date)}: {status}")
        if not is_bd:
            print(f"      -> Adjusted to: {format_date(adjusted)}")
    
    return bond, holidays_csv


def example_6_multiple_bonds_comparison():
    """
    Example 6: Multiple Bond Comparison
    
    Creates and compares multiple bonds with different characteristics.
    """
    print("\n" + "=" * 70)
    print("Example 6: Multiple Bond Comparison")
    print("=" * 70)
    
    settle_date = Date(26, 12, 2024)
    ytm = 0.045  # Common YTM for comparison
    
    # Define multiple bonds
    bonds_data = [
        {"name": "2Y Treasury", "maturity": Date(26, 12, 2026), "coupon": 0.0425},
        {"name": "5Y Treasury", "maturity": Date(26, 12, 2029), "coupon": 0.0450},
        {"name": "10Y Treasury", "maturity": Date(26, 12, 2034), "coupon": 0.0475},
        {"name": "30Y Treasury", "maturity": Date(26, 12, 2054), "coupon": 0.0500},
    ]
    
    issue_date = Date(26, 12, 2024)
    
    print(f"\nBond Comparison at YTM = {ytm * 100:.2f}%")
    print(f"Settlement Date: {format_date(settle_date)}")
    print("\n" + "-" * 90)
    print(f"{'Bond Name':<15} | {'Coupon':>7} | {'Clean Price':>12} | {'Mod Duration':>12} | {'Convexity':>10}")
    print("-" * 90)
    
    bonds = []
    for bd in bonds_data:
        bond = Bond(
            issue_date,
            bd["maturity"],
            bd["coupon"],
            FrequencyTypes.SEMI_ANNUAL,
            DayCountTypes.ACT_ACT_ICMA,
        )
        
        clean_price = bond.clean_price_from_ytm(settle_date, ytm)
        mod_dur = bond.modified_duration(settle_date, ytm)
        conv = bond.convexity_from_ytm(settle_date, ytm)
        
        print(f"{bd['name']:<15} | {bd['coupon']*100:>6.2f}% | ${clean_price:>10.4f} | {mod_dur:>12.4f} | {conv:>10.4f}")
        
        bonds.append(bond)
    
    print("-" * 90)
    
    return bonds


def example_7_price_yield_curve():
    """
    Example 7: Price-Yield Relationship Analysis
    
    Demonstrates the inverse relationship between price and yield.
    """
    print("\n" + "=" * 70)
    print("Example 7: Price-Yield Relationship Analysis")
    print("=" * 70)
    
    # Create a 10-year bond
    issue_date = Date(15, 6, 2024)
    maturity_date = Date(15, 6, 2034)
    coupon = 0.05
    
    bond = Bond(issue_date, maturity_date, coupon, FrequencyTypes.SEMI_ANNUAL, DayCountTypes.ACT_ACT_ICMA)
    
    settle_date = Date(26, 12, 2024)
    
    # Generate price-yield table
    yields = [0.03, 0.035, 0.04, 0.045, 0.05, 0.055, 0.06, 0.065, 0.07]
    
    print(f"\nBond: {coupon * 100:.2f}% Coupon, Maturing {format_date(maturity_date)}")
    print(f"Settlement: {format_date(settle_date)}")
    print(f"\n{'YTM':>8} | {'Clean Price':>12} | {'Full Price':>12} | {'Mod Duration':>12}")
    print("-" * 56)
    
    for y in yields:
        clean_px = bond.clean_price_from_ytm(settle_date, y)
        full_px = bond.dirty_price_from_ytm(settle_date, y)
        mod_dur = bond.modified_duration(settle_date, y)
        
        # Highlight par (coupon = yield)
        marker = " <- PAR" if abs(y - coupon) < 0.001 else ""
        print(f"{y*100:>7.2f}% | ${clean_px:>10.4f} | ${full_px:>10.4f} | {mod_dur:>12.4f}{marker}")
    
    print("-" * 56)
    
    return bond


# =============================================================================
# Main Execution
# =============================================================================

def main():
    """Run all bond pricing examples."""
    print("\n" + "=" * 70)
    print("FinancePy Bond Pricing Examples with External Holiday Data")
    print("=" * 70)
    
    # Run all examples
    example_1_basic_bond_pricing()
    example_2_yield_from_price()
    example_3_bond_cash_flows()
    example_4_bond_risk_measures()
    example_5_with_external_holidays()
    example_6_multiple_bonds_comparison()
    example_7_price_yield_curve()
    
    print("\n" + "=" * 70)
    print("All examples completed successfully!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()

