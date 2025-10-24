"""
AI Research Module - Fill missing data using LLM APIs
"""

import json
import os
from typing import Dict, Optional, Literal
import logging
from anthropic import Anthropic
import openai

logger = logging.getLogger(__name__)

LLMProvider = Literal["openai", "claude"]


class AIResearcher:
    """Use LLM to research and estimate missing product data"""

    def __init__(
        self,
        provider: LLMProvider = "openai",
        api_key: Optional[str] = None
    ):
        """
        Initialize AI Researcher

        Args:
            provider: LLM provider ("openai" or "claude")
            api_key: API key (if None, uses environment variables)
        """
        self.provider = provider

        if provider == "openai":
            openai.api_key = api_key or os.getenv("OPENAI_API_KEY")
            self.model = "gpt-4o-mini"
        elif provider == "claude":
            self.client = Anthropic(api_key=api_key or os.getenv("ANTHROPIC_API_KEY"))
            self.model = "claude-3-5-sonnet-20241022"
        else:
            raise ValueError(f"Unsupported provider: {provider}")

        logger.info(f"AIResearcher initialized with provider: {provider}")

    def estimate_missing_data(
        self,
        product_title: str,
        product_data: Dict,
        competitor_data: Optional[Dict] = None
    ) -> Dict:
        """
        Estimate missing product data using LLM

        Args:
            product_title: Product title
            product_data: Existing product data
            competitor_data: Optional competitor data for context

        Returns:
            Dictionary with estimated values and rationale
        """
        logger.info(f"Estimating missing data for: {product_title[:50]}...")

        # Build prompt
        prompt = self._build_estimation_prompt(
            product_title,
            product_data,
            competitor_data
        )

        try:
            # Call LLM
            response = self._call_llm(prompt)

            # Parse response
            estimated_data = self._parse_estimation_response(response)

            logger.info(f"Estimation completed with confidence: {estimated_data.get('confidence', 0):.2f}")

            return estimated_data

        except Exception as e:
            logger.error(f"Error estimating data: {e}")
            return {
                'cogs_estimate': 0,
                'patent_flag': False,
                'category': 'Unknown',
                'ppc_initial_budget': 500,
                'acos_cap': 30,
                'rationale': f'Error during estimation: {str(e)}',
                'confidence': 0.0
            }

    def _build_estimation_prompt(
        self,
        product_title: str,
        product_data: Dict,
        competitor_data: Optional[Dict]
    ) -> str:
        """Build prompt for LLM estimation"""

        prompt = f"""You are a market research analyst for Amazon products. Analyze the following product and provide realistic estimates for missing data.

**Product Information:**
- Title: {product_title}
- Price: ${product_data.get('price', 'N/A')}
- Revenue: ${product_data.get('revenue', 'N/A')}
- Units Sold: {product_data.get('units', 'N/A')}
- Reviews: {product_data.get('review_count', 'N/A')}
- Rating: {product_data.get('rating', 'N/A')}
- BSR: {product_data.get('bsr', 'N/A')}
- Brand: {product_data.get('brand', 'N/A')}
"""

        if competitor_data:
            prompt += f"""
**Competitor Market Data:**
- Average Price: ${competitor_data.get('avg_price', 'N/A')}
- Average ACOS: {competitor_data.get('avg_acos', 'N/A')}%
- Average Revenue: ${competitor_data.get('avg_revenue', 'N/A')}
- Average Units: {competitor_data.get('avg_units', 'N/A')}
"""

        prompt += """
**Please provide the following estimates in JSON format:**

1. **cogs_estimate** (number): Estimated Cost of Goods Sold per unit in USD. Be realistic based on the product type and price point.

2. **patent_flag** (boolean): Does this product potentially have patented components or unique intellectual property?

3. **category** (string): Primary product category (e.g., "Health & Personal Care", "Home & Kitchen", "Sports & Outdoors")

4. **ppc_initial_budget** (number): Realistic initial monthly PPC budget in USD to launch this product (considering competition and price point)

5. **acos_cap** (number): Maximum sustainable ACOS (Advertising Cost of Sale) percentage to maintain profitability

6. **rationale** (string): Brief explanation (2-3 sentences) of your estimates based on market analysis

7. **confidence** (number): Your confidence level in these estimates (0.0 to 1.0)

**IMPORTANT:**
- Base estimates on REAL market data and product type
- COGS is typically 20-40% of retail price for most products
- PPC budgets should be $300-$3000 for new product launches
- ACOS cap should be 15-35% depending on margins
- Confidence should be lower (<0.6) if critical data is missing

Return ONLY valid JSON, no other text:
"""

        return prompt

    def _call_llm(self, prompt: str) -> str:
        """Call LLM API"""

        if self.provider == "openai":
            response = openai.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise market research analyst. Return only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=1000
            )
            return response.choices[0].message.content

        elif self.provider == "claude":
            response = self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                temperature=0.3,
                system="You are a precise market research analyst. Return only valid JSON.",
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            return response.content[0].text

    def _parse_estimation_response(self, response: str) -> Dict:
        """Parse LLM response into structured data"""

        try:
            # Try to extract JSON from response
            # Handle cases where LLM includes markdown code blocks
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()

            data = json.loads(response)

            # Validate and set defaults
            return {
                'cogs_estimate': float(data.get('cogs_estimate', 0)),
                'patent_flag': bool(data.get('patent_flag', False)),
                'category': str(data.get('category', 'Unknown')),
                'ppc_initial_budget': float(data.get('ppc_initial_budget', 500)),
                'acos_cap': float(data.get('acos_cap', 30)),
                'rationale': str(data.get('rationale', 'No rationale provided')),
                'confidence': float(data.get('confidence', 0.5))
            }

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.debug(f"Response was: {response}")

            # Return default values
            return {
                'cogs_estimate': 0,
                'patent_flag': False,
                'category': 'Unknown',
                'ppc_initial_budget': 500,
                'acos_cap': 30,
                'rationale': 'Failed to parse LLM response',
                'confidence': 0.0
            }

    def research_usp_formula(
        self,
        product_title: str,
        competitor_formulas: list,
        market_gaps: Dict
    ) -> Dict:
        """
        Research and suggest unique product formula/USP

        Args:
            product_title: Product title
            competitor_formulas: List of competitor formulas
            market_gaps: Identified market gaps

        Returns:
            Dictionary with USP suggestion
        """
        logger.info(f"Researching USP for: {product_title[:50]}...")

        prompt = f"""You are a product development expert specializing in Amazon FBA products.

**Product:** {product_title}

**Competitor Formulas:**
{json.dumps(competitor_formulas, indent=2)}

**Market Gaps Identified:**
{json.dumps(market_gaps, indent=2)}

**Task:** Suggest a unique product formula or USP (Unique Selling Proposition) that:
1. Differentiates from competitors
2. Fills a market gap
3. Is realistic to manufacture
4. Has proven demand indicators

**Provide the following in JSON format:**

1. **usp_formula** (string): Detailed formula or unique feature combination
2. **target_audience** (string): Specific target customer segment
3. **rationale** (string): Why this will succeed (2-4 sentences with market proof)
4. **expected_margin_improvement** (number): Expected margin improvement vs competitors (0.0 to 1.0)
5. **manufacturing_complexity** (string): "low", "medium", or "high"
6. **confidence** (number): Confidence in success (0.0 to 1.0)

Return ONLY valid JSON:
"""

        try:
            response = self._call_llm(prompt)
            usp_data = self._parse_usp_response(response)

            logger.info(f"USP research completed with confidence: {usp_data.get('confidence', 0):.2f}")

            return usp_data

        except Exception as e:
            logger.error(f"Error researching USP: {e}")
            return {
                'usp_formula': 'Standard formula',
                'target_audience': 'General market',
                'rationale': f'Error during USP research: {str(e)}',
                'expected_margin_improvement': 0.0,
                'manufacturing_complexity': 'medium',
                'confidence': 0.0
            }

    def _parse_usp_response(self, response: str) -> Dict:
        """Parse USP research response"""

        try:
            # Extract JSON
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()

            data = json.loads(response)

            return {
                'usp_formula': str(data.get('usp_formula', 'Standard formula')),
                'target_audience': str(data.get('target_audience', 'General market')),
                'rationale': str(data.get('rationale', 'No rationale provided')),
                'expected_margin_improvement': float(data.get('expected_margin_improvement', 0.0)),
                'manufacturing_complexity': str(data.get('manufacturing_complexity', 'medium')),
                'confidence': float(data.get('confidence', 0.5))
            }

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse USP JSON response: {e}")

            return {
                'usp_formula': 'Standard formula',
                'target_audience': 'General market',
                'rationale': 'Failed to parse LLM response',
                'expected_margin_improvement': 0.0,
                'manufacturing_complexity': 'medium',
                'confidence': 0.0
            }
