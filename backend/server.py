"""NOWCOMMAND API server."""
import os
import uuid
import json
import logging
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, List
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

from db import get_db, now_iso, serialize
from auth import (
    hash_password, verify_password, create_token,
    get_current_user, require_admin,
)
from models import (
    SignupIn, LoginIn, CheckoutIn, AlacarteCheckoutIn, DropIn, DropUpdate,
    PostIn, CommentIn, NoteIn, QuizIn, QuizAttemptIn, LearningPathIn,
    ChecklistItemIn, SettingsIn, MonthlySummaryIn, ReminderIn, CancelIn,
    WaitlistIn, ManifestoIn, ArticleIn, ArticleUpdate, LeadIn, ProfileIn,
    EmailTemplateUpdate, BrandIn, PricingIn, TestimonialIn, TestimonialModerate,
    DropCommentIn, DMSendIn, NotifPrefsIn, DominionIn, UserEditIn,
)
from services import email_service, stripe_service, pdf_service, scheduler, welcome_book, ad_copy

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
log = logging.getLogger("nowcommand")


# ---------- Lifespan: seed + start scheduler + generate PDF ----------
@asynccontextmanager
async def lifespan(_app: FastAPI):
    from seed import seed_all
    await seed_all()
    pdf_service.ensure_pdf(force=True)
    welcome_book.ensure_pdf(force=True)
    # Load admin email-template overrides into the in-memory cache so triggers use them.
    try:
        import email_templates as _et
        _db = get_db()
        items = [o async for o in _db.email_template_overrides.find({}, {"_id": 0})]
        _et.load_overrides(items)
    except Exception:
        log.exception("Failed to load email overrides")
    scheduler.start()
    log.info("NOWCOMMAND started.")
    yield
    log.info("NOWCOMMAND stopping.")


app = FastAPI(title="NOWCOMMAND", lifespan=lifespan)
api = APIRouter(prefix="/api")

# ---- Static (PDF downloads) ----
STATIC_DIR = ROOT_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)
(STATIC_DIR / "downloads").mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ---------- helpers ----------

def _public_user(u: dict) -> dict:
    u = dict(u)
    u.pop("password_hash", None)
    u.pop("_id", None)
    return u


async def _get_setting(key: str) -> Optional[dict]:
    db = get_db()
    s = await db.settings.find_one({"key": key}, {"_id": 0})
    return s["value"] if s else None


async def _set_setting(key: str, value: dict):
    db = get_db()
    await db.settings.update_one({"key": key}, {"$set": {"value": value, "updated_at": now_iso()}}, upsert=True)


async def require_active_membership(user: dict):
    if user.get("tier") not in ("full", "foundational") and user.get("role") != "admin":
        raise HTTPException(403, "Active membership required")
    return user


async def _active_member_count() -> int:
    db = get_db()
    return await db.users.count_documents({"tier": {"$in": ["full", "foundational"]}})


async def _resolve_pricing() -> dict:
    """Effective pricing = Admin overrides (DB) -> env fallback.

    This is the single source of truth so a price change in the Admin panel
    flows straight into new Stripe checkouts and the public site.
    """
    o = await _get_setting("pricing_overrides") or {}
    return {
        "full_monthly_cents": int(o.get("full_monthly_cents", os.environ.get("PRICE_FULL_MONTHLY_CENTS", 4400))),
        "full_after_promo_monthly_cents": int(o.get("full_after_promo_monthly_cents", os.environ.get("PRICE_FULL_AFTER_PROMO_CENTS", 7700))),
        "full_annual_cents": int(o.get("full_annual_cents", os.environ.get("PRICE_FULL_ANNUAL_CENTS", 50000))),
        "foundational_monthly_cents": int(o.get("foundational_monthly_cents", os.environ.get("PRICE_FOUNDATIONAL_MONTHLY_CENTS", 1100))),
        "promo_days": int(o.get("promo_days", os.environ.get("LAUNCH_PROMO_DAYS", 21))),
        "cap": int(o.get("cap", os.environ.get("MEMBERSHIP_CAP", 300))),
        "show_foundational_publicly": bool(o.get("show_foundational_publicly", False)),
    }


async def _current_full_price_cents() -> int:
    """Return founder price (during promo) or post-promo price (after) based on launch settings."""
    launch = await _get_setting("launch") or {}
    pricing = await _resolve_pricing()
    promo_days = int(launch.get("promo_days", pricing["promo_days"]))
    promo_cents = pricing["full_monthly_cents"]
    after_cents = pricing["full_after_promo_monthly_cents"]
    if not launch.get("launched") or not launch.get("launch_date"):
        return promo_cents  # pre-launch shows promo
    launched_at = datetime.fromisoformat(launch["launch_date"].replace("Z", "+00:00"))
    if datetime.now(timezone.utc) <= launched_at + timedelta(days=promo_days):
        return promo_cents
    return after_cents


async def _promo_remaining_seconds() -> Optional[int]:
    launch = await _get_setting("launch") or {}
    if not launch.get("launched") or not launch.get("launch_date"):
        return None
    launched_at = datetime.fromisoformat(launch["launch_date"].replace("Z", "+00:00"))
    end = launched_at + timedelta(days=int(launch.get("promo_days", 21)))
    remaining = (end - datetime.now(timezone.utc)).total_seconds()
    return max(int(remaining), 0)


async def _resolve_stripe_event(request: Request, secret_env_var: str = "STRIPE_WEBHOOK_SECRET") -> dict:
    payload = await request.body()
    webhook_secret = os.environ.get(secret_env_var, "").strip()
    if webhook_secret:
        try:
            return stripe_service.construct_event(payload, request.headers.get("stripe-signature", ""), webhook_secret)
        except Exception:
            raise HTTPException(400, "Invalid Stripe webhook signature.")
    try:
        return json.loads(payload.decode("utf-8") if payload else "{}")
    except Exception:
        raise HTTPException(400, "Malformed Stripe webhook payload.")


def _stripe_plan_from_subscription(data: dict) -> Optional[str]:
    try:
        items = data.get("items", {}).get("data", [])
        if not items:
            return None
        price = items[0].get("price", {})
        metadata = price.get("metadata", {})
        if metadata.get("plan"):
            return metadata["plan"]
        nickname = price.get("nickname", "") or ""
        if "foundational" in nickname.lower():
            return "foundational_monthly"
        if "annual" in nickname.lower():
            return "full_annual"
        if "monthly" in nickname.lower():
            return "full_monthly"
    except Exception:
        pass
    return None


async def _sync_subscription_state(user: dict, data: dict):
    db = get_db()
    updates = {}
    status = data.get("status")
    if status == "paused":
        updates["paused"] = True
    elif status in ("active", "trialing"):
        updates["paused"] = False
    plan = _stripe_plan_from_subscription(data)
    if plan:
        updates["stripe_plan"] = plan
        if user.get("tier") == "canceled":
            new_tier = "foundational" if plan == "foundational_monthly" else "full"
            updates["tier"] = new_tier
    if updates:
        await db.users.update_one({"id": user["id"]}, {
            "$set": updates,
        })


async def _finalize_payment_transaction(tx: dict, session: dict):
    if tx.get("payment_status") == "paid":
        return
    if session.get("payment_status") != "paid":
        return

    db = get_db()
    user = await db.users.find_one({"id": tx["user_id"]})
    if not user:
        return

    update = {
        "payment_status": "paid",
        "status": session.get("status"),
        "updated_at": now_iso(),
        "finalized_at": now_iso(),
    }

    if tx["type"] == "subscription":
        plan = tx.get("plan", "full_monthly")
        new_tier = "foundational" if plan == "foundational_monthly" else "full"
        sub_id = session.get("subscription") or f"sub_dev_{tx['session_id']}"
        await db.users.update_one({"id": user["id"]}, {"$set": {
            "tier": new_tier,
            "stripe_subscription_id": sub_id,
            "stripe_plan": plan,
            "downloads_available": list(set((user.get("downloads_available") or []) + ["mammon_breaker"])),
            "subscribed_at": now_iso(),
            "paused": False,
        }})
        ref = tx.get("metadata", {}).get("ref")
        amt = tx.get("amount_cents") or 0
        if ref:
            affiliate = await db.users.find_one({"affiliate_code": ref})
            if affiliate and affiliate["id"] != user["id"]:
                payout = int(amt * 0.5)
                await db.users.update_one({"id": affiliate["id"]}, {"$inc": {"affiliate_earnings_cents": payout}})
                await db.affiliate_referrals.insert_one({
                    "id": str(uuid.uuid4()),
                    "affiliate_user_id": affiliate["id"],
                    "referred_email": user["email"],
                    "amount_cents": amt,
                    "payout_cents": payout,
                    "status": "credited",
                    "created_at": now_iso(),
                })
        try:
            import email_templates as _et
            subj, html = _et.render("onboarding", {
                "name": user.get("name", ""),
                "frontend": os.environ.get("FRONTEND_BASE_URL", "").rstrip("/"),
            })
        except Exception:
            subj = "Welcome to NOWCOMMAND"
            html = email_service.wrap_html("Welcome", "<p>Open your dashboard.</p>")
        await email_service.send_email(user["email"], subj, html, kind="onboarding")
        try:
            admin = await db.users.find_one({"role": "admin"})
            if admin and (admin.get("notif_prefs") or {}).get("admin_on_purchase", True):
                await email_service.send_email(
                    admin["email"],
                    f"💰 New {new_tier} member: {user['email']}",
                    email_service.wrap_html(
                        f"{user.get('name','')} just took a seat in the room",
                        f"<p>Tier: <strong>{new_tier}</strong></p><p>Amount: ${(tx.get('amount_cents') or 0)/100:.2f}</p>",
                        cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=members",
                        cta_label="Open members",
                    ),
                    kind="admin_purchase",
                )
        except Exception:
            pass
    elif tx["type"] == "alacarte":
        drop_id = tx.get("drop_id")
        await db.alacarte_unlocks.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": user["id"],
            "drop_id": drop_id,
            "amount_cents": tx.get("amount_cents"),
            "created_at": now_iso(),
        })
        # Credit affiliate for a-la-carte purchases too (50% of the one-time amount)
        ref = tx.get("metadata", {}).get("ref")
        amt = tx.get("amount_cents") or 0
        if ref:
            affiliate = await db.users.find_one({"affiliate_code": ref})
            if affiliate and affiliate["id"] != user["id"]:
                payout = int(amt * 0.5)
                await db.users.update_one({"id": affiliate["id"]}, {"$inc": {"affiliate_earnings_cents": payout}})
                await db.affiliate_referrals.insert_one({
                    "id": str(uuid.uuid4()),
                    "affiliate_user_id": affiliate["id"],
                    "referred_email": user["email"],
                    "amount_cents": amt,
                    "payout_cents": payout,
                    "status": "credited",
                    "created_at": now_iso(),
                })
        try:
            import email_templates as _et
            d = await db.drops.find_one({"id": drop_id}, {"_id": 0})
            subj, html = _et.render("alacarte_purchased", {
                "title": (d or {}).get("title", "Your asset"),
                "frontend": os.environ.get("FRONTEND_BASE_URL", "").rstrip("/"),
            })
            await email_service.send_email(user["email"], subj, html, kind="alacarte_purchased")
        except Exception:
            pass

    await db.payment_transactions.update_one({"session_id": tx["session_id"]}, {"$set": update})


# ============================================================
#  PUBLIC
# ============================================================

@api.get("/")
async def root():
    return {"app": "NOWCOMMAND", "status": "ok"}


@api.get("/public/state")
async def public_state():
    launch = await _get_setting("launch") or {}
    pricing = await _resolve_pricing()
    doors = await _get_setting("doors") or {"open": True, "cap": pricing["cap"]}
    count = await _active_member_count()
    cap = doors.get("cap", pricing["cap"])
    return {
        "launched": bool(launch.get("launched")),
        "launch_date": launch.get("launch_date"),
        "promo_days": launch.get("promo_days", pricing["promo_days"]),
        "promo_remaining_seconds": await _promo_remaining_seconds(),
        "current_full_monthly_cents": await _current_full_price_cents(),
        "annual_cents": pricing["full_annual_cents"],
        "foundational_monthly_cents": pricing["foundational_monthly_cents"],
        "after_promo_monthly_cents": pricing["full_after_promo_monthly_cents"],
        "show_foundational_publicly": pricing["show_foundational_publicly"],
        "active_members": count,
        "cap": cap,
        "doors_open": bool(doors.get("open", True)) and count < cap,
        "stripe_real": stripe_service.is_real_key(),
    }


@api.post("/public/waitlist")
async def join_waitlist(body: WaitlistIn):
    db = get_db()
    existing = await db.waitlist.find_one({"email": body.email.lower()})
    if existing:
        return {"status": "already_on_waitlist"}
    await db.waitlist.insert_one({
        "id": str(uuid.uuid4()),
        "email": body.email.lower(),
        "created_at": now_iso(),
    })
    await email_service.send_email(
        body.email,
        "You're on the NOWCOMMAND waitlist",
        email_service.wrap_html(
            "You're on the list",
            "<p>The vault holds 300 seats. When one opens, you will be the first to know. Hold your posture.</p>",
        ),
        kind="waitlist",
    )
    return {"status": "joined"}


# ============================================================
#  AUTH
# ============================================================

@api.post("/auth/signup")
async def signup(body: SignupIn, response: Response):
    db = get_db()
    email = body.email.lower()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(409, "An account with that email already exists.")
    ref_code = body.ref.strip().upper() if body.ref else None
    # Validate the ref code exists
    if ref_code:
        ref_user = await db.users.find_one({"affiliate_code": ref_code})
        if not ref_user:
            ref_code = None  # silently ignore invalid ref codes
    user = {
        "id": str(uuid.uuid4()),
        "email": email,
        "name": body.name or email.split("@")[0],
        "password_hash": hash_password(body.password),
        "role": "member",
        "tier": "none",  # becomes 'full'/'foundational' on successful checkout
        "stripe_customer_id": None,
        "stripe_subscription_id": None,
        "stripe_plan": None,
        "last_login": now_iso(),
        "created_at": now_iso(),
        "affiliate_code": uuid.uuid4().hex[:8].upper(),
        "affiliate_earnings_cents": 0,
        "referred_by": ref_code,  # affiliate code that referred this user
        "stripe_connect_account_id": None,
        "stripe_connect_onboarding_complete": False,
        "stripe_connect_payouts_enabled": False,
        "stripe_connect_charges_enabled": False,
        "is_active": True,
        "downloads_available": [],
    }
    await db.users.insert_one(user)
    # Notify admin if they want signup notifications
    try:
        admin = await db.users.find_one({"role": "admin"})
        if admin and (admin.get("notif_prefs") or {}).get("admin_on_signup", True):
            await email_service.send_email(
                admin["email"],
                f"New NOWCOMMAND signup: {user['email']}",
                email_service.wrap_html(
                    "Someone just signed up",
                    f"<p>{user.get('name','')} ({user['email']}) just created an account. "
                    f"They have not paid yet \u2014 watch for the conversion.</p>",
                    cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=members",
                    cta_label="Open members",
                ),
                kind="admin_signup",
            )
    except Exception:
        log.exception("admin signup notify failed")
    token = create_token(user["id"], "member")
    # Set httpOnly cookie for browser-based auth (frontend will rely on cookie)
    front_is_https = os.environ.get("FRONTEND_BASE_URL", "").startswith("https")
    response.set_cookie(
        key="nowcommand_token",
        value=token,
        httponly=True,
        secure=front_is_https,
        samesite="lax",
        max_age=30 * 24 * 3600,
    )
    return {"token": token, "user": _public_user(user)}


@api.post("/auth/login")
async def login(body: LoginIn, response: Response):
    db = get_db()
    email = body.email.lower()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(body.password, user.get("password_hash", "")):
        raise HTTPException(401, "Invalid email or password")
    token = create_token(user["id"], user.get("role", "member"))
    await db.users.update_one({"id": user["id"]}, {"$set": {"last_login": now_iso()}})
    front_is_https = os.environ.get("FRONTEND_BASE_URL", "").startswith("https")
    response.set_cookie(
        key="nowcommand_token",
        value=token,
        httponly=True,
        secure=front_is_https,
        samesite="lax",
        max_age=30 * 24 * 3600,
    )
    return {"token": token, "user": _public_user(user)}


@api.post("/auth/logout")
async def logout(response: Response):
    # Clear auth cookie
    response.delete_cookie("nowcommand_token")
    return {"ok": True}


@api.get("/auth/me")
async def me(user: dict = Depends(get_current_user)):
    return {"user": _public_user(user)}


# ============================================================
#  CHECKOUT
# ============================================================

@api.post("/checkout/subscription")
async def checkout_subscription(body: CheckoutIn, user: dict = Depends(get_current_user)):
    db = get_db()

    # Doors check (300 cap)
    doors = await _get_setting("doors") or {"open": True, "cap": 300}
    count = await _active_member_count()
    if not doors.get("open", True) or count >= doors.get("cap", 300):
        raise HTTPException(403, "Doors are closed. Join the waitlist.")

    # If launched, after promo only allow current price (no $44 anymore).
    pricing = await _resolve_pricing()
    pricing = {**pricing, "full_monthly_cents": await _current_full_price_cents()}

    cust_id = stripe_service.create_or_get_customer(user["email"], user.get("name"), user.get("stripe_customer_id"))
    if cust_id and cust_id != user.get("stripe_customer_id"):
        await db.users.update_one({"id": user["id"]}, {"$set": {"stripe_customer_id": cust_id}})

    metadata = {
        "user_id": user["id"],
        "email": user["email"],
        "plan": body.plan,
    }
    # Pass referral code into metadata if provided
    if body.ref:
        metadata["ref"] = body.ref.strip().upper()
    elif user.get("referred_by"):
        metadata["ref"] = user["referred_by"]
    origin = body.origin_url.rstrip("/")
    success_url = f"{origin}/checkout/success?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/pricing?canceled=1"

    try:
        result = stripe_service.create_subscription_checkout(
            customer_id=cust_id,
            plan=body.plan,
            success_url=success_url,
            cancel_url=cancel_url,
            pricing=pricing,
            metadata=metadata,
        )
    except Exception as e:
        log.exception("Stripe checkout failed")
        raise HTTPException(500, "Stripe checkout is unavailable. Ensure STRIPE_API_KEY is set to a real Stripe secret key.")

    await db.payment_transactions.insert_one({
        "id": str(uuid.uuid4()),
        "session_id": result["session_id"],
        "user_id": user["id"],
        "user_email": user["email"],
        "type": "subscription",
        "plan": body.plan,
        "amount_cents": result.get("amount"),
        "currency": "usd",
        "status": "initiated",
        "payment_status": "pending",
        "stripe_customer_id": cust_id,
        "metadata": metadata,
        "dev_mode": result.get("dev_mode", False),
        "created_at": now_iso(),
    })
    return {"url": result["url"], "session_id": result["session_id"], "dev_mode": result.get("dev_mode", False)}


@api.post("/checkout/alacarte")
async def checkout_alacarte(body: AlacarteCheckoutIn, user: dict = Depends(get_current_user)):
    db = get_db()
    drop = await db.drops.find_one({"id": body.drop_id})
    if not drop or not drop.get("alacarte_price_cents"):
        raise HTTPException(404, "A-la-carte drop not found")

    cust_id = stripe_service.create_or_get_customer(user["email"], user.get("name"), user.get("stripe_customer_id"))
    if cust_id and cust_id != user.get("stripe_customer_id"):
        await db.users.update_one({"id": user["id"]}, {"$set": {"stripe_customer_id": cust_id}})

    metadata = {"user_id": user["id"], "drop_id": body.drop_id, "type": "alacarte"}
    origin = body.origin_url.rstrip("/")
    success_url = f"{origin}/checkout/success?session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{origin}/dashboard?canceled=1"

    try:
        result = stripe_service.create_alacarte_checkout(
            customer_id=cust_id,
            amount_cents=int(drop["alacarte_price_cents"]),
            description=f"NOWCOMMAND: {drop['title']}",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata=metadata,
        )
    except Exception as e:
        log.exception("Stripe checkout failed")
        raise HTTPException(500, "Stripe checkout is unavailable. Ensure STRIPE_API_KEY is set to a real Stripe secret key.")

    await db.payment_transactions.insert_one({
        "id": str(uuid.uuid4()),
        "session_id": result["session_id"],
        "user_id": user["id"],
        "user_email": user["email"],
        "type": "alacarte",
        "drop_id": body.drop_id,
        "amount_cents": int(drop["alacarte_price_cents"]),
        "currency": "usd",
        "status": "initiated",
        "payment_status": "pending",
        "stripe_customer_id": cust_id,
        "metadata": metadata,
        "dev_mode": result.get("dev_mode", False),
        "created_at": now_iso(),
    })
    return {"url": result["url"], "session_id": result["session_id"], "dev_mode": result.get("dev_mode", False)}


@api.get("/checkout/status/{session_id}")
async def checkout_status(session_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    tx = await db.payment_transactions.find_one({"session_id": session_id, "user_id": user["id"]}, {"_id": 0})
    if not tx:
        raise HTTPException(404, "Transaction not found")
    # If already finalized, return as-is (idempotency).
    if tx.get("payment_status") == "paid":
        return tx

    s = stripe_service.retrieve_session(session_id)
    await _finalize_payment_transaction(tx, s)
    tx2 = await db.payment_transactions.find_one({"session_id": session_id}, {"_id": 0})
    return tx2


@api.post("/billing/portal")
async def billing_portal(body: dict, user: dict = Depends(get_current_user)):
    cust_id = user.get("stripe_customer_id")
    if not cust_id:
        raise HTTPException(400, "No customer on file")
    s = stripe_service.create_portal_session(cust_id, body.get("return_url") or os.environ.get("FRONTEND_BASE_URL", ""))
    return s


@api.post("/billing/cancel")
async def billing_cancel(body: CancelIn, user: dict = Depends(get_current_user)):
    db = get_db()
    sub_id = user.get("stripe_subscription_id")
    if not sub_id:
        raise HTTPException(400, "No active subscription")
    if body.action == "pause":
        stripe_service.pause_subscription(sub_id)
        await db.users.update_one({"id": user["id"]}, {"$set": {"paused": True, "paused_at": now_iso()}})
        return {"status": "paused"}
    if body.action == "downgrade":
        pricing = await _resolve_pricing()
        amt = pricing["foundational_monthly_cents"]
        stripe_service.update_subscription_price(sub_id, amt, "month", "NOWCOMMAND Quieter Tier")
        await db.users.update_one({"id": user["id"]}, {"$set": {"tier": "foundational", "stripe_plan": "foundational_monthly"}})
        return {"status": "downgraded", "tier": "foundational"}
    if body.action == "cancel":
        stripe_service.cancel_subscription(sub_id)
        # Per spec: all custom data disappears on cancel
        await db.notes.delete_many({"user_id": user["id"]})
        await db.bookmarks.delete_many({"user_id": user["id"]})
        await db.quiz_attempts.delete_many({"user_id": user["id"]})
        await db.learning_progress.delete_many({"user_id": user["id"]})
        await db.users.update_one({"id": user["id"]}, {"$set": {
            "tier": "canceled",
            "stripe_subscription_id": None,
            "downloads_available": [],
            "canceled_at": now_iso(),
            "cancel_reason": body.reason or "",
        }})
        # Send cancel confirmation
        try:
            import email_templates as _et
            subj, html = _et.render("cancel_confirmation", {"frontend": os.environ.get("FRONTEND_BASE_URL", "")})
            await email_service.send_email(user["email"], subj, html, kind="cancel_confirmation")
        except Exception:
            pass
        # Notify admin
        try:
            admin = await db.users.find_one({"role": "admin"})
            if admin and (admin.get("notif_prefs") or {}).get("admin_on_cancel", True):
                await email_service.send_email(
                    admin["email"],
                    f"Cancellation: {user['email']}",
                    email_service.wrap_html(
                        f"{user.get('name','')} canceled",
                        f"<p>Reason: <em>{body.reason or 'not provided'}</em></p>",
                        cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=members",
                        cta_label="See members",
                    ),
                    kind="admin_cancel",
                )
        except Exception:
            pass
        return {"status": "canceled"}
    raise HTTPException(400, "Unknown action")


@api.post("/billing/resume")
async def billing_resume(user: dict = Depends(get_current_user)):
    db = get_db()
    sub_id = user.get("stripe_subscription_id")
    if not sub_id:
        raise HTTPException(400, "No subscription")
    stripe_service.resume_subscription(sub_id)
    await db.users.update_one({"id": user["id"]}, {"$set": {"paused": False, "resumed_at": now_iso()}})
    return {"status": "resumed"}


# ============================================================
#  STRIPE WEBHOOK (smart retry / card expiration / cancellations)
# ============================================================

@api.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    evt = await _resolve_stripe_event(request, "STRIPE_WEBHOOK_SECRET")
    db = get_db()
    etype = evt.get("type", "")
    data = (evt.get("data") or {}).get("object") or {}
    cust_id = data.get("customer") or data.get("customer_id")
    user = None
    if cust_id:
        user = await db.users.find_one({"stripe_customer_id": cust_id})

    admin = await db.users.find_one({"role": "admin"})
    if etype == "checkout.session.completed":
        session_id = data.get("id")
        if session_id:
            tx = await db.payment_transactions.find_one({"session_id": session_id})
            if tx:
                await _finalize_payment_transaction(tx, data)
    elif etype == "invoice.payment_failed" and user:
        await email_service.send_email(
            user["email"],
            "Payment hiccup — NOWCOMMAND auto-retry scheduled",
            email_service.wrap_html(
                "A small detour, no breach.",
                "<p>Your last NOWCOMMAND payment didn’t go through. Stripe will retry automatically over the next several days.</p>"
                "<p>One click below updates your card in 10 seconds.</p>",
                cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/billing",
                cta_label="Update card",
            ),
            kind="payment_failed",
        )
        if admin and (admin.get("notif_prefs") or {}).get("admin_on_payment_failed", True):
            await email_service.send_email(
                admin["email"],
                f"Payment failed — {user['email']}",
                email_service.wrap_html(
                    "Stripe payment failed",
                    f"<p>{user['email']} had a payment failure on their NOWCOMMAND subscription.</p>",
                    cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=members",
                    cta_label="View members",
                ),
                kind="admin_payment_failed",
            )
    elif etype == "invoice.payment_succeeded" and user:
        try:
            import email_templates as _et
            subj, html = _et.render("payment_succeeded", {
                "frontend": os.environ.get("FRONTEND_BASE_URL", "").rstrip("/"),
            })
            await email_service.send_email(user["email"], subj, html, kind="payment_succeeded")
        except Exception:
            pass
        if admin and (admin.get("notif_prefs") or {}).get("admin_on_payment_succeeded", False):
            await email_service.send_email(
                admin["email"],
                f"Renewal succeeded — {user['email']}",
                email_service.wrap_html(
                    "Stripe payment succeeded",
                    f"<p>{user['email']} successfully renewed their NOWCOMMAND subscription.</p>",
                    cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=members",
                    cta_label="View members",
                ),
                kind="admin_payment_succeeded",
            )
    elif etype == "invoice.upcoming" and user:
        await email_service.send_email(
            user["email"],
            "NOWCOMMAND renewal preview",
            email_service.wrap_html(
                "Renewal preview",
                "<p>Your NOWCOMMAND membership will renew shortly. If your card has changed, one click updates it.</p>"
                "<p>If your card is current, no action is needed.</p>",
                cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/billing",
                cta_label="Manage Billing",
            ),
            kind="invoice_upcoming",
        )
    elif etype == "customer.subscription.updated" and user:
        await _sync_subscription_state(user, data)
    elif etype == "customer.subscription.paused" and user:
        await _sync_subscription_state(user, data)
        try:
            import email_templates as _et
            subj, html = _et.render("subscription_paused", {
                "frontend": os.environ.get("FRONTEND_BASE_URL", "").rstrip("/"),
            })
            await email_service.send_email(user["email"], subj, html, kind="subscription_paused")
        except Exception:
            pass
        if admin and (admin.get("notif_prefs") or {}).get("admin_on_subscription_paused", True):
            await email_service.send_email(
                admin["email"],
                f"Subscription paused — {user['email']}",
                email_service.wrap_html(
                    "A member paused their subscription.",
                    f"<p>{user['email']} has paused their NOWCOMMAND subscription.</p>",
                    cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=members",
                    cta_label="View members",
                ),
                kind="admin_subscription_paused",
            )
    elif etype == "customer.subscription.resumed" and user:
        await _sync_subscription_state(user, data)
        try:
            import email_templates as _et
            subj, html = _et.render("subscription_resumed", {
                "frontend": os.environ.get("FRONTEND_BASE_URL", "").rstrip("/"),
            })
            await email_service.send_email(user["email"], subj, html, kind="subscription_resumed")
        except Exception:
            pass
        if admin and (admin.get("notif_prefs") or {}).get("admin_on_subscription_resumed", True):
            await email_service.send_email(
                admin["email"],
                f"Subscription resumed — {user['email']}",
                email_service.wrap_html(
                    "A member resumed their subscription.",
                    f"<p>{user['email']} has resumed their NOWCOMMAND subscription.</p>",
                    cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=members",
                    cta_label="View members",
                ),
                kind="admin_subscription_resumed",
            )
    elif etype == "customer.subscription.deleted" and user:
        await db.users.update_one({"id": user["id"]}, {"$set": {"tier": "canceled"}})
        if admin and (admin.get("notif_prefs") or {}).get("admin_on_cancel", True):
            await email_service.send_email(
                admin["email"],
                f"Subscription deleted — {user['email']}",
                email_service.wrap_html(
                    "A subscription was deleted.",
                    f"<p>{user['email']}'s subscription was deleted in Stripe.</p>",
                    cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=members",
                    cta_label="View members",
                ),
                kind="admin_cancel",
            )
    return {"received": True}


# ============================================================
#  DROPS
# ============================================================

def _drop_visible_to(d: dict, user: dict) -> bool:
    if not d.get("published"):
        return False
    if user.get("role") == "admin":
        return True
    if user.get("tier") == "full":
        return True
    if user.get("tier") == "foundational" and d.get("foundational"):
        return True
    return False


@api.get("/drops")
async def list_drops(user: dict = Depends(get_current_user)):
    await require_active_membership(user)
    db = get_db()
    out = []
    async for d in db.drops.find().sort("scheduled_for", -1):
        d.pop("_id", None)
        visible = _drop_visible_to(d, user)
        # Upcoming preview: members can see title + insight_preview even if not yet published
        if not visible and not d.get("published") and user.get("tier") in ("full", "foundational"):
            out.append({
                "id": d["id"],
                "title": d["title"],
                "insight_preview": d.get("insight_preview"),
                "scheduled_for": d.get("scheduled_for"),
                "tags": d.get("tags", []),
                "foundational": d.get("foundational", False),
                "quick_win": d.get("quick_win", False),
                "alacarte_price_cents": d.get("alacarte_price_cents"),
                "preview": True,
                "published": False,
            })
            continue
        if visible:
            d["preview"] = False
            out.append(d)
        elif d.get("alacarte_price_cents") and d.get("published"):
            # A-la-carte buyers can see locked drops; full body shown after unlock
            unlocked = await db.alacarte_unlocks.find_one({"user_id": user["id"], "drop_id": d["id"]})
            if not unlocked:
                out.append({
                    "id": d["id"],
                    "title": d["title"],
                    "insight_preview": d.get("insight_preview"),
                    "alacarte_price_cents": d.get("alacarte_price_cents"),
                    "locked": True,
                    "published": True,
                    "scheduled_for": d.get("scheduled_for"),
                })
            else:
                d["preview"] = False
                out.append(d)
    return {"drops": out}


@api.get("/drops/{drop_id}")
async def get_drop(drop_id: str, user: dict = Depends(get_current_user)):
    await require_active_membership(user)
    db = get_db()
    d = await db.drops.find_one({"id": drop_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Drop not found")
    if not _drop_visible_to(d, user):
        unlocked = await db.alacarte_unlocks.find_one({"user_id": user["id"], "drop_id": drop_id})
        if not unlocked:
            raise HTTPException(403, "Not unlocked")
    quiz = await db.quizzes.find_one({"drop_id": drop_id}, {"_id": 0})
    note = await db.notes.find_one({"user_id": user["id"], "drop_id": drop_id}, {"_id": 0})
    bookmarked = bool(await db.bookmarks.find_one({"user_id": user["id"], "drop_id": drop_id}))
    return {"drop": d, "quiz": quiz, "note": note, "bookmarked": bookmarked}


# ============================================================
#  NOTES / BOOKMARKS / PROGRESS
# ============================================================

@api.post("/notes")
async def save_note(body: NoteIn, user: dict = Depends(get_current_user)):
    await require_active_membership(user)
    db = get_db()
    existing = await db.notes.find_one({"user_id": user["id"], "drop_id": body.drop_id})
    if existing:
        await db.notes.update_one({"id": existing["id"]}, {"$set": {"body": body.body, "updated_at": now_iso()}})
        return {"status": "updated", "id": existing["id"]}
    nid = str(uuid.uuid4())
    await db.notes.insert_one({
        "id": nid, "user_id": user["id"], "drop_id": body.drop_id, "body": body.body,
        "created_at": now_iso(), "updated_at": now_iso(),
    })
    return {"status": "created", "id": nid}


@api.get("/notes")
async def list_notes(user: dict = Depends(get_current_user)):
    await require_active_membership(user)
    db = get_db()
    notes = await db.notes.find({"user_id": user["id"]}, {"_id": 0}).sort("updated_at", -1).to_list(500)
    return {"notes": notes}


@api.post("/bookmarks/{drop_id}")
async def toggle_bookmark(drop_id: str, user: dict = Depends(get_current_user)):
    await require_active_membership(user)
    db = get_db()
    existing = await db.bookmarks.find_one({"user_id": user["id"], "drop_id": drop_id})
    if existing:
        await db.bookmarks.delete_one({"id": existing["id"]})
        return {"bookmarked": False}
    await db.bookmarks.insert_one({"id": str(uuid.uuid4()), "user_id": user["id"], "drop_id": drop_id, "created_at": now_iso()})
    return {"bookmarked": True}


@api.get("/bookmarks")
async def list_bookmarks(user: dict = Depends(get_current_user)):
    await require_active_membership(user)
    db = get_db()
    bms = await db.bookmarks.find({"user_id": user["id"]}, {"_id": 0}).to_list(500)
    return {"bookmarks": bms}


@api.get("/progress")
async def get_progress(user: dict = Depends(get_current_user)):
    await require_active_membership(user)
    db = get_db()
    total_drops = await db.drops.count_documents({"published": True})
    notes_count = await db.notes.count_documents({"user_id": user["id"]})
    bookmarks_count = await db.bookmarks.count_documents({"user_id": user["id"]})
    quiz_count = await db.quiz_attempts.count_documents({"user_id": user["id"]})
    last_login = user.get("last_login")
    days_since = None
    if last_login:
        try:
            days_since = (datetime.now(timezone.utc) - datetime.fromisoformat(last_login.replace("Z", "+00:00"))).days
        except Exception:
            days_since = None
    sub_at = user.get("subscribed_at")
    days_member = None
    if sub_at:
        try:
            days_member = (datetime.now(timezone.utc) - datetime.fromisoformat(sub_at.replace("Z", "+00:00"))).days
        except Exception:
            days_member = None
    return {
        "total_drops": total_drops,
        "notes_count": notes_count,
        "bookmarks_count": bookmarks_count,
        "quizzes_taken": quiz_count,
        "days_since_last_login": days_since,
        "days_a_member": days_member,
    }


# ============================================================
#  QUIZZES
# ============================================================

@api.post("/quizzes/{quiz_id}/attempt")
async def submit_quiz(quiz_id: str, body: QuizAttemptIn, user: dict = Depends(get_current_user)):
    db = get_db()
    quiz = await db.quizzes.find_one({"id": quiz_id}, {"_id": 0})
    if not quiz:
        raise HTTPException(404, "Quiz not found")
    score = 0
    for i, q in enumerate(quiz.get("questions", [])):
        if i < len(body.answers) and body.answers[i] == q.get("correct_index"):
            score += 1
    total = len(quiz.get("questions", []))
    await db.quiz_attempts.insert_one({
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "quiz_id": quiz_id,
        "answers": body.answers,
        "score": score,
        "total": total,
        "created_at": now_iso(),
    })
    return {"score": score, "total": total}


# ============================================================
#  LEARNING PATHS
# ============================================================

@api.get("/learning-paths")
async def list_paths(user: dict = Depends(get_current_user)):
    db = get_db()
    paths = await db.learning_paths.find({}, {"_id": 0}).to_list(100)
    progress = {p["path_id"]: p for p in await db.learning_progress.find({"user_id": user["id"]}, {"_id": 0}).to_list(100)}
    for p in paths:
        prog = progress.get(p["id"], {})
        p["completed_drop_ids"] = prog.get("completed_drop_ids", [])
    return {"paths": paths}


@api.post("/learning-paths/{path_id}/complete/{drop_id}")
async def mark_path_drop_complete(path_id: str, drop_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    existing = await db.learning_progress.find_one({"user_id": user["id"], "path_id": path_id})
    if existing:
        completed = set(existing.get("completed_drop_ids", []))
        completed.add(drop_id)
        await db.learning_progress.update_one({"id": existing["id"]}, {"$set": {
            "completed_drop_ids": list(completed), "updated_at": now_iso(),
        }})
    else:
        await db.learning_progress.insert_one({
            "id": str(uuid.uuid4()), "user_id": user["id"], "path_id": path_id,
            "completed_drop_ids": [drop_id], "updated_at": now_iso(),
        })
    return {"status": "ok"}


# ============================================================
#  COMMUNITY (posts, comments, moderation)
# ============================================================

def _is_member_or_admin(user: dict) -> bool:
    return user.get("role") == "admin" or user.get("tier") in ("full", "foundational")


def _is_full_member_or_admin(user: dict) -> bool:
    return user.get("role") == "admin" or user.get("tier") == "full"


@api.get("/community/feed")
async def community_feed(user: dict = Depends(get_current_user)):
    if not _is_member_or_admin(user):
        raise HTTPException(403, "Members only")
    db = get_db()
    posts = []
    async for p in db.posts.find({"deleted": {"$ne": True}}).sort([("pinned", -1), ("created_at", -1)]).limit(200):
        p.pop("_id", None)
        c_count = await db.comments.count_documents({"post_id": p["id"], "deleted": {"$ne": True}})
        p["comment_count"] = c_count
        posts.append(p)
    rules = await _get_setting("community_rules")
    manifesto = await _get_setting("manifesto")
    return {"posts": posts, "rules": rules, "manifesto": manifesto}


@api.post("/community/posts")
async def create_post(body: PostIn, user: dict = Depends(get_current_user)):
    if not _is_full_member_or_admin(user):
        raise HTTPException(403, "The room is for full seats")
    db = get_db()
    pid = str(uuid.uuid4())
    await db.posts.insert_one({
        "id": pid,
        "user_id": user["id"],
        "user_name": user.get("name", user["email"]),
        "user_role": user.get("role", "member"),
        "user_avatar": user.get("avatar_url", ""),
        "body": body.body,
        "kind": body.kind,
        "pinned": False,
        "deleted": False,
        "created_at": now_iso(),
    })
    return {"id": pid}


@api.get("/community/posts/{post_id}/comments")
async def get_comments(post_id: str, user: dict = Depends(get_current_user)):
    if not _is_member_or_admin(user):
        raise HTTPException(403, "Members only")
    db = get_db()
    rows = await db.comments.find({"post_id": post_id, "deleted": {"$ne": True}}, {"_id": 0}).sort("created_at", 1).to_list(1000)
    return {"comments": rows}


@api.post("/community/posts/{post_id}/comments")
async def add_comment(post_id: str, body: CommentIn, user: dict = Depends(get_current_user)):
    if not _is_full_member_or_admin(user):
        raise HTTPException(403, "The room is for full seats")
    db = get_db()
    post = await db.posts.find_one({"id": post_id})
    if not post:
        raise HTTPException(404, "Post not found")
    cid = str(uuid.uuid4())
    await db.comments.insert_one({
        "id": cid, "post_id": post_id, "user_id": user["id"],
        "user_name": user.get("name", user["email"]), "user_role": user.get("role", "member"),
        "user_avatar": user.get("avatar_url", ""),
        "body": body.body, "deleted": False, "created_at": now_iso(),
    })
    return {"id": cid}


@api.delete("/community/posts/{post_id}")
async def delete_post(post_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    p = await db.posts.find_one({"id": post_id})
    if not p:
        raise HTTPException(404, "Not found")
    if user.get("role") != "admin" and p.get("user_id") != user["id"]:
        raise HTTPException(403, "Forbidden")
    await db.posts.update_one({"id": post_id}, {"$set": {"deleted": True, "deleted_at": now_iso()}})
    return {"status": "ok"}


@api.delete("/community/comments/{comment_id}")
async def delete_comment(comment_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    c = await db.comments.find_one({"id": comment_id})
    if not c:
        raise HTTPException(404, "Not found")
    if user.get("role") != "admin" and c.get("user_id") != user["id"]:
        raise HTTPException(403, "Forbidden")
    await db.comments.update_one({"id": comment_id}, {"$set": {"deleted": True, "deleted_at": now_iso()}})
    return {"status": "ok"}


@api.post("/community/posts/{post_id}/pin")
async def pin_post(post_id: str, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    p = await db.posts.find_one({"id": post_id})
    if not p:
        raise HTTPException(404, "Not found")
    await db.posts.update_one({"id": post_id}, {"$set": {"pinned": not p.get("pinned", False)}})
    return {"pinned": not p.get("pinned", False)}


# ============================================================
#  AFFILIATE
# ============================================================

@api.get("/affiliate/me")
async def affiliate_me(user: dict = Depends(get_current_user)):
    db = get_db()
    refs = await db.affiliate_referrals.find({"affiliate_user_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(500)
    fe = os.environ.get("FRONTEND_BASE_URL", "").rstrip("/")
    return {
        "code": user.get("affiliate_code"),
        "link": f"{fe}/?ref={user.get('affiliate_code')}",
        "earnings_cents": user.get("affiliate_earnings_cents", 0),
        "referrals": refs,
    }


@api.post("/affiliate/connect")
async def affiliate_connect(user: dict = Depends(get_current_user)):
    """Create or retrieve a Stripe Connect Express account for this affiliate.

    Returns an onboarding URL the affiliate must visit to complete KYC.
    """
    db = get_db()
    existing_id = user.get("stripe_connect_account_id")
    if existing_id:
        # Already has an account — return its status
        status = stripe_service.retrieve_connect_account(existing_id)
        return {
            "account_id": existing_id,
            "onboarding_complete": status.get("details_submitted", False),
            "payouts_enabled": status.get("payouts_enabled", False),
            "charges_enabled": status.get("charges_enabled", False),
            "onboarding_url": None,
            "dev_mode": status.get("dev_mode", False),
        }
    try:
        result = stripe_service.create_connect_account(user["email"], user["id"])
    except RuntimeError as e:
        raise HTTPException(500, str(e))
    # Store the account id on the user
    await db.users.update_one({"id": user["id"]}, {"$set": {
        "stripe_connect_account_id": result["account_id"],
    }})
    return {
        "account_id": result["account_id"],
        "onboarding_url": result.get("onboarding_url"),
        "onboarding_complete": False,
        "payouts_enabled": False,
        "charges_enabled": False,
        "dev_mode": result.get("dev_mode", False),
    }


@api.get("/affiliate/connect-status")
async def affiliate_connect_status(user: dict = Depends(get_current_user)):
    """Check the current status of the affiliate's Connect account."""
    account_id = user.get("stripe_connect_account_id")
    if not account_id:
        return {"connected": False, "onboarding_complete": False, "payouts_enabled": False}
    status = stripe_service.retrieve_connect_account(account_id)
    return {
        "connected": True,
        "account_id": account_id,
        "onboarding_complete": status.get("details_submitted", False),
        "payouts_enabled": status.get("payouts_enabled", False),
        "charges_enabled": status.get("charges_enabled", False),
        "requirements": status.get("requirements", {}),
        "dev_mode": status.get("dev_mode", False),
    }


@api.post("/affiliate/request-payout")
async def affiliate_request_payout(user: dict = Depends(get_current_user)):
    """Request a payout of the affiliate's current earnings to their Stripe Connect account.

    Transfers the full affiliate_earnings_cents balance to the connected account.
    """
    db = get_db()
    account_id = user.get("stripe_connect_account_id")
    if not account_id:
        raise HTTPException(400, "No Stripe Connect account. Set up payout account first.")
    # Verify the account is fully onboarded
    status = stripe_service.retrieve_connect_account(account_id)
    if not status.get("details_submitted"):
        raise HTTPException(400, "Payout account onboarding not complete.")
    if not status.get("payouts_enabled"):
        raise HTTPException(400, "Payouts not enabled on your account yet.")

    earnings = user.get("affiliate_earnings_cents", 0)
    if earnings < 1000:
        raise HTTPException(400, "Minimum payout is $10.00 (1000 cents).")

    try:
        transfer = stripe_service.create_connect_transfer(
            amount_cents=earnings,
            destination_account_id=account_id,
            metadata={
                "user_id": user["id"],
                "email": user["email"],
                "type": "affiliate_payout",
            },
        )
    except RuntimeError as e:
        raise HTTPException(500, str(e))

    # Record the payout
    payout_id = str(uuid.uuid4())
    await db.affiliate_payouts.insert_one({
        "id": payout_id,
        "user_id": user["id"],
        "user_email": user["email"],
        "amount_cents": earnings,
        "stripe_transfer_id": transfer["id"],
        "status": transfer.get("status", "pending"),
        "created_at": now_iso(),
    })
    # Reset earnings to 0 (they've been transferred out)
    await db.users.update_one({"id": user["id"]}, {"$set": {"affiliate_earnings_cents": 0}})

    return {
        "payout_id": payout_id,
        "amount_cents": earnings,
        "stripe_transfer_id": transfer["id"],
        "status": transfer.get("status", "pending"),
        "dev_mode": transfer.get("dev_mode", False),
    }


@api.get("/affiliate/payouts")
async def affiliate_payouts(user: dict = Depends(get_current_user)):
    """List all payouts made to this affiliate."""
    db = get_db()
    rows = await db.affiliate_payouts.find(
        {"user_id": user["id"]},
        {"_id": 0},
    ).sort("created_at", -1).to_list(100)
    return {"payouts": rows}


# ============================================================
#  STRIPE CONNECT WEBHOOK
# ============================================================

@api.post("/webhook/stripe/connect")
async def stripe_connect_webhook(request: Request):
    """Handle Stripe Connect account.updated events.

    When an affiliate completes (or fails) onboarding, Stripe sends this.
    We update the user's record accordingly.
    """
    evt = await _resolve_stripe_event(request, "STRIPE_CONNECT_WEBHOOK_SECRET")
    etype = evt.get("type", "")
    data = (evt.get("data") or {}).get("object") or {}
    account_id = data.get("id")
    if not account_id:
        return {"received": True}

    db = get_db()
    user = await db.users.find_one({"stripe_connect_account_id": account_id})
    if not user:
        log.warning(f"Connect webhook for unknown account: {account_id}")
        return {"received": True}

    if etype == "account.updated":
        details_submitted = data.get("details_submitted", False)
        payouts_enabled = data.get("payouts_enabled", False)
        charges_enabled = data.get("charges_enabled", False)
        await db.users.update_one({"id": user["id"]}, {"$set": {
            "stripe_connect_onboarding_complete": details_submitted,
            "stripe_connect_payouts_enabled": payouts_enabled,
            "stripe_connect_charges_enabled": charges_enabled,
            "stripe_connect_updated_at": now_iso(),
        }})
        log.info(f"Connect account {account_id} updated: details_submitted={details_submitted}, payouts_enabled={payouts_enabled}")

    return {"received": True}


# ============================================================
#  DOWNLOADS
# ============================================================

@api.get("/downloads/the_way_in")
@api.get("/downloads/mammon_breaker")
async def download_the_way_in(user: dict = Depends(get_current_user)):
    if "mammon_breaker" not in (user.get("downloads_available") or []) and user.get("role") != "admin":
        raise HTTPException(403, "Not unlocked")
    pdf_path = pdf_service.ensure_pdf()
    return FileResponse(pdf_path, media_type="application/pdf", filename="NOWCOMMAND_The_Way_In.pdf")


# ============================================================
#  ADMIN: drops, settings, checklist, summary, members, reminders, launch
# ============================================================

@api.post("/admin/drops")
async def admin_create_drop(body: DropIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    did = str(uuid.uuid4())
    published = False
    published_at = None
    if not body.scheduled_for:
        published = True
        published_at = now_iso()
    doc = {
        "id": did,
        "title": body.title,
        "body_md": body.body_md,
        "media_url": body.media_url,
        "foundational": body.foundational,
        "scheduled_for": body.scheduled_for,
        "insight_preview": body.insight_preview,
        "quick_win": body.quick_win,
        "alacarte_price_cents": body.alacarte_price_cents,
        "tags": body.tags,
        "youtube_url": body.youtube_url,
        "transcript_md": body.transcript_md,
        "related_links": body.related_links,
        "community_announcement": body.community_announcement,
        "published": published,
        "published_at": published_at,
        "created_at": now_iso(),
        "created_by": user["id"],
    }
    await db.drops.insert_one(doc)
    # If published immediately AND announcement supplied, create gold-banner community post.
    if published and body.community_announcement:
        await _post_drop_announcement(doc, body.community_announcement, user)
    doc.pop("_id", None)
    return {"drop": doc}


async def _post_drop_announcement(d: dict, announcement: str, user: dict):
    db = get_db()
    pid = str(uuid.uuid4())
    await db.posts.insert_one({
        "id": pid,
        "user_id": user["id"],
        "user_name": user.get("name", "Robin Angel"),
        "user_role": "admin",
        "user_avatar": user.get("avatar_url", ""),
        "body": announcement,
        "kind": "new_drop_announcement",
        "drop_id": d["id"],
        "drop_title": d["title"],
        "gold_banner": True,
        "pinned": True,
        "deleted": False,
        "created_at": now_iso(),
    })


@api.patch("/admin/drops/{drop_id}")
async def admin_update_drop(drop_id: str, body: DropUpdate, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items()}
    if update.get("published") is True:
        update["published_at"] = now_iso()
    await db.drops.update_one({"id": drop_id}, {"$set": update})
    d = await db.drops.find_one({"id": drop_id}, {"_id": 0})
    return {"drop": d}


@api.delete("/admin/drops/{drop_id}")
async def admin_delete_drop(drop_id: str, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    await db.drops.delete_one({"id": drop_id})
    return {"status": "ok"}


@api.get("/admin/drops")
async def admin_list_drops(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    drops = await db.drops.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return {"drops": drops}


@api.get("/admin/checklist")
async def admin_checklist(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    items = await db.checklist.find({}, {"_id": 0}).sort("order", 1).to_list(100)
    return {"items": items}


@api.patch("/admin/checklist/{item_id}")
async def admin_checklist_toggle(item_id: str, body: dict, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    await db.checklist.update_one({"id": item_id}, {"$set": {"done": bool(body.get("done")), "updated_at": now_iso()}})
    item = await db.checklist.find_one({"id": item_id}, {"_id": 0})
    return {"item": item}


@api.post("/admin/checklist")
async def admin_checklist_add(body: ChecklistItemIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    count = await db.checklist.count_documents({})
    doc = {"id": str(uuid.uuid4()), "title": body.title, "description": body.description or "", "done": False, "order": count, "created_at": now_iso()}
    await db.checklist.insert_one(doc)
    doc.pop("_id", None)
    return {"item": doc}


@api.post("/admin/launch")
async def admin_launch(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    incomplete = await db.checklist.count_documents({"done": False})
    settings = await _get_setting("launch") or {}
    settings["launched"] = True
    settings["launch_date"] = now_iso()
    settings["promo_days"] = int(os.environ.get("LAUNCH_PROMO_DAYS", 21))
    settings["checklist_incomplete_at_launch"] = incomplete
    await _set_setting("launch", settings)
    return {"launched": True, "launch_date": settings["launch_date"], "promo_days": settings["promo_days"], "checklist_incomplete": incomplete}


@api.post("/admin/settings")
async def admin_set_settings(body: SettingsIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    await _set_setting(body.key, body.value)
    return {"key": body.key, "value": body.value}


@api.get("/admin/settings/{key}")
async def admin_get_settings(key: str, user: dict = Depends(get_current_user)):
    await require_admin(user)
    v = await _get_setting(key)
    return {"key": key, "value": v}


@api.get("/admin/members")
async def admin_members(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    members = []
    async for u in db.users.find({"role": {"$ne": "admin"}}, {"_id": 0, "password_hash": 0}).sort("created_at", -1):
        members.append(u)
    return {"members": members, "count_active": await _active_member_count()}


@api.post("/admin/monthly-summary")
async def admin_monthly_summary(body: MonthlySummaryIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    doc = {
        "id": str(uuid.uuid4()),
        "matters": body.matters,
        "ignore": body.ignore,
        "one_resource": body.one_resource,
        "sent": False,
        "send_at": now_iso() if body.send_now else now_iso(),
        "created_at": now_iso(),
    }
    await db.monthly_summaries.insert_one(doc)
    if body.send_now:
        await scheduler._send_summary(doc)
        await db.monthly_summaries.update_one({"id": doc["id"]}, {"$set": {"sent": True, "sent_at": now_iso()}})
        doc["sent"] = True
        doc["sent_at"] = now_iso()
    doc.pop("_id", None)
    return {"summary": doc}


@api.get("/admin/monthly-summary")
async def admin_list_summaries(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    rows = await db.monthly_summaries.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"summaries": rows}


@api.get("/admin/reminders")
async def admin_reminders(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    items = await db.reminders.find({}, {"_id": 0}).sort("when", 1).to_list(200)
    today = datetime.now(timezone.utc).date().isoformat()
    todays_post = await db.daily_post_log.find_one({"date": today})
    cadence = (await _get_setting("reminder_cadence")) or {"sales_posts_per_day": 2, "nurture_posts_per_day": 2}
    return {
        "items": items,
        "today": {
            "sales_posts_target": cadence.get("sales_posts_per_day", 2),
            "sales_posts_done": (todays_post or {}).get("sales", 0),
            "nurture_posts_target": cadence.get("nurture_posts_per_day", 2),
            "nurture_posts_done": (todays_post or {}).get("nurture", 0),
        },
    }


@api.post("/admin/reminders/log-post")
async def admin_log_post(body: dict, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    today = datetime.now(timezone.utc).date().isoformat()
    kind = body.get("kind", "sales")
    field = "sales" if kind == "sales" else "nurture"
    await db.daily_post_log.update_one(
        {"date": today},
        {"$inc": {field: 1}, "$setOnInsert": {"date": today}},
        upsert=True,
    )
    log_entry = await db.daily_post_log.find_one({"date": today}, {"_id": 0})
    return {"log": log_entry}


@api.post("/admin/reminders")
async def admin_add_reminder(body: ReminderIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    doc = {"id": str(uuid.uuid4()), "title": body.title, "when": body.when, "completed": False, "created_at": now_iso()}
    await db.reminders.insert_one(doc)
    doc.pop("_id", None)
    return {"item": doc}


@api.patch("/admin/reminders/{rid}")
async def admin_toggle_reminder(rid: str, body: dict, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    await db.reminders.update_one({"id": rid}, {"$set": {"completed": bool(body.get("completed"))}})
    return {"status": "ok"}


@api.get("/admin/outbox")
async def admin_outbox(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    rows = await db.emails_outbox.find({}, {"_id": 0}).sort("created_at", -1).limit(200).to_list(200)
    return {"emails": rows}


@api.post("/admin/manifesto")
async def admin_save_manifesto(body: ManifestoIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    await _set_setting("manifesto", {"body_md": body.body_md})
    return {"status": "ok"}


@api.post("/admin/community-rules")
async def admin_save_rules(body: ManifestoIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    await _set_setting("community_rules", {"body_md": body.body_md})
    return {"status": "ok"}


@api.post("/admin/quizzes")
async def admin_create_quiz(body: QuizIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    qid = str(uuid.uuid4())
    await db.quizzes.insert_one({
        "id": qid, "drop_id": body.drop_id, "title": body.title,
        "questions": [q.model_dump() for q in body.questions], "created_at": now_iso(),
    })
    return {"id": qid}


@api.post("/admin/learning-paths")
async def admin_create_path(body: LearningPathIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    pid = str(uuid.uuid4())
    await db.learning_paths.insert_one({
        "id": pid, "title": body.title, "description": body.description or "",
        "ordered_drop_ids": body.ordered_drop_ids, "created_at": now_iso(),
    })
    return {"id": pid}


@api.post("/admin/regenerate-pdf")
async def admin_regenerate_pdf(user: dict = Depends(get_current_user)):
    await require_admin(user)
    path = pdf_service.ensure_pdf(force=True)
    return {"path": path}


@api.post("/admin/trigger-winback")
async def admin_trigger_winback(user: dict = Depends(get_current_user)):
    await require_admin(user)
    await scheduler._winback_inactive()
    return {"status": "triggered"}


@api.post("/admin/trigger-drops")
async def admin_trigger_drops(user: dict = Depends(get_current_user)):
    await require_admin(user)
    await scheduler._publish_due_drops()
    await scheduler._publish_due_articles()
    return {"status": "triggered"}


@api.get("/admin/waitlist")
async def admin_waitlist(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    rows = await db.waitlist.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return {"waitlist": rows, "count": len(rows)}


@api.get("/admin/affiliates")
async def admin_affiliates(user: dict = Depends(get_current_user)):
    """List all affiliates with their earnings and Connect status."""
    await require_admin(user)
    db = get_db()
    affiliates = []
    async for u in db.users.find(
        {"affiliate_earnings_cents": {"$gt": 0}},
        {"_id": 0, "password_hash": 0},
    ).sort("affiliate_earnings_cents", -1):
        ref_count = await db.affiliate_referrals.count_documents({"affiliate_user_id": u["id"]})
        affiliates.append({
            "id": u["id"],
            "email": u["email"],
            "name": u.get("name", ""),
            "affiliate_code": u.get("affiliate_code"),
            "earnings_cents": u.get("affiliate_earnings_cents", 0),
            "referrals_count": ref_count,
            "connect_account_id": u.get("stripe_connect_account_id"),
            "connect_onboarding_complete": u.get("stripe_connect_onboarding_complete", False),
            "connect_payouts_enabled": u.get("stripe_connect_payouts_enabled", False),
        })
    return {"affiliates": affiliates}


@api.post("/admin/affiliate/payouts")
async def admin_affiliate_payouts(user: dict = Depends(get_current_user)):
    """Admin triggers payouts for all affiliates with Connect accounts and sufficient balance.

    Transfers each affiliate's earnings to their connected Stripe account.
    Returns a list of results.
    """
    await require_admin(user)
    db = get_db()
    results = []
    async for u in db.users.find(
        {
            "affiliate_earnings_cents": {"$gte": 1000},
            "stripe_connect_account_id": {"$ne": None},
            "stripe_connect_onboarding_complete": True,
            "stripe_connect_payouts_enabled": True,
        },
        {"_id": 0},
    ):
        account_id = u["stripe_connect_account_id"]
        earnings = u["affiliate_earnings_cents"]
        try:
            transfer = stripe_service.create_connect_transfer(
                amount_cents=earnings,
                destination_account_id=account_id,
                metadata={
                    "user_id": u["id"],
                    "email": u["email"],
                    "type": "admin_batch_affiliate_payout",
                },
            )
            payout_id = str(uuid.uuid4())
            await db.affiliate_payouts.insert_one({
                "id": payout_id,
                "user_id": u["id"],
                "user_email": u["email"],
                "amount_cents": earnings,
                "stripe_transfer_id": transfer["id"],
                "status": transfer.get("status", "pending"),
                "created_at": now_iso(),
                "triggered_by": "admin",
            })
            await db.users.update_one({"id": u["id"]}, {"$set": {"affiliate_earnings_cents": 0}})
            results.append({
                "user_id": u["id"],
                "email": u["email"],
                "amount_cents": earnings,
                "status": "paid",
                "transfer_id": transfer["id"],
            })
        except Exception as e:
            log.exception(f"Payout failed for {u['email']}")
            results.append({
                "user_id": u["id"],
                "email": u["email"],
                "amount_cents": earnings,
                "status": "failed",
                "error": str(e),
            })
    return {"results": results, "count": len(results)}


@api.get("/admin/affiliate/payouts")
async def admin_list_affiliate_payouts(user: dict = Depends(get_current_user)):
    """List all affiliate payouts."""
    await require_admin(user)
    db = get_db()
    rows = await db.affiliate_payouts.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return {"payouts": rows}


# ============================================================
#  ARTICLES / BLOG  (free + vault)
# ============================================================

import re as _re


def _slugify(s: str) -> str:
    s = (s or "").lower().strip()
    s = _re.sub(r"[^a-z0-9\s-]", "", s)
    s = _re.sub(r"\s+", "-", s)
    s = _re.sub(r"-+", "-", s)
    return s[:80].strip("-") or uuid.uuid4().hex[:8]


def _article_visible(a: dict, user: Optional[dict]) -> bool:
    if not a.get("published"):
        return False
    if not a.get("vault"):
        return True
    if not user:
        return False
    return user.get("role") == "admin" or user.get("tier") in ("full", "foundational")


@api.get("/public/articles")
async def public_articles(tag: Optional[str] = None, limit: int = 50):
    db = get_db()
    q = {"published": True, "vault": False}
    if tag:
        q["tags"] = tag
    rows = await db.articles.find(q, {"_id": 0, "body_md": 0}).sort("published_at", -1).limit(limit).to_list(limit)
    # vault peek (just titles + excerpts) for marketing on the public blog page
    vault_peek = await db.articles.find(
        {"published": True, "vault": True},
        {"_id": 0, "body_md": 0, "sales_copy_md": 0},
    ).sort("published_at", -1).limit(6).to_list(6)
    return {"articles": rows, "vault_peek": vault_peek}


@api.get("/public/articles/{slug}")
async def public_article(slug: str):
    db = get_db()
    a = await db.articles.find_one({"slug": slug, "published": True, "vault": False}, {"_id": 0})
    if not a:
        raise HTTPException(404, "Article not found")
    await db.articles.update_one({"slug": slug}, {"$inc": {"views": 1}})
    return {"article": a}


@api.get("/vault/articles")
async def vault_articles(user: dict = Depends(get_current_user)):
    if not _is_member_or_admin(user):
        raise HTTPException(403, "A full or quieter seat is required")
    db = get_db()
    rows = await db.articles.find({"published": True, "vault": True}, {"_id": 0, "body_md": 0}).sort("published_at", -1).to_list(500)
    return {"articles": rows}


@api.get("/vault/articles/{slug}")
async def vault_article(slug: str, user: dict = Depends(get_current_user)):
    db = get_db()
    a = await db.articles.find_one({"slug": slug, "published": True}, {"_id": 0})
    if not a:
        raise HTTPException(404, "Article not found")
    if a.get("vault") and not _is_member_or_admin(user):
        raise HTTPException(403, "Vault content requires an active membership")
    await db.articles.update_one({"slug": slug}, {"$inc": {"views": 1}})
    return {"article": a}


@api.post("/public/lead")
async def capture_lead(body: LeadIn):
    db = get_db()
    email = body.email.lower()
    existing = await db.leads.find_one({"email": email})
    if not existing:
        await db.leads.insert_one({
            "id": str(uuid.uuid4()),
            "email": email,
            "name": body.name or "",
            "source": body.source or "blog",
            "created_at": now_iso(),
        })
    # Fire opt-in welcome email
    try:
        import email_templates
        subj, html = email_templates.render("lead_optin", {
            "frontend": os.environ.get("FRONTEND_BASE_URL", ""),
        })
        await email_service.send_email(email, subj, html, kind="lead_optin")
    except Exception:
        pass
    return {"status": "ok"}


@api.post("/admin/articles")
async def admin_create_article(body: ArticleIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    slug = _slugify(body.slug or body.title)
    # ensure unique slug
    base = slug; i = 1
    while await db.articles.find_one({"slug": slug}):
        i += 1
        slug = f"{base}-{i}"
    published = False
    published_at = None
    if not body.scheduled_for:
        published = True
        published_at = now_iso()
    doc = {
        "id": str(uuid.uuid4()),
        "slug": slug,
        "title": body.title,
        "subtitle": body.subtitle or "",
        "excerpt": body.excerpt or "",
        "body_md": body.body_md,
        "cover_image_url": body.cover_image_url or "",
        "tags": body.tags,
        "seo_title": body.seo_title or body.title,
        "seo_description": body.seo_description or body.excerpt or "",
        "og_image_url": body.og_image_url or body.cover_image_url or "",
        "vault": bool(body.vault),
        "scheduled_for": body.scheduled_for,
        "sales_copy_md": body.sales_copy_md or "",
        "optin_headline": body.optin_headline or "",
        "optin_cta": body.optin_cta or "",
        "post_kind": body.post_kind,
        "youtube_url": body.youtube_url or "",
        "published": published,
        "published_at": published_at,
        "views": 0,
        "created_at": now_iso(),
        "created_by": user["id"],
        "author_name": user.get("name", "Robin Angel"),
        "author_avatar": user.get("avatar_url", ""),
    }
    await db.articles.insert_one(doc)
    doc.pop("_id", None)
    return {"article": doc}


@api.patch("/admin/articles/{article_id}")
async def admin_update_article(article_id: str, body: ArticleUpdate, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items()}
    if "slug" in update and update["slug"]:
        update["slug"] = _slugify(update["slug"])
    if update.get("published") is True:
        update["published_at"] = now_iso()
    await db.articles.update_one({"id": article_id}, {"$set": update})
    a = await db.articles.find_one({"id": article_id}, {"_id": 0})
    return {"article": a}


@api.delete("/admin/articles/{article_id}")
async def admin_delete_article(article_id: str, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    await db.articles.delete_one({"id": article_id})
    return {"status": "ok"}


@api.get("/admin/articles")
async def admin_list_articles(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    rows = await db.articles.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return {"articles": rows}


@api.get("/admin/leads")
async def admin_leads(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    rows = await db.leads.find({}, {"_id": 0}).sort("created_at", -1).to_list(5000)
    return {"leads": rows, "count": len(rows)}


# ============================================================
#  PROFILES (avatar, cover, bio, setup wizard)
# ============================================================

@api.patch("/me/profile")
async def update_my_profile(body: ProfileIn, user: dict = Depends(get_current_user)):
    db = get_db()
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    if update:
        await db.users.update_one({"id": user["id"]}, {"$set": update})
    u = await db.users.find_one({"id": user["id"]}, {"_id": 0, "password_hash": 0})
    return {"user": u}


@api.get("/users/{user_id}/public")
async def public_user_profile(user_id: str, viewer: dict = Depends(get_current_user)):
    if not _is_member_or_admin(viewer):
        raise HTTPException(403, "Members only")
    db = get_db()
    u = await db.users.find_one({"id": user_id}, {
        "_id": 0, "id": 1, "name": 1, "bio": 1, "avatar_url": 1,
        "cover_image_url": 1, "cover_position_y": 1, "location": 1, "website": 1, "keeper_road": 1,
        "tier": 1, "role": 1, "created_at": 1,
    })
    if not u:
        raise HTTPException(404, "Not found")
    posts = await db.posts.find({"user_id": user_id, "deleted": {"$ne": True}}, {"_id": 0}).sort("created_at", -1).limit(20).to_list(20)
    return {"user": u, "posts": posts}


# ============================================================
#  EMAIL TEMPLATES (admin preview + override)
# ============================================================

@api.get("/admin/email-templates")
async def admin_email_templates(user: dict = Depends(get_current_user)):
    await require_admin(user)
    import email_templates as et
    db = get_db()
    overrides = {}
    async for o in db.email_template_overrides.find({}, {"_id": 0}):
        overrides[o["key"]] = o
    out = []
    fe = os.environ.get("FRONTEND_BASE_URL", "")
    for key, meta in et.TEMPLATES.items():
        sample_ctx = {"frontend": fe, "name": "Keeper", "topic": "the Saturday teaching",
                      "title": "Sample title", "preview": "Sample preview",
                      "excerpt": "Sample excerpt", "slug": "sample", "vault": False,
                      "matters": ["A", "B", "C"], "ignore": ["X", "Y"],
                      "one_resource": "The one resource",
                      "amount": "$22.00", "referred": "a new Keeper"}
        try:
            subj, html = meta["fn"](sample_ctx)
        except Exception as e:
            subj, html = "(render error)", str(e)
        out.append({
            "key": key,
            "label": meta["label"],
            "trigger": meta["trigger"],
            "variables": meta["variables"],
            "preview_subject": subj,
            "preview_html": html,
            "override": overrides.get(key),
        })
    return {"templates": out}


@api.patch("/admin/email-templates/{key}")
async def admin_email_template_update(key: str, body: EmailTemplateUpdate, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items()}
    if update:
        await db.email_template_overrides.update_one(
            {"key": key},
            {"$set": {**update, "key": key, "updated_at": now_iso()}},
            upsert=True,
        )
    o = await db.email_template_overrides.find_one({"key": key}, {"_id": 0})
    import email_templates as et
    et.set_override(key, o)
    return {"override": o}


@api.post("/admin/email-templates/{key}/send-test")
async def admin_send_test_email(key: str, user: dict = Depends(get_current_user)):
    await require_admin(user)
    import email_templates as et
    fe = os.environ.get("FRONTEND_BASE_URL", "")
    ctx = {"frontend": fe, "name": user.get("name", "Robin"),
           "topic": "the Saturday teaching", "title": "Guest, Patron, Steward, Heir",
           "preview": "Sample preview", "excerpt": "Sample excerpt",
           "slug": "sample", "vault": False,
           "matters": ["A", "B", "C"], "ignore": ["X"],
           "one_resource": "The one resource",
           "amount": "$22.00", "referred": "a new Keeper"}
    subj, html = et.render(key, ctx)
    rec = await email_service.send_email(user["email"], "[TEST] " + subj, html, kind=f"test_{key}")
    return {"status": rec.get("status"), "id": rec.get("id"), "error": rec.get("error")}


# ---- Email sender settings (From address / reply-to) ----
@api.get("/admin/email-settings")
async def admin_get_email_settings(user: dict = Depends(get_current_user)):
    await require_admin(user)
    cfg = await email_service._email_config()
    saved = await _get_setting("email_settings") or {}
    return {
        "from_name": saved.get("from_name", "NOWCOMMAND"),
        "from_email": saved.get("from_email", ""),
        "reply_to": saved.get("reply_to", ""),
        "resolved_from": cfg["from_full"],
        "using_dev_domain": cfg["using_dev_domain"],
        "resend_connected": bool((os.environ.get("RESEND_API_KEY") or "").strip()),
    }


@api.post("/admin/email-settings")
async def admin_set_email_settings(payload: dict, user: dict = Depends(get_current_user)):
    await require_admin(user)
    allowed = {k: v for k, v in (payload or {}).items() if k in ("from_name", "from_email", "reply_to")}
    current = await _get_setting("email_settings") or {}
    current.update(allowed)
    await _set_setting("email_settings", current)
    cfg = await email_service._email_config()
    return {"saved": current, "resolved_from": cfg["from_full"], "using_dev_domain": cfg["using_dev_domain"]}


# ============================================================
#  ADMIN STATS (dashboard tiles)
# ============================================================

@api.get("/admin/stats")
async def admin_stats(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    return {
        "members_active": await db.users.count_documents({"tier": {"$in": ["full", "foundational"]}}),
        "members_full": await db.users.count_documents({"tier": "full"}),
        "members_foundational": await db.users.count_documents({"tier": "foundational"}),
        "members_canceled": await db.users.count_documents({"tier": "canceled"}),
        "drops": await db.drops.count_documents({}),
        "drops_published": await db.drops.count_documents({"published": True}),
        "articles": await db.articles.count_documents({}),
        "articles_published": await db.articles.count_documents({"published": True}),
        "vault_articles": await db.articles.count_documents({"vault": True, "published": True}),
        "leads": await db.leads.count_documents({}),
        "waitlist": await db.waitlist.count_documents({}),
        "emails_sent": await db.emails_outbox.count_documents({"status": "sent"}),
        "emails_queued": await db.emails_outbox.count_documents({"status": {"$in": ["queued", "queued_no_key"]}}),
        "testimonials_pending": await db.testimonials.count_documents({"status": "pending"}),
        "testimonials_approved": await db.testimonials.count_documents({"status": {"$in": ["approved", "featured"]}}),
        "dms_unread_for_me": await db.dm_messages.count_documents({"recipient_id": user["id"], "read": False}),
    }


# ============================================================
#  IMAGE UPLOAD (avatar / cover / drop media)
# ============================================================
import base64

@api.post("/upload/image")
async def upload_image(payload: dict, user: dict = Depends(get_current_user)):
    """Accept data-URL base64, validate with Pillow, save under /static/uploads."""
    data = payload.get("data") or ""
    purpose = payload.get("purpose", "misc")
    if not data.startswith("data:"):
        raise HTTPException(400, "Expected data URL")
    try:
        head, b64 = data.split(",", 1)
        raw = base64.b64decode(b64)
        if len(raw) > 8 * 1024 * 1024:
            raise HTTPException(413, "Image too large (max 8MB)")
        # Magic-byte validation via Pillow
        from PIL import Image
        from io import BytesIO
        img = Image.open(BytesIO(raw))
        img.verify()
        fmt = (img.format or "").lower()
        if fmt not in ("png", "jpeg", "webp", "gif"):
            raise HTTPException(400, f"Unsupported image format: {fmt}")
        ext = {"jpeg": "jpg"}.get(fmt, fmt)
        fname = f"{user['id'][:8]}_{purpose}_{uuid.uuid4().hex[:10]}.{ext}"
        out_dir = ROOT_DIR / "static" / "uploads"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / fname).write_bytes(raw)
        return {"url": f"/static/uploads/{fname}"}
    except HTTPException:
        raise
    except Exception as e:
        log.exception("upload failed")
        raise HTTPException(400, f"Upload failed: {e}")


# ============================================================
#  BRAND + PRICING SETTINGS (admin-editable, applied site-wide)
# ============================================================
DEFAULT_BRAND = {
    "site_name": "NOWCOMMAND",
    "tagline": "What you carry must be received. The way in, designed.",
    # Only NOWCOMMAND's gold color carries over. The rest follows
    # unlockroyalcodes.com: ivory parchment, near-black forest ink,
    # Blackletter features strongly: Grenze Gotisch display lettering,
    # IM Fell French Canon reading type, IBM Plex Mono for exact data.
    # Gold stands where Tiffany blue would.
    "primary_hex": "#D4AF37",
    "primary_hi_hex": "#E5C158",
    "ink_hex": "#14231B",
    "bg_hex": "#F3EDE0",
    "surface_hex": "#FBF8F1",
    "border_hex": "#D8C9A3",
    "display_font": "Grenze Gotisch",
    "body_font": "IM Fell French Canon",
    "mono_font": "IBM Plex Mono",
    "logo_url": "",
}

# Exact values from the retired dark system. A stored brand that still
# carries these defaults is migrated to the new system on read, while
# any genuinely custom admin choice is left alone.
LEGACY_BRAND_DEFAULTS = {
    "ink_hex": {"#F2EFE9"},
    "bg_hex": {"#0A0A0A"},
    "surface_hex": {"#121212"},
    "border_hex": {"#332D21"},
    # Felipa was the first overhaul's display face; Robin then directed
    # that blackletter feature strongly, so a stored Felipa migrates too.
    "display_font": {"Cormorant Garamond", "Felipa"},
    "body_font": {"Outfit"},
    "mono_font": {"JetBrains Mono"},
}


def _brand_with_defaults(stored):
    brand = {**DEFAULT_BRAND, **(stored or {})}
    for key, legacy_values in LEGACY_BRAND_DEFAULTS.items():
        if str(brand.get(key, "")).lower() in {v.lower() for v in legacy_values}:
            brand[key] = DEFAULT_BRAND[key]
    return brand

@api.get("/public/brand")
async def public_brand():
    """Public read-only endpoint so frontend can theme without auth."""
    b = await _get_setting("brand") or {}
    return _brand_with_defaults(b)


@api.post("/admin/brand")
async def admin_set_brand(body: BrandIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    current = await _get_setting("brand") or {}
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    current.update(update)
    await _set_setting("brand", current)
    return {"brand": _brand_with_defaults(current)}


@api.get("/admin/pricing")
async def admin_get_pricing(user: dict = Depends(get_current_user)):
    await require_admin(user)
    overrides = await _get_setting("pricing_overrides") or {}
    return {
        "full_monthly_cents": overrides.get("full_monthly_cents", int(os.environ.get("PRICE_FULL_MONTHLY_CENTS", 4400))),
        "full_annual_cents": overrides.get("full_annual_cents", int(os.environ.get("PRICE_FULL_ANNUAL_CENTS", 50000))),
        "foundational_monthly_cents": overrides.get("foundational_monthly_cents", int(os.environ.get("PRICE_FOUNDATIONAL_MONTHLY_CENTS", 1100))),
        "full_after_promo_monthly_cents": overrides.get("full_after_promo_monthly_cents", int(os.environ.get("PRICE_FULL_AFTER_PROMO_CENTS", 7700))),
        "promo_days": overrides.get("promo_days", int(os.environ.get("LAUNCH_PROMO_DAYS", 21))),
        "cap": overrides.get("cap", int(os.environ.get("MEMBERSHIP_CAP", 300))),
        "show_foundational_publicly": overrides.get("show_foundational_publicly", False),
    }


@api.post("/admin/pricing")
async def admin_set_pricing(body: PricingIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    current = await _get_setting("pricing_overrides") or {}
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    current.update(update)
    await _set_setting("pricing_overrides", current)
    # Also keep doors.cap in sync
    if "cap" in update:
        doors = await _get_setting("doors") or {"open": True, "cap": 300}
        doors["cap"] = int(update["cap"])
        await _set_setting("doors", doors)
    # Push the new pricing to Stripe automatically (new checkouts already use the
    # latest price via inline price_data; this also materializes catalog objects).
    pricing = await _resolve_pricing()
    sync = stripe_service.sync_catalog(pricing)
    if sync.get("synced"):
        await _set_setting("stripe_catalog", {**sync, "synced_at": now_iso()})
    return {"pricing": current, "stripe_sync": sync}


# ============================================================
#  TESTIMONIALS
# ============================================================

@api.post("/testimonials")
async def submit_testimonial(body: TestimonialIn, user: dict = Depends(get_current_user)):
    if not _is_member_or_admin(user):
        raise HTTPException(403, "Members only")
    db = get_db()
    t = {
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "user_name": user.get("name", "Keeper"),
        "user_avatar": user.get("avatar_url", ""),
        "headline": body.headline or "",
        "body": body.body,
        "image_url": body.image_url or "",
        "status": "pending",
        "created_at": now_iso(),
    }
    await db.testimonials.insert_one(t)
    # Notify admin
    admin = await db.users.find_one({"role": "admin"})
    if admin:
        prefs = (admin.get("notif_prefs") or {})
        if prefs.get("admin_on_testimonial", True):
            await email_service.send_email(
                admin["email"],
                f"New testimonial from {t['user_name']}",
                email_service.wrap_html(
                    f"{t['user_name']} just submitted a testimonial",
                    f"<p><strong>{t.get('headline','')}</strong></p><p>{t['body']}</p>",
                    cta_url=f"{os.environ.get('FRONTEND_BASE_URL','')}/admin?tab=testimonials",
                    cta_label="Review & approve",
                ),
                kind="admin_testimonial",
            )
    t.pop("_id", None)
    return {"testimonial": t}


@api.get("/public/testimonials")
async def public_testimonials():
    db = get_db()
    # Hide entire page until admin enables it (auto-enables once first testimonial is featured/approved)
    setting = await _get_setting("testimonials_published")
    rows = await db.testimonials.find({"status": {"$in": ["approved", "featured"]}}, {"_id": 0}).sort([("status", -1), ("created_at", -1)]).limit(50).to_list(50)
    # Page stays UNPUBLISHED until the admin explicitly turns it on in the admin panel.
    published = bool(setting)
    return {"testimonials": rows if published else [], "published": published}


@api.post("/admin/testimonials/publish")
async def admin_testimonials_publish(payload: dict, user: dict = Depends(get_current_user)):
    await require_admin(user)
    await _set_setting("testimonials_published", bool(payload.get("published")))
    return {"published": bool(payload.get("published"))}


@api.patch("/admin/members/{member_id}")
async def admin_edit_member(member_id: str, body: UserEditIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    target = await db.users.find_one({"id": member_id})
    if not target:
        raise HTTPException(404, "Member not found")
    if target.get("role") == "admin":
        raise HTTPException(403, "Cannot edit admin account")
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    confirm = update.pop("confirm", None)
    if not confirm:
        return {"status": "confirm_required", "message": "This will update the member's account. Pass confirm=true to proceed.", "fields": list(update.keys())}
    if update:
        await db.users.update_one({"id": member_id}, {"$set": update})
    return {"status": "ok"}


@api.delete("/admin/members/{member_id}")
async def admin_delete_member(member_id: str, user: dict = Depends(get_current_user), confirm: bool = False):
    await require_admin(user)
    db = get_db()
    target = await db.users.find_one({"id": member_id})
    if not target:
        raise HTTPException(404, "Member not found")
    if target.get("role") == "admin":
        raise HTTPException(403, "Cannot delete admin account")
    if not confirm:
        return {"status": "confirm_required", "message": f"This will permanently delete {target.get('name', target['email'])} and all their data. Pass ?confirm=true to proceed."}
    # Clean up related data
    await db.notes.delete_many({"user_id": member_id})
    await db.bookmarks.delete_many({"user_id": member_id})
    await db.quiz_attempts.delete_many({"user_id": member_id})
    await db.learning_progress.delete_many({"user_id": member_id})
    await db.posts.delete_many({"user_id": member_id})
    await db.comments.delete_many({"user_id": member_id})
    await db.alacarte_unlocks.delete_many({"user_id": member_id})
    await db.payment_transactions.delete_many({"user_id": member_id})
    await db.affiliate_referrals.delete_many({"affiliate_user_id": member_id})
    await db.affiliate_payouts.delete_many({"user_id": member_id})
    await db.users.delete_one({"id": member_id})
    return {"status": "deleted"}


@api.patch("/admin/members/{member_id}/note")
async def admin_member_private_note(member_id: str, payload: dict, user: dict = Depends(get_current_user)):
    """Private admin note never shown to the member."""
    await require_admin(user)
    db = get_db()
    note = (payload or {}).get("note", "")
    await db.users.update_one({"id": member_id}, {"$set": {"admin_note": note, "admin_note_at": now_iso()}})
    return {"status": "ok"}


@api.get("/admin/testimonials")
async def admin_list_testimonials(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    rows = await db.testimonials.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    return {"testimonials": rows}


@api.patch("/admin/testimonials/{tid}")
async def admin_moderate_testimonial(tid: str, body: TestimonialModerate, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    update["moderated_at"] = now_iso()
    await db.testimonials.update_one({"id": tid}, {"$set": update})
    return {"status": "ok"}


@api.post("/admin/win-to-testimonial/{post_id}")
async def admin_convert_win_to_testimonial(post_id: str, user: dict = Depends(get_current_user)):
    """One-click: take an approved community win post and seed it as a pending testimonial for the user."""
    await require_admin(user)
    db = get_db()
    p = await db.posts.find_one({"id": post_id})
    if not p:
        raise HTTPException(404, "Post not found")
    if p.get("kind") != "win":
        raise HTTPException(400, "Only 'win' posts can be converted to testimonials")
    existing = await db.testimonials.find_one({"source_post_id": post_id})
    if existing:
        return {"status": "already_seeded", "id": existing["id"]}
    t = {
        "id": str(uuid.uuid4()),
        "user_id": p["user_id"],
        "user_name": p.get("user_name", "Keeper"),
        "user_avatar": p.get("user_avatar", ""),
        "headline": "",
        "body": p["body"],
        "status": "pending",
        "source_post_id": post_id,
        "created_at": now_iso(),
    }
    await db.testimonials.insert_one(t)
    # Notify the user so they can confirm permission
    u = await db.users.find_one({"id": p["user_id"]})
    if u:
        await email_service.send_email(
            u["email"],
            "Robin wants to feature your win",
            email_service.wrap_html(
                "Your win moved Robin",
                f"<p>Robin read what you wrote in the room and would like to ask whether it may be published as a witness, in your own words:</p>"
                f"<blockquote style='border-left:3px solid #D4AF37;padding-left:16px;color:#A39F98'>{p['body']}</blockquote>"
                "<p>If that's a yes, just reply to this email or do nothing \u2014 Robin won't publish without your nod.</p>",
            ),
            kind="testimonial_permission",
        )
    t.pop("_id", None)
    return {"testimonial": t}


# ============================================================
#  DROP COMMENTS (auto cross-post to community)
# ============================================================

@api.get("/drops/{drop_id}/comments")
async def list_drop_comments(drop_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    rows = await db.drop_comments.find({"drop_id": drop_id, "deleted": {"$ne": True}}, {"_id": 0}).sort("created_at", 1).to_list(500)
    return {"comments": rows}


@api.post("/drops/{drop_id}/comments")
async def post_drop_comment(drop_id: str, body: DropCommentIn, user: dict = Depends(get_current_user)):
    if not _is_member_or_admin(user):
        raise HTTPException(403, "Members only")
    db = get_db()
    d = await db.drops.find_one({"id": drop_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Drop not found")
    cid = str(uuid.uuid4())
    doc = {
        "id": cid, "drop_id": drop_id, "user_id": user["id"],
        "user_name": user.get("name", "Keeper"), "user_avatar": user.get("avatar_url", ""),
        "user_role": user.get("role", "member"),
        "body": body.body, "deleted": False, "created_at": now_iso(),
    }
    await db.drop_comments.insert_one(doc)
    # Cross-post to community if requested AND user is full-tier or admin (the room is for full seats)
    if body.cross_post_to_community and _is_full_member_or_admin(user):
        pid = str(uuid.uuid4())
        await db.posts.insert_one({
            "id": pid, "user_id": user["id"],
            "user_name": user.get("name", "Keeper"),
            "user_role": user.get("role", "member"),
            "user_avatar": user.get("avatar_url", ""),
            "body": f"💬 On the drop \"{d['title']}\":\n\n{body.body}",
            "kind": "drop_comment",
            "drop_id": drop_id,
            "pinned": False, "deleted": False, "created_at": now_iso(),
        })
        await db.drop_comments.update_one({"id": cid}, {"$set": {"community_post_id": pid}})
    return {"id": cid}


@api.delete("/drops/comments/{comment_id}")
async def delete_drop_comment(comment_id: str, user: dict = Depends(get_current_user)):
    db = get_db()
    c = await db.drop_comments.find_one({"id": comment_id})
    if not c:
        raise HTTPException(404, "Not found")
    if user.get("role") != "admin" and c.get("user_id") != user["id"]:
        raise HTTPException(403, "Forbidden")
    await db.drop_comments.update_one({"id": comment_id}, {"$set": {"deleted": True}})
    if c.get("community_post_id"):
        await db.posts.update_one({"id": c["community_post_id"]}, {"$set": {"deleted": True}})
    return {"status": "ok"}


# ============================================================
#  DIRECT MESSAGES (member-to-member)
# ============================================================

def _thread_key(a: str, b: str) -> str:
    return ":".join(sorted([a, b]))


@api.post("/dm/send")
async def dm_send(body: DMSendIn, user: dict = Depends(get_current_user)):
    if not _is_member_or_admin(user):
        raise HTTPException(403, "Members only")
    db = get_db()
    if body.recipient_id == user["id"]:
        raise HTTPException(400, "Cannot DM yourself")
    if len(body.body) > 4000:
        raise HTTPException(413, "Message too long (max 4000 chars)")
    # Rate limit: max 20 messages per 60 seconds per sender
    since = (datetime.now(timezone.utc) - timedelta(seconds=60)).isoformat()
    recent = await db.dm_messages.count_documents({"sender_id": user["id"], "created_at": {"$gte": since}})
    if recent >= 20:
        raise HTTPException(429, "Slow down — too many messages in the last minute.")
    recipient = await db.users.find_one({"id": body.recipient_id})
    if not recipient:
        raise HTTPException(404, "Recipient not found")
    if not _is_member_or_admin(recipient):
        raise HTTPException(400, "Recipient is not an active member")
    tk = _thread_key(user["id"], body.recipient_id)
    msg = {
        "id": str(uuid.uuid4()),
        "thread_key": tk,
        "sender_id": user["id"],
        "sender_name": user.get("name", "Keeper"),
        "sender_avatar": user.get("avatar_url", ""),
        "recipient_id": body.recipient_id,
        "body": body.body,
        "read": False,
        "created_at": now_iso(),
    }
    await db.dm_messages.insert_one(msg)
    await db.dm_threads.update_one(
        {"key": tk},
        {"$set": {"key": tk, "participants": sorted([user["id"], body.recipient_id]),
                  "last_body": body.body, "last_sender_id": user["id"], "last_at": now_iso()}},
        upsert=True,
    )
    msg.pop("_id", None)
    return {"message": msg}


@api.get("/dm/threads")
async def dm_threads(user: dict = Depends(get_current_user)):
    if not _is_member_or_admin(user):
        raise HTTPException(403, "Members only")
    db = get_db()
    threads = []
    rows = await db.dm_threads.find({"participants": user["id"]}, {"_id": 0}).sort("last_at", -1).to_list(200)
    for t in rows:
        other_id = [p for p in t["participants"] if p != user["id"]][0]
        other = await db.users.find_one({"id": other_id}, {"_id": 0, "id": 1, "name": 1, "avatar_url": 1, "tier": 1, "role": 1})
        unread = await db.dm_messages.count_documents({"thread_key": t["key"], "recipient_id": user["id"], "read": False})
        threads.append({**t, "other": other, "unread": unread})
    return {"threads": threads}


@api.get("/dm/thread/{user_id}")
async def dm_thread(user_id: str, user: dict = Depends(get_current_user)):
    if not _is_member_or_admin(user):
        raise HTTPException(403, "Members only")
    if user_id == user["id"]:
        raise HTTPException(400, "Self-thread not allowed")
    db = get_db()
    # IDOR guard: ensure requester is one of the thread participants by deriving key
    tk = _thread_key(user["id"], user_id)
    msgs = await db.dm_messages.find({"thread_key": tk}, {"_id": 0}).sort("created_at", 1).to_list(1000)
    # Mark recipient-side as read
    await db.dm_messages.update_many({"thread_key": tk, "recipient_id": user["id"], "read": False}, {"$set": {"read": True}})
    other = await db.users.find_one({"id": user_id}, {"_id": 0, "id": 1, "name": 1, "avatar_url": 1, "tier": 1, "role": 1})
    return {"messages": msgs, "other": other}


# ============================================================
#  NOTIFICATION PREFS + DAILY DIGEST
# ============================================================

DEFAULT_PREFS = {
    "admin_on_signup": True,
    "admin_on_purchase": True,
    "admin_on_cancel": True,
    "admin_on_post": False,
    "admin_on_testimonial": True,
    "admin_on_lead": False,
    "admin_on_payment_failed": True,
    "admin_on_payment_succeeded": True,
    "admin_on_subscription_paused": True,
    "admin_on_subscription_resumed": True,
    "admin_digest_frequency": "daily",
    "member_daily_digest": True,
    "member_drop_announcement": True,
    "member_dm_notify": True,
}

@api.get("/me/notif-prefs")
async def my_notif_prefs(user: dict = Depends(get_current_user)):
    return {"prefs": {**DEFAULT_PREFS, **(user.get("notif_prefs") or {})}}


@api.patch("/me/notif-prefs")
async def update_notif_prefs(body: NotifPrefsIn, user: dict = Depends(get_current_user)):
    db = get_db()
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    current = user.get("notif_prefs") or {}
    current.update(update)
    await db.users.update_one({"id": user["id"]}, {"$set": {"notif_prefs": current}})
    return {"prefs": {**DEFAULT_PREFS, **current}}


# ============================================================
#  AD COPY GENERATOR
# ============================================================

@api.post("/admin/ad-copy/drop/{drop_id}")
async def admin_ad_copy_drop(drop_id: str, payload: dict, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    d = await db.drops.find_one({"id": drop_id}, {"_id": 0})
    if not d:
        raise HTTPException(404, "Drop not found")
    days_left = await _promo_remaining_seconds() or 0
    days_left = max(0, int(days_left / 86400))
    return {"variants": ad_copy.for_drop(d, public=bool(payload.get("public", False)), days_left=days_left)}


@api.post("/admin/ad-copy/article/{article_id}")
async def admin_ad_copy_article(article_id: str, payload: dict, user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    a = await db.articles.find_one({"id": article_id}, {"_id": 0})
    if not a:
        raise HTTPException(404, "Article not found")
    return {"variants": ad_copy.for_article(a, public=bool(payload.get("public", True)))}


# ============================================================
#  WELCOME BOOK DOWNLOAD
# ============================================================

@api.get("/downloads/welcome_book")
async def download_welcome_book(user: dict = Depends(get_current_user)):
    if user.get("tier") not in ("full", "foundational") and user.get("role") != "admin":
        raise HTTPException(403, "Active membership required")
    path = welcome_book.ensure_pdf()
    return FileResponse(path, media_type="application/pdf", filename="NOWCOMMAND_The_House_That_Holds.pdf")


@api.post("/admin/regenerate-welcome-book")
async def admin_regen_welcome_book(user: dict = Depends(get_current_user)):
    await require_admin(user)
    path = welcome_book.ensure_pdf(force=True)
    return {"path": path}


# ============================================================
#  FILE UPLOAD (PDF / audio for your books)
# ============================================================
_ALLOWED_FILE_EXT = {
    "application/pdf": "pdf",
    "audio/mpeg": "mp3", "audio/mp3": "mp3",
    "audio/mp4": "m4a", "audio/x-m4a": "m4a",
    "audio/wav": "wav", "audio/x-wav": "wav",
    "audio/aac": "aac", "audio/ogg": "ogg",
}

@api.post("/upload/file")
async def upload_file(payload: dict, user: dict = Depends(get_current_user)):
    """Accept a data-URL (base64) for PDF/audio. Admin-only (book/audiobook assets)."""
    await require_admin(user)
    data = payload.get("data") or ""
    purpose = payload.get("purpose", "asset")
    if not data.startswith("data:"):
        raise HTTPException(400, "Expected data URL")
    try:
        head, b64 = data.split(",", 1)
        mime = head.split(":", 1)[1].split(";", 1)[0].strip().lower()
        ext = _ALLOWED_FILE_EXT.get(mime)
        if not ext:
            raise HTTPException(400, f"Unsupported file type: {mime}")
        raw = base64.b64decode(b64)
        if len(raw) > 60 * 1024 * 1024:
            raise HTTPException(413, "File too large (max 60MB). For large audiobooks, paste a hosted URL instead.")
        fname = f"{purpose}_{uuid.uuid4().hex[:10]}.{ext}"
        out_dir = ROOT_DIR / "static" / "uploads"
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / fname).write_bytes(raw)
        return {"url": f"/static/uploads/{fname}", "mime": mime}
    except HTTPException:
        raise
    except Exception as e:
        log.exception("file upload failed")
        raise HTTPException(400, f"Upload failed: {e}")


# ============================================================
#  DOMINION LIBRARY (book + audiobook — forthcoming → auto-unlock)
# ============================================================

DEFAULT_DOMINION = {
    "book_url": "",
    "book_status": "forthcoming",
    "book_note": "The House That Holds, the welcome book for the three Keeper roads, is in your downloads from the first day.",
    "audiobook_url": "",
    "audiobook_status": "forthcoming",
    "audiobook_note": "A narrated edition is being prepared. It will appear here when it is ready, and not before.",
}


async def _dominion_settings() -> dict:
    v = await _get_setting("dominion_assets") or {}
    return {**DEFAULT_DOMINION, **v}


@api.get("/dominion")
async def member_dominion(user: dict = Depends(get_current_user)):
    """Member-facing library state. Both book & audiobook stay 'forthcoming' until admin uploads."""
    if user.get("tier") not in ("full", "foundational") and user.get("role") != "admin":
        raise HTTPException(403, "Active membership required")
    s = await _dominion_settings()
    book_available = s["book_status"] == "available" and bool(s["book_url"])
    audio_available = s["audiobook_status"] == "available" and bool(s["audiobook_url"])
    return {
        "book": {
            "status": "available" if book_available else "forthcoming",
            "url": s["book_url"] if book_available else "",
            "note": s["book_note"],
        },
        "audiobook": {
            "status": "available" if audio_available else "forthcoming",
            "url": s["audiobook_url"] if audio_available else "",
            "note": s["audiobook_note"],
        },
    }


@api.get("/admin/dominion")
async def admin_get_dominion(user: dict = Depends(get_current_user)):
    await require_admin(user)
    return {"dominion": await _dominion_settings()}


@api.post("/admin/dominion")
async def admin_set_dominion(body: DominionIn, user: dict = Depends(get_current_user)):
    await require_admin(user)
    current = await _get_setting("dominion_assets") or {}
    update = {k: v for k, v in body.model_dump(exclude_unset=True).items() if v is not None}
    # Auto-flip status to available when a URL is set (auto-unlock behavior).
    if update.get("audiobook_url"):
        update.setdefault("audiobook_status", "available")
    if update.get("book_url"):
        update.setdefault("book_status", "available")
    current.update(update)
    await _set_setting("dominion_assets", current)
    return {"dominion": {**DEFAULT_DOMINION, **current}}


# ============================================================
#  GAMIFICATION — ACHIEVEMENT BADGES (retention)
# ============================================================

@api.get("/me/badges")
async def my_badges(user: dict = Depends(get_current_user)):
    """Compute achievement badges from the member's real activity. No new schema."""
    await require_active_membership(user)
    db = get_db()
    uid = user["id"]
    notes = await db.notes.count_documents({"user_id": uid})
    bookmarks = await db.bookmarks.count_documents({"user_id": uid})
    quizzes = await db.quiz_attempts.count_documents({"user_id": uid})
    posts = await db.posts.count_documents({"user_id": uid, "deleted": {"$ne": True}})
    wins = await db.posts.count_documents({"user_id": uid, "kind": "win", "deleted": {"$ne": True}})
    comments = await db.comments.count_documents({"user_id": uid, "deleted": {"$ne": True}})
    referrals = await db.affiliate_referrals.count_documents({"affiliate_user_id": uid})
    testimonials = await db.testimonials.count_documents({"user_id": uid})

    days_member = 0
    sub_at = user.get("subscribed_at") or user.get("created_at")
    if sub_at:
        try:
            days_member = (datetime.now(timezone.utc) - datetime.fromisoformat(sub_at.replace("Z", "+00:00"))).days
        except Exception:
            days_member = 0

    def badge(bid, label, desc, icon, earned, progress=None, goal=None):
        return {"id": bid, "label": label, "desc": desc, "icon": icon,
                "earned": bool(earned), "progress": progress, "goal": goal}

    badges = [
        badge("threshold", "Entered the Room", "You took your seat in NOWCOMMAND.", "crown", True),
        badge("first_note", "First Margin", "Saved your first private note on a teaching.", "book", notes >= 1, notes, 1),
        badge("scribe", "The Keeper of Margins", "Saved five private notes. You keep what you see.", "feather", notes >= 5, notes, 5),
        badge("first_quiz", "First Honest Test", "Completed the honest test on a teaching.", "target", quizzes >= 1, quizzes, 1),
        badge("collector", "The Returning Reader", "Kept three teachings to return to.", "bookmark", bookmarks >= 3, bookmarks, 3),
        badge("voice", "A Voice in the Room", "Made your first community post.", "message", posts >= 1, posts, 1),
        badge("conversationalist", "A Steady Presence", "Left five comments in the room.", "messages", comments >= 5, comments, 5),
        badge("win_sharer", "What Held", "Named what held this week in the room.", "trophy", wins >= 1, wins, 1),
        badge("witness", "The Witness", "Offered a plain account of what changed.", "sparkles", testimonials >= 1, testimonials, 1),
        badge("multiplier", "Brought a Keeper", "A Keeper you brought took a seat through your link.", "users", referrals >= 1, referrals, 1),
        badge("week_one", "Week One", "7 days as a member.", "calendar", days_member >= 7, days_member, 7),
        badge("month_one", "Month One", "30 days as a member.", "moon", days_member >= 30, days_member, 30),
        badge("season", "A Full Season", "Ninety days keeping the standard.", "flame", days_member >= 90, days_member, 90),
    ]
    earned = [b for b in badges if b["earned"]]
    return {"badges": badges, "earned_count": len(earned), "total": len(badges), "days_member": days_member}


# ============================================================
#  CREATOR IDENTITY COURSE — progress persistence (admin)
# ============================================================

@api.get("/admin/identity-progress")
async def admin_get_identity_progress(user: dict = Depends(get_current_user)):
    await require_admin(user)
    v = await _get_setting("identity_progress") or {}
    return {"progress": v}


@api.patch("/admin/identity-progress")
async def admin_set_identity_progress(payload: dict, user: dict = Depends(get_current_user)):
    await require_admin(user)
    await _set_setting("identity_progress", payload or {})
    return {"progress": payload or {}}


# ============================================================
#  SEO / SITEMAP / ROBOTS
# ============================================================
from fastapi.responses import PlainTextResponse, Response

@api.get("/sitemap.xml", response_class=Response)
async def sitemap():
    db = get_db()
    fe = os.environ.get("FRONTEND_BASE_URL", "").rstrip("/")
    urls = [f"{fe}/", f"{fe}/pricing", f"{fe}/about", f"{fe}/blog", f"{fe}/testimonials", f"{fe}/legal/privacy", f"{fe}/legal/terms", f"{fe}/legal/disclaimer", f"{fe}/faq"]
    async for a in db.articles.find({"published": True, "vault": False}, {"slug": 1, "_id": 0, "published_at": 1}):
        urls.append(f"{fe}/blog/{a['slug']}")
    body = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
    for u in urls:
        body += f"<url><loc>{u}</loc></url>"
    body += "</urlset>"
    return Response(content=body, media_type="application/xml")


@api.get("/robots.txt", response_class=PlainTextResponse)
async def robots():
    fe = os.environ.get("FRONTEND_BASE_URL", "").rstrip("/")
    return f"User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /dashboard\nDisallow: /stewardship\nDisallow: /vault\nSitemap: {fe}/api/sitemap.xml\n"


# ============================================================
#  HEALTH DASHBOARD (MRR, churn, engagement, alerts)
# ============================================================

@api.get("/admin/health")
async def admin_health(user: dict = Depends(get_current_user)):
    await require_admin(user)
    db = get_db()
    now = datetime.now(timezone.utc)
    last30 = (now - timedelta(days=30)).isoformat()
    last7 = (now - timedelta(days=7)).isoformat()

    active_full = await db.users.count_documents({"tier": "full"})
    active_found = await db.users.count_documents({"tier": "foundational"})
    canceled30 = await db.users.count_documents({"tier": "canceled", "canceled_at": {"$gte": last30}})
    new30 = await db.users.count_documents({"role": "member", "created_at": {"$gte": last30}})
    paid30 = await db.payment_transactions.count_documents({"type": "subscription", "payment_status": "paid", "created_at": {"$gte": last30}})
    pricing = await _get_setting("pricing_overrides") or {}
    full_cents = pricing.get("full_monthly_cents", int(os.environ.get("PRICE_FULL_MONTHLY_CENTS", 4400)))
    found_cents = pricing.get("foundational_monthly_cents", int(os.environ.get("PRICE_FOUNDATIONAL_MONTHLY_CENTS", 1100)))
    mrr_cents = active_full * full_cents + active_found * found_cents
    active_base = active_full + active_found + canceled30
    churn_pct = round((canceled30 / active_base * 100), 1) if active_base else 0.0

    inactive_14 = await db.users.count_documents({"tier": {"$in": ["full", "foundational"]}, "last_login": {"$lt": (now - timedelta(days=14)).isoformat()}})
    posts7 = await db.posts.count_documents({"deleted": {"$ne": True}, "created_at": {"$gte": last7}})
    failed_payments = await db.payment_transactions.count_documents({"payment_status": "failed"})
    pending_testimonials = await db.testimonials.count_documents({"status": "pending"})
    drops_scheduled = await db.drops.count_documents({"published": False, "scheduled_for": {"$ne": None}})
    articles_scheduled = await db.articles.count_documents({"published": False, "scheduled_for": {"$ne": None}})
    cap = (await _get_setting("doors") or {}).get("cap", 300)
    seats_left = cap - (active_full + active_found)

    alerts = []
    if churn_pct > 5: alerts.append({"level": "warn", "msg": f"Cancellations at {churn_pct}% over 30 days. Read the reasons in Admin before changing anything."})
    if inactive_14 > 0: alerts.append({"level": "info", "msg": f"{inactive_14} member(s) have not visited in 14 days. A quiet personal note is worth more than a campaign."})
    if failed_payments > 0: alerts.append({"level": "warn", "msg": f"{failed_payments} failed payment(s) on file — Stripe is auto-retrying. Review in /admin?tab=members."})
    if pending_testimonials >= 3: alerts.append({"level": "info", "msg": f"{pending_testimonials} testimonials waiting — approve in /admin?tab=testimonials."})
    if drops_scheduled == 0: alerts.append({"level": "warn", "msg": "No Saturday teaching is scheduled. Queue the next teaching."})
    if seats_left <= 30 and seats_left > 0: alerts.append({"level": "info", "msg": f"{seats_left} seats remain in the room."})
    if seats_left <= 0: alerts.append({"level": "info", "msg": "The room is full. The waitlist is open."})
    if not alerts: alerts.append({"level": "good", "msg": "The room is in order. Teach on Saturday. Keep the standard."})

    return {
        "active_full": active_full, "active_foundational": active_found,
        "canceled_30d": canceled30, "churn_pct_30d": churn_pct,
        "new_30d": new30, "paid_30d": paid30,
        "mrr_cents": mrr_cents, "arr_cents": mrr_cents * 12,
        "seats_left": seats_left, "cap": cap,
        "inactive_14d": inactive_14, "posts_7d": posts7,
        "failed_payments": failed_payments,
        "pending_testimonials": pending_testimonials,
        "drops_scheduled": drops_scheduled, "articles_scheduled": articles_scheduled,
        "alerts": alerts,
    }


# ============================================================
#  PUBLIC CONTENT: FAQ + LEGAL
# ============================================================

@api.get("/public/faq")
async def public_faq():
    return {"sections": [
        {"title": "The Room and the Three Roads", "qa": [
            {"q": "What is NOWCOMMAND?", "a": "NOWCOMMAND is a private membership room for the Keeper, the person who carries something consequential and wants a room worthy of it. The work is plain. What you carry must be received by someone else, and the way in was never designed. Here, we design it."},
            {"q": "What are the three roads?", "a": "The Collector-Patron keeps an estate, a collection, land, or a name, and must hand on stewardship, not only assets. The Kingdom Steward carries payroll, family, and a house whose order must hold in their absence. The Aesthete Worldbuilder makes work people admire, and must give the right people a path to enter it without shrinking it. One room, one membership. The road changes your first matter and the order of your teachings."},
            {"q": "Who is this not for?", "a": "It is not for a person who wants rescue, tactics, formulas, or a promise that money will arrive. It is not done for you. You will do the work. Robin teaches, shows the seeing, and keeps the standard of the room."},
            {"q": "What do I receive?", "a": "A teaching every Saturday, the founding nine teachings in your road order, the library of deeper pieces, the private room, your own notes and bookmarks, one honest test with each teaching, two books to download on the first day, and a monthly Keeping Letter. Short teachings under fifteen minutes are marked plainly."},
        ]},
        {"title": "Entering and the First Days", "qa": [
            {"q": "How do I enter after paying?", "a": "Stripe confirms your payment and returns you to NOWCOMMAND. Your seat is active, your two books are ready to download, and the first steps ask you to choose your road and read the manifesto."},
            {"q": "Where are the two books?", "a": "The Way In and The House That Holds are in your dashboard from the first day. The welcome email carries the same path back to them."},
            {"q": "I did not receive the welcome email.", "a": "Look in spam first, and add the sender to your contacts. Your seat and your books do not depend on the email. Sign in and open your dashboard."},
            {"q": "What happens every Saturday?", "a": "A new teaching is placed in the room. One situation, the misread, the distinction, one exact move, and one honest test. You may receive an email when it lands, and you can turn that off in your preferences."},
            {"q": "What is the Tuesday letter?", "a": "One plain teaching each Tuesday for free readers. It is the public path toward the room. The Saturday teaching and the library belong to members."},
        ]},
        {"title": "Price, Pause, and Leaving", "qa": [
            {"q": "What does it cost?", "a": "The price is stated plainly on the pricing page before you pay. Founder pricing runs for the first twenty-one days after the room opens, and the standard monthly price follows it. The annual seat is also stated there. There are no hidden charges from NOWCOMMAND."},
            {"q": "How does billing work?", "a": "Stripe renews your seat monthly or annually, as you chose. You can update your card from your stewardship page. If a payment fails, Stripe retries it and we write to you plainly."},
            {"q": "What is the refund policy?", "a": "Purchases are final and non-refundable, and that is stated before you pay. If your season changes, you may pause your seat or step down to the quieter tier instead of leaving at once."},
            {"q": "Can I pause?", "a": "Yes. From your stewardship page you may pause. Billing stops, your seat is held, and you may resume when the season turns."},
            {"q": "Can I cancel?", "a": "Yes, from the same page. You will be shown the pause and the quieter tier first, because some people only need a slower season. If you still choose to leave, the cancellation is completed there and your private material is removed as the terms state."},
            {"q": "What is the quieter tier?", "a": "It is a lower-priced seat offered inside the leaving flow for a member who needs a slower season. It keeps the books, the founding teachings, and your notes. The room and the newest teachings wait for your return to the full seat."},
        ]},
        {"title": "The Room, Privacy, and Your Work", "qa": [
            {"q": "Is the room private?", "a": "Yes. Members are not listed in public. What is shared in the room stays in the room. Robin moderates, and selling or private pressure on members is not permitted."},
            {"q": "Can I write to another member?", "a": "Yes, from their profile, inside the membership. Keep it plain and kind. Rate limits protect the quiet of the room."},
            {"q": "What are notes and bookmarks for?", "a": "Your private margin. Save the teaching that names your situation, write what you saw, and return when the test has had time to tell the truth. Your notes are yours."},
            {"q": "May I share a witness?", "a": "A member may offer a plain account of what changed. Robin reads every one before anything is published. No witness is promised, bought, or used as a guarantee for another person."},
        ]},
        {"title": "Bringing a Keeper", "qa": [
            {"q": "How does bringing a Keeper work?", "a": "Your stewardship page carries your personal link. When a person you brought takes a seat through it, half of each payment they make is credited to you for as long as they remain, under the published terms."},
            {"q": "When am I paid?", "a": "Credits are tracked in your account as they occur. Payouts are issued through Stripe on the schedule stated in your stewardship page. If a number looks wrong, write to Robin with the date and the amount."},
            {"q": "How should I invite someone?", "a": "Plainly, once, and only a person who truly carries something consequential. Say what the room is, say the price, and let them sit with it in quiet. Do not chase. A Keeper recognizes a worthy room without being pressed."},
        ]},
        {"title": "Privacy and Help", "qa": [
            {"q": "Is my data safe?", "a": "Your password is stored only as a secure hash. Payments are handled by Stripe, and NOWCOMMAND never sees your full card. The privacy policy states the rest in plain terms."},
            {"q": "Can I delete my account?", "a": "Yes. Cancel from your stewardship page and your private material is removed as the terms state, or write to Robin and ask for deletion."},
            {"q": "I still need help.", "a": "Write to Robin from the support page. Messages are read and answered in batches, usually within three working days. For a billing matter, include the date and the amount so it can be found quickly."},
        ]},
    ]}


@api.get("/public/legal/{doc}")
async def public_legal(doc: str):
    company = os.environ.get("COMPANY_LEGAL_NAME", "Robin Angel LLC")
    site = os.environ.get("BRAND_SITE_NAME", "NOWCOMMAND")
    domain = os.environ.get("BRAND_SITE_DOMAIN", "nowcommand.com")
    email = os.environ.get("ADMIN_EMAIL", "robinangel700@gmail.com")
    docs = {
        "privacy": {
            "title": "Privacy Policy",
            "updated": "2026-12-23",
            "body_md": f"""**{company}** operates {site} ({domain}). This Privacy Policy explains what data we collect, why, and how we protect it.

## What we collect
- **Account data**: email, name, password hash (bcrypt). We never see your plain-text password.
- **Profile**: avatar, cover image, bio, location, website — entirely optional.
- **Activity**: drops read, notes saved, bookmarks, quiz attempts, community posts, last-login timestamp. Used to personalize the dashboard, drive the win-back system, and produce the daily digest.
- **Payment data**: handled exclusively by Stripe. We store your Stripe customer/subscription IDs and the last four digits of the card via Stripe — we never store full card numbers.
- **Leads**: if you opt into the blog, we store your email + source page.

## How we use it
- Deliver the service (drops, community, billing, downloads).
- Send transactional and marketing emails via Resend. You can opt out from /profile preferences.
- Improve content and operations. We do not sell your data, ever.

## Cookies & local storage
We store a JWT auth token in your browser's localStorage to keep you signed in. No third-party tracking cookies.

## Your rights
- Export: email {email} to request a copy of your data.
- Delete: cancel your membership from /stewardship — your custom data is removed automatically. Or email {email}.

## Third-party processors
Stripe (payments), Resend (email delivery), MongoDB Atlas (database). Each is bound by their own privacy policies.

## Contact
{company} · {email}
"""
        },
        "terms": {
            "title": "Terms of Service",
            "updated": "2026-12-23",
            "body_md": f"""These Terms govern your use of {site} ({domain}), operated by {company}.

## 1. Acceptance
By creating an account or purchasing a subscription, you agree to these Terms in full.

## 2. Eligibility
You must be at least 18 years old and capable of forming a binding contract.

## 3. Membership tiers & pricing
{site} offers a Keeper membership at $44/month or $500/year (founder pricing during the first 21 days after the room opens; $77/month thereafter). A quieter tier at $11/month is available as a step-down option inside the leaving flow. All prices are in USD.

## 4. Auto-renewal
Subscriptions auto-renew until canceled. You may cancel, pause, or downgrade at any time from /stewardship. Cancellation takes effect at the end of your current billing period unless otherwise stated.

## 5. No refunds
**All purchases are final and non-refundable.** By purchasing you acknowledge that you have read the membership description, the price, and this no-refund policy, and have made an informed decision. If circumstances change, you may pause or downgrade — but no refunds will be issued. This includes annual subscriptions.

## 6. Content & spiritual context
{site} is a faith-rooted, Christian membership room for people who keep consequential things. Content references Scripture and the keeping of a house, a collection, a company, and a body of work. It is not a substitute for financial, medical, legal, tax, or mental-health advice, and it does not replace your own advisors. You assume full responsibility for any decisions you make based on the content.

## 7. No financial guarantees
{site} does not promise income, outcomes, or results of any kind. A member witness, if published, is one person's account and not a promise to another person.

## 8. Conduct
You agree not to harass, dox, spam, or sell to other members. Robin reserves the right to remove any member at any time without refund for violation of community rules. No screen-recording, no sharing of paid content outside the membership.

## 9. Intellectual property
All content (teachings, essays, library pieces, manifesto, books, audio, and video) is the property of {company} and licensed to you for personal, non-commercial use during your active membership. On cancellation, your license terminates.

## 10. Affiliate program
The 50% share for a member you brought is credited under the published schedule for as long as that member remains. Self-referrals, refund-fraud, and abusive patterns void the affiliate account.

## 11. Limitation of liability
To the maximum extent permitted by law, {company}'s total liability is capped at the amount you paid in the 12 months preceding the claim.

## 12. Governing law
These Terms are governed by the laws of the State in which {company} is registered. Any disputes shall be resolved in that jurisdiction.

## 13. Changes
We may update these Terms. Continued use after an update constitutes acceptance.

## Contact
{company} · {email}
"""
        },
        "disclaimer": {
            "title": "Disclaimer",
            "updated": "2026-12-23",
            "body_md": f"""{site} provides faith-rooted educational content from a Christian perspective, for people who keep consequential things. We are not financial advisors, attorneys, accountants, doctors, or licensed therapists.

Nothing on this site constitutes financial, legal, tax, medical, or psychological advice. All decisions you make based on content from {site} are your own responsibility. {company} expressly disclaims any and all liability for outcomes resulting from action or inaction based on our content.

No witness, example, or teaching on this site is a guarantee. What another person received does not promise what you will receive.
"""
        },
        "cookies": {
            "title": "Cookie & Local Storage Policy",
            "updated": "2026-12-23",
            "body_md": f"""{site} uses minimal browser storage:

- **Auth token**: stored in localStorage to keep you signed in. Cleared when you log out.
- **Affiliate referral code**: stored in localStorage if you arrive via someone's affiliate link.

We do not use third-party advertising or tracking cookies. Stripe sets its own session cookies on its checkout pages — see Stripe's cookie policy for details.
"""
        },
    }
    d = docs.get(doc)
    if not d:
        raise HTTPException(404, "Legal doc not found")
    return d

# ---------- mount and CORS ----------
app.include_router(api)

_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
# If wildcard is set but FRONTEND_BASE_URL is provided, prefer explicit frontend origin
frontend_origin = os.environ.get("FRONTEND_BASE_URL")
if "*" in _origins and frontend_origin:
    _origins = [frontend_origin.rstrip("/")]

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
