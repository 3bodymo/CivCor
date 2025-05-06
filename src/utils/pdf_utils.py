import json
import os
import cv2
import fitz
import shutil
from typing import List, Dict, Any


class PDFProcessor:
    def __init__(self) -> None:
        """
        Initialize the PDFProcessor.

        Creates an output folder for storing temporary image files and initializes
        an empty list for tracking generated image paths.
        """
        # Create output folder for images
        os.makedirs("pdf_pages", exist_ok=True)
        self.image_paths = []

    def load_pdf(self, pdf_path: str) -> List[str]:
        """
        Load PDF and convert each page to an image.

        Args:
            pdf_path: Path to the PDF file to process.

        Returns:
            List of paths to generated page images.
        """
        doc = fitz.open(pdf_path)
        self.image_paths = []

        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=300)
            image_path = f"pdf_pages/page_{i}.png"
            pix.save(image_path)
            self.image_paths.append(image_path)

        return self.image_paths

    def detect_checkboxes(self, image_path: str) -> List[Dict[str, Any]]:
        """
        Detect checkboxes in image using OpenCV.

        Performs image processing to identify checkbox-like shapes and determine
        whether they are checked or not. Creates a debug image showing detection results.

        Args:
            image_path: Path to the page image to analyze.

        Returns:
            List of detected checkboxes with their properties (position, dimensions, state).
        """
        # Read image
        image = cv2.imread(image_path, cv2.IMREAD_COLOR)
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Apply preprocessing to enhance checkbox detection
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        _, thresh = cv2.threshold(blur, 180, 255, cv2.THRESH_BINARY_INV)

        # Morphological operations to clean up the image
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)

        # Find contours
        contours, _ = cv2.findContours(
            thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        checkboxes = []

        # Debug image to visualize detected boxes
        debug_img = image.copy()

        for cnt in contours:
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(cnt)

            # Filter by size - adjusted for ~50 pixel boxes
            if 35 < w < 65 and 35 < h < 65:
                # Check aspect ratio for square-like shape
                aspect_ratio = float(w) / h
                if 0.8 <= aspect_ratio <= 1.2:  # Square-ish
                    # Check if contour is approximately a quadrilateral
                    peri = cv2.arcLength(cnt, True)
                    approx = cv2.approxPolyDP(cnt, 0.04 * peri, True)

                    # Checkboxes typically have 4 corners
                    if len(approx) >= 4 and len(approx) <= 8:
                        # Extract ROI for fill analysis
                        roi = thresh[y : y + h, x : x + w]

                        # Use more sophisticated fill analysis
                        inner_margin = int(min(w, h) * 0.15)  # 15% margin
                        if inner_margin > 0:
                            inner_roi = roi[
                                inner_margin:-inner_margin, inner_margin:-inner_margin
                            ]
                        else:
                            inner_roi = roi

                        # Analyze both the whole box and inner region
                        total_pixels = roi.size
                        total_filled = cv2.countNonZero(roi)
                        border_ratio = total_filled / total_pixels

                        inner_ratio = 0
                        if inner_roi.size > 0:
                            inner_filled = cv2.countNonZero(inner_roi)
                            inner_total = inner_roi.size
                            inner_ratio = inner_filled / inner_total

                        # Classify as empty checkbox or checked box
                        is_checkbox = 0.05 <= border_ratio <= 0.4 and inner_ratio <= 0.2
                        is_checked = 0.05 <= border_ratio <= 0.8 and inner_ratio > 0.3

                        if is_checkbox or is_checked:
                            # Draw on debug image
                            color = (0, 0, 255) if is_checked else (0, 255, 0)
                            cv2.rectangle(debug_img, (x, y), (x + w, y + h), color, 2)

                            # Add text for visual clarity with coordinates
                            status = "Checked" if is_checked else "Empty"
                            status_with_coords = f"{status} ({x},{y})"
                            cv2.putText(
                                debug_img,
                                status_with_coords,
                                (x, y - 5),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.5,
                                color,
                                1,
                            )

                            checkboxes.append(
                                {
                                    "x": x,
                                    "y": y,
                                    "w": w,
                                    "h": h,
                                    "filled": is_checked,
                                    "border_ratio": border_ratio,
                                    "inner_ratio": inner_ratio,
                                }
                            )

        # Save debug images
        debug_path = image_path.replace(".png", "_checkboxes_debug.png")
        cv2.imwrite(debug_path, debug_img)

        return checkboxes

    def cleanup_files(self) -> None:
        """
        Remove temporary image files and folder after processing.

        Deletes all generated page images, debug images, and the containing
        folder to maintain a clean workspace after processing is complete.
        """
        # First remove individual files
        for path in self.image_paths:
            if os.path.exists(path):
                os.remove(path)
                # Also remove any debug images that were created
                debug_path = path.replace(".png", "_checkboxes_debug.png")
                if os.path.exists(debug_path):
                    os.remove(debug_path)

        # Then remove the folder if it exists
        if os.path.exists("pdf_pages"):
            shutil.rmtree("pdf_pages")

        # Clear the list of paths
        self.image_paths = []

    def process_form(self, pdf_path: str, questions_json_path: str) -> Dict[str, Any]:
        """
        Process the PDF form and extract answers based on questions JSON.

        Loads the PDF, detects checkboxes on each page, and matches them to questions
        defined in the provided JSON file. Determines which options are selected for
        each question.

        Args:
            pdf_path: Path to the PDF form to process.
            questions_json_path: Path to JSON file containing question definitions and coordinates.

        Returns:
            Dictionary containing the extracted answers for each question on each page.
        """
        # Load questions data
        with open(questions_json_path, "r", encoding="utf-8") as f:
            questions_data = json.load(f)

        # Load the PDF first
        self.load_pdf(pdf_path)

        # Create a deep copy of the questions structure for our answers
        answers_data = {"pages": []}

        # Process each page
        for page_data in questions_data["pages"]:
            page_num = page_data["page_number"]

            # Skip if page number is out of bounds
            if page_num >= len(self.image_paths):
                continue

            # Process this page's checkboxes
            image_path = self.image_paths[page_num]
            checkboxes = self.detect_checkboxes(image_path)

            # Create a new page entry for answers
            answers_page = {"page_number": page_num, "questions": []}

            # Match checkboxes with questions for this page
            for question in page_data["questions"]:
                question_text = question["question"]

                # Create answer structure with the same question text
                answer_entry = {"question": question_text, "answer": None}

                # Check each option (ja/nein) against detected checkboxes
                for option, coords in question["options"].items():
                    # Look for matching checkbox
                    for checkbox in checkboxes:
                        # Use a more flexible coordinate matching with percentage tolerance
                        tolerance = 20  # pixels
                        if (
                            abs(checkbox["x"] - coords["x"]) <= tolerance
                            and abs(checkbox["y"] - coords["y"]) <= tolerance
                        ):

                            # If checkbox is filled, this is our answer
                            if checkbox["filled"]:
                                answer_entry["answer"] = option

                # If no answer found, mark as unanswered
                if answer_entry["answer"] is None:
                    answer_entry["answer"] = "unanswered"

                # Add to our answers for this page
                answers_page["questions"].append(answer_entry)

            # Add page to answers data
            answers_data["pages"].append(answers_page)

        # Clean up temporary files and folder after processing
        self.cleanup_files()

        return answers_data
