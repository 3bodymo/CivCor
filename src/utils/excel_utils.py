import json
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet
from typing import Dict, Any


class ExcelHandler:
    def __init__(self):
        """
        Initialize the ExcelHandler for processing Excel files with form answers.
        """
        pass

    def get_master_cell(self, sheet: Worksheet, cell_ref: str) -> str:
        """
        Get the master cell coordinate for a merged cell range.

        Args:
            sheet: The worksheet containing the cell
            cell_ref: The cell reference to check

        Returns:
            The coordinate of the master cell if in a merged range, otherwise the original cell reference
        """
        for merged_range in sheet.merged_cells.ranges:
            if cell_ref in merged_range:
                return merged_range.start_cell.coordinate
        return cell_ref

    def update_excel(
        self, questions_file: str, answers_dict: Dict[str, Any], excel_file: str
    ) -> None:
        """
        Update an existing Excel file with form answers.

        Args:
            questions_file: Path to the JSON file containing questions data
            answers_dict: Dictionary containing the form answers
            excel_file: Path to the Excel file to be updated
        """
        # Load the questions JSON
        with open(questions_file, "r", encoding="utf-8") as f:
            questions_data = json.load(f)

        # Load the Excel workbook
        workbook = load_workbook(excel_file)
        sheet = workbook.active

        # Create a flattened dictionary of answers for easier lookup
        flat_answers = self._flatten_answers(answers_dict)

        # Update the Excel file with answers
        self._apply_answers_to_sheet(questions_data, flat_answers, sheet)

        # Save the updated workbook
        workbook.save(excel_file)

    def create_new_excel(
        self,
        questions_file: str,
        answers_dict: Dict[str, Any],
        template_file: str,
        output_file: str,
    ) -> None:
        """
        Create a new Excel file based on a template and fill it with form answers.

        Args:
            questions_file: Path to the JSON file containing questions data
            answers_dict: Dictionary containing the form answers
            template_file: Path to the Excel template file
            output_file: Path where the new Excel file will be saved
        """
        # Load the questions JSON
        with open(questions_file, "r", encoding="utf-8") as f:
            questions_data = json.load(f)

        # Load the template workbook
        workbook = load_workbook(template_file)
        sheet = workbook.active

        # Create a flattened dictionary of answers for easier lookup
        flat_answers = self._flatten_answers(answers_dict)

        # Update the Excel file with answers
        self._apply_answers_to_sheet(questions_data, flat_answers, sheet)

        # Save as new workbook
        workbook.save(output_file)

    def _flatten_answers(self, answers_dict: Dict[str, Any]) -> Dict[str, str]:
        """
        Create a flattened dictionary of answers for easier lookup.

        Args:
            answers_dict: The hierarchical dictionary containing form answers

        Returns:
            A flattened dictionary mapping question text to answer values
        """
        flat_answers = {}
        for page in answers_dict["pages"]:
            for question in page["questions"]:
                flat_answers[question["question"]] = question["answer"]
        return flat_answers

    def _apply_answers_to_sheet(
        self,
        questions_data: Dict[str, Any],
        flat_answers: Dict[str, str],
        sheet: Worksheet,
    ) -> None:
        """
        Apply the provided answers to the Excel worksheet.

        Args:
            questions_data: Dictionary containing questions structure
            flat_answers: Dictionary mapping question text to answer values
            sheet: The worksheet to update with answers
        """
        # Iterate through pages and questions
        for page in questions_data["pages"]:
            for question in page["questions"]:
                question_text = question["question"]
                options = question["options"]

                # Check if the question has an answer
                if question_text in flat_answers:
                    selected_answer = flat_answers[question_text]
                    if selected_answer in options:
                        cell_ref = options[selected_answer]["excel_position"]
                        master_cell_ref = self.get_master_cell(sheet, cell_ref)
                        sheet[master_cell_ref] = 1
