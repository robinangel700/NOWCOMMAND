"""Plain invitation copy for a teaching or essay.

No pressure, no invented proof, no promised outcome. Each variant names
the Keeper, the problem, and the next plain step. Robin edits before use.
"""
import random
from typing import Dict, List


OPENINGS = [
    "What you carry must be received by someone else.",
    "The estate is safe. It has no way to receive people.",
    "Your people learn the rules by breaking them.",
    "People admire the work. They cannot find the way in.",
    "A Keeper is not the person who has the most. A Keeper can be trusted with what they have.",
    "The right people know how to enter, and the standard holds when you are not in the room.",
    "Acquisition is not stewardship.",
    "Admire is not enter.",
]

CTAS_MEMBER = [
    "The teaching is in the room now.",
    "Read it slowly. Take the one exact move.",
    "Open your road and take the honest test.",
]

CTAS_PUBLIC = [
    "The Tuesday letter is free. One plain teaching each week.",
    "Read the essay in full, free.",
    "The room, the roads, and the price are stated plainly at NOWCOMMAND.",
]


def for_drop(d: Dict, public: bool = False, days_left: int = 21) -> List[Dict]:
    """Five plain variants for a Saturday teaching."""
    title = d.get("title", "")
    preview = d.get("insight_preview") or (d.get("body_md") or "")[:240]
    ctas = CTAS_PUBLIC if public else CTAS_MEMBER
    openings = random.sample(OPENINGS, k=min(5, len(OPENINGS)))
    place = "inside NOWCOMMAND" if not public else "in the Tuesday letter"
    return [
        {"platform": "Facebook (long)",
         "copy": f"{openings[0]}\n\n{preview}\n\nThis week's teaching {place} is \"{title}\".\n\n{ctas[0]}"},
        {"platform": "Instagram (caption)",
         "copy": f"{openings[1]}\n\n\"{title}\"\n\n{preview[:160]}\n\n{ctas[1 % len(ctas)]}\n\n#keeper #stewardship #nowcommand"},
        {"platform": "Story / Reel hook",
         "copy": f"{openings[2]}\n\n\"{title}\"\n\n{ctas[2 % len(ctas)]}"},
        {"platform": "X / Threads",
         "copy": f"{openings[3]}\n\n\"{title}\" — {ctas[0]}"},
        {"platform": "Email broadcast",
         "copy": f"Subject: {title}\n\n{openings[4]}\n\n{preview}\n\n{ctas[1 % len(ctas)]}"},
    ]


def for_article(a: Dict, public: bool = True) -> List[Dict]:
    title = a.get("title", "")
    excerpt = a.get("excerpt") or (a.get("body_md") or "")[:240]
    openings = random.sample(OPENINGS, k=min(5, len(OPENINGS)))
    return [
        {"platform": "Facebook (long)",
         "copy": f"{openings[0]}\n\n{excerpt}\n\n\"{title}\" is free to read at NOWCOMMAND. The link is in the comments."},
        {"platform": "Instagram (caption)",
         "copy": f"{openings[1]}\n\n\"{title}\"\n\n{excerpt[:160]}\n\nFree to read. The link is in the profile.\n\n#keeper #stewardship #nowcommand"},
        {"platform": "Story / Reel hook",
         "copy": f"{openings[2]}\n\n\"{title}\" — free to read."},
        {"platform": "X / Threads",
         "copy": f"{openings[3]}\n\n\"{title}\" — free at NOWCOMMAND. The Tuesday letter carries one teaching each week."},
        {"platform": "Email broadcast",
         "copy": f"Subject: {title}\n\n{openings[4]}\n\n{excerpt}\n\nRead it free. The library and the Saturday teachings belong to the room."},
    ]
