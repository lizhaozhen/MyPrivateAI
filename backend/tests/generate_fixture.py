from pathlib import Path

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer


def create_sample_pdf(target: Path) -> None:
    styles = getSampleStyleSheet()
    content = [
        Paragraph("MyPrivateAI Local Sample Policy", styles["Title"]),
        Spacer(1, 18),
        Paragraph(
            "Sample policy ID SAMPLE-001. The annual premium is 420 dollars, "
            "and the standard excess is 250 dollars.",
            styles["BodyText"],
        ),
        PageBreak(),
        Paragraph("Claims and Renewal", styles["Heading1"]),
        Paragraph(
            "Storm damage claims must be reported within 30 days. "
            "The renewal date is 1 July.",
            styles["BodyText"],
        ),
    ]
    target.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(target)).build(content)


if __name__ == "__main__":
    create_sample_pdf(Path(__file__).parent / "fixtures" / "example.pdf")
