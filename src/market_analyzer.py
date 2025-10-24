"""
Market Analyzer - Competitive market analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from scipy import stats
from sklearn.cluster import KMeans
import logging
from .utils import calculate_percentile, clean_numeric, safe_divide

logger = logging.getLogger(__name__)


class MarketAnalyzer:
    """Analyze competitive market data"""

    def __init__(self, market_data: pd.DataFrame):
        """
        Initialize Market Analyzer

        Args:
            market_data: DataFrame with market/competitor data
        """
        self.market_data = market_data
        self.clusters = {}
        self.statistics = {}

    def analyze_market(self) -> Dict:
        """
        Perform comprehensive market analysis

        Returns:
            Dictionary with market insights
        """
        logger.info("Starting market analysis...")

        analysis = {
            'price_analysis': self._analyze_prices(),
            'revenue_analysis': self._analyze_revenue(),
            'acos_analysis': self._analyze_acos(),
            'review_analysis': self._analyze_reviews(),
            'competition_analysis': self._analyze_competition(),
            'market_clusters': self._cluster_market(),
            'market_concentration': self._calculate_market_concentration()
        }

        self.statistics = analysis
        logger.info("Market analysis completed")

        return analysis

    def _analyze_prices(self) -> Dict:
        """Analyze price distribution"""

        if 'Price' not in self.market_data.columns:
            logger.warning("Price column not found")
            return {}

        prices = self.market_data['Price'].dropna()

        if len(prices) == 0:
            return {}

        return {
            'count': len(prices),
            'min': float(prices.min()),
            'max': float(prices.max()),
            'mean': float(prices.mean()),
            'median': float(prices.median()),
            'p25': float(calculate_percentile(prices.tolist(), 25)),
            'p50': float(calculate_percentile(prices.tolist(), 50)),
            'p75': float(calculate_percentile(prices.tolist(), 75)),
            'p90': float(calculate_percentile(prices.tolist(), 90)),
            'std': float(prices.std()),
            'coefficient_of_variation': float(safe_divide(prices.std(), prices.mean()))
        }

    def _analyze_revenue(self) -> Dict:
        """Analyze revenue distribution"""

        if 'Revenue' not in self.market_data.columns:
            logger.warning("Revenue column not found")
            return {}

        revenues = self.market_data['Revenue'].dropna()

        if len(revenues) == 0:
            return {}

        return {
            'count': len(revenues),
            'total': float(revenues.sum()),
            'min': float(revenues.min()),
            'max': float(revenues.max()),
            'mean': float(revenues.mean()),
            'median': float(revenues.median()),
            'p25': float(calculate_percentile(revenues.tolist(), 25)),
            'p50': float(calculate_percentile(revenues.tolist(), 50)),
            'p75': float(calculate_percentile(revenues.tolist(), 75)),
            'p90': float(calculate_percentile(revenues.tolist(), 90))
        }

    def _analyze_acos(self) -> Dict:
        """
        Analyze ACOS distribution

        Note: ACOS might not be directly in data, may need to calculate
        from PPC spend / Revenue
        """

        # Try to find ACOS column or calculate it
        acos_values = []

        if 'ACOS' in self.market_data.columns:
            acos_values = self.market_data['ACOS'].dropna().tolist()
        elif 'PPC Spend' in self.market_data.columns and 'Revenue' in self.market_data.columns:
            # Calculate ACOS = (PPC Spend / Revenue) * 100
            for idx, row in self.market_data.iterrows():
                ppc = clean_numeric(row.get('PPC Spend', 0))
                rev = clean_numeric(row.get('Revenue', 0))
                if rev > 0:
                    acos_values.append((ppc / rev) * 100)

        if not acos_values:
            logger.warning("Could not find or calculate ACOS")
            # Return realistic defaults based on industry standards
            return {
                'median': 25.0,
                'mean': 27.5,
                'p25': 18.0,
                'p75': 35.0,
                'p90': 45.0,
                'note': 'Using industry defaults'
            }

        return {
            'count': len(acos_values),
            'min': float(min(acos_values)),
            'max': float(max(acos_values)),
            'mean': float(np.mean(acos_values)),
            'median': float(np.median(acos_values)),
            'p25': float(calculate_percentile(acos_values, 25)),
            'p50': float(calculate_percentile(acos_values, 50)),
            'p75': float(calculate_percentile(acos_values, 75)),
            'p90': float(calculate_percentile(acos_values, 90))
        }

    def _analyze_reviews(self) -> Dict:
        """Analyze review counts and ratings"""

        review_col = None
        rating_col = None

        # Find review columns (flexible naming)
        for col in self.market_data.columns:
            if 'review' in col.lower() and 'count' in col.lower():
                review_col = col
            if 'rating' in col.lower():
                rating_col = col

        analysis = {}

        if review_col:
            reviews = self.market_data[review_col].dropna()
            if len(reviews) > 0:
                analysis['review_count'] = {
                    'median': float(reviews.median()),
                    'mean': float(reviews.mean()),
                    'p25': float(calculate_percentile(reviews.tolist(), 25)),
                    'p75': float(calculate_percentile(reviews.tolist(), 75)),
                    'p90': float(calculate_percentile(reviews.tolist(), 90))
                }

        if rating_col:
            ratings = self.market_data[rating_col].dropna()
            if len(ratings) > 0:
                analysis['rating'] = {
                    'median': float(ratings.median()),
                    'mean': float(ratings.mean()),
                    'min': float(ratings.min()),
                    'max': float(ratings.max())
                }

        return analysis

    def _analyze_competition(self) -> Dict:
        """Analyze competition intensity"""

        sellers_col = None
        for col in self.market_data.columns:
            if 'seller' in col.lower() and 'active' in col.lower():
                sellers_col = col
                break

        if not sellers_col:
            logger.warning("Active sellers column not found")
            return {}

        sellers = self.market_data[sellers_col].dropna()

        if len(sellers) == 0:
            return {}

        return {
            'median_sellers': float(sellers.median()),
            'mean_sellers': float(sellers.mean()),
            'max_sellers': float(sellers.max()),
            'p75_sellers': float(calculate_percentile(sellers.tolist(), 75)),
            'competition_level': self._classify_competition_level(sellers.median())
        }

    def _classify_competition_level(self, median_sellers: float) -> str:
        """Classify competition level"""

        if median_sellers < 5:
            return "Low"
        elif median_sellers < 15:
            return "Medium"
        elif median_sellers < 30:
            return "High"
        else:
            return "Very High"

    def _cluster_market(self) -> Dict:
        """
        Cluster market into segments (Premium, Mid-range, Budget, etc.)
        """

        # Select features for clustering
        features = []
        feature_names = []

        if 'Price' in self.market_data.columns:
            features.append(self.market_data['Price'].fillna(0))
            feature_names.append('Price')

        if 'Revenue' in self.market_data.columns:
            features.append(self.market_data['Revenue'].fillna(0))
            feature_names.append('Revenue')

        if len(features) < 2:
            logger.warning("Not enough features for clustering")
            return {}

        # Create feature matrix
        X = np.column_stack(features)

        # Normalize features
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)

        # Perform K-means clustering (4 clusters: Budget, Mid, Premium, Luxury)
        try:
            kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
            labels = kmeans.fit_predict(X_scaled)

            # Add cluster labels to data
            self.market_data['cluster'] = labels

            # Analyze each cluster
            clusters = {}
            cluster_names = ['Budget', 'Mid-Range', 'Premium', 'Luxury']

            # Sort clusters by average price
            cluster_avg_price = []
            for i in range(4):
                cluster_mask = labels == i
                avg_price = self.market_data[cluster_mask]['Price'].mean()
                cluster_avg_price.append((i, avg_price))

            cluster_avg_price.sort(key=lambda x: x[1])

            for rank, (cluster_id, _) in enumerate(cluster_avg_price):
                cluster_mask = labels == cluster_id
                cluster_data = self.market_data[cluster_mask]

                clusters[cluster_names[rank]] = {
                    'count': int(cluster_mask.sum()),
                    'avg_price': float(cluster_data['Price'].mean()),
                    'avg_revenue': float(cluster_data['Revenue'].mean()) if 'Revenue' in cluster_data.columns else 0,
                    'price_range': {
                        'min': float(cluster_data['Price'].min()),
                        'max': float(cluster_data['Price'].max())
                    }
                }

            self.clusters = clusters
            logger.info(f"Identified {len(clusters)} market clusters")

            return clusters

        except Exception as e:
            logger.error(f"Error during clustering: {e}")
            return {}

    def _calculate_market_concentration(self) -> Dict:
        """Calculate market concentration (Herfindahl-Hirschman Index)"""

        if 'Revenue' not in self.market_data.columns:
            return {}

        revenues = self.market_data['Revenue'].dropna()

        if len(revenues) == 0:
            return {}

        total_revenue = revenues.sum()

        if total_revenue == 0:
            return {}

        # Calculate market shares
        market_shares = revenues / total_revenue

        # Calculate HHI (sum of squared market shares)
        hhi = (market_shares ** 2).sum() * 10000  # Multiply by 10000 for standard HHI scale

        # Classify market concentration
        if hhi < 1500:
            concentration = "Low (Competitive)"
        elif hhi < 2500:
            concentration = "Moderate"
        else:
            concentration = "High (Concentrated)"

        # Calculate CR4 (Concentration Ratio - top 4 players)
        top4_share = market_shares.nlargest(4).sum()

        return {
            'hhi': float(hhi),
            'concentration_level': concentration,
            'top4_market_share': float(top4_share * 100),
            'number_of_players': len(revenues)
        }

    def get_market_benchmarks(self, product_data: Dict) -> Dict:
        """
        Get market benchmarks for a specific product

        Args:
            product_data: Product data dictionary

        Returns:
            Benchmarks comparison
        """

        price = product_data.get('price', 0)
        revenue = product_data.get('revenue', 0)

        benchmarks = {}

        # Price benchmark
        if 'price_analysis' in self.statistics:
            price_stats = self.statistics['price_analysis']
            benchmarks['price_percentile'] = self._calculate_percentile_rank(
                price,
                self.market_data['Price'].dropna().tolist()
            )
            benchmarks['price_vs_median'] = safe_divide(price, price_stats.get('median', 1))

        # Revenue benchmark
        if 'revenue_analysis' in self.statistics:
            rev_stats = self.statistics['revenue_analysis']
            benchmarks['revenue_percentile'] = self._calculate_percentile_rank(
                revenue,
                self.market_data['Revenue'].dropna().tolist()
            )
            benchmarks['revenue_vs_median'] = safe_divide(revenue, rev_stats.get('median', 1))

        return benchmarks

    def _calculate_percentile_rank(self, value: float, data_list: List[float]) -> float:
        """Calculate percentile rank of a value"""

        if not data_list or value == 0:
            return 0.0

        below = sum(1 for x in data_list if x < value)
        equal = sum(1 for x in data_list if x == value)

        percentile = ((below + 0.5 * equal) / len(data_list)) * 100

        return percentile

    def identify_market_gaps(self) -> List[Dict]:
        """
        Identify potential market gaps or opportunities

        Returns:
            List of identified gaps
        """

        gaps = []

        # Price gap analysis
        if 'Price' in self.market_data.columns:
            prices = sorted(self.market_data['Price'].dropna())

            # Look for price gaps (where next price is >20% higher)
            for i in range(len(prices) - 1):
                current = prices[i]
                next_price = prices[i + 1]

                if next_price > current * 1.2:  # 20% gap
                    gaps.append({
                        'type': 'price_gap',
                        'price_range': (float(current), float(next_price)),
                        'opportunity': f'Underserved price point around ${(current + next_price) / 2:.2f}'
                    })

        # Review gap analysis
        review_col = None
        for col in self.market_data.columns:
            if 'review' in col.lower() and 'count' in col.lower():
                review_col = col
                break

        if review_col:
            low_review_products = self.market_data[
                self.market_data[review_col] < 50
            ]

            if len(low_review_products) > len(self.market_data) * 0.3:
                gaps.append({
                    'type': 'review_gap',
                    'opportunity': 'Many products with <50 reviews - opportunity to build trust quickly'
                })

        logger.info(f"Identified {len(gaps)} market gaps")

        return gaps
