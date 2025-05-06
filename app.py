import os
import shutil
import tempfile
import uvicorn
import uuid
from typing import Optional
from pydantic import BaseModel
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from src.core.form import process_form

# Create upload and output directories if they don't exist
OUTPUT_DIR = Path("outputs")
OUTPUT_DIR.mkdir(exist_ok=True)

STATIC_DIR = Path("static")

app = FastAPI(title="CivCor - Civic Corruption Risk Analyzer")

# Mount static files directory
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/outputs", StaticFiles(directory="outputs"), name="outputs")


@app.get("/")
async def read_index():
    return FileResponse(STATIC_DIR / "index.html")


class ProcessResponse(BaseModel):
    status: str
    message: str
    excel_path: Optional[str] = None
    analysis: Optional[dict] = None


@app.post("/api/process-form", response_model=ProcessResponse)
async def api_process_form(
    pdf_file: UploadFile = File(...),
):
    """Process a PDF form and generate filled Excel with analysis"""

    # Check file extension
    if not pdf_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")

    # Save the uploaded file temporarily
    temp_dir = tempfile.mkdtemp()
    try:
        temp_pdf_path = os.path.join(temp_dir, pdf_file.filename)

        # Save uploaded PDF to temp directory
        with open(temp_pdf_path, "wb") as pdf_buffer:
            pdf_content = await pdf_file.read()
            pdf_buffer.write(pdf_content)

        # Define paths for the template Excel and output
        template_excel_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "data",
            "Auswertung Fragebogen II; Blanco.xlsx",
        )

        # Generate a unique filename for the output
        output_filename = f"filled_{os.path.splitext(os.path.basename(pdf_file.filename))[0]}_{uuid.uuid4().hex[:8]}.xlsx"
        output_path = os.path.join(OUTPUT_DIR, output_filename)

        result = process_form(temp_pdf_path, template_excel_path, output_path)

        # If successful, return the filled Excel path and analysis
        if result["status"] == "success":
            relative_path = f"/outputs/{output_filename}"

            return {
                "status": "success",
                "message": "Form processed successfully",
                "excel_path": relative_path,
                "analysis": result["analysis"],
            }
        else:
            return {"status": "error", "message": result["message"]}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing form: {str(e)}")
    finally:
        shutil.rmtree(temp_dir)


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=3001, reload=True)
