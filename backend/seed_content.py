"""NOWCOMMAND seeded teachings. Core soul: Mammon and Kairos.
Messaging is aimed at people who carry capital, payroll, or a body of work.
No archetype labels appear in member-facing copy.
Idempotent: keyed by title (drops) and slug (articles)."""
import uuid
from db import now_iso

def _drop(title, body, tags, foundational=False, quick=False):
    return {"title": title, "body_md": body, "tags": tags,
            "foundational": foundational, "quick_win": quick,
            "insight_preview": body.split("\n")[2][:160] if len(body.split("\n")) > 2 else title}

DROPS = [
 _drop("Self-Diagnostic: How Are You Holding Money & Time — Right Now?",
"""## Begin here

Answer plainly, on paper. Where does money name the decision before you pray? Where does the calendar name the season before God does? Which purchase, hire, price, or gift are you rushing because Chronos is loud?

## The distinction

Mammon is not money. Mammon is money enthroned. Chronos is not time. Chronos is time enthroned. Kairos is the appointed time, received rather than seized.

## One exact move

Name the one decision Mammon or Chronos is currently naming for you. Write the decision, the fear under it, and the date you will revisit it in prayer. Do not decide it today.

## The honest test

Seven days from now, read what you wrote. Did the fear keep its size, or did it shrink when it stopped ruling?""",
["Mammon", "Kairos", "Diagnostic"], foundational=True, quick=True),
 _drop("Acquisition Is Not Stewardship",
"""## The situation

The capital is safe. The collection grows. Land, art, first editions, another account, another property. And still the direction is not settled, because every new acquisition answers a question it cannot settle: am I worthy of what I keep?

## The misread

Mammon calls acquisition stewardship. If it is rare, beautiful, and well bought, it must be faithful. But a pile of worthy objects with no assignment is not a kept house. It is a warehouse with good taste.

## The distinction

Ownership asks, what can I get? Stewardship asks, what has been entrusted to me, and what can it become? Kairos asks the second question at the right time, before the next purchase answers the first one again.

## One exact move

Take one thing you keep and write its assignment in one sentence: who it is for, what it is for, and when it should move. If you cannot write the sentence, do not buy the next thing until you can.

## The honest test

In thirty days, can the people who will receive what you keep say what it is for, in your words, without you in the room?""",
["Mammon", "Stewardship", "Capital"]),
 _drop("The Timing of the Gift",
"""## The situation

You can give. That is not the question. The question is when, to whom, in what measure, and whether the gift prepares the receiver or merely relieves the giver.

## The misread

Chronos gives at year-end, at the tax deadline, at the moment guilt gets loud. Mammon gives to be seen, or withholds to stay in control. Neither one asks whether the heir, the child, or the work is ready to carry what lands on them.

## The distinction

A gift in Kairos lands on prepared ground. The same amount, given one season early, can crush the very person it meant to bless.

## One exact move

Choose one planned gift. Before you send it, write what the receiver must be able to carry the day after it arrives, and one conversation that prepares them. Have the conversation first.

## The honest test

After the gift, is the receiver more capable, or only more funded? Capability is the receipt.""",
["Kairos", "Giving", "Inheritance"]),
 _drop("Market Chronos, Kingdom Kairos",
"""## The situation

The market moves, the news shouts, and capital that took decades to gather starts making decisions in an afternoon. Direction after liquidity is not a portfolio problem. It is a lordship problem.

## The misread

Chronos says move now or be left behind. Mammon says your worth is the number and the number must not fall. Together they make a keeper into a trader of his own peace.

## The distinction

Kairos does not ignore timing. Kairos receives timing. There is a season to buy, a season to hold, a season to give away, and a season to do nothing on purpose.

## One exact move

Write your rules before the next loud week: what you will never decide in a day, what portion is assigned to giving regardless of markets, and who may speak into a large move. Sign it. Keep it where the statements land.

## The honest test

In the next drop, did your written rule decide, or did the headline?""",
["Kairos", "Chronos", "Capital"]),
 _drop("Payroll Without Fear",
"""## The situation

Friday is coming and people are counting on you. You carry payroll, family, and a name, and cash flow sets the mood of the house. Fear makes you grip. Gripping makes you the bottleneck. The house stands only while you never rest.

## The misread

Chronos calls anxiety diligence. Mammon calls provision your job alone. But a house that cannot stand while its keeper rests is not yet in right order, however hard the keeper works.

## The distinction

Provision is entrusted before it is earned. Margin is not what is left over. Margin is the first assignment, the space where Kairos can actually be heard.

## One exact move

Before the next payroll, set aside the margin first, even if it is small, and write the order of the house in one page: who decides what when you are away. Give that page to the person who would carry it.

## The honest test

Take one real day of rest. What broke, what held, and what did you learn about where the order still lives only in your head?""",
["Mammon", "Payroll", "Margin"]),
 _drop("The Order Lives in Your Head",
"""## The situation

New hires learn the rules by breaking them. Clients receive an invoice instead of a welcome. Your children receive money without a staged way into responsibility. Every decision still passes through you.

## The misread

You call it standards. Underneath, Chronos is running the house: everything urgent, everything through one person, no season for training because today is already full.

## The distinction

Kairos builds in stages. A guest becomes a learner, a learner becomes trusted, the trusted become stewards. The standard stops depending on your presence when the way of the house is written, shown, and practiced.

## One exact move

Write the first seven days for the next person who joins your house: what they receive, what they practice, what they may decide, and how correction comes with a way back.

## The honest test

Can a trusted person run that first week without asking you anything? If not, the order still lives in your head.""",
["Chronos", "Kairos", "House"]),
 _drop("Release Is a Timing, Not a Loss",
"""## The situation

You know the next level requires release: a manager trusted with real authority, a child trusted with real money, a successor named before crisis names one for you. And still your hand stays closed.

## The misread

Mammon calls release loss. Chronos calls it premature, always, until it is forced. A clenched hand cannot receive, and it cannot hand on either.

## The distinction

Entrustment in Kairos is staged and tested: faithful with little, then trusted with more. Release is not abdication. It is assignment, given in season, with the standard written down.

## One exact move

Choose one thing only you currently carry. Name the person, the measure, and the test date. Release that measure this week, and do not take it back in the first uncomfortable hour.

## The honest test

On the test date, judge the fruit, not your feelings during the release.""",
["Kairos", "Entrustment", "Release"]),
 _drop("Underpriced Is a Mammon Agreement",
"""## The situation

People admire the work. They say it is beautiful, exact, unlike anything else. Then you name a price that apologizes for existing, because the feast-or-famine clock is loud and the next commission has not landed.

## The misread

Mammon sets prices by fear: take the wrong work now, discount before they ask, rush the piece to meet a panic deadline. The work gets flattened and the maker gets resentful, and both call it business.

## The distinction

Your taste is not decoration. It is knowledge. Kairos prices plainly and waits rightly: the work meets its patron in its season, at a number that lets it be made well.

## One exact move

Take your next offer and write three lines before you answer: the price, the process, and who it is for. Send those three lines exactly. Do not soften the number in the same message.

## The honest test

Did the right person recognize themselves and enter cleanly, and did the wrong person leave cleanly? Both are fruit.""",
["Mammon", "Pricing", "Work"]),
 _drop("The Feast-or-Famine Clock",
"""## The situation

A commission lands and you work like the house is on fire. Then quiet comes and you call the quiet failure. Launch dates, client deadlines, and other people's urgency set the rhythm of work that was meant to be made in season.

## The misread

Chronos measures a maker by output per week. Kairos measures by appointed time: the piece finished when it is ripe, released when its people can receive it, rested between makings without shame.

## The distinction

Margin is not idleness. Margin is where the next work is conceived and where Mammon loses his vote on your calendar.

## One exact move

Put margin on the calendar before the next commission: one block each week that cannot be sold, rushed, or filled with other people's urgency. Guard it like a client.

## The honest test

After four weeks, is the work more exact, and are you less ruled by the quiet weeks?""",
["Chronos", "Kairos", "Margin"]),
 _drop("When the Work Meets Its Patron",
"""## The situation

The work is ready and the right person has not arrived, or the right person arrived and you nearly talked them out of it by explaining, discounting, and hurrying. Admire is not enter, and enter is not the same as seize.

## The misread

Mammon says close them now. Chronos says the window is closing. Both make you grasp at people who were meant to be received, not captured.

## The distinction

Kairos prepares the way in and then lets recognition do its work. The right person knows how to begin, what it asks, and why it matters. The wrong person can leave cleanly, and that departure is also mercy.

## One exact move

Write the way in for your next piece in plain words: who it is for, what it costs, how it begins, and what it asks of them. Put it where admirers actually land.

## The honest test

Are inquiries arriving already decided, or are you still convincing people the work is for them?""",
["Kairos", "Patron", "Work"]),
]

ARTICLES = [
 {"slug": "why-kairos-beats-calendar", "title": "Why Kairos Beats Calendar",
  "excerpt": "The calendar is a tool. It was never meant to be a master.",
  "tags": ["Kairos", "Chronos"], "vault": False,
  "body_md": """## The calendar is not lying. It is just not lord.

Chronos counts. Kairos appoints. A keeper who lives by Chronos alone will always feel behind: behind the market, behind payroll, behind the launch, behind the version of the work that should have shipped last season.

## What Kairos actually asks

Not, how fast? But, is it time? Capital given in season prepares an heir. A hire made in season carries a house. A price named in season lets work be made well. The same acts, forced by panic, become Mammon's instruments.

## Begin here

Take one decision the calendar is currently ruling. Write the appointed-time question beside it, and wait one full day before you obey the louder clock."""},
 {"slug": "mammon-speaks-in-every-room", "title": "Mammon Speaks in Every Room",
  "excerpt": "In the estate, in the payroll meeting, and in the studio, the voice is the same. So is the answer.",
  "tags": ["Mammon"], "vault": False,
  "body_md": """## Three rooms, one voice

To the one who keeps capital, Mammon says acquire once more and you will finally feel settled. To the one who carries payroll, Mammon says provision depends on your fear staying awake. To the one whose taste is the product, Mammon says discount now, before the quiet week proves you were never worth it.

## The answer is also one

Cast out Mammon. Rule over the Increase. Operate in Kairos. Money assigned, time received, work priced plainly, gifts given in season, houses that stand while their keeper rests.

## Begin here

Name the room you are standing in today, and the exact sentence Mammon is speaking in it. Write the Kairos sentence underneath. Act on the second one."""},
 {"slug": "the-weight-of-getting-what-you-want", "title": "The Weight of Getting What You Want",
  "excerpt": "Increase has weight. The question is whether your house, your heirs, and your calendar can carry it.",
  "tags": ["Increase", "Kairos"], "vault": False,
  "body_md": """## Increase is not light

Answered prayer arrives with payroll attached, or heirs attached, or a patron attached, or a calendar that suddenly has no margin in it. Getting what you want exposes whether Mammon or Kairos governs what comes next.

## Carry it rightly

Assign the increase before it assigns you. Decide the giving portion, the margin portion, and the rest portion while you are still clear-headed.

## Begin here

Write the three portions for the next increase, however small. Percentages on paper beat intentions in a panic."""},
]

async def seed_content(db):
    for d in DROPS:
        if not await db.drops.find_one({"title": d["title"]}):
            await db.drops.insert_one({
                "id": str(uuid.uuid4()), "published": True,
                "scheduled_for": None, "media_url": None,
                "alacarte_price_cents": None, "youtube_url": None,
                "transcript_md": None, "related_links": [],
                "community_announcement": None,
                "created_at": now_iso(), "updated_at": now_iso(), **d})
    for a in ARTICLES:
        if not await db.articles.find_one({"slug": a["slug"]}):
            await db.articles.insert_one({
                "id": str(uuid.uuid4()), "published": True,
                "subtitle": None, "cover_image_url": None,
                "seo_title": a["title"], "seo_description": a["excerpt"],
                "og_image_url": None, "scheduled_for": None,
                "sales_copy_md": None, "optin_headline": None,
                "optin_cta": None, "post_kind": "essay",
                "youtube_url": None, "published_at": now_iso(),
                "created_at": now_iso(), "updated_at": now_iso(), **a})
