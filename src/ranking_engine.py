"""
Ranking Engine - Final ranking and scoring system
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class RankingEngine:
    """
    Rank products based on multi-factor scoring

    Scoring formula (as per spec):
    Total Score = 0.45 * ROI_36M + 0.25 * Realism_Score + 0.15 * Investor_Sexiness + 0.15 * USP_Novelty
    """

    def __init__(self):
        """Initialize Ranking Engine"""
        self.weights = {
            'roi_36m': 0.45,
            'realism_score': 0.25,
            'investor_sexiness': 0.15,
            'usp_novelty': 0.15
        }

    def calculate_total_score(
        self,
        roi_36m: float,
        realism_score: float,
        investor_sexiness: float,
        usp_novelty: float
    ) -> float:
        """
        Calculate weighted total score

        Args:
            roi_36m: ROI over 36 months (normalized 0-100)
            realism_score: Realism score (0-100)
            investor_sexiness: Investor appeal score (0-100)
            usp_novelty: USP novelty score (0-100)

        Returns:
            Total score (0-100)
        """

        total = (
            self.weights['roi_36m'] * roi_36m +
            self.weights['realism_score'] * realism_score +
            self.weights['investor_sexiness'] * investor_sexiness +
            self.weights['usp_novelty'] * usp_novelty
        )

        return min(100, max(0, total))

    def normalize_roi_36m(self, roi_36m: float) -> float:
        """
        Normalize ROI to 0-100 scale

        Args:
            roi_36m: Cumulative ROI over 36 months (percentage)

        Returns:
            Normalized score 0-100
        """

        # ROI benchmarks:
        # 0% = 0 points
        # 50% = 50 points
        # 100% = 75 points
        # 200%+ = 100 points

        if roi_36m <= 0:
            return 0

        if roi_36m >= 200:
            return 100

        # Linear scaling from 0-200% ROI to 0-100 score
        # with diminishing returns above 100%
        if roi_36m <= 100:
            return roi_36m * 0.75
        else:
            # Above 100%: slower increase
            return 75 + ((roi_36m - 100) * 0.25)

    def rank_products(
        self,
        products: List[Dict]
    ) -> pd.DataFrame:
        """
        Rank all products by total score

        Args:
            products: List of product dictionaries with scores

        Returns:
            DataFrame with ranked products
        """

        logger.info(f"Ranking {len(products)} products...")

        ranked_data = []

        for product in products:
            # Extract scores
            roi_36m = product.get('roi_36m', 0)
            realism_score = product.get('realism_score', 0)
            investor_sexiness = product.get('investor_sexiness', 0)
            usp_novelty = product.get('usp_novelty', 0)

            # Normalize ROI
            roi_normalized = self.normalize_roi_36m(roi_36m)

            # Calculate total score
            total_score = self.calculate_total_score(
                roi_normalized,
                realism_score,
                investor_sexiness,
                usp_novelty * 100  # Convert 0-1 to 0-100
            )

            ranked_data.append({
                'asin': product.get('asin', 'N/A'),
                'title': product.get('title', 'N/A'),
                'brand': product.get('brand', 'N/A'),
                'price': product.get('price', 0),
                'roi_36m': roi_36m,
                'roi_normalized': roi_normalized,
                'realism_score': realism_score,
                'investor_sexiness': investor_sexiness,
                'usp_novelty': usp_novelty,
                'total_score': total_score,
                'total_revenue_36m': product.get('total_revenue_36m', 0),
                'total_profit_36m': product.get('total_profit_36m', 0),
                'usp_formula': product.get('usp_formula', 'N/A')
            })

        # Create DataFrame
        df = pd.DataFrame(ranked_data)

        # Sort by total score descending
        df = df.sort_values('total_score', ascending=False).reset_index(drop=True)

        # Add rank
        df.insert(0, 'rank', range(1, len(df) + 1))

        logger.info(f"Ranking completed. Top score: {df['total_score'].max():.1f}")

        return df

    def get_top_n(
        self,
        ranked_df: pd.DataFrame,
        n: int = 4,
        min_score: float = 60.0
    ) -> pd.DataFrame:
        """
        Get top N products that meet minimum score threshold

        Args:
            ranked_df: Ranked products DataFrame
            n: Number of top products to return
            min_score: Minimum total score threshold

        Returns:
            DataFrame with top N products
        """

        # Filter by minimum score
        qualified = ranked_df[ranked_df['total_score'] >= min_score]

        if len(qualified) == 0:
            logger.warning(f"No products meet minimum score of {min_score}")
            return pd.DataFrame()

        # Get top N
        top_n = qualified.head(n)

        logger.info(f"Selected top {len(top_n)} products (min score: {min_score})")

        return top_n

    def identify_sexy_products(
        self,
        ranked_df: pd.DataFrame,
        top_n: int = 4
    ) -> Tuple[pd.DataFrame, str]:
        """
        Identify truly 'sexy' products worth pursuing

        Args:
            ranked_df: Ranked products DataFrame
            top_n: Target number of top products

        Returns:
            Tuple of (top products DataFrame, message)
        """

        # Criteria for 'sexy' products:
        # 1. Total score >= 70
        # 2. Realism score >= 70
        # 3. ROI >= 50%
        # 4. USP novelty >= 0.3

        sexy_criteria = (
            (ranked_df['total_score'] >= 70) &
            (ranked_df['realism_score'] >= 70) &
            (ranked_df['roi_36m'] >= 50) &
            (ranked_df['usp_novelty'] >= 0.3)
        )

        sexy_products = ranked_df[sexy_criteria]

        if len(sexy_products) == 0:
            message = "⚠️ נמצאו פחות מ-4 וריאציות סקסיות אמיתיות. אין מוצרים שעומדים בכל הקריטריונים."
            logger.warning("No truly sexy products found")
            return pd.DataFrame(), message

        elif len(sexy_products) < top_n:
            message = f"⚠️ נמצאו רק {len(sexy_products)} וריאציות סקסיות אמיתיות (מתוך {top_n} מבוקשות)."
            logger.warning(f"Only {len(sexy_products)} sexy products found")
            return sexy_products.head(top_n), message

        else:
            message = f"✅ נמצאו {min(len(sexy_products), top_n)} וריאציות סקסיות אמיתיות!"
            logger.info(f"Found {len(sexy_products)} sexy products")
            return sexy_products.head(top_n), message

    def generate_ranking_report(
        self,
        ranked_df: pd.DataFrame,
        top_n: int = 4
    ) -> Dict:
        """
        Generate comprehensive ranking report

        Args:
            ranked_df: Ranked products DataFrame
            top_n: Number of top products to highlight

        Returns:
            Report dictionary
        """

        if len(ranked_df) == 0:
            return {
                'total_products': 0,
                'top_products': [],
                'message': 'No products to rank'
            }

        top_products, message = self.identify_sexy_products(ranked_df, top_n)

        report = {
            'total_products': len(ranked_df),
            'products_analyzed': len(ranked_df),
            'sexy_products_found': len(top_products),
            'message': message,
            'top_products': top_products.to_dict('records') if len(top_products) > 0 else [],
            'statistics': {
                'avg_total_score': float(ranked_df['total_score'].mean()),
                'avg_roi_36m': float(ranked_df['roi_36m'].mean()),
                'avg_realism': float(ranked_df['realism_score'].mean()),
                'avg_investor_sexiness': float(ranked_df['investor_sexiness'].mean()),
                'avg_usp_novelty': float(ranked_df['usp_novelty'].mean()),
                'max_score': float(ranked_df['total_score'].max()),
                'min_score': float(ranked_df['total_score'].min())
            }
        }

        return report

    def export_ranking(
        self,
        ranked_df: pd.DataFrame,
        filepath: str,
        include_all: bool = True
    ):
        """
        Export ranking to CSV

        Args:
            ranked_df: Ranked products DataFrame
            filepath: Output file path
            include_all: Include all products or just top products
        """

        try:
            if include_all:
                ranked_df.to_csv(filepath, index=False)
            else:
                top_products, _ = self.identify_sexy_products(ranked_df)
                top_products.to_csv(filepath, index=False)

            logger.info(f"Ranking exported to {filepath}")

        except Exception as e:
            logger.error(f"Error exporting ranking: {e}")
            raise

    def create_comparison_chart_data(
        self,
        top_products: pd.DataFrame
    ) -> Dict:
        """
        Create data for comparison charts

        Args:
            top_products: Top products DataFrame

        Returns:
            Chart data dictionary
        """

        if len(top_products) == 0:
            return {}

        chart_data = {
            'products': top_products['title'].tolist(),
            'total_scores': top_products['total_score'].tolist(),
            'roi_scores': top_products['roi_normalized'].tolist(),
            'realism_scores': top_products['realism_score'].tolist(),
            'investor_scores': top_products['investor_sexiness'].tolist(),
            'usp_scores': (top_products['usp_novelty'] * 100).tolist(),
            'revenue_36m': top_products['total_revenue_36m'].tolist(),
            'profit_36m': top_products['total_profit_36m'].tolist()
        }

        return chart_data
