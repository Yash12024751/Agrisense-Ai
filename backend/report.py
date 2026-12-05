"""PDF report generation (fpdf2)."""
import time

from fpdf import FPDF

from backend import config as C


def _s(text) -> str:
    """Make text safe for the built-in latin-1 PDF fonts."""
    text = str(text).replace("–", "-").replace("—", "-").replace("’", "'").replace("**", "")
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf(title: str, inputs: dict, results: list, tips: list) -> bytes:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_fill_color(31, 77, 43)
    pdf.rect(0, 0, 210, 30, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(12, 7)
    pdf.cell(0, 9, _s(C.APP_NAME))
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(12, 18)
    pdf.cell(0, 6, _s(f"{title} | generated {time.strftime('%d %b %Y, %H:%M')}"))
    pdf.set_text_color(27, 42, 31)
    pdf.set_y(38)

    def heading(text):
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(31, 77, 43)
        pdf.cell(0, 9, _s(text), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(27, 42, 31)

    heading("Inputs")
    pdf.set_font("Helvetica", "", 10)
    for k, v in inputs.items():
        pdf.set_fill_color(243, 246, 236)
        pdf.cell(60, 7, _s(str(k).replace("_", " ").title()), border=0, fill=True)
        pdf.cell(0, 7, _s(v), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    heading("Results")
    pdf.set_font("Helvetica", "", 11)
    for r in results:
        pdf.multi_cell(0, 6.5, _s("- " + str(r)), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    heading("Advice")
    pdf.set_font("Helvetica", "", 10)
    for t in tips:
        pdf.multi_cell(0, 6, _s("- " + str(t)), new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(-22)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(110, 110, 110)
    pdf.multi_cell(0, 4, _s("Model-based estimate for decision support only. Confirm with local agriculture "
                            "officers and soil testing before making major farming decisions."),
                   new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
