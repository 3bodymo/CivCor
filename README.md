# CivCor - Civic Corruption Risk Analyzer

![CivCor Web Interface](screenshots/web_page.png)

## Project Overview

CivCor is a web-based tool designed to analyze corruption risks in civic organizations by processing digitally filled PDF forms. The system uses computer vision to detect checkboxes in PDF documents, extracts the answers, fills out an Excel template with the results, and provides an AI-powered corruption risk analysis.

## Key Features

- **PDF Form Processing**: Automatically detects and extracts checkbox selections from PDF forms
- **Excel Integration**: Populates Excel templates with extracted form data
- **AI-Powered Risk Analysis**: Analyzes form responses to assess corruption risk levels
- **User-Friendly Web Interface**: Simple drag-and-drop interface for uploading PDF forms
- **Visual Results**: Displays corruption risk scores and analysis in an intuitive dashboard

## How It Works

### PDF Checkbox Detection

The system uses computer vision techniques to identify and analyze checkboxes in PDF forms:

1. **PDF to Image Conversion**: Each page of the PDF is converted to a high-resolution image
2. **Image Processing**: OpenCV is used to detect checkbox-like shapes in the images
3. **Fill Detection**: The system analyzes the pixel density inside each checkbox to determine if it's checked

> **Note**: Currently, the system only processes checkbox-based answers. Text-based answers in the PDF forms are not included in the AI analysis or Excel processing.

![Checkbox Detection](screenshots/page_1_checkboxes_debug.png)

### Form Processing Pipeline

1. User uploads a digitally filled PDF form through the web interface
2. The system converts the PDF to images and detects checkboxes
3. Detected checkboxes are matched with questions defined in a JSON configuration file
4. Answers are extracted and used to fill an Excel template
5. The AI analyzer assesses the corruption risk based on the answers
6. Results are displayed to the user with risk scores and analysis

> **Important**: Text fields in the PDF forms are not currently processed. Only checkbox selections are analyzed and included in the risk assessment and Excel output.

## Getting Started

### Prerequisites

- Python 3.10 or higher
- Required Python packages (install via `pip install -r requirements.txt`)
- OpenAI API key (for the AI analysis component)
- Docker and Docker Compose (optional, for containerized deployment)

### Installation

#### Option 1: Standard Installation

1. Clone this repository
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root with your OpenAI API key:
   ```
   OPENAI_API_KEY=your_api_key_here
   ```

#### Option 2: Docker Installation

1. Clone this repository
2. Create a `.env` file in the project root with your OpenAI API key:
   ```
   OPENAI_API_KEY=your_api_key_here
   ```
3. Build and run the Docker container:
   ```
   docker compose -f docker-compose.yml up --build
   ```

### Running the Application

#### Standard Method

```bash
python app.py
```

#### Docker Method

```bash
docker compose -f docker-compose.yml up --build
```

The web interface will be available at http://localhost:3001

## Customizing the Form Template

### Questions JSON Configuration

The system uses a JSON file (`src/utils/questions.json`) to define the questions and checkbox positions in the PDF form. Each question is defined with:

- Question text
- Checkbox coordinates for each option ("ja"/"nein")
- Excel cell position where the answer should be recorded

Example question configuration:

```json
{
  "question": "Haben Sie regelmäßig und längere Zeit Kontakt mit Dritten im Rahmen Ihrer Aufgabenwahrnehmung?",
  "options": {
    "ja": {
      "x": 414,
      "y": 2041,
      "excel_position": "I6"
    },
    "nein": {
      "x": 769,
      "y": 2043,
      "excel_position": "J6"
    }
  }
}
```

### Adjusting Excel Template

The system uses the Excel template file (`data/Auswertung Fragebogen II; Blanco.xlsx`) to populate with the extracted answers. To customize the Excel template:

1. Modify the Excel template as needed, keeping the cell structure for answers
2. Update the `questions.json` file to match the new cell positions in your Excel template
3. Ensure the `excel_position` values in the JSON file correspond to the cells in your template

## Example Forms

The repository includes example PDF forms in the `data` directory:

- `Fragebogen II, fingiertes Ausfüllbeispiel.pdf` - An example filled form
- `Modified_Fragebogen II, fingiertes Ausfüllbeispiel.pdf` - Another example with different answers

These can be used to test the system and understand the expected format of the PDF forms.

## How to Add New Questions

To add new questions to the system:

1. Update your PDF form template with the new questions and checkboxes
2. Determine the pixel coordinates of the new checkboxes in the PDF
3. Add the new questions to the `questions.json` file with appropriate coordinates and Excel positions
4. Update the Excel template to include cells for the new questions

## Acknowledgment

Developed as part of the CAIRO Hackathon on April 4, 2025, addressing civic corruption risk assessment challenge
