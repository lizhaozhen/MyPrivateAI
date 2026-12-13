"""Write fixtures/statement.pdf. Run with the backend dev environment, which has reportlab:

    backend/.venv/bin/python e2e/fixtures/generate_statement.py
"""

from pathlib import Path

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from statement_data import STATEMENT_LINES


def main() -> None:
    styles = getSampleStyleSheet()
    title, *lines = STATEMENT_LINES
    content = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
    content += [Paragraph(line, styles["BodyText"]) for line in lines]
    target = Path(__file__).parent / "statement.pdf"
    SimpleDocTemplate(str(target)).build(content)
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
