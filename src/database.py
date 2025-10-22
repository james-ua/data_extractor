"""Database module for SQLite operations."""

import sqlite3
from pathlib import Path
from typing import Optional, List, Dict, Any
import pandas as pd
from datetime import datetime


class TransactionDB:
    """Manage SQLite database for financial transactions."""

    def __init__(self, db_path: str | Path = "data/output/transactions.db"):
        """
        Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = None
        self._connect()
        self._create_tables()

    def _connect(self):
        """Establish database connection."""
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row  # Return rows as dictionaries

    def _create_tables(self):
        """Create transactions table if it doesn't exist."""
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                amount REAL,
                category TEXT,
                description TEXT,
                data_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()

    def insert_transactions(self, df: pd.DataFrame) -> int:
        """
        Insert transactions from DataFrame into database.
        Stores all columns flexibly.

        Args:
            df: DataFrame containing transaction data

        Returns:
            Number of rows inserted
        """
        import json

        print(f"\nDB: Attempting to insert {len(df)} rows into database...")
        print(f"DB: Columns: {list(df.columns)}")

        if df.empty:
            print("WARNING: DataFrame is empty!")
            return 0

        inserted_count = 0
        error_count = 0

        for idx, row in df.iterrows():
            try:
                # Store entire row as JSON
                row_dict = row.to_dict()
                data_json = json.dumps(row_dict, ensure_ascii=False)

                # Try to extract common columns if they exist
                date_val = (
                    str(row.get("date", row.get("дата", "")))
                    if "date" in row or "дата" in row
                    else ""
                )
                amount_val = (
                    float(row.get("amount", row.get("сума", 0)))
                    if "amount" in row or "сума" in row
                    else 0.0
                )
                category_val = (
                    str(row.get("category", row.get("категорія", "")))
                    if "category" in row or "категорія" in row
                    else ""
                )
                description_val = (
                    str(row.get("description", row.get("опис", "")))
                    if "description" in row or "опис" in row
                    else ""
                )

                cursor = self.conn.cursor()
                cursor.execute(
                    """
                    INSERT INTO transactions 
                    (date, amount, category, description, data_json)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (
                        date_val,
                        amount_val,
                        category_val,
                        description_val,
                        data_json,
                    ),
                )

                if cursor.rowcount > 0:
                    inserted_count += 1
                else:
                    print(f"WARNING: Row {idx} insertion returned 0 rows affected")

            except Exception as e:
                error_count += 1
                print(f"ERROR: Error inserting row {idx}: {e}")
                print(f"   Row data: {row.to_dict()}")
                if error_count >= 3:
                    print("   (Suppressing further errors)")
                    break

        self.conn.commit()
        print(
            f"SUCCESS: Committed to database: {inserted_count} inserted, {error_count} errors"
        )
        return inserted_count

    def get_all_transactions(self) -> pd.DataFrame:
        """Retrieve all transactions from database."""
        query = "SELECT * FROM transactions ORDER BY date DESC"
        return pd.read_sql_query(query, self.conn)

    def get_transactions_by_date_range(
        self, start_date: str, end_date: str
    ) -> pd.DataFrame:
        """Retrieve transactions within a date range."""
        query = """
            SELECT * FROM transactions 
            WHERE date BETWEEN ? AND ?
            ORDER BY date DESC
        """
        return pd.read_sql_query(query, self.conn, params=(start_date, end_date))

    def get_transactions_by_category(self, category: str) -> pd.DataFrame:
        """Retrieve transactions for a specific category."""
        query = "SELECT * FROM transactions WHERE category = ? ORDER BY date DESC"
        return pd.read_sql_query(query, self.conn, params=(category,))

    def get_categories(self) -> List[str]:
        """Get list of all unique categories."""
        query = "SELECT DISTINCT category FROM transactions ORDER BY category"
        cursor = self.conn.cursor()
        cursor.execute(query)
        return [row[0] for row in cursor.fetchall()]

    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics."""
        cursor = self.conn.cursor()

        # Total transactions
        cursor.execute("SELECT COUNT(*) FROM transactions")
        total_count = cursor.fetchone()[0]

        # Total amount
        cursor.execute("SELECT SUM(amount) FROM transactions")
        total_amount = cursor.fetchone()[0] or 0

        # Date range
        cursor.execute("SELECT MIN(date), MAX(date) FROM transactions")
        date_range = cursor.fetchone()

        # Categories
        categories = self.get_categories()

        return {
            "total_transactions": total_count,
            "total_amount": total_amount,
            "date_range": {"start": date_range[0], "end": date_range[1]},
            "categories": categories,
            "category_count": len(categories),
        }

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
