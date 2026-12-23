"""Generate The Way In, the first NOWCOMMAND book for the three Keeper roads."""
import os
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from services.blackletter_fonts import register_blackletter

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "downloads")
PDF_PATH = os.path.join(OUT_DIR, "keeper_the_way_in.pdf")


def ensure_pdf(force: bool = False) -> str:
    os.makedirs(OUT_DIR, exist_ok=True)
    if os.path.exists(PDF_PATH) and not force:
        return PDF_PATH

    doc = SimpleDocTemplate(PDF_PATH, pagesize=LETTER,
                            leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                            topMargin=0.9 * inch, bottomMargin=0.9 * inch,
                            title="The Way In — NOWCOMMAND")
    styles = getSampleStyleSheet()
    fonts = register_blackletter()
    blackletter = fonts["GrenzeGotisch-ExtraBold"]
    blackletter_bold = fonts["GrenzeGotisch-Bold"]
    wordmark = fonts["UnifrakturMaguntia"]
    gold = HexColor("#D4AF37")
    cream = HexColor("#14231B")
    muted = HexColor("#46554C")

    title = ParagraphStyle("title", parent=styles["Title"], fontName=blackletter,
                           fontSize=48, leading=50, alignment=TA_LEFT, textColor=cream)
    over = ParagraphStyle("over", parent=styles["Normal"], fontName=blackletter_bold,
                          fontSize=14, leading=18, textColor=gold, spaceAfter=8)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName=blackletter_bold,
                        fontSize=24, leading=28, textColor=cream, spaceBefore=18, spaceAfter=8)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontName="Helvetica",
                          fontSize=11, leading=16, textColor=cream)
    foot = ParagraphStyle("foot", parent=styles["BodyText"], fontName="Helvetica-Oblique",
                          fontSize=9, leading=12, textColor=muted)

    def page_decoration(canv, doc_):
        canv.saveState()
        canv.setFillColor(HexColor("#F3EDE0"))
        canv.rect(0, 0, LETTER[0], LETTER[1], fill=1, stroke=0)
        canv.setStrokeColor(gold)
        canv.setLineWidth(0.5)
        canv.rect(0.5 * inch, 0.5 * inch, LETTER[0] - 1 * inch, LETTER[1] - 1 * inch, stroke=1, fill=0)
        canv.setFont(wordmark, 13)
        canv.setFillColor(gold)
        canv.drawString(0.9 * inch, 0.65 * inch, "NOWCOMMAND // ROBIN ANGEL")
        canv.drawRightString(LETTER[0] - 0.9 * inch, 0.65 * inch, f"PAGE {doc_.page}")
        canv.restoreState()

    story = []
    story.append(Paragraph("NOWCOMMAND // THE THREE ROADS", over))
    story.append(Paragraph("The Way In", title))
    story.append(Spacer(1, 18))
    story.append(Paragraph(
        "What you carry must be received by someone else, and the way in was never designed. "
        "This book is the first design. It is for the Collector-Patron who must hand on stewardship, "
        "not only assets; for the Kingdom Steward whose house must stand in their absence; and for "
        "the Aesthete Worldbuilder whose work is admired and not yet entered.",
        body))
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "Read your road first. Then read the other two, because every Keeper meets all three matters in time.",
        body))

    codes = [
        ("I &mdash; The Keeper",
         "A Keeper is not the person who has the most. A Keeper is the person who can be trusted with what they have. "
         "You already have capacity: money, taste, or payroll. You are not here for rescue. You are here for order, "
         "beauty, privacy, and a standard that holds."),
        ("II &mdash; The Exact Problem",
         "What you carry must pass to someone else. To an heir, a hire, a client, a patron, a child, a successor. "
         "Today that passing happens by accident, and the accident is teaching people the wrong thing. "
         "The estate teaches access without duty. The house teaches dependence on the owner. The work teaches admiration without entry."),
        ("III &mdash; The Collector-Patron",
         "Acquisition is not stewardship. Name the stages plainly: guest, patron, steward, heir. "
         "Give the future keeper one small true duty, and let the record, not your hope, say when they are ready for more. "
         "Hand on the story and the standard with the assets, or the assets will arrive without their meaning."),
        ("IV &mdash; The Kingdom Steward",
         "The order of your house must be written, shown, and practiced. Name the stages: guest, learner, trusted, steward. "
         "Correct with a way back, never with shame. Release people into a standard that holds when you leave the room, "
         "so the house can survive your hands."),
        ("V &mdash; The Aesthete Worldbuilder",
         "Admire is not enter. State the price, the process, and the right person in plain words. "
         "Let the right one enter with honor and the wrong one leave cleanly. "
         "You are a source, not a vendor, and the work does not have to shrink to be entered."),
        ("VI &mdash; One Exact Move",
         "Choose one matter, one person, and one step. Write the first step down where the right person will see it. "
         "A designed way in begins smaller than you think and plainer than you want. That is why it works."),
        ("VII &mdash; One Honest Test",
         "Give the move thirty days and read the record. Did the duty get carried? Did the rule hold in your absence? "
         "Could the admirer name the first step? The record will tell the truth without flattery, and the next move will be clear."),
    ]
    for h, p_ in codes:
        story.append(Paragraph(h, h2))
        story.append(Paragraph(p_, body))

    story.append(PageBreak())
    story.append(Paragraph("YOUR FIRST WEEK IN THE ROOM", h2))
    story.append(Paragraph(
        "1. Choose your road in your dashboard.<br/>"
        "2. Read the manifesto and the house rules.<br/>"
        "3. Read the first teaching on your road and write one private note.<br/>"
        "4. On Saturday, the next teaching will be placed in the room.",
        body))
    story.append(Spacer(1, 24))

    # ---- The three roads at a glance ----
    story.append(PageBreak())
    story.append(Paragraph("THE THREE ROADS // AT A GLANCE", over))
    story.append(Paragraph("One Room,<br/>Three Roads", title))
    story.append(Spacer(1, 14))
    story.append(Paragraph(
        "One identity, one room, one price. The road changes your first matter and the order of your teachings. "
        "It never changes the truth of the offer.",
        body))
    roads = [
        ("The Collector-Patron",
         "First matter: possession. What have I been given to keep? The path runs guest, patron, steward, heir. "
         "The promise is a room worthy of what you keep, and stewardship handed on with the assets."),
        ("The Kingdom Steward",
         "First matter: entrustment. What must I release so it holds after me? The path runs guest, learner, trusted, steward. "
         "The promise is a house that stands, and a standard that holds when you are not in the room."),
        ("The Aesthete Worldbuilder",
         "First matter: fascination. How do I make my world encounterable? The path runs admire, approach, enter, receive. "
         "The promise is a way in worthy of the work, with the work unshrunk."),
    ]
    for h, p_ in roads:
        story.append(Paragraph(h, h2))
        story.append(Paragraph(p_, body))
    story.append(Spacer(1, 18))
    story.append(Paragraph(
        "The right people know how to enter. The standard holds when you are not in the room. &mdash; Robin Angel",
        foot))

    doc.build(story, onFirstPage=page_decoration, onLaterPages=page_decoration)
    return PDF_PATH
