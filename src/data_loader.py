"""
Data Loader - Load and parse Helium/Xray CSV files
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging
from pathlib import Path
from .utils import clean_numeric, validate_asin, logger

# Column mapping for enriched CSV
ENRICHED_COLUMNS = {
    # Product data
    'asin': 'ASIN',
    'brand': 'Brand',
    'title': 'Title',
    'parent_asin': 'Parent ASIN',
    'variations': 'Variations',

    # Market data
    'price': 'Price',
    'revenue': 'Revenue',
    'units': 'Units',
    'bsr': 'BSR',
    'review_count': 'Review Count',
    'rating': 'Rating',

    # Listing quality
    'images': 'Images',
    'a_plus_content': 'A+ Content',
    'videos': 'Videos',
    'questions_answered': 'Questions Answered',

    # Competition
    'active_sellers': 'Active Sellers',
    'sponsored_top_10': 'Sponsored in Top 10',
    'coupons': 'Coupons',
    'badges': 'Badges',

    # Costs/logistics
    'fees': 'Fees',
    'weight': 'Weight',
    'size_tier': 'Size Tier',
    'dimensions': 'Dimensions',
    'storage': 'Storage',

    # Meta
    'listing_age': 'Listing Age',
    'seller_type': 'Seller Type',
    'fulfillment': 'Fulfillment',
    'country': 'Country'
}


class DataLoader:
    """Load and process Helium/Xray data files"""

    def __init__(self):
        self.enriched_data = None
        self.projection_data = {}
        self.raw_data = None

    def load_enriched_csv(self, filepath: str) -> pd.DataFrame:
        """
        Load enriched CSV file with Helium/Xray data

        Args:
            filepath: Path to enriched CSV file

        Returns:
            DataFrame with enriched data
        """
        logger.info(f"Loading enriched CSV from {filepath}")

        try:
            # Read CSV with flexible column names
            df = pd.read_csv(filepath, encoding='utf-8-sig')

            # Store raw data
            self.raw_data = df.copy()

            # Normalize column names (case-insensitive, strip spaces)
            df.columns = df.columns.str.strip()

            # Clean numeric columns
            numeric_cols = [
                'price', 'revenue', 'units', 'bsr', 'review_count',
                'rating', 'fees', 'weight', 'storage', 'active_sellers'
            ]

            for col in df.columns:
                col_lower = col.lower()
                # Check if column matches any numeric field
                for numeric_col in numeric_cols:
                    if numeric_col in col_lower or col_lower in numeric_col:
                        df[col] = df[col].apply(clean_numeric)

            # Validate ASINs
            if 'ASIN' in df.columns:
                df['asin_valid'] = df['ASIN'].apply(validate_asin)
                invalid_count = (~df['asin_valid']).sum()
                if invalid_count > 0:
                    logger.warning(f"Found {invalid_count} invalid ASINs")

            self.enriched_data = df
            logger.info(f"Loaded {len(df)} products from enriched CSV")

            return df

        except FileNotFoundError:
            logger.error(f"File not found: {filepath}")
            raise
        except Exception as e:
            logger.error(f"Error loading enriched CSV: {e}")
            raise

    def load_projection_csv(self, filepath: str, variation_id: str) -> pd.DataFrame:
        """
        Load projection CSV for a specific variation

        Args:
            filepath: Path to projection CSV file
            variation_id: Variation identifier

        Returns:
            DataFrame with projection data
        """
        logger.info(f"Loading projection CSV for {variation_id} from {filepath}")

        try:
            df = pd.read_csv(filepath)

            # Ensure required columns exist
            required_cols = ['month', 'price', 'units', 'revenue', 'profit_total']
            missing_cols = [col for col in required_cols if col not in df.columns]

            if missing_cols:
                logger.warning(f"Missing columns in projection: {missing_cols}")

            self.projection_data[variation_id] = df
            logger.info(f"Loaded {len(df)} months of projection data")

            return df

        except FileNotFoundError:
            logger.error(f"Projection file not found: {filepath}")
            raise
        except Exception as e:
            logger.error(f"Error loading projection CSV: {e}")
            raise

    def load_all_projections(self, directory: str) -> Dict[str, pd.DataFrame]:
        """
        Load all projection CSV files from a directory

        Args:
            directory: Directory containing projection files

        Returns:
            Dictionary of variation_id -> DataFrame
        """
        logger.info(f"Loading all projection files from {directory}")

        projection_files = Path(directory).glob("variation_projection_*.csv")

        for filepath in projection_files:
            # Extract variation ID from filename
            # e.g., variation_projection_B08XYZ1234.csv -> B08XYZ1234
            variation_id = filepath.stem.replace('variation_projection_', '')

            try:
                self.load_projection_csv(str(filepath), variation_id)
            except Exception as e:
                logger.error(f"Failed to load projection for {variation_id}: {e}")

        logger.info(f"Loaded {len(self.projection_data)} projection files")

        return self.projection_data

    def get_product_by_asin(self, asin: str) -> Optional[pd.Series]:
        """
        Get product data by ASIN

        Args:
            asin: Product ASIN

        Returns:
            Product data as Series or None
        """
        if self.enriched_data is None:
            logger.error("No enriched data loaded")
            return None

        # Find by ASIN column (case-insensitive)
        asin_col = None
        for col in self.enriched_data.columns:
            if col.lower() == 'asin':
                asin_col = col
                break

        if asin_col is None:
            logger.error("ASIN column not found in data")
            return None

        matches = self.enriched_data[self.enriched_data[asin_col] == asin]

        if len(matches) == 0:
            logger.warning(f"No product found with ASIN {asin}")
            return None

        return matches.iloc[0]

    def get_products_by_category(self, category: str) -> pd.DataFrame:
        """
        Filter products by category

        Args:
            category: Category name or pattern

        Returns:
            Filtered DataFrame
        """
        if self.enriched_data is None:
            logger.error("No enriched data loaded")
            return pd.DataFrame()

        # Find category column
        category_col = None
        for col in self.enriched_data.columns:
            if 'category' in col.lower():
                category_col = col
                break

        if category_col is None:
            logger.warning("Category column not found")
            return self.enriched_data

        # Filter by category (case-insensitive)
        mask = self.enriched_data[category_col].str.contains(
            category, case=False, na=False
        )

        return self.enriched_data[mask]

    def get_summary_statistics(self) -> Dict:
        """
        Get summary statistics of loaded data

        Returns:
            Dictionary with summary stats
        """
        if self.enriched_data is None:
            return {}

        stats = {
            'total_products': len(self.enriched_data),
            'unique_brands': self.enriched_data['Brand'].nunique() if 'Brand' in self.enriched_data.columns else 0,
            'projections_loaded': len(self.projection_data)
        }

        # Price statistics
        if 'Price' in self.enriched_data.columns:
            prices = self.enriched_data['Price'].dropna()
            stats['price_min'] = prices.min()
            stats['price_max'] = prices.max()
            stats['price_median'] = prices.median()
            stats['price_mean'] = prices.mean()

        # Revenue statistics
        if 'Revenue' in self.enriched_data.columns:
            revenues = self.enriched_data['Revenue'].dropna()
            stats['revenue_total'] = revenues.sum()
            stats['revenue_median'] = revenues.median()
            stats['revenue_mean'] = revenues.mean()

        # Units statistics
        if 'Units' in self.enriched_data.columns:
            units = self.enriched_data['Units'].dropna()
            stats['units_total'] = units.sum()
            stats['units_median'] = units.median()
            stats['units_mean'] = units.mean()

        return stats

    def export_to_csv(self, df: pd.DataFrame, filepath: str):
        """
        Export DataFrame to CSV

        Args:
            df: DataFrame to export
            filepath: Output file path
        """
        try:
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
            logger.info(f"Data exported to {filepath}")
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            raise

    def get_variations_for_parent(self, parent_asin: str) -> pd.DataFrame:
        """
        Get all variations for a parent ASIN

        Args:
            parent_asin: Parent ASIN

        Returns:
            DataFrame with all variations
        """
        if self.enriched_data is None:
            return pd.DataFrame()

        # Find parent ASIN column
        parent_col = None
        for col in self.enriched_data.columns:
            if 'parent' in col.lower() and 'asin' in col.lower():
                parent_col = col
                break

        if parent_col is None:
            logger.warning("Parent ASIN column not found")
            return pd.DataFrame()

        return self.enriched_data[self.enriched_data[parent_col] == parent_asin]

    def detect_missing_data(self) -> Dict[str, List[str]]:
        """
        Detect products with missing critical data

        Returns:
            Dictionary of missing data by type
        """
        if self.enriched_data is None:
            return {}

        missing = {
            'no_price': [],
            'no_revenue': [],
            'no_units': [],
            'no_fees': [],
            'no_reviews': []
        }

        for idx, row in self.enriched_data.iterrows():
            asin = row.get('ASIN', f'row_{idx}')

            if 'Price' in row and (pd.isna(row['Price']) or row['Price'] == 0):
                missing['no_price'].append(asin)

            if 'Revenue' in row and (pd.isna(row['Revenue']) or row['Revenue'] == 0):
                missing['no_revenue'].append(asin)

            if 'Units' in row and (pd.isna(row['Units']) or row['Units'] == 0):
                missing['no_units'].append(asin)

            if 'Fees' in row and pd.isna(row['Fees']):
                missing['no_fees'].append(asin)

            if 'Review Count' in row and (pd.isna(row['Review Count']) or row['Review Count'] == 0):
                missing['no_reviews'].append(asin)

        # Log summary
        for key, asins in missing.items():
            if asins:
                logger.warning(f"{len(asins)} products with {key}")

        return missing
