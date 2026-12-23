import { useCallback, useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Check, Hourglass, Lock } from "lucide-react";
import { toast } from "sonner";
import { api, fmt } from "../lib/api";
import { useAuth } from "../lib/auth";
import Countdown from "../components/Countdown";

export default function Pricing() {
  const [state, setState] = useState(null);
  const [busy, setBusy] = useState(null);
  const [waitEmail, setWaitEmail] = useState("");
  const [autoStarted, setAutoStarted] = useState(false);
  const { user } = useAuth();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const autoPlan = params.get("auto");

  // Capture affiliate referral code from URL
  useEffect(() => {
    const ref = params.get("ref");
    if (ref) {
      sessionStorage.setItem("affiliate_ref", ref.trim().toUpperCase());
    }
  }, [params]);

  useEffect(() => {
    api.get("/public/state").then((r) => setState(r.data));
  }, []);

  const startCheckout = useCallback(async (plan) => {
    if (!user) { nav(`/signup?plan=${plan}`); return; }
    if (!state?.doors_open) { toast.error("The room is full. Join the waitlist."); return; }
    if (!state?.stripe_real) { toast.error("Stripe is not configured correctly. Checkout is unavailable."); return; }
    setBusy(plan);
    try {
      const payload = { plan, origin_url: window.location.origin };
      const ref = sessionStorage.getItem("affiliate_ref");
      if (ref) payload.ref = ref;
      const { data } = await api.post("/checkout/subscription", payload);
      window.location.href = data.url;
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Could not start checkout");
      setBusy(null);
    }
  }, [nav, state, user, setBusy]);

  useEffect(() => {
    if (!autoPlan || autoStarted || !state) return;
    if (!user) {
      nav(`/signup?plan=${autoPlan}`);
      return;
    }
    if (!state.doors_open) {
      toast.error("The room is full. Join the waitlist.");
      return;
    }
    setAutoStarted(true);
    startCheckout(autoPlan);
  }, [autoPlan, autoStarted, user, state, nav, startCheckout]);

  const joinWaitlist = async (e) => {
    e.preventDefault();
    try {
      await api.post("/public/waitlist", { email: waitEmail });
      toast.success("Your name is on the list. You will be written to plainly when a seat opens.");
      setWaitEmail("");
    } catch (error) {
      toast.error("Could not join waitlist");
    }
  };

  if (!state) return <div className="min-h-screen flex items-center justify-center"><Hourglass className="w-6 h-6 text-gold animate-glow" /></div>;

  const fullMonthly = state.current_full_monthly_cents;
  const promo = state.launched && state.promo_remaining_seconds > 0;

  const plans = [
    {
      key: "full_monthly",
      name: "Keeper Monthly",
      price: fmt.money(fullMonthly),
      cadence: "/mo",
      tag: promo ? "FOUNDER PRICE" : "STANDARD",
      desc: "The full room. Every Saturday teaching, the library, the private room, and your two books from the first day.",
      features: ["A teaching every Saturday, in your road order", "The founding nine teachings, ready on day one", "The library and the private room", "Your private margin: notes, bookmarks, honest tests", "The Way In and The House That Holds, yours to keep", "The monthly Keeping Letter"],
      highlight: true,
    },
    {
      key: "full_annual",
      name: "Keeper Annual",
      price: fmt.money(state.annual_cents),
      cadence: "/yr",
      tag: "BEST VALUE",
      desc: "Twelve months in the room, at one plain price. It renews yearly until you cancel.",
      features: ["Everything in Keeper Monthly", "One payment for the full year", "Your road, your margin, and your seat kept through every season", "Pause or cancel from your stewardship page"],
    },
  ];
  // Foundational ($11) is intentionally NOT shown on the public sales page.
  // It only appears inside the cancel flow as a softer landing.

  return (
    <div className="min-h-screen py-24 px-6 lg:px-10">
      <div className="max-w-7xl mx-auto">
        <div className="overline mb-4">THE PRICE, STATED PLAINLY &middot; 300 SEATS &middot; {state.active_members} TAKEN</div>
        <h1 className="font-display text-5xl md:text-7xl text-cream leading-none">Enter the room.</h1>
        <p className="mt-6 text-textMuted text-lg max-w-2xl leading-relaxed">
          NOWCOMMAND is a private room for the Keeper who carries something consequential.
          One membership, three roads, a teaching every Saturday, and a standard that holds when you are not in the room.
          The price and the terms are below, in plain words, before you pay.
        </p>

        {promo && (
          <div className="mt-10 inline-flex flex-col gap-3 p-5 border border-borderGold bg-surface">
            <div className="overline">FOUNDER PRICING, FOR THE FIRST TWENTY-ONE DAYS</div>
            <Countdown seconds={state.promo_remaining_seconds} />
            <div className="text-xs font-mono text-textMuted">After this window the monthly price is {fmt.money(state.after_promo_monthly_cents)}. The room and the terms do not change.</div>
          </div>
        )}

        {!state.doors_open && (
          <div className="mt-10 p-6 border border-ruby/60 bg-ruby/10">
            <div className="overline text-cream mb-2">THE ROOM IS FULL</div>
            <p className="text-cream/80 mb-4">All three hundred seats are taken, so the room can stay private and exact. Leave your name and you will be written to plainly when a seat opens.</p>
            <form onSubmit={joinWaitlist} className="flex flex-col md:flex-row gap-3 max-w-md">
              <input data-testid="waitlist-email" type="email" required placeholder="your@email.com" value={waitEmail} onChange={(e) => setWaitEmail(e.target.value)} />
              <button data-testid="waitlist-submit" type="submit" className="btn-gold">Join the waitlist</button>
            </form>
          </div>
        )}

        {autoPlan && (
          <div className="mt-10 rounded border border-gold/20 bg-gold/5 p-5 text-sm text-cream">
            {user
              ? "You are signed in. Stripe checkout is the last step, and your seat opens when payment is confirmed."
              : "Create your account first. You will then be taken to Stripe to complete payment before your seat opens."}
          </div>
        )}

        {!state.stripe_real && (
          <div className="mt-10 p-6 border border-ruby/60 bg-ruby/10">
            <div className="overline text-cream mb-2">CHECKOUT IS NOT OPEN YET</div>
            <p className="text-cream/80">Payment is not connected yet, so no seat can be taken and no card will be charged. Join the Tuesday letter and you will be told plainly when the room opens.</p>
          </div>
        )}
        <div className="grid md:grid-cols-2 gap-px bg-borderGold mt-16">
          {plans.map((p) => (
            <div key={p.key} className={`bg-void p-8 md:p-10 ${p.highlight ? "ring-1 ring-gold" : ""}`}>
              <div className="flex items-center justify-between">
                <div className="overline">// {p.tag}</div>
                {p.highlight && <Hourglass className="w-4 h-4 text-gold animate-glow" />}
              </div>
              <h3 className="font-display text-3xl text-cream mt-4">{p.name}</h3>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="font-display text-6xl bg-gold-grad">{p.price}</span>
                <span className="text-textMuted text-sm">{p.cadence}</span>
              </div>
              <p className="text-textMuted text-sm mt-3 leading-relaxed">{p.desc}</p>
              <ul className="mt-6 space-y-3">
                {p.features.map((f) => (
                  <li key={f} className="flex gap-3 text-sm text-cream/90">
                    <Check className="w-4 h-4 text-gold mt-0.5 shrink-0" /> <span>{f}</span>
                  </li>
                ))}
              </ul>
              <button
                data-testid={`buy-${p.key}`}
                disabled={busy === p.key || !state.doors_open || !state.stripe_real}
                onClick={() => startCheckout(p.key)}
                className={`mt-8 w-full ${p.highlight ? "btn-gold" : "btn-ghost"} justify-center disabled:opacity-50`}
              >
                {busy === p.key ? "Opening Stripe..." : !state.doors_open ? <><Lock className="w-4 h-4" /> The room is full</> : "Take this seat"}
              </button>
            </div>
          ))}
        </div>

        <div className="mt-16 grid md:grid-cols-3 gap-6 text-sm leading-relaxed">
          <div className="panel p-6">
            <div className="overline mb-3">WHO THIS IS FOR</div>
            <p className="text-textMuted">The Collector-Patron, the Kingdom Steward, and the Aesthete Worldbuilder. You already have capacity, you answer to beauty, and you will do the work.</p>
          </div>
          <div className="panel p-6">
            <div className="overline mb-3">WHO THIS IS NOT FOR</div>
            <p className="text-textMuted">A person who wants rescue, tactics, formulas, or a promised outcome. Nothing here is done for you, and no income or result is promised.</p>
          </div>
          <div className="panel p-6">
            <div className="overline mb-3">THE TERMS, PLAINLY</div>
            <p className="text-textMuted">Your seat renews until you cancel. Purchases are final and non-refundable. You may pause, step down to a quieter tier, or leave cleanly from your stewardship page. The room is private and members are not listed in public.</p>
          </div>
        </div>
      </div>
    </div>
  );
}
