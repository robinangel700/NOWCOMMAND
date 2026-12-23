"""NOWCOMMAND content for the three Keeper roads.

Robin confirmed there are no active subscribers, so this is the founding
content of the room, written to be seeded whole. Every teaching follows
the same honest shape: the situation, the misread, the distinction, one
exact move, and one honest test. Nothing here promises an outcome.
"""
import uuid

ROADS = {
    "collector": "Collector-Patron",
    "steward": "Kingdom Steward",
    "worldbuilder": "Aesthete Worldbuilder",
}


def _teaching(title, road, preview, situation, misread, distinction, move, test, quiz):
    body = (
        f"## The situation\n\n{situation}\n\n"
        f"## The misread\n\n{misread}\n\n"
        f"## The distinction\n\n{distinction}\n\n"
        f"## One exact move\n\n{move}\n\n"
        f"## One honest test\n\n{test}\n"
    )
    return {
        "title": title,
        "road": road,
        "insight_preview": preview,
        "body_md": body,
        "tags": [ROADS[road].upper(), "THE WAY IN"],
        "quiz": quiz,
    }


TEACHINGS = [
    _teaching(
        "Guest, Patron, Steward, Heir",
        "collector",
        "Access is not responsibility. Each person who meets what you keep needs the step that matches what they have proved.",
        "You have built or received something worth keeping. Land, a collection, a company, a house, a name. The people around it meet access and status first. An heir meets money before duty. An advisor meets assets before assignment. A guest meets the room before the reason for the room.",
        "The misread is that love, blood, or a signature has already prepared a person to carry a thing. It has not. A person can be dear to you and still be a guest in the matter of keeping.",
        "There are four honest places to stand. A guest receives welcome. A patron gives honor and support. A steward carries a named duty and answers for it. An heir receives what will one day be theirs to keep. Trouble begins when a guest is treated as an heir, or an heir is never asked to become a steward.",
        "Choose one person and one thing you keep. Write which place they truly stand in today, not the place you hope they will stand in later. Then name the one duty that would move them one step nearer, and give them that duty in plain words.",
        "In thirty days, look at the record. Did they carry the small duty without being chased? The record will tell you more than your hope will.",
        {
            "q": "A beloved heir has never carried a duty in the estate. Where do they stand today?",
            "options": ["Heir, fully ready", "Guest, until proved with a small duty", "Patron, because they are family"],
            "correct_index": 1,
        },
    ),
    _teaching(
        "Acquisition Is Not Stewardship",
        "collector",
        "Buying the right thing is the beginning. Keeping it well, and preparing its next keeper, is the work.",
        "You know how to recognize what is rare. You have the eye, the patience, and the means. The collection grows. The house fills. The land is secured. And still a quiet question follows you from room to room. Is this worthy of me, and am I worthy of it?",
        "The misread is that the next acquisition will answer the question. It will not. One more worthy object added to a room with no way in only makes the pile more beautiful and the duty less clear.",
        "Acquisition asks, what can I get? Stewardship asks, what has been entrusted to me, and what can it become? The first question ends at the purchase. The second question begins there, and it includes the people who will one day stand where you stand.",
        "Take the finest thing you keep. Write three sentences about it. What it is. Why it matters. Who must learn to keep it after you. Put the page where the thing itself is kept, so the story and the object are never separated again.",
        "Show the page to one trusted person. If they can say back why the thing matters and what keeping it asks, the room has begun to exist.",
        {
            "q": "What question marks the turn from acquisition to stewardship?",
            "options": ["What else can I get?", "What has been entrusted to me, and what can it become?", "What will this be worth?"],
            "correct_index": 1,
        },
    ),
    _teaching(
        "Hand On Stewardship, Not Only Assets",
        "collector",
        "An inheritance that lands before a person is prepared is a weight. Prepared, it is a charge they can carry with honor.",
        "The papers are in order. The trust is written. The accounts are named. On paper, everything will pass cleanly. But no one has been shown the standard, the story, or the duties. The estate is safe, and it has no way to receive people.",
        "The misread is that a clean transfer is the same as a faithful one. Assets can move in a day. Stewardship is learned over seasons, in small duties, under a standard that can be seen.",
        "You are not only handing on things. You are handing on a way of keeping things. The heir who has practiced with little can be trusted with more. The heir who has only waited can only guess.",
        "Give one future keeper one real duty this month. Let them host the guest, tend the land, read the letters, or sit with the advisor. Stay near enough to correct, and far enough to let the duty be truly theirs.",
        "Afterward, ask them what the duty taught them. A steward can name the standard. A guest can only name the experience.",
        {
            "q": "What must be handed on beside the assets?",
            "options": ["Only the documents", "The story, the standard, and practiced duties", "A larger allowance"],
            "correct_index": 1,
        },
    ),
    _teaching(
        "The Order Lives in Your Head",
        "steward",
        "Your people learn the rules by breaking them. That is not a people problem. It is a way-in problem.",
        "You carry payroll, family, clients, and a name. The order of the house is real, and you can feel it the moment it is broken. But the order lives in your head. A new hire learns by trial. A client receives an invoice before a welcome. Your children receive money before they receive a staged way into responsibility.",
        "The misread is that good people should simply know. They cannot know what has never been written, shown, and practiced. When every decision passes through you, the house is teaching dependence on you, even while you pray for people who can carry weight.",
        "A house that holds has a way that can be seen. Written, so it can be read. Shown, so it can be believed. Practiced, so it can be trusted. Then your presence becomes a blessing to the house instead of the only thing holding it up.",
        "Choose the one rule your people break most often. Write it in one plain sentence, with the reason under it. Put it where the work begins, and walk the next person through it yourself, once, slowly.",
        "Leave the room for one full working day. If the rule holds without your voice, it has begun to belong to the house.",
        {
            "q": "Why do good people keep breaking the order of the house?",
            "options": ["They do not care", "The order has never been written, shown, and practiced", "They need more pressure"],
            "correct_index": 1,
        },
    ),
    _teaching(
        "Guest, Learner, Trusted, Steward",
        "steward",
        "Every person who joins your house is being formed by something. Give the forming a design.",
        "A hire arrives. A client signs. A child comes of age. A partner draws near. Each one is already being initiated into something, by accident or by design. By accident, they learn that the owner is the door, the judge, and the rescue. By design, they learn the way of the house.",
        "The misread is that trust is a feeling you grant when someone seems ready. Trust is a record. It is built in stages, and each stage has its own honor and its own limit.",
        "A guest is welcomed and shown the house. A learner practices under a clear standard. The trusted carry real weight and can be corrected without shame. A steward keeps the standard for others and can be left with the keys. No stage is a lesser worth. Each stage is a true place.",
        "Name the stages for one part of your house, in writing, where your people can read them. Beside each stage, write what is given and what is asked. Let no one have to guess where they stand.",
        "Ask one person on your team which stage they believe they are in, and what the next stage asks. If they can answer plainly, the way in is working.",
        {
            "q": "What is trust, in a house that holds?",
            "options": ["A feeling about a person", "A record built in clear stages", "A reward for loyalty alone"],
            "correct_index": 1,
        },
    ),
    _teaching(
        "The Standard Holds When You Leave the Room",
        "steward",
        "The test of your house is not how it runs beside you. It is how it runs in your absence, and after your hands.",
        "You are the one who makes it hold. That sentence has carried you for years, and it is beginning to cost you. You cannot be away without worry. You cannot be sick without the house bending. You ask what has been entrusted to you, and whether it will survive your hands.",
        "The misread is that release is the same as letting go of the standard. Release is the opposite. You release people into a standard that no longer needs your body in the room to be true.",
        "Receive, cultivate, increase, release. That is the pulse of a steward. A clenched hand cannot receive, and a house that cannot stand without you cannot be handed on. The standard must become the keeper when you are gone.",
        "Choose one decision that only you make. Write how it is made, in plain steps, with the reason for each step. Give the next one to a trusted person, and let their record, not your fear, judge the result.",
        "Take one true day away, with your phone quiet. What held, what bent, and what broke will show you exactly where the way in still needs design.",
        {
            "q": "What does release mean for a Kingdom Steward?",
            "options": ["Lowering the standard", "Releasing people into a standard that holds without you", "Walking away from the house"],
            "correct_index": 1,
        },
    ),
    _teaching(
        "Admire Is Not Enter",
        "worldbuilder",
        "People love the work and cannot find the way in. Admiration is not a path. It is a sign that a path is missing.",
        "Your taste is the product. You make rooms, objects, gatherings, and worlds that people remember. They praise the work in public. Then they go quiet. They do not know what to ask for, what it costs, how it begins, or whether they are the right person to ask.",
        "The misread is that the work needs to be louder, cheaper, or simpler to be entered. The work is not too much. The way in is too hidden. Your standard lives as a password, and the right people are standing outside it, embarrassed to knock.",
        "Admire and enter are two different acts. Admiration needs beauty. Entry needs a path. The path can be as beautiful as the work, and it must be as exact. The right person should know how to begin, what it asks, and why it matters.",
        "Write the first step into your work in three plain sentences. Who it is for. What happens first. What it costs to begin. Put those sentences where admiration already gathers, and change nothing about the work itself.",
        "Watch the next ten people who praise the work. If the right ones can name the first step without asking you in private, the path has begun to carry its weight.",
        {
            "q": "Why do admirers go quiet instead of entering?",
            "options": ["The work is too beautiful", "They cannot see the first step, the price, or whether they belong", "They were never serious"],
            "correct_index": 1,
        },
    ),
    _teaching(
        "Price, Process, Right Person",
        "worldbuilder",
        "Clarity is not the enemy of mystery. The mystery belongs in the work. The way in should be plain.",
        "You have been told your work is too niche, too slow, or too much. So the price stays vague, the process stays in your head, and every inquiry becomes a private negotiation with your own standard. You end each one a little more tired and a little less sure of the name you are building.",
        "The misread is that plain terms will flatten the work. Plain terms protect the work. When the price and the process are clear, the conversation can finally be about the thing itself.",
        "Three clarities guard a worldbuilder. The price, stated without apology. The process, shown in its true order. The right person, described so exactly that the wrong person can recognize themselves and leave cleanly. You are a source, not a vendor, and a source has banks as well as water.",
        "Write your price, your process, and your right person on one page. Read it aloud. If any sentence apologizes for the standard, cut the apology and keep the standard.",
        "Send the page to the next person who asks. A clean yes or a clean no, without a long private rescue, means the page is doing its work.",
        {
            "q": "What do plain terms protect?",
            "options": ["The mystery of the price", "The work itself, from being negotiated down in private", "The feelings of the wrong person"],
            "correct_index": 1,
        },
    ),
    _teaching(
        "The Wrong Person Leaves Cleanly",
        "worldbuilder",
        "A well-designed way in does two kindnesses at once. The right person enters with honor. The wrong person leaves without shame.",
        "Not everyone who admires your world belongs inside it. Some want the look without the standard. Some want your taste at a price that would require you to shrink. Each wrong entry costs you weeks, and teaches your right people that the standard can be bargained with.",
        "The misread is that a no must be cold to be true. A clean no is a form of care. It honors the person, the work, and the people already inside.",
        "The standard is a map, not a wall. A map shows who the road is for and where it leads. When the map is plain, the wrong person can see the mismatch early and leave with their dignity, and you never have to lower the work to be entered.",
        "Write the sentence you will use when the fit is wrong. Make it plain, kind, and final. Keep it where you answer inquiries, so you never have to invent it while tired.",
        "Use it once, exactly as written. If the person leaves thanked and clear, and your standard stands untouched, the sentence is true.",
        {
            "q": "What does a well-designed way in do for the wrong person?",
            "options": ["It shames them into trying harder", "It lets them leave cleanly, early, with dignity", "It hides the price until they are committed"],
            "correct_index": 1,
        },
    ),
]


def _article(title, slug, road, excerpt, body, vault):
    return {
        "title": title,
        "slug": slug,
        "subtitle": ROADS[road],
        "excerpt": excerpt,
        "body_md": body,
        "tags": [ROADS[road].upper()],
        "vault": vault,
        "seo_title": f"{title} · NOWCOMMAND",
        "seo_description": excerpt,
        "optin_headline": "THE TUESDAY LETTER",
        "optin_cta": "One plain teaching each Tuesday, for the Keeper who carries something consequential.",
    }


ARTICLES = [
    _article(
        "What You Keep Must Be Received",
        "what-you-keep-must-be-received",
        "collector",
        "The estate is safe. The collection is worthy. The people who will receive it have not yet been shown how to enter.",
        "## The room around the things\n\n"
        "A collection can be complete and still be homeless. The objects are kept, the papers are signed, the land is held, and yet there is no room around what you keep, no story told in order, no duty given in season, no path by which a guest becomes a patron, a patron a steward, and a steward an heir.\n\n"
        "This is the quiet trouble of the Collector-Patron. Acquisition was mastered years ago. Stewardship is the work now. The question is no longer what else can be gathered. The question is what has been entrusted to you, and what it can become in hands that have been prepared.\n\n"
        "## The first matter\n\n"
        "Begin with one thing and one person. Write what the thing is, why it matters, and who must learn to keep it. Give that person one small true duty. The record of that duty will teach you more than another purchase ever will.\n\n"
        "NOWCOMMAND is a private room where this work is taken seriously, one teaching at a time, among Keepers who answer to beauty and exactness.",
        False,
    ),
    _article(
        "Your People Learn the Rules by Breaking Them",
        "your-people-learn-the-rules-by-breaking-them",
        "steward",
        "The order of your house is real. It lives in your head. That is why the house bends when you leave the room.",
        "## Dependence is being taught\n\n"
        "Every house initiates its people into something. If the order lives only in the owner, the house teaches dependence on the owner. Hires guess. Clients wait. Children receive before they are staged into responsibility. Then the owner carries more, and calls it faithfulness.\n\n"
        "The Kingdom Steward is not being asked to care less. The Steward is being asked to write the way of the house down, show it with their own hands, and practice it with their people until the standard holds in their absence.\n\n"
        "## The first matter\n\n"
        "Name the stages. Guest, learner, trusted, steward. Write what is given and what is asked at each stage. Let no one in your house have to guess where they stand.\n\n"
        "NOWCOMMAND gathers Stewards who want the house to stand, and to survive their hands.",
        False,
    ),
    _article(
        "Admired, and Not Entered",
        "admired-and-not-entered",
        "worldbuilder",
        "People love the work. They cannot find the way in. The standard is real, and it lives as a password.",
        "## The password problem\n\n"
        "The Aesthete Worldbuilder does not suffer from a lack of beauty. The work is seen, praised, and remembered. Then the admirer goes quiet, because the first step is hidden, the price is vague, and no one has told them whether they are the right person to ask.\n\n"
        "The answer is not to shrink the work. The answer is to design the way in with the same exactness as the work itself. Price, process, and right person, stated plainly, so the right one enters with honor and the wrong one leaves cleanly.\n\n"
        "## The first matter\n\n"
        "Write the first step in three plain sentences and put it where admiration already gathers. Change nothing about the work.\n\n"
        "NOWCOMMAND is for the worldbuilder who is a source, not a vendor, and who refuses to flatten the work to be entered.",
        False,
    ),
    _article(
        "The Worthy Room",
        "the-worthy-room",
        "collector",
        "You are carrying something too consequential to leave outside a room like this. The room must be worthy of it, and you of the room.",
        "## Worth before wealth\n\n"
        "A Keeper is not the person who has the most. A Keeper is the person who can be trusted with what they have. That sentence judges every acquisition and every gift. It asks whether the room is worthy of the thing, and whether the keeper is worthy of the room.\n\n"
        "Build the room before the next thing arrives. Story, standard, duties, and a path for people to enter in their right order. Then what you keep can be received, and handed on, without losing its meaning on the way.\n\n"
        "## The practice\n\n"
        "Walk your own rooms as a guest would. Where would a trusted heir stand? What would they touch first? What would no one think to tell them? Write the answers down. That page is the beginning of the room.",
        True,
    ),
    _article(
        "The Way of the House, Written",
        "the-way-of-the-house-written",
        "steward",
        "Written, shown, practiced. Three words that turn an owner's burden into a house that can stand.",
        "## Three verbs\n\n"
        "Written, so the standard can be read when you are not there to say it. Shown, so your people believe it is real and not a mood. Practiced, so trust becomes a record and not a hope.\n\n"
        "Most houses attempt only the second verb, and only on the owner's best days. The Steward who writes the way down is not becoming cold or corporate. The Steward is making room for other people to be faithful.\n\n"
        "## The practice\n\n"
        "Take one recurring decision and write how it is made. Give the next one away. Correct with a way back, never with shame. Repeat until the house can correct itself in your voice without your presence.",
        True,
    ),
    _article(
        "A Source, Not a Vendor",
        "a-source-not-a-vendor",
        "worldbuilder",
        "A bucket eventually empties. A spring keeps producing. Build the banks that let the spring be approached.",
        "## Banks for the spring\n\n"
        "The vendor waits to be chosen and bends to be kept. The source produces from its own depth and states its terms plainly. Both can be paid. Only one can be at peace.\n\n"
        "Your taste is a form of knowledge. Treat it that way. Name the price. Show the process. Describe the right person so exactly that admiration can become entry, and mismatch can become a clean, kind no.\n\n"
        "## The practice\n\n"
        "Read your own page as a stranger who loves the work. Can you find the first step in under a minute? If not, the spring is fine. The banks are missing.",
        True,
    ),
]


PATHS = [
    ("collector", "The Collector-Patron Road", "From acquisition to stewardship. Guest, patron, steward, heir, and a room worthy of what you keep."),
    ("steward", "The Kingdom Steward Road", "From carrying it all to a house that stands. Guest, learner, trusted, steward, and a standard that holds in your absence."),
    ("worldbuilder", "The Aesthete Worldbuilder Road", "From admired to entered. Price, process, and right person, stated plainly, with the work unshrunk."),
]


async def seed_keeper_content(db, now_iso):
    """Seed the founding teachings, essays, library pieces, quizzes, and roads.

    Idempotent by title and slug. Seeded records are marked so Robin can
    tell founding content from anything she adds later in Admin.
    """
    drop_ids = {}
    for t in TEACHINGS:
        existing = await db.drops.find_one({"title": t["title"]})
        doc = {
            "title": t["title"],
            "body_md": t["body_md"],
            "media_url": None,
            "foundational": True,
            "scheduled_for": None,
            "insight_preview": t["insight_preview"],
            "quick_win": False,
            "alacarte_price_cents": None,
            "tags": t["tags"],
            "youtube_url": None,
            "transcript_md": None,
            "related_links": [],
            "community_announcement": None,
            "published": True,
            "seeded_keeper": True,
            "keeper_road": t["road"],
        }
        if existing:
            drop_ids[t["title"]] = existing["id"]
            await db.drops.update_one({"id": existing["id"]}, {"$set": doc})
        else:
            did = str(uuid.uuid4())
            drop_ids[t["title"]] = did
            await db.drops.insert_one({
                **doc,
                "id": did,
                "published_at": now_iso(),
                "created_at": now_iso(),
                "created_by": "keeper-seed",
            })
        quiz = await db.quizzes.find_one({"drop_id": drop_ids[t["title"]]})
        quiz_doc = {
            "drop_id": drop_ids[t["title"]],
            "title": f"One honest test · {t['title']}",
            "questions": [t["quiz"]],
            "seeded_keeper": True,
        }
        if quiz:
            await db.quizzes.update_one({"id": quiz["id"]}, {"$set": quiz_doc})
        else:
            await db.quizzes.insert_one({**quiz_doc, "id": str(uuid.uuid4()), "created_at": now_iso()})

    for a in ARTICLES:
        existing = await db.articles.find_one({"slug": a["slug"]})
        doc = {
            **a,
            "cover_image_url": None,
            "og_image_url": None,
            "scheduled_for": None,
            "sales_copy_md": None,
            "post_kind": "essay",
            "youtube_url": None,
            "published": True,
            "seeded_keeper": True,
        }
        if existing:
            await db.articles.update_one({"id": existing["id"]}, {"$set": doc})
        else:
            await db.articles.insert_one({
                **doc,
                "id": str(uuid.uuid4()),
                "published_at": now_iso(),
                "created_at": now_iso(),
                "created_by": "keeper-seed",
            })

    for road, title, description in PATHS:
        ordered = [drop_ids[t["title"]] for t in TEACHINGS if t["road"] == road]
        existing = await db.learning_paths.find_one({"title": title})
        doc = {"title": title, "description": description, "ordered_drop_ids": ordered, "seeded_keeper": True, "keeper_road": road}
        if existing:
            await db.learning_paths.update_one({"id": existing["id"]}, {"$set": doc})
        else:
            await db.learning_paths.insert_one({**doc, "id": str(uuid.uuid4()), "created_at": now_iso()})
