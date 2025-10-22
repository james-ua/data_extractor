"""Translation module for Ukrainian to English.

⚠️ PRIVACY WARNING: This module uses googletrans which sends text to Google's servers.
Your financial data will be transmitted to Google Translate API.
If you want 100% local processing, skip translation and manually map categories.
"""

from typing import List, Optional
import pandas as pd
from googletrans import Translator, LANGCODES


class DataTranslator:
    """Translate Ukrainian text to English.

    ⚠️ WARNING: Uses Google Translate API - data IS sent to Google servers.
    For maximum privacy, consider skipping translation and mapping categories manually.
    """

    def __init__(self):
        """Initialize Google Translator."""
        print("⚠️  Translation uses Google API - data will be sent to Google servers")
        self.translator = Translator()

    def translate_text(
        self, text: str, src_lang: str = "uk", dest_lang: str = "en"
    ) -> str:
        """
        Translate a single text string.

        Args:
            text: Text to translate
            src_lang: Source language code (default: 'uk' for Ukrainian)
            dest_lang: Destination language code (default: 'en' for English)

        Returns:
            Translated text
        """
        if not text or pd.isna(text):
            return text

        try:
            result = self.translator.translate(text, src=src_lang, dest=dest_lang)
            return result.text
        except Exception as e:
            print(f"Translation error for '{text}': {e}")
            return text  # Return original text on error

    def translate_column(
        self, df: pd.DataFrame, column: str, src_lang: str = "uk", dest_lang: str = "en"
    ) -> pd.DataFrame:
        """
        Translate a column in a DataFrame.

        Args:
            df: DataFrame containing the column to translate
            column: Name of the column to translate
            src_lang: Source language code
            dest_lang: Destination language code

        Returns:
            DataFrame with translated column
        """
        df = df.copy()

        if column not in df.columns:
            print(f"Column '{column}' not found in DataFrame")
            return df

        # Translate each unique value
        unique_values = df[column].dropna().unique()
        translation_map = {}

        print(
            f"Translating {len(unique_values)} unique values from column '{column}'..."
        )

        for value in unique_values:
            translated = self.translate_text(str(value), src_lang, dest_lang)
            translation_map[value] = translated
            print(f"  {value} -> {translated}")

        # Apply translations
        df[column] = df[column].map(translation_map).fillna(df[column])

        return df

    def translate_df(
        self,
        df: pd.DataFrame,
        columns: Optional[List[str]] = None,
        src_lang: str = "uk",
        dest_lang: str = "en",
    ) -> pd.DataFrame:
        """
        Translate multiple columns in a DataFrame.

        Args:
            df: DataFrame to translate
            columns: List of column names to translate (if None, auto-detect text columns)
            src_lang: Source language code
            dest_lang: Destination language code

        Returns:
            DataFrame with translated columns
        """
        df = df.copy()

        if columns is None:
            # Auto-detect text columns (exclude date, numeric columns)
            columns = [
                col
                for col in df.columns
                if df[col].dtype == "object"
                and col.lower() not in ["date", "amount", "balance"]
            ]

        for column in columns:
            if column in df.columns:
                df = self.translate_column(df, column, src_lang, dest_lang)

        return df
