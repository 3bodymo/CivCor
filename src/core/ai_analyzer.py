import re
from typing import Dict, List, TypedDict
from openai import OpenAI
import os
from dotenv import load_dotenv

load_dotenv()


class CorruptionAnalysisResult(TypedDict):
    relevant_qa: List[Dict[str, str]]
    analysis: str
    corruption_level: str
    corruption_percentage: int
    justification: str
    raw_response: str


class CorruptionAnalyzer:
    def __init__(self, model_name: str = "gpt-4o", temperature: float = 0.1):
        """
        Initialize the CorruptionAnalyzer with OpenAI API settings.

        Args:
            model_name: The OpenAI model to use for analysis
            temperature: The creativity/randomness parameter (0.0-1.0)
        """
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
        )
        self.model_name = model_name
        self.temperature = temperature

    def analyze_form_answers(self, answers_data: Dict) -> CorruptionAnalysisResult:
        """
        Analyze form answers to detect corruption risks.

        Args:
            answers_data: Dictionary containing form answers structured by pages and questions

        Returns:
            CorruptionAnalysisResult containing the analysis, corruption level, percentage and justification
        """
        formatted_answers = self._format_answers(answers_data)

        system_prompt = """
        Du bist ein Experte für Korruptionsanalyse in Deutschland. Analysiere die gegebenen Antworten aus einem Fragebogen 
        und bewerte das Korruptionsrisiko. Formatiere deine Antwort mit den folgenden XML-Tags:

        <relevant_qa>
        [Liste der relevanten Fragen und Antworten, eine pro Zeile im Format "Q: Frage | A: Antwort"]
        </relevant_qa>

        <analysis>
        [Detaillierte Analyse auf Deutsch]
        </analysis>

        <level>
        [Niedrig|Mittel|Hoch]
        </level>

        <percentage>
        [Zahl zwischen 0-100]
        </percentage>

        <justification>
        [Kurze Begründung für die Einstufung]
        </justification>
        """

        user_prompt = f"""
        Bitte analysiere diese Fragebogenantworten auf Korruptionsrisiken:
        {formatted_answers}
        """

        response = self.client.chat.completions.create(
            model=self.model_name,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        return self._parse_response(response.choices[0].message.content)

    def _extract_tag_content(self, response: str, tag_name: str) -> str:
        """
        Extract content between specified XML tags.

        Args:
            response: The full XML-formatted response string
            tag_name: The name of the XML tag to extract content from

        Returns:
            The extracted content as a string
        """
        pattern = f"<{tag_name}>(.*?)</{tag_name}>"
        result = re.findall(pattern, response, re.DOTALL)
        return "\n".join(result).strip() if result else ""

    def _parse_response(self, response: str) -> CorruptionAnalysisResult:
        """
        Parse the AI response into structured data.

        Args:
            response: The raw XML-formatted response from the AI

        Returns:
            A structured CorruptionAnalysisResult dictionary
        """
        relevant_qa_text = self._extract_tag_content(response, "relevant_qa")
        analysis = self._extract_tag_content(response, "analysis")
        level = self._extract_tag_content(response, "level")
        percentage_str = self._extract_tag_content(response, "percentage")
        justification = self._extract_tag_content(response, "justification")

        # Parse relevant Q&A
        relevant_qa = []
        for qa_line in relevant_qa_text.split("\n"):
            if "|" in qa_line:
                q, a = qa_line.split("|", 1)  # Split on first occurrence only
                relevant_qa.append(
                    {
                        "question": q.replace("Q:", "").strip(),
                        "answer": a.replace("A:", "").strip(),
                    }
                )

        # Convert percentage to int, with fallback to 0
        try:
            percentage = int(percentage_str.strip())
        except (ValueError, TypeError):
            percentage = 0

        return {
            "relevant_qa": relevant_qa,
            "analysis": analysis,
            "corruption_level": level,
            "corruption_percentage": percentage,
            "justification": justification,
            "raw_response": response,
        }

    def _format_answers(self, answers_data: Dict) -> str:
        """
        Format the provided answers data into a string format for AI analysis.

        Args:
            answers_data: Dictionary containing form answers structured by pages and questions

        Returns:
            A formatted string representation of all questions and answers
        """
        formatted = []

        for page in answers_data["pages"]:
            for question in page["questions"]:
                q_text = question["question"]
                answer = question["answer"]
                formatted.append(f"Frage: {q_text}\nAntwort: {answer}\n")

        return "\n".join(formatted)
