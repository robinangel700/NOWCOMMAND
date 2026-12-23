"""Idempotent seeders for admin user, default settings, and deliverable checklist."""
import os
import uuid
from db import get_db, now_iso
from auth import hash_password


DEFAULT_CHECKLIST = [
    ("Set your keeper profile", "Upload a profile picture, cover image, and one plain line about what you keep. Members see this on your posts and across the room.", "/admin?tab=profile"),
    ("Read the nine founding teachings", "Three for the Collector-Patron, three for the Kingdom Steward, three for the Aesthete Worldbuilder. They are seeded and published. Edit any of them in Admin > Teachings.", "/admin?tab=drops"),
    ("Write the next Saturday teaching", "One situation, the misread, the distinction, one exact move, one honest test. Schedule it for Saturday.", "/admin?tab=drops"),
    ("Approve the manifesto and house rules", "Admin > Community. The founding words are seeded. Make them yours, in your own voice.", "/admin?tab=community"),
    ("Write the next Tuesday letter", "One plain teaching for the Keeper who carries something consequential. Free readers receive it by email.", "/admin?tab=articles"),
    ("Add one library piece", "Admin > Articles, mark it for the library. Deeper work for members, in the same plain words.", "/admin?tab=articles"),
    ("Review every email in the room's voice", "Admin > Emails. Send a test of each one to yourself. Plain words, no pressure, no invented proof.", "/admin?tab=emails"),
    ("Confirm Stripe is connected with live keys", "Checkout must be real before a seat can be taken. Check Admin > Launch.", "/admin?tab=launch"),
    ("Confirm Resend is connected", "Until email is connected, messages queue in Admin > Email Log instead of reaching members.", "/admin?tab=launch"),
    ("Set this month's Keeping Letter", "Admin > Summary. What matters, what to leave alone, one resource worth keeping.", "/admin?tab=summary"),
    ("Open the room", "Admin > Launch. This starts the founder pricing window and opens public signup.", "/admin?tab=launch"),
]


# Items added in later releases. Seeded only if missing by title.
_LATER_ITEMS = [
    "Set your keeper profile",
    "Read the nine founding teachings",
    "Review every email in the room's voice",
    "Confirm Resend is connected",
]


async def seed_all():
    db = get_db()

    # ---- Admin user
    admin_email = os.environ["ADMIN_EMAIL"].lower()
    existing = await db.users.find_one({"email": admin_email})
    if not existing:
        await db.users.insert_one({
            "id": str(uuid.uuid4()),
            "email": admin_email,
            "name": os.environ.get("ADMIN_NAME", "Robin Angel"),
            "password_hash": hash_password(os.environ["ADMIN_PASSWORD"]),
            "role": "admin",
            "tier": "admin",
            "stripe_customer_id": None,
            "stripe_subscription_id": None,
            "last_login": now_iso(),
            "created_at": now_iso(),
            "affiliate_code": "ROBIN",
            "affiliate_earnings_cents": 0,
            "is_active": True,
            "downloads_available": ["mammon_breaker"],
        })
    else:
        # Always reset admin password to env value so it stays in sync.
        await db.users.update_one({"email": admin_email}, {"$set": {
            "password_hash": hash_password(os.environ["ADMIN_PASSWORD"]),
            "role": "admin",
            "tier": "admin",
        }})

    # ---- Settings
    defaults = {
        "launch": {"launched": False, "launch_date": None, "promo_days": int(os.environ.get("LAUNCH_PROMO_DAYS", 21))},
        "doors": {"open": True, "cap": int(os.environ.get("MEMBERSHIP_CAP", 300))},
        "manifesto": {"body_md": (
            "# The NOWCOMMAND Manifesto\n\n"
            "What you carry must be received.\n\n"
            "The way in was never designed. Here, we design it.\n\n"
            "The Collector learns stewardship. The Steward builds a house that stands. "
            "The Worldbuilder makes a path worthy of the work.\n\n"
            "The right people know how to enter. The standard holds when you are not in the room.\n\n"
            "*\u2014 Robin Angel*"
        )},
        "community_rules": {"body_md": (
            "1. Speak plainly, as a keeper among keepers.\n"
            "2. Bring the real situation. Leave the performance outside.\n"
            "3. No selling, no pitching, no private pressure on members.\n"
            "4. What is shared in this room stays in this room.\n"
            "5. Correct with a way back, never with shame. Robin moderates the room."
        )},
        "kingdom_upsell": {
            "url": "https://unlockroyalcodes.com",
            "headline": "The private library",
            "copy": (
                "NOWCOMMAND is the room where Keepers practice the way in. "
                "The Royal Codes is the private library behind it: 163 Codes, kept whole, "
                "for the house, the standard, and the keeping."
            ),
        },
        "reminder_cadence": {"sales_posts_per_day": 2, "nurture_posts_per_day": 2},
    }
    # Founding content replaces the retired defaults. Robin confirmed
    # there are no active subscribers, so the room is seeded whole.
    _retired_markers = {
        "manifesto": "We do not chase money. We assign it.",
        "community_rules": "Speak from dominion, not from desperation.",
        "kingdom_upsell": "KingdomTitleDeed",
    }
    for k, v in defaults.items():
        existing_s = await db.settings.find_one({"key": k})
        if not existing_s:
            await db.settings.insert_one({"key": k, "value": v, "updated_at": now_iso()})
        elif k in _retired_markers and _retired_markers[k] in str(existing_s.get("value", {})):
            await db.settings.update_one(
                {"key": k}, {"$set": {"value": v, "updated_at": now_iso()}}
            )

    # ---- Founding teachings, essays, library pieces, and the three roads
    from keeper_content import seed_keeper_content
    await seed_keeper_content(db, now_iso)

    # ---- Indexes for affiliate collections
    for coll_name, index_fields in [
        ("affiliate_referrals", [("affiliate_user_id", 1), ("created_at", -1)]),
        ("affiliate_payouts", [("user_id", 1), ("created_at", -1)]),
        ("payment_transactions", [("session_id", 1)]),
    ]:
        try:
            await db[coll_name].create_index(index_fields)
        except Exception:
            pass  # index may already exist

    # ---- Deliverable checklist
    # Remove legacy MVP titles that have been superseded by new richer items
    LEGACY_TITLES = [
        "Upload final Mammon Breaker Activation Codes PDF",
        "Schedule your first 4 Saturday Drops",
        "Set this month's Executive Summary",
        "Decide first a-la-carte drop & price",
        "Set KingdomTitleDeed upsell copy",
        "Approve community rules",
    ]
    await db.checklist.delete_many({"title": {"$in": LEGACY_TITLES}, "done": False})

    # Force-refresh description on the canonical items (handles wording updates like 'pronouns' removal).
    for title, desc, link in DEFAULT_CHECKLIST:
        await db.checklist.update_one(
            {"title": title},
            {"$set": {"description": desc, "link": link}},
        )

    existing_titles = {it["title"] async for it in db.checklist.find({}, {"title": 1, "_id": 0})}
    if not existing_titles:
        for i, (title, desc, link) in enumerate(DEFAULT_CHECKLIST):
            await db.checklist.insert_one({
                "id": str(uuid.uuid4()),
                "title": title,
                "description": desc,
                "link": link,
                "done": False,
                "order": i,
                "created_at": now_iso(),
            })
    else:
        # Migrate: ensure newly-added items exist, and add 'link' to old rows.
        existing_max_order = 0
        async for it in db.checklist.find({}, {"order": 1, "_id": 0}):
            existing_max_order = max(existing_max_order, it.get("order", 0))
        for title, desc, link in DEFAULT_CHECKLIST:
            if title not in existing_titles:
                existing_max_order += 1
                await db.checklist.insert_one({
                    "id": str(uuid.uuid4()),
                    "title": title,
                    "description": desc,
                    "link": link,
                    "done": False,
                    "order": existing_max_order,
                    "created_at": now_iso(),
                })
        # backfill link field on legacy rows
        for title, desc, link in DEFAULT_CHECKLIST:
            await db.checklist.update_one(
                {"title": title, "$or": [{"link": {"$exists": False}}, {"link": ""}]},
                {"$set": {"link": link}},
            )
