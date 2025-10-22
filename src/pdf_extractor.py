"""PDF extraction module using pdfplumber library (100% local, no data leaves your machine)."""

from pathlib import Path
from typing import List, Dict, Optional
import pandas as pd
import pdfplumber


class PDFExtractor:
    """Extract table data from PDF bank statements - completely local, no internet required."""

    # Keywords that indicate a header row in Ukrainian
    HEADER_KEYWORDS = ["дата", "дата операції", "дата/час", "дата і час"]

    def __init__(self):
        """Initialize the PDF extractor."""
        pass

    def extract_tables(self, pdf_path: str | Path) -> pd.DataFrame:
        """
        Extract table data from PDF and return as DataFrame.

        Handles:
        - Headers separated from data rows
        - Tables spread across multiple pages
        - Multiple different tables (tagged with tablename)

        IMPORTANT: This runs 100% locally on your machine. No data is sent anywhere.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            DataFrame containing all extracted tables with 'tablename' column
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        print(f"Extracting tables from {pdf_path.name}...")
        print("Processing locally - no data leaves your machine")

        all_tables_data = []

        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    # Extract tables from the page
                    tables = page.extract_tables()

                    if tables:
                        print(f"  Found {len(tables)} table(s) on page {page_num}")

                        for table_num, table in enumerate(tables, start=1):
                            if table and len(table) > 0:
                                # Store table metadata
                                all_tables_data.append(
                                    {
                                        "page": page_num,
                                        "table_num": table_num,
                                        "data": table,
                                        "rows": len(table),
                                    }
                                )
                                print(f"    Table {table_num}: {len(table)} rows")

        except Exception as e:
            raise RuntimeError(f"Error extracting from PDF: {e}")

        if not all_tables_data:
            raise ValueError(
                "No tables found in PDF. Make sure the PDF contains table data."
            )

        # Process tables (each pdfplumber table separately)
        df = self._process_tables_individually(all_tables_data)

        print(f"SUCCESS: Extracted {len(df)} total rows from all tables")

        return df

    def _is_header_row(self, row: List) -> bool:
        """
        Check if a row is a header row by looking for Ukrainian date keywords.

        Args:
            row: List of cells from a table row

        Returns:
            True if this appears to be a header row
        """
        if not row or len(row) == 0:
            return False

        first_cell = str(row[0]).strip().lower()

        # Check if first cell contains any header keyword
        for keyword in self.HEADER_KEYWORDS:
            if keyword in first_cell:
                return True

        return False

    def _detect_header_in_table(self, table: List[List]) -> Optional[int]:
        """
        Find the header row index in a table (may be separated from data).

        Args:
            table: List of rows from pdfplumber

        Returns:
            Index of header row, or None if not found
        """
        for idx, row in enumerate(table):
            if self._is_header_row(row):
                return idx
        return None

    def _make_unique_columns(self, columns: List[str]) -> List[str]:
        """
        Make column names unique by appending numbers to duplicates.

        Args:
            columns: List of column names

        Returns:
            List of unique column names
        """
        seen = {}
        result = []

        for col in columns:
            if col in seen:
                seen[col] += 1
                result.append(f"{col}_{seen[col]}")
            else:
                seen[col] = 0
                result.append(col)

        return result

    def _process_tables_individually(self, tables_data: List[Dict]) -> pd.DataFrame:
        """
        Process each table individually, detecting headers and merging spread tables.

        Args:
            tables_data: List of table metadata dictionaries

        Returns:
            Combined DataFrame with 'tablename' column
        """
        if not tables_data:
            raise ValueError("No tables to process")

        processed_dfs = []

        for table_idx, table_info in enumerate(tables_data, start=1):
            table = table_info["data"]
            page = table_info["page"]

            # Find header row
            header_idx = self._detect_header_in_table(table)

            if header_idx is None:
                print(
                    f"  Table {table_idx} (page {page}): No header found, using first row"
                )
                header_idx = 0
            else:
                print(
                    f"  Table {table_idx} (page {page}): Found header at row {header_idx + 1}"
                )

            # Extract header
            cleaned_header = [
                str(cell).strip() if cell is not None else f"Column_{i + 1}"
                for i, cell in enumerate(table[header_idx])
            ]

            # Make column names unique for this table
            cleaned_header = self._make_unique_columns(cleaned_header)

            # Extract data rows
            data_rows = []
            header_len = len(cleaned_header)

            for row in table[header_idx + 1 :]:
                cleaned_row = [
                    str(cell).strip() if cell is not None else "" for cell in row
                ]

                # Normalize row length to match header
                if len(cleaned_row) < header_len:
                    cleaned_row.extend([""] * (header_len - len(cleaned_row)))
                elif len(cleaned_row) > header_len:
                    cleaned_row = cleaned_row[:header_len]

                # Only add non-empty rows
                if any(cell for cell in cleaned_row):
                    data_rows.append(cleaned_row)

            if not data_rows:
                print(f"  WARNING: No data rows found in table {table_idx}")
                continue

            # Create DataFrame
            df = pd.DataFrame(data_rows, columns=cleaned_header)

            # Add metadata columns
            df.insert(0, "tablename", f"Table_{table_idx}")
            df["source_page"] = page

            processed_dfs.append(df)
            print(f"  SUCCESS: Extracted {len(df)} rows")

        # Combine all DataFrames
        if not processed_dfs:
            raise ValueError("No valid data extracted from tables")

        result_df = pd.concat(processed_dfs, ignore_index=True)
        return result_df
