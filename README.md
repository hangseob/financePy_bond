# FinancePy Bond Sample Code with External Holiday Lists

This project demonstrates how to use the **financepy** library's bond functions with custom holiday lists loaded from external data sources.

## Installation

```bash
pip install -r requirements.txt
```

## Project Structure

```
financePy_bond/
├── bond_sample.py       # Main sample code with 7 examples
├── holidays_data.csv    # Holiday list in CSV format
├── holidays_data.json   # Holiday list in JSON format
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## Holiday Data Files

### CSV Format (`holidays_data.csv`)

```csv
date,name,country
2024-01-01,New Year's Day,US
2024-07-04,Independence Day,US
...
```

### JSON Format (`holidays_data.json`)

```json
{
    "holidays": [
        {"date": "2024-01-01", "name": "New Year's Day", "country": "US"},
        ...
    ]
}
```

## Examples Included

### Example 1: Basic Fixed Rate Bond Pricing
- Create a fixed rate bond
- Calculate full price (dirty), clean price, and accrued interest
- Demonstrates basic YTM-based pricing

### Example 2: Yield to Maturity from Price
- Calculate YTM given market price
- Compare prices at discount, par, and premium

### Example 3: Bond Cash Flow Analysis
- Extract and display bond cash flow schedules
- Quarterly coupon payment analysis

### Example 4: Bond Risk Measures
- Macaulay Duration
- Modified Duration
- Convexity
- Price sensitivity analysis

### Example 5: Bond Pricing with External Holiday List
- Load holidays from CSV file
- Load holidays from JSON file
- Use FinancePy Calendar for business day adjustments
- Demonstrate holiday-aware date processing

### Example 6: Multiple Bond Comparison
- Compare 2Y, 5Y, 10Y, and 30Y Treasury bonds
- Risk metrics comparison

### Example 7: Price-Yield Relationship Analysis
- Generate price-yield table
- Demonstrate inverse relationship between price and yield

## Usage

Run all examples:

```bash
python bond_sample.py
```

### Using Holiday Data in Your Code

```python
from bond_sample import load_holidays_from_csv, load_holidays_from_json

# Load from CSV
holidays = load_holidays_from_csv('holidays_data.csv')

# Load from JSON
holidays = load_holidays_from_json('holidays_data.json')

# Use with FinancePy Calendar
from financepy.utils.calendar import Calendar, CalendarTypes

cal = Calendar(CalendarTypes.UNITED_STATES)
is_business_day = cal.is_business_day(some_date)
adjusted_date = cal.adjust(some_date)
```

## Key FinancePy Concepts

### Date Creation
```python
from financepy.utils.date import Date

# Format: Date(day, month, year)
settle_date = Date(26, 12, 2024)
```

### Bond Creation
```python
from financepy.products.bonds.bond import Bond
from financepy.utils.frequency import FrequencyTypes
from financepy.utils.day_count import DayCountTypes

bond = Bond(
    issue_date=Date(15, 1, 2024),
    maturity_date=Date(15, 1, 2034),
    coupon=0.05,  # 5% annual coupon
    freq_type=FrequencyTypes.SEMI_ANNUAL,
    dc_type=DayCountTypes.ACT_ACT_ICMA
)
```

### Common Frequency Types
- `FrequencyTypes.ANNUAL` - Annual payments
- `FrequencyTypes.SEMI_ANNUAL` - Semi-annual payments
- `FrequencyTypes.QUARTERLY` - Quarterly payments
- `FrequencyTypes.MONTHLY` - Monthly payments

### Common Day Count Types
- `DayCountTypes.ACT_ACT_ICMA` - Actual/Actual (ICMA)
- `DayCountTypes.THIRTY_360_BOND` - 30/360 Bond Basis
- `DayCountTypes.ACT_360` - Actual/360
- `DayCountTypes.ACT_365F` - Actual/365 Fixed

### Key Bond Methods
```python
# Price from yield
clean_price = bond.clean_price_from_ytm(settle_date, ytm)
full_price = bond.full_price_from_ytm(settle_date, ytm)

# Yield from price
ytm = bond.yield_to_maturity(settle_date, clean_price)

# Accrued interest
accrued = bond.accrued_interest(settle_date)

# Risk measures
mod_duration = bond.modified_duration(settle_date, ytm)
mac_duration = bond.macaulay_duration(settle_date, ytm)
convexity = bond.convexity_from_ytm(settle_date, ytm)

# Cash flows
bond.print_flows(settle_date)
```

## Customizing Holiday Lists

You can create your own holiday lists by:

1. **Editing the CSV/JSON files** - Add or remove holidays as needed
2. **Programmatically** - Create holidays in code:

```python
from financepy.utils.date import Date

holidays = [
    Date(1, 1, 2025),   # New Year's Day
    Date(4, 7, 2025),   # Independence Day
    Date(25, 12, 2025), # Christmas
]
```

## License

This sample code is provided for educational purposes.

