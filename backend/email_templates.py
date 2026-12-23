"""Pre-written email templates. Variables interpolated at send time.

Each template returns (subject, html_body). Keep them ready-to-fire so a single
trigger lands a polished email in the recipient's inbox.
"""
from typing import Dict, Tuple, Callable
from services.email_service import wrap_html

# In-memory cache of admin overrides {key: {subject_override, html_override}}.
# Loaded at startup and refreshed whenever the admin edits a template, so that
# every trigger (onboarding, drops, win-back, etc.) sends the admin's version.
_OVERRIDES: Dict[str, Dict] = {}


class _SafeDict(dict):
    def __missing__(self, k):
        return "{" + k + "}"


def _fmt(s: str, ctx: Dict) -> str:
    try:
        return s.format_map(_SafeDict(ctx))
    except Exception:
        return s


def set_override(key: str, data: Dict):
    if data:
        _OVERRIDES[key] = data
    else:
        _OVERRIDES.pop(key, None)


def load_overrides(items):
    _OVERRIDES.clear()
    for it in items or []:
        k = it.get("key")
        if k:
            _OVERRIDES[k] = it


def _onboarding(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    name = (ctx.get("name") or "Keeper").split(" ")[0]
    return (
        "Welcome to NOWCOMMAND. Your books are inside.",
        wrap_html(
            f"Welcome to the room, {name}.",
            "<p>Your seat in NOWCOMMAND is active. <strong>The Way In</strong> and <strong>The House That Holds</strong> are waiting in your dashboard.</p>"
            "<p><strong>Your first steps, in order:</strong></p>"
            "<ol style='line-height:1.9'>"
            "<li>Choose your road. Collector-Patron, Kingdom Steward, or Aesthete Worldbuilder.</li>"
            "<li>Read the manifesto. It is short, and it governs the room.</li>"
            "<li>Download your two books and read the first teaching on your road.</li>"
            "<li>Write one private note. Name the situation as it truly is.</li>"
            "<li>On Saturday, the next teaching will be placed in the room.</li>"
            "</ol>"
            "<p style='margin-top:24px'>What you carry must be received. Here, we design the way in.</p>",
            cta_url=f"{fe}/dashboard?wizard=1",
            cta_label="Begin with your road",
        ),
    )


def _winback(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    topic = ctx.get("topic", "the matter you were keeping")
    return (
        "The room is still here",
        wrap_html(
            "The room is still here",
            f"<p>You were last with us around <strong>{topic}</strong>.</p>"
            "<p>No pressure is coming with this note. When you return, open your road, read one teaching, "
            "and write one honest sentence in your private margin. That is enough for one day.</p>"
            "<p>The standard has not moved. Neither has your seat.</p>",
            cta_url=f"{fe}/dashboard",
            cta_label="Return to your road",
        ),
    )


def _payment_failed(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "Your NOWCOMMAND payment did not go through",
        wrap_html(
            "A plain note about your payment",
            "<p>Your last NOWCOMMAND payment did not go through. Stripe will retry it over the next several days.</p>"
            "<p>If your card has changed, you can update it in one place. Your seat is held while Stripe retries.</p>",
            cta_url=f"{fe}/stewardship",
            cta_label="Update your card",
        ),
    )


def _invoice_upcoming(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "Your NOWCOMMAND seat renews soon",
        wrap_html(
            "Your seat renews soon",
            "<p>Your NOWCOMMAND membership will renew shortly at the price you chose. If your card has changed, you can update it now.</p>"
            "<p>If everything is current, nothing is asked of you.</p>",
            cta_url=f"{fe}/stewardship",
            cta_label="Review your seat",
        ),
    )


def _reengagement_step2(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "Your road is where you left it",
        wrap_html(
            "Your road is where you left it",
            "<p>Your seat is active and your teachings are in their order. Return to one teaching, take its honest test, and write what the record shows.</p>"
            "<p>One exact move is enough.</p>",
            cta_url=f"{fe}/dashboard",
            cta_label="Open your dashboard",
        ),
    )


def _reengagement_step3(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "A last quiet note from NOWCOMMAND",
        wrap_html(
            "A last quiet note",
            "<p>Your seat remains open. This is the last note of this kind, because a Keeper is not chased.</p>"
            "<p>When the season turns, your road will be where you left it.</p>",
            cta_url=f"{fe}/dashboard",
            cta_label="Return when you are ready",
        ),
    )


def _payment_succeeded(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "Your NOWCOMMAND seat is renewed",
        wrap_html(
            "Your seat is renewed",
            "<p>Your payment went through and your membership continues without interruption.</p>"
            "<p>Your card and your plan can be reviewed at any time from your stewardship page.</p>",
            cta_url=f"{fe}/stewardship",
            cta_label="Review your seat",
        ),
    )


def _subscription_paused(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "Your NOWCOMMAND seat is paused",
        wrap_html(
            "Your seat is paused",
            "<p>Billing has stopped and your seat is held. Resume when the season turns. Nothing else is asked of you.</p>",
            cta_url=f"{fe}/stewardship",
            cta_label="Resume your seat",
        ),
    )


def _subscription_resumed(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "Your NOWCOMMAND seat is active again",
        wrap_html(
            "Welcome back to the room",
            "<p>Your membership has resumed. Your road, your notes, and the Saturday teachings are where you left them.</p>",
            cta_url=f"{fe}/dashboard",
            cta_label="Open your dashboard",
        ),
    )


def _drop_published(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    title = ctx.get("title", "A new teaching")
    preview = ctx.get("preview", "A new Saturday teaching has been placed in the room.")
    return (
        f"Saturday teaching: {title}",
        wrap_html(
            title,
            f"<p>{preview}</p><p>Read it slowly. Take the one exact move. Let the honest test tell the truth.</p>",
            cta_url=f"{fe}/drops",
            cta_label="Read the teaching",
        ),
    )


def _article_published(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    title = ctx.get("title", "A new essay")
    excerpt = ctx.get("excerpt", "")
    slug = ctx.get("slug", "")
    vault = ctx.get("vault", False)
    return (
        ("From the library: " if vault else "") + title,
        wrap_html(
            title,
            f"<p>{excerpt}</p>",
            cta_url=f"{fe}/{'vault' if vault else 'blog'}/{slug}",
            cta_label="Read it",
        ),
    )


def _vault_teaser(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    title = ctx.get("title", "A new library piece")
    return (
        f"Placed in the library: {title}",
        wrap_html(
            "A new piece in the library",
            f"<p><strong>{title}</strong> has been placed in the members' library.</p>"
            "<p>The Tuesday letter is the public path. The library belongs to the room, where Keepers read at depth and in private.</p>",
            cta_url=f"{fe}/pricing",
            cta_label="See the room and the price",
        ),
    )


def _monthly_summary(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    matters = "".join(f"<li>{m}</li>" for m in ctx.get("matters", []))
    ignore = "".join(f"<li>{i}</li>" for i in ctx.get("ignore", []))
    h3 = "color:#14231B;font-family:'Grenze Gotisch',Georgia,serif;font-size:24px;font-weight:700;border-bottom:1px solid #D4AF37;padding-bottom:6px"
    return (
        "NOWCOMMAND. The monthly Keeping Letter",
        wrap_html(
            "The Keeping Letter",
            f"<h3 style='{h3}'>What matters this month</h3><ul>{matters}</ul>"
            f"<h3 style='{h3}'>What to leave alone</h3><ul>{ignore}</ul>"
            f"<h3 style='{h3}'>One resource worth keeping</h3>"
            f"<p>{ctx.get('one_resource','')}</p>",
            cta_url=f"{fe}/dashboard",
            cta_label="Open your dashboard",
        ),
    )


def _waitlist(ctx: Dict) -> Tuple[str, str]:
    return (
        "You are on the NOWCOMMAND waitlist",
        wrap_html(
            "Your name is on the list",
            "<p>The room holds three hundred seats so it can stay private and exact. When a seat opens, you will be written to plainly, with the price and the terms.</p>"
            "<p>Until then, the Tuesday letter will keep arriving.</p>",
        ),
    )


def _lead_optin(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "Welcome to the Tuesday letter",
        wrap_html(
            "Welcome to the Tuesday letter",
            "<p>Each Tuesday you will receive one plain teaching for the Keeper who carries something consequential.</p>"
            "<p>Three roads meet in NOWCOMMAND. The Collector-Patron must hand on stewardship, not only assets. "
            "The Kingdom Steward must build a house whose standard holds in their absence. "
            "The Aesthete Worldbuilder must give the right people a path to enter the work without shrinking it.</p>"
            "<p>Read the letter each week. Take the one exact move. Let the honest test tell the truth. "
            "When you want the room itself, the price and the terms are stated plainly, and no one will chase you.</p>",
            cta_url=f"{fe}/pricing",
            cta_label="See the room and the price",
        ),
    )


def _affiliate_payout(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    amount = ctx.get("amount", "$22.00")
    referred = ctx.get("referred", "A Keeper you brought")
    return (
        "A Keeper you brought has taken a seat",
        wrap_html(
            "A Keeper you brought has taken a seat",
            f"<p>{referred} entered NOWCOMMAND through your link. <strong>{amount}</strong> has been credited to you, half of their payment, under the published terms.</p>"
            "<p>Thank them plainly. Then let them keep in quiet.</p>",
            cta_url=f"{fe}/stewardship",
            cta_label="See your stewardship page",
        ),
    )


def _alacarte_purchased(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    title = ctx.get("title", "Your teaching")
    return (
        f"Yours to keep: {title}",
        wrap_html(
            title,
            "<p>This teaching is now in your dashboard, yours to return to. Read it slowly and take its honest test.</p>",
            cta_url=f"{fe}/dashboard",
            cta_label="Open your dashboard",
        ),
    )


def _cancel_confirmation(ctx: Dict) -> Tuple[str, str]:
    fe = ctx.get("frontend", "")
    return (
        "Your NOWCOMMAND seat has been released",
        wrap_html(
            "Your seat has been released",
            "<p>Your membership is canceled and billing has stopped. Your private notes, bookmarks, and room access have been removed as the terms state.</p>"
            "<p>Thank you for the season you kept with us. If a later season brings you back, the price and terms will be stated plainly, as they were this time.</p>",
            cta_url=f"{fe}/pricing",
            cta_label="See the room",
        ),
    )


TEMPLATES: Dict[str, Dict] = {
    "onboarding": {
        "label": "Onboarding (purchase complete)",
        "trigger": "Sent automatically when payment_status=paid on a subscription checkout.",
        "fn": _onboarding,
        "variables": ["name", "frontend"],
    },
    "winback": {
        "label": "Quiet return note (14 days away)",
        "trigger": "Sent by scheduler when a member hasn't logged in for 14+ days (max once per 7 days).",
        "fn": _winback,
        "variables": ["topic", "frontend"],
    },
    "payment_failed": {
        "label": "Payment failed",
        "trigger": "Stripe webhook 'invoice.payment_failed'.",
        "fn": _payment_failed,
        "variables": ["frontend"],
    },
    "payment_succeeded": {
        "label": "Renewal success",
        "trigger": "Stripe webhook 'invoice.payment_succeeded'.",
        "fn": _payment_succeeded,
        "variables": ["frontend"],
    },
    "subscription_paused": {
        "label": "Subscription paused",
        "trigger": "Stripe webhook 'customer.subscription.paused'.",
        "fn": _subscription_paused,
        "variables": ["frontend"],
    },
    "subscription_resumed": {
        "label": "Subscription resumed",
        "trigger": "Stripe webhook 'customer.subscription.resumed'.",
        "fn": _subscription_resumed,
        "variables": ["frontend"],
    },
    "reengagement_step2": {
        "label": "Re-engagement sequence: step 2",
        "trigger": "Automated re-engagement sequence for inactive members.",
        "fn": _reengagement_step2,
        "variables": ["frontend"],
    },
    "reengagement_step3": {
        "label": "Re-engagement sequence: step 3",
        "trigger": "Automated re-engagement sequence for inactive members.",
        "fn": _reengagement_step3,
        "variables": ["frontend"],
    },
    "subscription_resumed": {
        "label": "Subscription resumed",
        "trigger": "Stripe webhook 'customer.subscription.resumed'.",
        "fn": _subscription_resumed,
        "variables": ["frontend"],
    },
    "invoice_upcoming": {
        "label": "Renewal heads-up / card expiration",
        "trigger": "Stripe webhook 'invoice.upcoming'.",
        "fn": _invoice_upcoming,
        "variables": ["frontend"],
    },
    "drop_published": {
        "label": "Saturday teaching placed",
        "trigger": "Sent to every active member when a drop is auto-published by the scheduler.",
        "fn": _drop_published,
        "variables": ["title", "preview", "frontend"],
    },
    "article_published": {
        "label": "New blog article",
        "trigger": "Sent when an article is published (free → to leads + members, vault → to members).",
        "fn": _article_published,
        "variables": ["title", "excerpt", "slug", "vault", "frontend"],
    },
    "vault_teaser": {
        "label": "Library notice (to Tuesday readers)",
        "trigger": "Optional broadcast to free leads when a vault article publishes.",
        "fn": _vault_teaser,
        "variables": ["title", "frontend"],
    },
    "monthly_summary": {
        "label": "Monthly Keeping Letter",
        "trigger": "Sent when admin presses 'Send to all members' in the Summary tab.",
        "fn": _monthly_summary,
        "variables": ["matters", "ignore", "one_resource", "frontend"],
    },
    "waitlist": {
        "label": "Waitlist joined",
        "trigger": "Sent when a seeker joins the waitlist (doors closed at 300).",
        "fn": _waitlist,
        "variables": [],
    },
    "lead_optin": {
        "label": "Blog opt-in confirmation",
        "trigger": "Sent when someone subscribes via the blog opt-in form.",
        "fn": _lead_optin,
        "variables": ["frontend"],
    },
    "affiliate_payout": {
        "label": "Keeper you brought, credited",
        "trigger": "Sent to the affiliate when a referral converts.",
        "fn": _affiliate_payout,
        "variables": ["amount", "referred", "frontend"],
    },
    "alacarte_purchased": {
        "label": "Single teaching, yours to keep",
        "trigger": "Sent when a one-time asset purchase completes.",
        "fn": _alacarte_purchased,
        "variables": ["title", "frontend"],
    },
    "cancel_confirmation": {
        "label": "Cancellation confirmation",
        "trigger": "Sent when a member completes cancel flow.",
        "fn": _cancel_confirmation,
        "variables": ["frontend"],
    },
}


def render(key: str, ctx: Dict) -> Tuple[str, str]:
    tpl = TEMPLATES.get(key)
    if not tpl:
        raise KeyError(f"Unknown email template: {key}")
    subj, html = tpl["fn"](ctx)
    ov = _OVERRIDES.get(key)
    if ov:
        if ov.get("subject_override"):
            subj = _fmt(ov["subject_override"], ctx)
        if ov.get("html_override"):
            # Admin writes the body content (HTML allowed); we wrap it in the
            # branded shell so it always looks polished.
            html = wrap_html(subj, _fmt(ov["html_override"], ctx))
    return subj, html
