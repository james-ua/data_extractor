"""Main orchestration script for the ETL pipeline."""

import argparse
from pathlib import Path
import pandas as pd

from .pdf_extractor import PDFExtractor
from .database import TransactionDB


def run_etl_pipeline(pdf_path: str, auto_approve: bool = False) -> pd.DataFrame:
    """
    Run the complete ETL pipeline.

    Args:
        pdf_path: Path to PDF file
        auto_approve: If True, automatically insert into database without review

    Returns:
        Extracted DataFrame
    """
    print("🚀 Starting ETL Pipeline...")
    print(f"📄 Processing PDF: {pdf_path}")

    # Step 1: Extract PDF
    print("\n📖 Step 1: Extracting data from PDF...")
    extractor = PDFExtractor()
    df = extractor.extract_tables(pdf_path)
    print(f"✅ Extracted {len(df)} rows")
    print(f"Columns: {list(df.columns)}")

    # No translation or category mapping - keeping original data

    # Step 4: Insert into database
    if auto_approve:
        print("\n💾 Step 4: Inserting into database...")
        db = TransactionDB()
        inserted_count = db.insert_transactions(df)
        db.close()
        print(f"✅ Inserted {inserted_count} transactions")
    else:
        print("\n✅ ETL complete! Review data in web interface.")
        print("Run: python -m src.web_app")

    return df


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Extract and process bank statement PDFs"
    )
    parser.add_argument("pdf_path", help="Path to PDF file")
    parser.add_argument(
        "--auto-approve",
        action="store_true",
        help="Automatically insert into database without review",
    )

    args = parser.parse_args()

    # Validate PDF path
    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        print(f"❌ Error: PDF file not found: {pdf_path}")
        return

    # Run pipeline
    try:
        df = run_etl_pipeline(str(pdf_path), auto_approve=args.auto_approve)

        # Show summary
        print("\n" + "=" * 50)
        print("SUMMARY")
        print("=" * 50)
        print(f"Total rows: {len(df)}")
        if "date" in df.columns:
            print(f"Date range: {df['date'].min()} to {df['date'].max()}")
        if "amount" in df.columns:
            print(f"Total amount: {df['amount'].sum():.2f}")
        if "category" in df.columns:
            print(f"Categories: {df['category'].nunique()}")
            print(df["category"].value_counts())

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
