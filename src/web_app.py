"""FastAPI web interface for reviewing ETL results."""

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from starlette.middleware import Middleware
import pandas as pd
from pathlib import Path
import json
from typing import Optional
import uvicorn

from .pdf_extractor import PDFExtractor
from .database import TransactionDB


app = FastAPI(title="Bank Statement ETL Review", version="0.1.0")

# Setup templates directory
templates_dir = Path(__file__).parent.parent / "templates"
templates_dir.mkdir(exist_ok=True)
templates = Jinja2Templates(directory=str(templates_dir))

# Global state for current extraction
current_etl_result: Optional[pd.DataFrame] = None
current_etl_stats: Optional[dict] = None


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Home page with upload form."""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Bank Statement ETL Review</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 1200px; margin: 50px auto; padding: 20px; }
            .upload-area { border: 2px dashed #ccc; padding: 40px; text-align: center; border-radius: 10px; }
            .upload-area:hover { border-color: #007bff; }
            button { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; }
            button:hover { background: #0056b3; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #f2f2f2; position: sticky; top: 0; }
            .stats { background: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0; }
            .error { color: red; }
            .success { color: green; }
        </style>
    </head>
    <body>
        <h1>🏦 Bank Statement ETL Review</h1>
        <div style="background: #fff3cd; padding: 15px; border-radius: 5px; margin-bottom: 20px;">
            <strong>🔒 Privacy Notice:</strong> PDF extraction runs 100% locally. Translation sends data to Google. 
            See <a href="https://github.com/your-repo/PRIVACY.md">PRIVACY.md</a> for details.
        </div>
        <div class="upload-area">
            <h2>Upload PDF Bank Statement</h2>
            <form action="/upload" method="post" enctype="multipart/form-data">
                <input type="file" name="file" accept=".pdf" required style="margin: 20px;">
                <br>
                <button type="submit">Extract & Translate</button>
            </form>
        </div>
        <div id="results"></div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload and process PDF file."""
    global current_etl_result, current_etl_stats

    try:
        # Save uploaded file temporarily
        temp_dir = Path("data/temp")
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = temp_dir / file.filename

        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Extract PDF
        extractor = PDFExtractor()
        df = extractor.extract_tables(temp_path)

        print(f"\nExtracted DataFrame shape: {df.shape}")
        print(f"Columns: {list(df.columns)}")
        print(f"First few rows:\n{df.head()}")

        # Translation and category mapping disabled for simplicity

        # Store results
        current_etl_result = df
        current_etl_stats = {
            "row_count": len(df),
            "columns": list(df.columns),
            "date_range": {
                "start": str(df["date"].min()) if "date" in df.columns else "N/A",
                "end": str(df["date"].max()) if "date" in df.columns else "N/A",
            },
            "categories": df["category"].unique().tolist()
            if "category" in df.columns
            else [],
        }

        # Return HTML with results
        return HTMLResponse(content=_generate_results_html(df, current_etl_stats))

    except Exception as e:
        return HTMLResponse(
            content=f"<div class='error'>Error: {str(e)}</div>", status_code=500
        )


@app.get("/review")
async def review_data():
    """Get the current ETL results as JSON."""
    if current_etl_result is None:
        raise HTTPException(
            status_code=404, detail="No data available. Please upload a PDF first."
        )

    return JSONResponse(
        {"data": current_etl_result.to_dict("records"), "stats": current_etl_stats}
    )


@app.post("/approve")
async def approve_data():
    """Approve and insert data into database."""
    global current_etl_result

    if current_etl_result is None:
        raise HTTPException(status_code=404, detail="No data to approve")

    try:
        db = TransactionDB()
        inserted_count = db.insert_transactions(current_etl_result)
        db.close()

        return JSONResponse(
            {
                "success": True,
                "message": f"Successfully inserted {inserted_count} transactions",
                "inserted_count": inserted_count,
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get database statistics."""
    try:
        db = TransactionDB()
        stats = db.get_statistics()
        db.close()

        return JSONResponse(stats)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _generate_results_html(df: pd.DataFrame, stats: dict) -> str:
    """Generate HTML for displaying results."""
    html = f"""
    <div class="stats">
        <h2>📊 Extraction Results</h2>
        <p><strong>Rows:</strong> {stats["row_count"]}</p>
        <p><strong>Columns:</strong> {", ".join(stats["columns"])}</p>
        <p><strong>Date Range:</strong> {stats["date_range"]["start"]} to {stats["date_range"]["end"]}</p>
        <p><strong>Categories:</strong> {len(stats["categories"])}</p>
    </div>
    
    <div style="max-height: 500px; overflow-y: auto;">
        <table>
            <thead>
                <tr>
    """

    for col in df.columns:
        html += f"<th>{col}</th>"

    html += """
                </tr>
            </thead>
            <tbody>
    """

    for _, row in df.head(100).iterrows():  # Show first 100 rows
        html += "<tr>"
        for col in df.columns:
            value = row[col]
            html += f"<td>{value}</td>"
        html += "</tr>"

    html += """
            </tbody>
        </table>
    </div>
    
    <div style="margin-top: 20px;">
        <form action="/approve" method="post">
            <button type="submit" style="background: #28a745;">✅ Approve & Insert into Database</button>
        </form>
    </div>
    """

    return html


def run_server(host: str = "127.0.0.1", port: int = 8000):
    """Run the FastAPI server."""
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
