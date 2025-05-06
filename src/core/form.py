import os
from src.utils.pdf_utils import PDFProcessor
from src.utils.excel_utils import ExcelHandler
from src.core.ai_analyzer import CorruptionAnalyzer


def process_form(pdf_path, template_excel_path, output_path=None):
    """
    Process a PDF form, extract answers, fill Excel template, and analyze for corruption

    Args:
        pdf_path: Path to the PDF form
        template_excel_path: Path to the Excel template
        output_path: Path to save the filled Excel

    Returns:
        dict: Results including filled Excel path, analysis, and status
    """
    pdf_processor = PDFProcessor()
    excel_handler = ExcelHandler()
    ai_analyzer = CorruptionAnalyzer()

    # Load questions from the JSON file
    questions_json_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "utils",
        "questions.json",
    )

    try:
        answers = pdf_processor.process_form(pdf_path, questions_json_path)

        # Default output path if not provided
        if not output_path:
            base_name = os.path.splitext(os.path.basename(pdf_path))[0]
            output_path = os.path.join(
                os.path.dirname(pdf_path), f"{base_name}_filled.xlsx"
            )

        # Create new Excel with answers
        excel_handler.create_new_excel(
            questions_json_path, answers, template_excel_path, output_path
        )

        # Analyze answers for corruption
        analysis_result = ai_analyzer.analyze_form_answers(answers)

        return {
            "status": "success",
            "excel_path": output_path,
            "analysis": analysis_result,
            "message": "Form processed successfully",
        }
    except Exception as e:
        return {"status": "error", "message": f"Error processing form: {str(e)}"}
