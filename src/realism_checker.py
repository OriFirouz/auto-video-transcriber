"""
Realism Checker - Validate and auto-tune forecasts for realism
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import logging
from .utils import safe_divide, clip_to_market_range, log_assumption
from .market_analyzer import MarketAnalyzer

logger = logging.getLogger(__name__)


class RealismChecker:
    """Check and enforce realism in product forecasts"""

    def __init__(
        self,
        market_analyzer: MarketAnalyzer,
        max_iterations: int = 5
    ):
        """
        Initialize Realism Checker

        Args:
            market_analyzer: MarketAnalyzer instance with market data
            max_iterations: Maximum auto-tune iterations
        """
        self.market_analyzer = market_analyzer
        self.max_iterations = max_iterations
        self.assumptions_log = []

    def check_realism(self, forecast: pd.DataFrame, product_data: Dict) -> Tuple[float, Dict]:
        """
        Check forecast realism and return score

        Args:
            forecast: 36-month forecast DataFrame
            product_data: Product metadata

        Returns:
            Tuple of (realism_score, detailed_scores)
        """
        logger.info("Checking forecast realism...")

        scores = {
            'market_fit': self._check_market_fit(forecast, product_data),
            'growth_realism': self._check_growth_realism(forecast),
            'profitability': self._check_profitability(forecast),
            'review_realism': self._check_review_realism(forecast)
        }

        # Weighted average (as per spec)
        # 40% market fit, 30% growth, 20% profitability, 10% reviews
        total_score = (
            scores['market_fit'] * 0.40 +
            scores['growth_realism'] * 0.30 +
            scores['profitability'] * 0.20 +
            scores['review_realism'] * 0.10
        )

        logger.info(f"Realism score: {total_score:.1f}/100")

        return total_score, scores

    def _check_market_fit(self, forecast: pd.DataFrame, product_data: Dict) -> float:
        """
        Check if price and ACOS fit market benchmarks

        Returns:
            Score 0-100
        """
        score = 100.0
        penalties = []

        market_stats = self.market_analyzer.statistics

        # Check price fit
        if 'price' in forecast.columns and 'price_analysis' in market_stats:
            avg_price = forecast['price'].mean()
            market_median = market_stats['price_analysis'].get('median', avg_price)
            market_p90 = market_stats['price_analysis'].get('p90', avg_price * 2)

            if avg_price > market_p90:
                penalty = min(30, (avg_price - market_p90) / market_p90 * 100)
                penalties.append(('price_too_high', penalty))
                score -= penalty

        # Check ACOS fit
        if 'acos' in forecast.columns and 'acos_analysis' in market_stats:
            avg_acos = forecast['acos'].mean()
            market_median_acos = market_stats['acos_analysis'].get('median', 25)
            market_p25_acos = market_stats['acos_analysis'].get('p25', 15)

            if avg_acos < market_p25_acos:
                penalty = min(25, (market_p25_acos - avg_acos) / market_p25_acos * 100)
                penalties.append(('acos_too_low', penalty))
                score -= penalty

        # Check units vs reviews correlation
        if 'units' in forecast.columns and 'reviews_cum' in forecast.columns:
            final_units = forecast['units'].sum()
            final_reviews = forecast['reviews_cum'].iloc[-1] if len(forecast) > 0 else 0

            # Typical review rate: 1-3% of units
            expected_reviews = final_units * 0.02  # 2% average

            if final_reviews > expected_reviews * 3:  # More than 3x expected
                penalty = 15
                penalties.append(('reviews_unrealistic', penalty))
                score -= penalty

        return max(0, score)

    def _check_growth_realism(self, forecast: pd.DataFrame) -> float:
        """
        Check if growth rate is realistic

        Returns:
            Score 0-100
        """
        score = 100.0

        if 'units' not in forecast.columns:
            return score

        # Calculate month-over-month growth rates
        units = forecast['units'].values
        growth_rates = []

        for i in range(1, len(units)):
            if units[i - 1] > 0:
                growth = ((units[i] - units[i - 1]) / units[i - 1]) * 100
                growth_rates.append(growth)

        if not growth_rates:
            return score

        # Check for unrealistic spikes
        max_growth = max(growth_rates)
        if max_growth > 50:  # >50% month-over-month is rare
            penalty = min(30, (max_growth - 50) / 10)
            score -= penalty

        # Check for sustained high growth
        high_growth_months = sum(1 for g in growth_rates if g > 20)
        if high_growth_months > 6:  # Sustained high growth for >6 months is unrealistic
            penalty = (high_growth_months - 6) * 2
            score -= penalty

        # Check for negative growth in first 12 months (red flag)
        if len(growth_rates) >= 12:
            early_negatives = sum(1 for g in growth_rates[:12] if g < -10)
            if early_negatives > 2:
                penalty = early_negatives * 5
                score -= penalty

        return max(0, score)

    def _check_profitability(self, forecast: pd.DataFrame) -> float:
        """
        Check if profitability is consistent

        Returns:
            Score 0-100
        """
        score = 100.0

        if 'profit_total' not in forecast.columns:
            return score

        profits = forecast['profit_total'].values

        # Check for negative months
        negative_months = sum(1 for p in profits if p < 0)

        if negative_months > 6:  # >6 months of losses is concerning
            penalty = (negative_months - 6) * 3
            score -= penalty

        # Check profit margin
        if 'revenue' in forecast.columns:
            total_revenue = forecast['revenue'].sum()
            total_profit = forecast['profit_total'].sum()

            if total_revenue > 0:
                profit_margin = (total_profit / total_revenue) * 100

                # Healthy margin is 15-40%
                if profit_margin < 5:
                    score -= 30
                elif profit_margin < 10:
                    score -= 15
                elif profit_margin > 60:  # Too good to be true
                    score -= 20

        return max(0, score)

    def _check_review_realism(self, forecast: pd.DataFrame) -> float:
        """
        Check if review accumulation is realistic

        Returns:
            Score 0-100
        """
        score = 100.0

        if 'reviews_new' not in forecast.columns or 'units' not in forecast.columns:
            return score

        # Check review rate
        for i in range(len(forecast)):
            units = forecast['units'].iloc[i]
            new_reviews = forecast['reviews_new'].iloc[i]

            if units > 0:
                review_rate = (new_reviews / units) * 100

                # Typical review rate: 0.5% - 5%
                if review_rate > 10:  # >10% is unrealistic
                    score -= 5
                elif review_rate < 0.1:  # <0.1% is also odd
                    score -= 2

        return max(0, score)

    def auto_tune(
        self,
        forecast: pd.DataFrame,
        product_data: Dict,
        target_score: float = 75.0
    ) -> Tuple[pd.DataFrame, List[Dict]]:
        """
        Automatically tune forecast to be more realistic

        Args:
            forecast: Original forecast
            product_data: Product metadata
            target_score: Target realism score

        Returns:
            Tuple of (tuned_forecast, assumptions_log)
        """
        logger.info(f"Auto-tuning forecast (target score: {target_score})")

        self.assumptions_log = []
        current_forecast = forecast.copy()
        current_score, _ = self.check_realism(current_forecast, product_data)

        iteration = 0

        while current_score < target_score and iteration < self.max_iterations:
            iteration += 1
            logger.info(f"Iteration {iteration}/{self.max_iterations} - Score: {current_score:.1f}")

            # Apply tuning adjustments
            current_forecast = self._apply_tuning_adjustments(
                current_forecast,
                product_data
            )

            # Recalculate score
            current_score, _ = self.check_realism(current_forecast, product_data)

            if current_score >= target_score:
                logger.info(f"Target score reached: {current_score:.1f}")
                break

        if iteration == self.max_iterations:
            logger.warning(f"Max iterations reached. Final score: {current_score:.1f}")

        return current_forecast, self.assumptions_log

    def _apply_tuning_adjustments(
        self,
        forecast: pd.DataFrame,
        product_data: Dict
    ) -> pd.DataFrame:
        """Apply realistic adjustments to forecast"""

        market_stats = self.market_analyzer.statistics

        # Adjust ACOS to market median
        if 'acos' in forecast.columns and 'acos_analysis' in market_stats:
            market_median_acos = market_stats['acos_analysis'].get('median', 25)
            market_p25_acos = market_stats['acos_analysis'].get('p25', 18)

            avg_acos = forecast['acos'].mean()

            if avg_acos < market_p25_acos:
                # Gradually increase ACOS towards median
                adjustment_factor = market_median_acos / avg_acos
                forecast['acos'] = forecast['acos'] * min(adjustment_factor, 1.5)

                self.assumptions_log = log_assumption(
                    self.assumptions_log,
                    'ACOS_ADJUSTMENT',
                    f'ACOS adjusted from {avg_acos:.1f}% to ~{forecast["acos"].mean():.1f}% to match market',
                    avg_acos,
                    forecast['acos'].mean()
                )

        # Adjust price to market range
        if 'price' in forecast.columns and 'price_analysis' in market_stats:
            market_prices = self.market_analyzer.market_data['Price'].dropna().tolist()

            for i in range(len(forecast)):
                original_price = forecast['price'].iloc[i]
                clipped_price = clip_to_market_range(
                    original_price,
                    market_prices,
                    percentile_low=10,
                    percentile_high=90
                )

                if abs(clipped_price - original_price) > 0.01:
                    forecast.at[i, 'price'] = clipped_price

        # Smooth growth rates
        if 'units' in forecast.columns:
            forecast['units'] = self._smooth_growth(forecast['units'].values)

        # Adjust review rates
        if 'reviews_new' in forecast.columns and 'units' in forecast.columns:
            for i in range(len(forecast)):
                units = forecast['units'].iloc[i]
                # Apply realistic review rate: 1-3%
                realistic_reviews = int(units * 0.02)  # 2% rate
                forecast.at[i, 'reviews_new'] = min(
                    forecast['reviews_new'].iloc[i],
                    max(1, realistic_reviews)
                )

            # Recalculate cumulative reviews
            if 'reviews_cum' in forecast.columns:
                forecast['reviews_cum'] = forecast['reviews_new'].cumsum()

        # Recalculate derived metrics
        forecast = self._recalculate_metrics(forecast)

        return forecast

    def _smooth_growth(self, units: np.ndarray, window: int = 3) -> np.ndarray:
        """
        Smooth growth using moving average

        Args:
            units: Array of unit sales
            window: Smoothing window

        Returns:
            Smoothed array
        """
        if len(units) < window:
            return units

        smoothed = np.copy(units)

        for i in range(window, len(units)):
            smoothed[i] = np.mean(units[i - window:i])

        return smoothed

    def _recalculate_metrics(self, forecast: pd.DataFrame) -> pd.DataFrame:
        """Recalculate all derived metrics after adjustments"""

        # Recalculate revenue
        if 'price' in forecast.columns and 'units' in forecast.columns:
            forecast['revenue'] = forecast['price'] * forecast['units']

        # Recalculate PPC costs
        if 'acos' in forecast.columns and 'revenue' in forecast.columns:
            forecast['ppc_total'] = (forecast['revenue'] * forecast['acos']) / 100
            if 'units' in forecast.columns:
                forecast['ppc_per_unit'] = safe_divide(
                    forecast['ppc_total'],
                    forecast['units']
                )

        # Recalculate profit
        if all(col in forecast.columns for col in ['revenue', 'cogs', 'fees_total', 'ppc_total']):
            forecast['profit_total'] = (
                forecast['revenue'] -
                (forecast['cogs'] * forecast['units']) -
                forecast['fees_total'] -
                forecast['ppc_total']
            )

            if 'units' in forecast.columns:
                forecast['profit_per_unit'] = safe_divide(
                    forecast['profit_total'],
                    forecast['units']
                )

        # Recalculate ROI
        if 'profit_total' in forecast.columns and 'cogs' in forecast.columns and 'units' in forecast.columns:
            total_cost = forecast['cogs'] * forecast['units'] + forecast.get('ppc_total', 0)
            forecast['roi_month'] = safe_divide(forecast['profit_total'], total_cost) * 100

            # Cumulative ROI
            forecast['cumulative_profit'] = forecast['profit_total'].cumsum()
            forecast['cumulative_cost'] = total_cost.cumsum()
            forecast['roi_cumulative'] = safe_divide(
                forecast['cumulative_profit'],
                forecast['cumulative_cost']
            ) * 100

        return forecast
