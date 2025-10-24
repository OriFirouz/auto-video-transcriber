"""
USP Generator - Identify and generate unique selling propositions
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging
from collections import Counter
import re
from .ai_research import AIResearcher
from .market_analyzer import MarketAnalyzer

logger = logging.getLogger(__name__)


class USPGenerator:
    """Generate and analyze unique selling propositions"""

    def __init__(
        self,
        market_analyzer: MarketAnalyzer,
        ai_researcher: Optional[AIResearcher] = None
    ):
        """
        Initialize USP Generator

        Args:
            market_analyzer: MarketAnalyzer instance
            ai_researcher: Optional AIResearcher for advanced USP generation
        """
        self.market_analyzer = market_analyzer
        self.ai_researcher = ai_researcher

    def analyze_competitor_formulas(self) -> Dict:
        """
        Analyze competitor product formulas and features

        Returns:
            Dictionary with formula analysis
        """
        logger.info("Analyzing competitor formulas...")

        market_data = self.market_analyzer.market_data

        if 'Title' not in market_data.columns:
            logger.warning("Title column not found for formula analysis")
            return {}

        # Extract features from titles
        all_features = []

        for title in market_data['Title']:
            if pd.isna(title):
                continue

            features = self._extract_features_from_title(str(title))
            all_features.extend(features)

        # Count feature frequency
        feature_counts = Counter(all_features)

        # Identify common vs rare features
        total_products = len(market_data)
        common_features = {
            feature: count
            for feature, count in feature_counts.items()
            if count >= total_products * 0.3  # Present in >30% of products
        }

        rare_features = {
            feature: count
            for feature, count in feature_counts.items()
            if count < total_products * 0.1  # Present in <10% of products
        }

        logger.info(f"Found {len(common_features)} common features, {len(rare_features)} rare features")

        return {
            'all_features': dict(feature_counts),
            'common_features': common_features,
            'rare_features': rare_features,
            'total_products_analyzed': total_products
        }

    def _extract_features_from_title(self, title: str) -> List[str]:
        """Extract product features from title"""

        # Common supplement/product keywords to extract
        keywords = [
            'organic', 'natural', 'vegan', 'gluten-free', 'non-gmo',
            'bioavailable', 'chelated', 'methylated', 'patented',
            'time-release', 'extended-release', 'fast-acting',
            'pharmaceutical-grade', 'tested', 'certified',
            'sugar-free', 'allergen-free', 'soy-free', 'dairy-free',
            'extra strength', 'maximum strength', 'triple strength',
            'absorbable', 'bioavailable', 'liposomal',
            'antioxidant', 'anti-inflammatory', 'immune support',
            'energy', 'focus', 'sleep', 'recovery', 'performance'
        ]

        title_lower = title.lower()
        found_features = []

        for keyword in keywords:
            if keyword in title_lower:
                found_features.append(keyword)

        # Extract dosages (e.g., "1000mg", "500 mg")
        dosages = re.findall(r'\d+\s?mg|\d+\s?mcg|\d+\s?iu', title_lower)
        found_features.extend(dosages)

        return found_features

    def identify_market_gaps(self) -> List[Dict]:
        """
        Identify market gaps and opportunities

        Returns:
            List of identified gaps
        """
        logger.info("Identifying market gaps...")

        gaps = []

        # Use market analyzer to find gaps
        analyzer_gaps = self.market_analyzer.identify_market_gaps()
        gaps.extend(analyzer_gaps)

        # Feature combination gaps
        formula_analysis = self.analyze_competitor_formulas()

        if formula_analysis:
            common_features = formula_analysis.get('common_features', {})
            rare_features = formula_analysis.get('rare_features', {})

            # Look for popular features not commonly combined
            if len(common_features) >= 2:
                common_list = list(common_features.keys())

                # Suggest combining popular features
                for i in range(len(common_list)):
                    for j in range(i + 1, min(i + 3, len(common_list))):
                        feature1 = common_list[i]
                        feature2 = common_list[j]

                        gaps.append({
                            'type': 'feature_combination',
                            'features': [feature1, feature2],
                            'opportunity': f'Combine {feature1} + {feature2} for differentiation'
                        })

        logger.info(f"Identified {len(gaps)} market gaps")

        return gaps

    def generate_usp_recommendation(
        self,
        product_data: Dict,
        market_gaps: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Generate USP recommendation for a product

        Args:
            product_data: Product information
            market_gaps: Optional market gaps (auto-identified if None)

        Returns:
            USP recommendation dictionary
        """
        logger.info(f"Generating USP for product: {product_data.get('title', 'unknown')[:50]}...")

        if market_gaps is None:
            market_gaps = self.identify_market_gaps()

        # If AI researcher is available, use it for advanced USP generation
        if self.ai_researcher:
            return self._generate_ai_usp(product_data, market_gaps)
        else:
            return self._generate_rule_based_usp(product_data, market_gaps)

    def _generate_ai_usp(
        self,
        product_data: Dict,
        market_gaps: List[Dict]
    ) -> Dict:
        """Generate USP using AI researcher"""

        # Analyze competitor formulas
        formula_analysis = self.analyze_competitor_formulas()
        competitor_formulas = list(formula_analysis.get('common_features', {}).keys())[:10]

        # Call AI researcher
        usp_data = self.ai_researcher.research_usp_formula(
            product_title=product_data.get('title', ''),
            competitor_formulas=competitor_formulas,
            market_gaps={'gaps': market_gaps}
        )

        # Add novelty score
        usp_data['novelty_score'] = self._calculate_novelty_score(
            usp_data.get('usp_formula', ''),
            formula_analysis
        )

        return usp_data

    def _generate_rule_based_usp(
        self,
        product_data: Dict,
        market_gaps: List[Dict]
    ) -> Dict:
        """Generate USP using rule-based approach"""

        formula_analysis = self.analyze_competitor_formulas()

        # Find rare features that could be leveraged
        rare_features = formula_analysis.get('rare_features', {})

        if rare_features:
            # Pick top 2-3 rare features
            top_rare = sorted(
                rare_features.items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]

            usp_formula = ' + '.join([f[0] for f in top_rare])
            target_audience = "Health-conscious consumers seeking premium quality"
            rationale = f"Combines rare features ({', '.join([f[0] for f in top_rare])}) not commonly found together in the market"

        else:
            # Default USP
            usp_formula = "Enhanced formula with premium ingredients"
            target_audience = "General health & wellness market"
            rationale = "Standard formulation with quality focus"

        novelty_score = self._calculate_novelty_score(
            usp_formula,
            formula_analysis
        )

        return {
            'usp_formula': usp_formula,
            'target_audience': target_audience,
            'rationale': rationale,
            'expected_margin_improvement': min(0.15, novelty_score * 0.3),
            'manufacturing_complexity': 'medium',
            'confidence': 0.6,
            'novelty_score': novelty_score
        }

    def _calculate_novelty_score(
        self,
        formula: str,
        formula_analysis: Dict
    ) -> float:
        """
        Calculate how novel/unique a formula is

        Args:
            formula: Formula string
            formula_analysis: Analysis of competitor formulas

        Returns:
            Novelty score 0.0-1.0
        """

        if not formula or not formula_analysis:
            return 0.5

        common_features = formula_analysis.get('common_features', {})
        all_features = formula_analysis.get('all_features', {})

        formula_lower = formula.lower()

        # Check how many common features are in this formula
        common_count = sum(
            1 for feature in common_features
            if feature in formula_lower
        )

        # Check for rare/unique elements
        rare_count = 0
        for feature in all_features:
            if feature in formula_lower and all_features[feature] <= 2:
                rare_count += 1

        # Calculate novelty
        # High novelty = few common features + more rare features
        if len(common_features) > 0:
            commonality = common_count / len(common_features)
        else:
            commonality = 0

        novelty = 1.0 - (commonality * 0.7) + (rare_count * 0.1)

        return min(1.0, max(0.0, novelty))

    def calculate_investor_sexiness_score(
        self,
        product_data: Dict,
        usp_data: Dict,
        forecast_data: pd.DataFrame
    ) -> float:
        """
        Calculate 'investor sexiness' score

        Args:
            product_data: Product information
            usp_data: USP recommendation
            forecast_data: 36-month forecast

        Returns:
            Score 0-100
        """

        score = 0.0

        # 1. Market size / TAM (Total Addressable Market)
        # Higher revenue potential = more attractive
        total_revenue_36m = forecast_data['revenue'].sum() if 'revenue' in forecast_data.columns else 0

        if total_revenue_36m > 5000000:  # >$5M in 3 years
            score += 25
        elif total_revenue_36m > 2000000:  # >$2M
            score += 20
        elif total_revenue_36m > 1000000:  # >$1M
            score += 15
        else:
            score += 10

        # 2. Profitability / Margins
        total_profit_36m = forecast_data['profit_total'].sum() if 'profit_total' in forecast_data.columns else 0

        if total_revenue_36m > 0:
            margin = (total_profit_36m / total_revenue_36m) * 100

            if margin > 30:
                score += 25
            elif margin > 20:
                score += 20
            elif margin > 15:
                score += 15
            else:
                score += 10

        # 3. Uniqueness / IP potential
        novelty = usp_data.get('novelty_score', 0.5)
        patent_flag = product_data.get('patent_flag', False)

        if patent_flag:
            score += 20
        else:
            score += novelty * 20

        # 4. Scalability
        # Check if growth is sustainable
        if 'units' in forecast_data.columns:
            early_units = forecast_data['units'].iloc[:6].mean()
            late_units = forecast_data['units'].iloc[-6:].mean()

            if late_units > early_units * 3:  # 3x growth
                score += 15
            elif late_units > early_units * 2:  # 2x growth
                score += 10
            else:
                score += 5

        # 5. Competitive moat
        complexity = usp_data.get('manufacturing_complexity', 'medium')

        if complexity == 'high':
            score += 15  # Harder to copy
        elif complexity == 'medium':
            score += 10
        else:
            score += 5

        logger.info(f"Investor sexiness score: {score:.1f}/100")

        return min(100, score)
