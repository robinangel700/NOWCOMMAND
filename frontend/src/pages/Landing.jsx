import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowUpRight, Coffee, Compass, Crown, Hourglass, Sparkles, Zap, ArrowRight, Mail } from "lucide-react";
import { api, fmt } from "../lib/api";
import Countdown from "../components/Countdown";
import { useAuth } from "../lib/auth";

const CLOCK = "";

export default function Landing() {
  const [state, setState] = useState(null);
  const [blog, setBlog] = useState({ articles: [], vault_peek: [] });
  const [optinEmail, setOptinEmail] = useState("");
  const [params] = useSearchParams();
  const { user } = useAuth();
  const nav = useNavigate();

  // Capture affiliate referral code from URL and persist it
  useEffect(() => {
    const ref = params.get("ref");
    if (ref) {
      sessionStorage.setItem("affiliate_ref", ref.trim().toUpperCase());
    }
  }, [params]);

  useEffect(() => {
    api.get("/public/state").then((r) => setState(r.data));
    api.get("/public/articles").then((r) => setBlog(r.data));
  }, [params]);

  const submitOptin = async (e) => {
    e.preventDefault();
    if (!optinEmail) return;
    try { await api.post("/public/lead", { email: optinEmail, source: "landing_optin" });
      setOptinEmail("");
      const { toast } = await import("sonner");
      toast.success("You're on the list. Watch your inbox.");
    } catch (e) { console.error("Opt-in failed", e); const { toast } = await import("sonner"); toast.error("Could not join list"); }
  };

  const headlinePrice = state ? fmt.money(state.current_full_monthly_cents) : "$44";

  return (
    <div className="relative">
      {/* HERO */}
      <section className="relative min-h-[92vh] flex items-center overflow-hidden">
<div className="absolute inset-0"><div className="absolute inset-0 bg-gradient-to-b from-void via-surface to-void" /></div>
        <div className="relative max-w-7xl mx-auto px-6 lg:px-10 py-32 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-8 animate-fade-up">
            <div className="overline mb-6" data-testid="hero-overline">⚜ NOWCOMMAND · BY ROBIN ANGEL</div>
            <h1 className="font-display text-5xl md:text-7xl lg:text-8xl leading-[0.95] tracking-tight text-cream">
              Cast out <span className="bg-gold-grad">Mammon</span>.<br/>
              Rule over the <span className="italic">Increase</span>.<br/>
              Operate in <span className="bg-gold-grad">Kairos</span>.
            </h1>
            <p className="mt-8 text-lg md:text-xl text-textMuted max-w-2xl leading-relaxed">
              NOWCOMMAND is the private membership where Robin Angel teaches you to cast out Mammon, evict Chronos, and operate in Kairos — in the actual money and time decisions in front of you: capital that must not master you, payroll that must be met without fear, work that must not be rushed or underpriced. <span className="text-cream">You are not subscribing. You are crossing a threshold.</span>
            </p>
            <div className="mt-10 flex flex-wrap items-center gap-4">
              <button
                data-testid="hero-cta-claim"
                onClick={() => nav("/pricing")}
                className="btn-gold"
              >
                Claim a seat &mdash; {headlinePrice}/mo <ArrowUpRight className="w-4 h-4" />
              </button>
              <Link to="/about" data-testid="hero-cta-manifesto" className="btn-ghost">Read the Manifesto</Link>
            </div>
            {state?.launched && state?.promo_remaining_seconds > 0 && (
              <div className="mt-10 inline-flex flex-col gap-3 p-5 border border-borderGold bg-surface/70">
                <div className="overline">// FOUNDER PRICING WINDOW CLOSES</div>
                <Countdown seconds={state.promo_remaining_seconds} />
                <div className="text-xs font-mono text-textMuted">After this window: {fmt.money(state.after_promo_monthly_cents)}/month.</div>
              </div>
            )}
            <div className="mt-10 flex items-center gap-6 text-xs font-mono uppercase tracking-[0.25em] text-textDim">
              <span data-testid="seats-counter">{state?.active_members ?? 0} / {state?.cap ?? 300} seats taken</span>
              <span>&middot;</span>
              <span>Saturday drops</span>
              <span>&middot;</span>
              <span>Auto-renew</span>
            </div>
          </div>
          <div className="lg:col-span-4 hidden lg:block animate-fade-up">
            <div className="relative panel p-8">
              <div className="overline mb-4">// THE QUESTION UNDER THE MONEY</div>
              <span className="block text-4xl text-[#C0C8C2] mb-4">⚜</span>
              <p className="font-display text-2xl text-cream leading-snug">
                "Your money is finally safe, and your direction is not. Or the house stands only while you never rest. Or the work is admired and still underpriced. Mammon speaks in each room. So does Kairos."
              </p>
              <div className="gold-line my-6" />
              <p className="text-sm text-textMuted leading-relaxed">
                One Saturday drop at a time, Robin names which master is speaking — Mammon, Chronos, or Kairos — and the exact move that answers it.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* BLOG HERO */}
      <section className="py-24 md:py-32 border-t border-borderGold">
        <div className="max-w-7xl mx-auto px-6 lg:px-10">
          <div className="flex items-end justify-between flex-wrap gap-6 mb-12">
            <div>
              <div className="overline mb-3">// THE NOWCOMMAND BLOG</div>
              <h2 className="font-display text-4xl md:text-6xl text-cream leading-[1.0]">Read freely. <br/>Then cross the threshold.</h2>
              <p className="text-textMuted text-lg mt-5 max-w-2xl">Essays on Mammon, Chronos, and Kairos, written for people who carry capital, payroll, or a body of work that must be priced and timed rightly.</p>
            </div>
            <Link to="/blog" data-testid="landing-blog-link" className="btn-ghost">See all <ArrowRight className="w-4 h-4"/></Link>
          </div>
          {blog.articles.length > 0 ? (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-px bg-borderGold">
              {blog.articles.slice(0, 6).map((a) => (
                <Link key={a.id} to={`/blog/${a.slug}`} data-testid={`landing-article-${a.slug}`} className="bg-void p-7 group hover:bg-surface transition-colors">
                  {a.cover_image_url && (
                    <div className="h-44 -mx-7 -mt-7 mb-5 overflow-hidden">
                      <img src={a.cover_image_url} alt="" loading="lazy" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700"/>
                    </div>
                  )}
                  <div className="overline mb-3">{a.tags?.[0] || "ESSAY"} &middot; {fmt.date(a.published_at)}</div>
                  <h3 className="font-display text-2xl text-cream group-hover:text-gold transition-colors leading-tight">{a.title}</h3>
                  <p className="text-textMuted text-sm mt-3 line-clamp-3">{a.excerpt}</p>
                </Link>
              ))}
            </div>
          ) : (
            <div className="panel p-10 text-center">
              <span className="block text-4xl text-[#C0C8C2] mb-3">⚜</span>
              <p className="text-textMuted">Subscribe below and the Tuesday Transmission will reach you first.</p>
            </div>
          )}

          <form onSubmit={submitOptin} className="mt-12 panel p-6 md:p-8 max-w-2xl mx-auto" data-testid="landing-optin">
            <div className="overline mb-2 flex items-center gap-2"><Mail className="w-3 h-3"/>// TUESDAY TRANSMISSION</div>
            <h3 className="font-display text-2xl md:text-3xl text-cream mb-3">One short, sharp piece every Tuesday.</h3>
            <p className="text-textMuted mb-4 text-sm">Mammon. Chronos. Kairos. Free. Unsubscribe in one click.</p>
            <div className="flex flex-wrap gap-3">
              <input data-testid="landing-optin-email" type="email" required value={optinEmail} onChange={(e) => setOptinEmail(e.target.value)} placeholder="you@dominion.com" className="flex-1 min-w-[220px]"/>
              <button data-testid="landing-optin-submit" type="submit" className="btn-gold">Subscribe</button>
            </div>
          </form>
        </div>
      </section>

      {/* THREE ROOMS, UNNAMED */}
      <section className="relative py-24 md:py-32 border-t border-borderGold bg-surface/60">
        <div className="max-w-7xl mx-auto px-6 lg:px-10">
          <div className="overline mb-4">⚜ WHERE MAMMON AND CHRONOS SPEAK</div>
          <h2 className="font-display text-4xl md:text-6xl text-cream leading-[1.05] max-w-4xl">
            The money is not the master. <span className="bg-gold-grad">The clock is not the master either.</span>
          </h2>
          <div className="grid md:grid-cols-3 gap-px bg-borderGold mt-16">
            {[
              { h: "Capital that must not master you.", p: "You sold the company, or you keep family capital, art, land, and first editions. The money is safe and the direction is not. Mammon asks for one more acquisition. Kairos asks what has been entrusted to you, when to give, when to wait, and how heirs receive wealth and time rightly." },
              { h: "Payroll, provision, and rest.", p: "You carry people, a house, and a name. The order lives in your head, cash flow sets the mood, and the house stands only while you never stop. Chronos calls that faithfulness. Kairos teaches margin, release, and a standard that holds while you rest." },
              { h: "Work that must not be underpriced.", p: "Your taste is the product, and still the feast-or-famine clock sets your price. Mammon says take the wrong commission now. Kairos says the work meets its patron in its season, priced plainly, never rushed and never flattened." },
              { h: "Cast out Mammon.", p: "Evict the spirit of money from the decision, whether the decision is an inheritance, a hire, or a price named out loud." },
              { h: "Evict Chronos.", p: "Break agreement with delay, panic, and the calendar as master. Deadlines remain. They stop ruling." },
              { h: "Operate in Kairos.", p: "Move on divine signal. Give, hire, launch, rest, and receive inside the window God actually opened." },
            ].map((c, i) => (
              <div key={c.h} className="bg-void p-8 md:p-10">
                <div className="overline mb-4">⚜ 0{i + 1}</div>
                <h3 className="font-display text-3xl text-cream mb-3 leading-tight">{c.h}</h3>
                <p className="text-textMuted leading-relaxed">{c.p}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CONCEPT TRIPTYCH */}
      <section className="py-24 md:py-32 border-t border-borderGold">
        <div className="max-w-7xl mx-auto px-6 lg:px-10 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6">
            <div className="overline mb-4">// THE FOUR ACTIVATIONS</div>
            <h2 className="font-display text-4xl md:text-6xl text-cream leading-[1.05]">Money, taught to obey. Time, restored to Kairos.</h2>
            <p className="mt-6 text-textMuted text-lg leading-relaxed max-w-xl">
              Inside, four operations run in parallel. Each one dismantles a stronghold. Each one re-trains the field you walk through.
            </p>
          </div>
          <div className="lg:col-span-6">
            <div className="panel p-10 text-center"><div className="font-display text-7xl text-gold">Kairos</div><p className="text-textMuted mt-4">Not the calendar. The appointed time.</p><div className="text-4xl text-[#C0C8C2] mt-6">⚜</div></div>
          </div>
        </div>
        <div className="max-w-7xl mx-auto px-6 lg:px-10 mt-16 grid md:grid-cols-2 lg:grid-cols-4 gap-px bg-borderGold">
          {[
            { icon: Crown, h: "Cast out Mammon", p: "Evict the spirit of money. Restore your throne posture." },
            { icon: Hourglass, h: "Evict Chronos", p: "Break agreement with delay. Reclaim your timeline." },
            { icon: Sparkles, h: "Operate in Kairos", p: "Move on divine signal. Strike inside the window." },
            { icon: Zap, h: "Get activated", p: "Codes from Robin Angel. Begin your own rule over the increase." },
          ].map((c) => (
            <div key={c.h} className="bg-void p-8">
              <c.icon className="w-7 h-7 text-gold mb-5" />
              <h3 className="font-display text-2xl text-cream mb-2">{c.h}</h3>
              <p className="text-textMuted text-sm leading-relaxed">{c.p}</p>
            </div>
          ))}
        </div>
      </section>

      {/* WHAT YOU GET */}
      <section className="py-24 md:py-32 border-t border-borderGold bg-surface/30">
        <div className="max-w-7xl mx-auto px-6 lg:px-10">
          <div className="overline mb-4">// WHAT LANDS IN YOUR DASHBOARD</div>
          <h2 className="font-display text-4xl md:text-6xl text-cream max-w-3xl leading-[1.05]">The vault. The drops. The community. The codes.</h2>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6 mt-16">
            {[
              ["Saturday Drops", "A new transmission every Saturday, scheduled and pre-loaded. You see what's coming before it lands."],
              ["The Activation Codes PDF", "Instant download the moment you cross the threshold. Read once tonight. Read again tomorrow."],
              ["Personalized Dashboard", "Saved progress, private metrics, custom learning paths, your own atmosphere."],
              ["Quizzes & Notes", "Notes per drop, bookmarks, quiz attempts — a real archive of your dominion work."],
              ["The Room", "Posts, comments, the Weekly Biggest Win thread, the One Page Manifesto pinned at the top."],
              ["Quick-Win Assets", "A monthly asset under 15 minutes. One exact move, small enough to finish and real enough to matter."],
              ["Monthly Executive Summary", "Three bullets of what matters. Three of what to ignore. One resource to use."],
              ["A-la-carte Drops", "Single high-value assets, priced individually. Members and non-members alike can purchase."],
              ["Plain Billing", "Pause instead of cancel. Downgrade to foundational. Card auto-update. Smart retry on failure."],
            ].map(([h, p], i) => (
              <div key={h} className="panel p-7">
                <div className="overline mb-3">// 0{i + 1}</div>
                <h3 className="font-display text-2xl text-cream mb-2">{h}</h3>
                <p className="text-textMuted text-sm leading-relaxed">{p}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FINAL CTA */}
      <section className="py-32 border-t border-borderGold relative">
        <div className="max-w-5xl mx-auto px-6 lg:px-10 text-center">
          <div className="overline mb-6">// 300 SEATS &middot; THEN DOORS CLOSE</div>
          <h2 className="font-display text-5xl md:text-7xl text-cream leading-[1.0]">
            Cast out Mammon. <span className="bg-gold-grad">Operate in Kairos.</span>
          </h2>
          <p className="mt-8 text-lg text-textMuted max-w-2xl mx-auto">
            Saturday drops, the vault, the room, and the codes — for the money and time decisions you actually carry. The price is plain, the seats are capped at 300, and you may pause or leave cleanly.
          </p>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <button data-testid="footer-cta" onClick={() => nav("/pricing")} className="btn-gold">Cross the threshold</button>
            <Link data-testid="footer-cta-waitlist" to="/pricing" className="btn-ghost">See all options</Link>
          </div>
        </div>
      </section>
    </div>
  );
}
