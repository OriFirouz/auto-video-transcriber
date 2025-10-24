"""
Forecast Generator - Generate 36-month realistic forecasts
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Optional
import logging
from .utils import safe_divide, calculate_growth_rate
from .market_analyzer import MarketAnalyzer

logger = logging.getLogger(__name__)


class ForecastGenerator:
    """Generate realistic 36-month product forecasts"""

    def __init__(self, market_analyzer: MarketAnalyzer):
        """
        Initialize Forecast Generator

        Args:
            market_analyzer: MarketAnalyzer instance
        """
        self.market_analyzer = market_analyzer

    def generate_forecast(
        self,
        product_data: Dict,
        start_date: Optional[datetime] = None
    ) -> pd.DataFrame:
        """
        Generate 36-month forecast for a product

        Args:
            product_data: Product data including price, cogs, fees, etc.
            start_date: Start date for forecast (default: today)

        Returns:
            DataFrame with 36 months of forecast
        """
        logger.info(f"Generating forecast for product: {product_data.get('asin', 'unknown')}")

        if start_date is None:
            start_date = datetime.now()

        # Initialize forecast DataFrame
        months = 36
        forecast = pd.DataFrame({
            'month': [start_date + timedelta(days=30 * i) for i in range(months)]
        })

        # Extract product data
        price = product_data.get('price', 0)
        cogs = product_data.get('cogs_estimate', price * 0.3)  # Default: 30% of price
        initial_acos = product_data.get('acos_cap', 25)
        fees_percentage = product_data.get('fees', 15)  # Default: 15% of price
        ppc_budget = product_data.get('ppc_initial_budget', 500)

        # Generate base metrics
        forecast = self._generate_units_forecast(forecast, product_data)
        forecast = self._generate_price_forecast(forecast, price)
        forecast = self._generate_acos_forecast(forecast, initial_acos)
        forecast = self._generate_fees_forecast(forecast, price, fees_percentage)
        forecast = self._add_cogs(forecast, cogs)
        forecast = self._generate_ppc_forecast(forecast, ppc_budget)
        forecast = self._generate_review_forecast(forecast)
        forecast = self._calculate_financials(forecast)

        # Add source column
        forecast['source'] = 'generated'

        logger.info(f"Forecast generated: {len(forecast)} months")

        return forecast

    def _generate_units_forecast(
        self,
        forecast: pd.DataFrame,
        product_data: Dict
    ) -> pd.DataFrame:
        """Generate units sold forecast with realistic growth curve"""

        # Initial units based on market data or defaults
        initial_units = product_data.get('units', 30)  # Start conservative

        # Growth model: S-curve (logistic growth)
        # Month 1-6: Slow growth (launch phase)
        # Month 7-18: Rapid growth (growth phase)
        # Month 19-36: Plateau (maturity phase)

        units = []

        for month in range(36):
            if month < 6:
                # Launch phase: slow growth
                growth_factor = 1 + (month * 0.15)
            elif month < 18:
                # Growth phase: accelerated growth
                growth_factor = 1.9 + (month - 6) * 0.12
            else:
                # Maturity phase: plateau with slight growth
                growth_factor = 3.3 + (month - 18) * 0.03

            # Add some randomness (±10%)
            noise = np.random.uniform(0.9, 1.1)

            month_units = int(initial_units * growth_factor * noise)
            units.append(max(1, month_units))  # At least 1 unit

        forecast['units'] = units

        return forecast

    def _generate_price_forecast(
        self,
        forecast: pd.DataFrame,
        base_price: float
    ) -> pd.DataFrame:
        """Generate price forecast with minor fluctuations"""

        prices = []

        for month in range(36):
            # Small price fluctuations (±5%)
            # Possible promotional months (10% off)
            if month % 12 in [10, 11]:  # Black Friday / Holiday season
                price = base_price * 0.9
            else:
                noise = np.random.uniform(0.95, 1.05)
                price = base_price * noise

            prices.append(round(price, 2))

        forecast['price'] = prices

        return forecast

    def _generate_acos_forecast(
        self,
        forecast: pd.DataFrame,
        initial_acos: float
    ) -> pd.DataFrame:
        """Generate ACOS forecast - high initially, then decreasing"""

        acos_values = []

        for month in range(36):
            if month < 3:
                # Launch phase: high ACOS (40-50%)
                acos = initial_acos * 1.6
            elif month < 12:
                # Optimization phase: decreasing ACOS
                decay = (12 - month) / 12
                acos = initial_acos + (initial_acos * 0.6 * decay)
            else:
                # Steady state: target ACOS with slight variations
                noise = np.random.uniform(0.9, 1.1)
                acos = initial_acos * noise

            acos_values.append(round(acos, 2))

        forecast['acos'] = acos_values

        return forecast

    def _generate_fees_forecast(
        self,
        forecast: pd.DataFrame,
        base_price: float,
        fees_percentage: float
    ) -> pd.DataFrame:
        """Generate Amazon fees forecast"""

        # Fees = FBA fees + Referral fees + Storage
        # Typically 15-20% of price + storage

        fees_per_unit = (base_price * fees_percentage) / 100
        storage_per_unit = 0.75  # Average storage per unit per month

        forecast['fees_per_unit'] = fees_per_unit
        forecast['storage_per_unit'] = storage_per_unit
        forecast['fees_total'] = (fees_per_unit + storage_per_unit) * forecast['units']
        forecast['storage'] = storage_per_unit * forecast['units']

        return forecast

    def _add_cogs(self, forecast: pd.DataFrame, cogs: float) -> pd.DataFrame:
        """Add COGS (Cost of Goods Sold) to forecast"""

        forecast['cogs'] = cogs

        return forecast

    def _generate_ppc_forecast(
        self,
        forecast: pd.DataFrame,
        initial_budget: float
    ) -> pd.DataFrame:
        """Generate PPC spending forecast"""

        # PPC budget evolves with ACOS and revenue
        # PPC = Revenue * (ACOS / 100)

        if 'price' in forecast.columns and 'units' in forecast.columns:
            forecast['revenue'] = forecast['price'] * forecast['units']

            if 'acos' in forecast.columns:
                forecast['ppc_total'] = (forecast['revenue'] * forecast['acos']) / 100
                forecast['ppc_per_unit'] = safe_divide(
                    forecast['ppc_total'],
                    forecast['units']
                )
            else:
                forecast['ppc_total'] = initial_budget
                forecast['ppc_per_unit'] = safe_divide(
                    initial_budget,
                    forecast['units']
                )

        return forecast

    def _generate_review_forecast(self, forecast: pd.DataFrame) -> pd.DataFrame:
        """Generate review accumulation forecast"""

        # Review rate: typically 1-3% of units sold
        # New products get reviews faster initially

        reviews_new = []
        reviews_cum = []
        cumulative = 0

        for month in range(36):
            units = forecast['units'].iloc[month]

            # Review rate decreases over time
            if month < 6:
                review_rate = 0.03  # 3% for new products
            elif month < 12:
                review_rate = 0.02  # 2%
            else:
                review_rate = 0.015  # 1.5%

            new_reviews = int(units * review_rate)
            reviews_new.append(max(1, new_reviews))

            cumulative += new_reviews
            reviews_cum.append(cumulative)

        forecast['reviews_new'] = reviews_new
        forecast['reviews_cum'] = reviews_cum

        return forecast

    def _calculate_financials(self, forecast: pd.DataFrame) -> pd.DataFrame:
        """Calculate all financial metrics"""

        # Revenue
        forecast['revenue'] = forecast['price'] * forecast['units']

        # Total costs
        forecast['total_cogs'] = forecast['cogs'] * forecast['units']
        forecast['total_costs'] = (
            forecast['total_cogs'] +
            forecast['fees_total'] +
            forecast['ppc_total']
        )

        # Returns cost (assume 2% return rate)
        forecast['returns_cost'] = forecast['revenue'] * 0.02

        # Profit
        forecast['profit_total'] = (
            forecast['revenue'] -
            forecast['total_cogs'] -
            forecast['fees_total'] -
            forecast['ppc_total'] -
            forecast['returns_cost']
        )

        forecast['profit_per_unit'] = safe_divide(
            forecast['profit_total'],
            forecast['units']
        )

        # ROI calculations
        # Monthly ROI = Profit / Costs
        forecast['roi_month'] = safe_divide(
            forecast['profit_total'],
            forecast['total_costs']
        ) * 100

        # Cumulative metrics
        forecast['cumulative_revenue'] = forecast['revenue'].cumsum()
        forecast['cumulative_profit'] = forecast['profit_total'].cumsum()
        forecast['cumulative_costs'] = forecast['total_costs'].cumsum()

        # Cumulative ROI = Cumulative Profit / Cumulative Costs
        forecast['roi_cumulative'] = safe_divide(
            forecast['cumulative_profit'],
            forecast['cumulative_costs']
        ) * 100

        return forecast

    def generate_baseline_from_existing(
        self,
        existing_projection: pd.DataFrame,
        product_data: Dict
    ) -> pd.DataFrame:
        """
        Generate baseline forecast from existing projection data

        Args:
            existing_projection: Existing projection CSV data
            product_data: Product metadata

        Returns:
            Standardized forecast DataFrame
        """
        logger.info("Generating baseline from existing projection")

        # Ensure all required columns exist
        required_cols = [
            'month', 'price', 'acos', 'fees_total', 'storage', 'cogs',
            'ppc_per_unit', 'units', 'ppc_total', 'returns_cost',
            'revenue', 'profit_per_unit', 'profit_total', 'roi_month',
            'roi_cumulative', 'reviews_new', 'reviews_cum',
            'cumulative_revenue', 'cumulative_profit', 'source'
        ]

        # Start with existing data
        forecast = existing_projection.copy()

        # Add missing columns with defaults
        for col in required_cols:
            if col not in forecast.columns:
                if col == 'source':
                    forecast[col] = 'existing'
                elif col == 'month':
                    forecast[col] = pd.date_range(
                        start=datetime.now(),
                        periods=len(forecast),
                        freq='MS'
                    )
                else:
                    forecast[col] = 0.0

        # Recalculate financials if needed
        if forecast['profit_total'].sum() == 0:
            forecast = self._calculate_financials(forecast)

        return forecast[required_cols]

    def export_forecast(self, forecast: pd.DataFrame, filepath: str):
        """
        Export forecast to CSV

        Args:
            forecast: Forecast DataFrame
            filepath: Output file path
        """
        try:
            forecast.to_csv(filepath, index=False)
            logger.info(f"Forecast exported to {filepath}")
        except Exception as e:
            logger.error(f"Error exporting forecast: {e}")
            raise
