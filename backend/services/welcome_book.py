"""Generate The House That Holds, the NOWCOMMAND welcome book."""
import os
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.colors import HexColor, black
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from services.blackletter_fonts import register_blackletter

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "downloads")
PDF_PATH = os.path.join(OUT_DIR, "keeper_the_house_that_holds.pdf")


def ensure_pdf(force: bool = False) -> str:
    os.makedirs(OUT_DIR, exist_ok=True)
    if os.path.exists(PDF_PATH) and not force:
        return PDF_PATH

    doc = SimpleDocTemplate(PDF_PATH, pagesize=LETTER,
                            leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                            topMargin=1.0 * inch, bottomMargin=0.9 * inch,
                            title="The House That Holds — NOWCOMMAND")
    styles = getSampleStyleSheet()
    fonts = register_blackletter()
    blackletter = fonts["GrenzeGotisch-ExtraBold"]
    blackletter_bold = fonts["GrenzeGotisch-Bold"]
    wordmark = fonts["UnifrakturMaguntia"]
    gold = HexColor("#D4AF37")
    cream = HexColor("#14231B")
    muted = HexColor("#46554C")

    cover_title = ParagraphStyle("ctitle", parent=styles["Title"], fontName=blackletter,
                                 fontSize=58, leading=60, alignment=TA_LEFT, textColor=cream)
    cover_sub = ParagraphStyle("csub", parent=styles["Normal"], fontName="Helvetica-Oblique",
                               fontSize=14, leading=20, textColor=muted)
    over = ParagraphStyle("over", parent=styles["Normal"], fontName=blackletter_bold,
                          fontSize=14, leading=18, textColor=gold, spaceAfter=8)
    chapter = ParagraphStyle("ch", parent=styles["Heading1"], fontName=blackletter,
                             fontSize=36, leading=40, textColor=cream, spaceBefore=24, spaceAfter=12)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName=blackletter_bold,
                        fontSize=22, leading=26, textColor=cream, spaceBefore=14, spaceAfter=6)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontName="Helvetica",
                          fontSize=11, leading=17, textColor=cream, spaceAfter=10)
    quote = ParagraphStyle("quote", parent=styles["BodyText"], fontName="Helvetica-Oblique",
                           fontSize=12, leading=18, textColor=cream, leftIndent=24, spaceAfter=14)

    def page_dec(canv, doc_):
        canv.saveState()
        canv.setFillColor(HexColor("#F3EDE0"))
        canv.rect(0, 0, LETTER[0], LETTER[1], fill=1, stroke=0)
        canv.setStrokeColor(gold)
        canv.setLineWidth(0.5)
        canv.rect(0.5 * inch, 0.5 * inch, LETTER[0] - 1 * inch, LETTER[1] - 1 * inch, stroke=1, fill=0)
        canv.setFont(wordmark, 13)
        canv.setFillColor(gold)
        canv.drawString(0.9 * inch, 0.65 * inch, "THE HOUSE THAT HOLDS // ROBIN ANGEL")
        canv.drawRightString(LETTER[0] - 0.9 * inch, 0.65 * inch, f"PAGE {doc_.page}")
        canv.restoreState()

    story = []
    # Cover
    story.append(Spacer(1, 80))
    story.append(Paragraph("// NOWCOMMAND // THE WELCOME BOOK", over))
    story.append(Spacer(1, 30))
    story.append(Paragraph("The House", cover_title))
    story.append(Paragraph("That Holds", cover_title))
    story.append(Spacer(1, 30))
    story.append(Paragraph("For the Keeper whose standard must hold when they leave the room.", cover_sub))
    story.append(Spacer(1, 60))
    story.append(Paragraph("by Robin Angel", cover_sub))
    story.append(PageBreak())

    # Foreword
    story.append(Paragraph("FOREWORD", chapter))
    story.append(Paragraph(
        "You carry something consequential. An estate, a house, a company, a collection, a body of work, a name. "
        "You did not come here to be rescued, and no one in this room will treat you as though you did.",
        body))
    story.append(Paragraph(
        "The trouble is exact, and it is the same on all three roads. What you carry must be received by someone else, "
        "and the way in was never designed. So heirs meet access before duty, hires learn rules by breaking them, "
        "and admirers praise the work and cannot find the path to enter it.",
        body))
    story.append(Paragraph(
        "This book is short on purpose. Read it in one sitting. Then take the first teaching on your road.",
        body))
    story.append(PageBreak())

    chapters = [
        ("Chapter I", "The Keeper",
         [("Trusted With What You Have", "A Keeper is not the person who has the most. A Keeper is the person who can be trusted with what they have. Worth before wealth is the center of this room. Money, when it comes, is fruit and evidence. It is never the lead."),
          ("The Filter Is Reverence", "Scripture, beauty, old books, exactness, and a private court. If those words feel like home, you are in the right room. If they feel like decoration, this room will not become plainer to keep you.")]),
        ("Chapter II", "The Collector-Patron",
         [("Acquisition Is Not Stewardship", "You know how to recognize what is rare. The work now is the room around the things: the story told in order, the standard made visible, and duties given in season so an heir becomes a steward before the assets arrive."),
          ("Guest, Patron, Steward, Heir", "Name the stage each person truly stands in. Give the next small duty. Let the record speak. Hand on stewardship, not only assets.")]),
        ("Chapter III", "The Kingdom Steward",
         [("The Order in Your Head", "Your house already teaches something. If the order lives only in you, it teaches dependence on you. Write the way of the house down. Show it with your hands. Practice it with your people."),
          ("Guest, Learner, Trusted, Steward", "Trust is a record built in stages. Correct with a way back, never with shame. Release people into a standard that holds in your absence, so the house survives your hands.")]),
        ("Chapter IV", "The Aesthete Worldbuilder",
         [("Admire Is Not Enter", "Your taste is a form of knowledge. The work does not need to shrink. The way in needs design: price, process, and right person, stated plainly where admiration already gathers."),
          ("A Source, Not a Vendor", "A bucket empties. A spring keeps producing. Build the banks that let the spring be approached, and let the wrong person leave cleanly, early, with dignity.")]),
        ("Chapter V", "The Way In, Designed",
         [("One Exact Move", "Every teaching in this room ends the same way. One situation, the misread, the distinction, one exact move, one honest test. Small, plain, and true beats large, vague, and flattering."),
          ("The Silent Expanse", "After an offer, a person sits in quiet and decides. Do not fill that quiet with pressure. State the price, state the terms, and let a Keeper recognize a worthy room.")]),
        ("Chapter VI", "Privacy and Lineage",
         [("The Silent Room", "Members are not listed in public. What is shared in the room stays in the room. Your notes are your private margin, and your work remains yours."),
          ("What Lasts", "Build the thing that can be given. A room, a standard, a story, and people prepared to carry them. That is lineage, and it outlasts every season of acquisition.")]),
        ("Chapter VII", "Your First Thirty Days",
         [("The Practice", "Choose your road. Read one teaching each week and take its honest test. Write one private note each time, naming the situation as it truly is. On the thirtieth day, read your notes in order. The record will show you the next exact move.")]),
    ]
    for num, title, sections in chapters:
        story.append(Paragraph(num.upper(), over))
        story.append(Paragraph(title, chapter))
        for h, p_ in sections:
            story.append(Paragraph(h, h2))
            story.append(Paragraph(p_, body))
        story.append(PageBreak())

    # Closing
    story.append(Paragraph("A PLAIN BLESSING", chapter))
    story.append(Paragraph(
        "May the right people know how to enter what you carry. "
        "May your standard hold when you are not in the room. "
        "May what you keep be received, and handed on, with its meaning intact.",
        quote))
    story.append(Paragraph("\u2014 Robin Angel", body))

    doc.build(story, onFirstPage=page_dec, onLaterPages=page_dec)
    return PDF_PATH
