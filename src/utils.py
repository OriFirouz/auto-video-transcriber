"""
Utility functions for Helium Market Intelligence System
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import numpy as np
import pandas as pd

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safely divide two numbers, returning default if denominator is zero

    Args:
        numerator: Number to divide
        denominator: Number to divide by
        default: Default value if division by zero

    Returns:
        Result of division or default
    """
    try:
        if denominator == 0 or pd.isna(denominator):
            return default
        return numerator / denominator
    except:
        return default


def calculate_percentile(data: List[float], percentile: int) -> float:
    """
    Calculate percentile of a list of numbers

    Args:
        data: List of numbers
        percentile: Percentile to calculate (0-100)

    Returns:
        Percentile value
    """
    if not data or len(data) == 0:
        return 0.0

    clean_data = [x for x in data if not pd.isna(x)]
    if not clean_data:
        return 0.0

    return np.percentile(clean_data, percentile)


def clean_numeric(value: Any, default: float = 0.0) -> float:
    """
    Clean and convert value to numeric

    Args:
        value: Value to convert
        default: Default value if conversion fails

    Returns:
        Numeric value
    """
    if pd.isna(value):
        return default

    try:
        # Remove currency symbols and commas
        if isinstance(value, str):
            value = value.replace('$', '').replace(',', '').replace('%', '').strip()
        return float(value)
    except:
        return default


def validate_asin(asin: str) -> bool:
    """
    Validate ASIN format

    Args:
        asin: Amazon Standard Identification Number

    Returns:
        True if valid ASIN format
    """
    if not asin or not isinstance(asin, str):
        return False

    # ASIN is typically 10 characters, alphanumeric
    if len(asin) != 10:
        return False

    return asin.isalnum()


def log_assumption(
    assumption_log: List[Dict],
    assumption_type: str,
    message: str,
    old_value: Any = None,
    new_value: Any = None,
    confidence: float = 1.0
) -> List[Dict]:
    """
    Log an assumption made during analysis

    Args:
        assumption_log: List to append to
        assumption_type: Type of assumption (e.g., 'COGS_ESTIMATE', 'ACOS_ADJUSTMENT')
        message: Description of assumption
        old_value: Original value
        new_value: New value after adjustment
        confidence: Confidence level (0-1)

    Returns:
        Updated assumption log
    """
    assumption_log.append({
        'timestamp': datetime.now().isoformat(),
        'type': assumption_type,
        'message': message,
        'old_value': old_value,
        'new_value': new_value,
        'confidence': confidence
    })

    logger.info(f"Assumption logged: {assumption_type} - {message}")

    return assumption_log


def calculate_roi(revenue: float, costs: float) -> float:
    """
    Calculate ROI (Return on Investment)

    Args:
        revenue: Total revenue
        costs: Total costs

    Returns:
        ROI as percentage
    """
    if costs == 0:
        return 0.0

    return ((revenue - costs) / costs) * 100


def interpolate_missing_months(
    data: pd.DataFrame,
    date_column: str = 'month',
    max_months: int = 36
) -> pd.DataFrame:
    """
    Interpolate missing months in time series data

    Args:
        data: DataFrame with time series
        date_column: Name of date column
        max_months: Maximum number of months to fill

    Returns:
        DataFrame with interpolated values
    """
    if data.empty:
        return data

    # Ensure date column is datetime
    data[date_column] = pd.to_datetime(data[date_column])

    # Create full date range
    date_range = pd.date_range(
        start=data[date_column].min(),
        periods=max_months,
        freq='MS'
    )

    # Reindex and interpolate
    data = data.set_index(date_column)
    data = data.reindex(date_range)
    data = data.interpolate(method='linear')
    data = data.reset_index()
    data.rename(columns={'index': date_column}, inplace=True)

    return data


def format_currency(amount: float) -> str:
    """
    Format number as currency

    Args:
        amount: Amount to format

    Returns:
        Formatted currency string
    """
    return f"${amount:,.2f}"


def format_percentage(value: float, decimals: int = 2) -> str:
    """
    Format number as percentage

    Args:
        value: Value to format (e.g., 0.15 for 15%)
        decimals: Number of decimal places

    Returns:
        Formatted percentage string
    """
    return f"{value:.{decimals}f}%"


def calculate_growth_rate(current: float, previous: float) -> float:
    """
    Calculate growth rate between two values

    Args:
        current: Current period value
        previous: Previous period value

    Returns:
        Growth rate as percentage
    """
    if previous == 0:
        return 0.0

    return ((current - previous) / previous) * 100


def save_assumptions_log(log: List[Dict], filepath: str):
    """
    Save assumptions log to JSON file

    Args:
        log: List of assumptions
        filepath: Path to save file
    """
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(log, f, indent=2, ensure_ascii=False)
        logger.info(f"Assumptions log saved to {filepath}")
    except Exception as e:
        logger.error(f"Error saving assumptions log: {e}")


def load_assumptions_log(filepath: str) -> List[Dict]:
    """
    Load assumptions log from JSON file

    Args:
        filepath: Path to load file

    Returns:
        List of assumptions
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        logger.warning(f"Assumptions log not found at {filepath}")
        return []
    except Exception as e:
        logger.error(f"Error loading assumptions log: {e}")
        return []


def detect_outliers_iqr(data: pd.Series, multiplier: float = 1.5) -> pd.Series:
    """
    Detect outliers using IQR method

    Args:
        data: Series of numeric values
        multiplier: IQR multiplier (default 1.5)

    Returns:
        Boolean series indicating outliers
    """
    Q1 = data.quantile(0.25)
    Q3 = data.quantile(0.75)
    IQR = Q3 - Q1

    lower_bound = Q1 - multiplier * IQR
    upper_bound = Q3 + multiplier * IQR

    return (data < lower_bound) | (data > upper_bound)


def clip_to_market_range(
    value: float,
    market_data: List[float],
    percentile_low: int = 5,
    percentile_high: int = 95
) -> float:
    """
    Clip value to realistic market range

    Args:
        value: Value to clip
        market_data: List of market values for comparison
        percentile_low: Lower percentile bound
        percentile_high: Upper percentile bound

    Returns:
        Clipped value
    """
    if not market_data:
        return value

    lower = calculate_percentile(market_data, percentile_low)
    upper = calculate_percentile(market_data, percentile_high)

    return np.clip(value, lower, upper)


class AssumptionLogger:
    """Context manager for logging assumptions"""

    def __init__(self, log_file: str = "assumptions_log.json"):
        self.log_file = log_file
        self.assumptions = []

    def __enter__(self):
        self.assumptions = load_assumptions_log(self.log_file)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        save_assumptions_log(self.assumptions, self.log_file)

    def log(
        self,
        assumption_type: str,
        message: str,
        old_value: Any = None,
        new_value: Any = None,
        confidence: float = 1.0
    ):
        """Log an assumption"""
        self.assumptions = log_assumption(
            self.assumptions,
            assumption_type,
            message,
            old_value,
            new_value,
            confidence
        )
