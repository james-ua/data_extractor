"""Category mapping module for relabeling categories."""

import json
from pathlib import Path
from typing import Dict, Optional
import pandas as pd


class CategoryMapper:
    """Map and relabel categories in financial data."""

    def __init__(self, mappings_file: Optional[str | Path] = None):
        """
        Initialize category mapper.

        Args:
            mappings_file: Path to JSON file containing category mappings
        """
        self.mappings_file = (
            Path(mappings_file)
            if mappings_file
            else Path("config/category_mappings.json")
        )
        self.mappings = self._load_mappings()

    def _load_mappings(self) -> Dict[str, str]:
        """Load category mappings from JSON file."""
        if self.mappings_file.exists():
            with open(self.mappings_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def save_mappings(self):
        """Save current mappings to file."""
        self.mappings_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.mappings_file, "w", encoding="utf-8") as f:
            json.dump(self.mappings, f, indent=2, ensure_ascii=False)

    def add_mapping(self, ukrainian: str, english: str):
        """Add a new category mapping."""
        self.mappings[ukrainian] = english
        self.save_mappings()

    def map_category(self, category: str) -> str:
        """
        Map a Ukrainian category to English.

        Args:
            category: Category name in Ukrainian

        Returns:
            Mapped category name in English
        """
        if not category or pd.isna(category):
            return "Uncategorized"

        return self.mappings.get(str(category), category)

    def map_categories(
        self, df: pd.DataFrame, category_column: str = "category"
    ) -> pd.DataFrame:
        """
        Map categories in a DataFrame column.

        Args:
            df: DataFrame containing categories
            category_column: Name of the category column

        Returns:
            DataFrame with mapped categories
        """
        df = df.copy()

        if category_column not in df.columns:
            print(f"Column '{category_column}' not found in DataFrame")
            return df

        # Map each category
        df[category_column] = df[category_column].apply(self.map_category)

        return df

    def get_unmapped_categories(
        self, df: pd.DataFrame, category_column: str = "category"
    ) -> list:
        """
        Get list of categories that don't have mappings yet.

        Args:
            df: DataFrame to check
            category_column: Name of the category column

        Returns:
            List of unmapped categories
        """
        if category_column not in df.columns:
            return []

        unique_categories = df[category_column].dropna().unique()
        unmapped = [cat for cat in unique_categories if cat not in self.mappings]

        return unmapped
