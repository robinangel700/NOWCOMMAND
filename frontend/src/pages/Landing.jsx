import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowUpRight, ArrowRight, Mail, Crown, Landmark, Sparkles } from "lucide-react";
import { api, fmt } from "../lib/api";
import Countdown from "../components/Countdown";
import { useAuth } from "../lib/auth";

const HERO_IMG = "https://images.unsplash.com/photo-1518173946687-a4c8892bbd9f?crop=entropy&cs=srgb&fm=jpg&q=85&w=2000";
const CLOCK = "https://images.unsplash.com/photo-1518281361980-b26bfd556770?crop=entropy&cs=srgb&fm=jpg&q=85&w=2000";

const ROADS = [
  {
    key: "collector",
    icon: Landmark,
    name: "The Collector-Patron",
    first: "First matter: possession",
    who: "You keep an estate, a collection, land, first editions, a name. You already have capacity, and you answer to beauty.",
    broken: "The estate is safe, and it has no way to receive people. Heirs meet access and status, not responsibility. Advisors see assets, not assignment.",
    path: "Guest, then patron, then steward, then heir. Stewardship handed on with the assets, and a room worthy of what you keep.",
  },
  {
    key: "steward",
    icon: Crown,
    name: "The Kingdom Steward",
    first: "First matter: entrustment",
    who: "You carry payroll, family, clients, and a house. Or you curate the home, the books, the education, and the taste that form it.",
    broken: "The order is real, and it lives in your head. Your people learn the rules by breaking them. The house teaches dependence on you.",
    path: "Guest, then learner, then trusted, then steward. A way of the house that is written, shown, and practiced, so the standard holds when you are not in the room.",
  },
  {
    key: "worldbuilder",
    icon: Sparkles,
    name: "The Aesthete Worldbuilder",
    first: "First matter: fascination",
    who: "Your taste is the product. You make rooms, objects, gatherings, and worlds that people remember.",
    broken: "People admire the work and cannot find the way in. The standard is real, and it lives as a password. The right people go quiet rather than guess.",
    path: "Admire, approach, enter, receive. Price, process, and right person stated plainly, so the work does not have to shrink to be entered.",
  },
];

export default function Landing() {
  const [state, setState] = useState(null);
  const [blog, setBlog] = useState({ articles: [], vault_peek: [] });
  const [optinEmail, setOptinEmail] = useState("");
  const [params] = useSearchParams();
  const { user } = useAuth();
  const nav = useNavigate();

  useEffect(() => {
    const ref = params.get("ref");
    if (ref) sessionStorage.setItem("affiliate_ref", ref.trim().toUpperCase());
  }, [params]);

  useEffect(() => {
    api.get("/public/state").then((r) => setState(r.data)).catch(() => {});
    api.get("/public/articles").then((r) => setBlog(r.data)).catch(() => {});
  }, [params]);

  const chooseRoad = (key) => {
    sessionStorage.setItem("keeper_road", key);
    nav("/pricing");
  };

  const submitOptin = async (e) => {
    e.preventDefault();
    if (!optinEmail) return;
    try {
      await api.post("/public/lead", { email: optinEmail, source: "landing_optin" });
      setOptinEmail("");
      const { toast } = await import("sonner");
      toast.success("You are on the Tuesday list. The next letter will find you.");
    } catch (err) {
      console.error("Opt-in failed", err);
      const { toast } = await import("sonner");
      toast.error("Could not join the list");
    }
  };

  const headlinePrice = state ? fmt.money(state.current_full_monthly_cents) : "$44";

  return (
    <div className="relative">
      {/* HERO */}
      <section className="relative min-h-[92vh] flex items-center overflow-hidden">
        <div className="absolute inset-0">
          <img src={HERO_IMG} alt="" className="w-full h-full object-cover opacity-20 sepia-[0.35]" />
          <div className="absolute inset-0 bg-gradient-to-b from-void/70 via-void/85 to-void" />
        </div>
        <div className="relative max-w-7xl mx-auto px-6 lg:px-10 py-32 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-8 animate-fade-up">
            <div className="overline mb-6" data-testid="hero-overline">NOWCOMMAND · A PRIVATE ROOM FOR KEEPERS</div>
            <h1 className="font-display font-black text-6xl md:text-8xl lg:text-9xl leading-[0.92] tracking-tight text-cream">
              What you carry<br />
              must be <span className="bg-gold-grad">received</span>.
            </h1>
            <p className="mt-8 text-lg md:text-xl text-textMuted max-w-2xl leading-relaxed">
              You carry something consequential, and you want a room worthy of it. The trouble is exact.
              What you carry must pass to someone else, and the way in was never designed.
              <span className="text-cream"> Here, we design it.</span>
            </p>
            <div className="mt-10 flex flex-wrap items-center gap-4">
              <button data-testid="hero-cta-claim" onClick={() => nav("/pricing")} className="btn-gold">
                Enter NOWCOMMAND — {headlinePrice}/mo <ArrowUpRight className="w-4 h-4" />
              </button>
              <Link to="/about" data-testid="hero-cta-manifesto" className="btn-ghost">Read the manifesto</Link>
            </div>
            {state?.launched && state?.promo_remaining_seconds > 0 && (
              <div className="mt-10 inline-flex flex-col gap-3 p-5 border border-borderGold bg-surface/70">
                <div className="overline">FOUNDER PRICING, STATED PLAINLY</div>
                <Countdown seconds={state.promo_remaining_seconds} />
                <div className="text-xs font-mono text-textMuted">
                  Founder price {headlinePrice}/month. After this window, {fmt.money(state.after_promo_monthly_cents)}/month. The terms do not change.
                </div>
              </div>
            )}
            <div className="mt-10 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-mono uppercase tracking-[0.25em] text-textDim">
              <span data-testid="seats-counter">{state?.active_members ?? 0} / {state?.cap ?? 300} seats taken</span>
              <span>·</span>
              <span>A teaching every Saturday</span>
              <span>·</span>
              <span>Private. No public list.</span>
            </div>
          </div>
          <div className="lg:col-span-4 hidden lg:block animate-fade-up">
            <div className="relative panel p-8">
              <div className="overline mb-4">THE KEEPER</div>
              <div aria-hidden="true" className="text-3xl text-[#7E8B91] mb-4">⚜</div>
              <p className="font-display text-2xl text-cream leading-snug">
                A Keeper is not the person who has the most. A Keeper is the person who can be trusted with what they have.
              </p>
              <div className="gold-line my-6" />
              <p className="text-sm text-textMuted leading-relaxed">
                You already have capacity. Money, taste, or payroll. You are not here for rescue.
                You are here for order, beauty, privacy, and a standard that holds.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* THREE ROADS */}
      <section className="py-24 md:py-32 border-t border-borderGold">
        <div className="max-w-7xl mx-auto px-6 lg:px-10">
          <div className="overline mb-4">ONE ROOM · THREE ROADS</div>
          <h2 className="font-display text-4xl md:text-6xl text-cream leading-[1.05] max-w-4xl">
            Choose the road you are truly on.
          </h2>
          <p className="text-textMuted text-lg mt-5 max-w-2xl">
            One identity, one membership, one price. The road changes your first matter and the order of your teachings.
            It never changes the truth of the offer.
          </p>
          <div className="grid md:grid-cols-3 gap-px bg-borderGold mt-16">
            {ROADS.map((r) => (
              <div key={r.key} className="bg-void p-8 md:p-10 flex flex-col">
                <r.icon className="w-7 h-7 text-gold mb-5" />
                <div className="overline mb-3">{r.first}</div>
                <h3 className="font-display font-extrabold text-4xl text-cream leading-tight">{r.name}</h3>
                <p className="text-textMuted mt-4 leading-relaxed">{r.who}</p>
                <p className="text-textMuted mt-4 leading-relaxed">{r.broken}</p>
                <div className="gold-line my-6" />
                <p className="text-cream/90 leading-relaxed flex-1">{r.path}</p>
                <button
                  data-testid={`road-${r.key}`}
                  onClick={() => chooseRoad(r.key)}
                  className="btn-ghost mt-8 self-start text-xs"
                >
                  This is my road <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* THE EXACT PROBLEM */}
      <section className="relative py-24 md:py-32 border-t border-borderGold">
        <div className="max-w-7xl mx-auto px-6 lg:px-10 grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6">
            <div className="overline mb-4">THE EXACT PROBLEM</div>
            <h2 className="font-display text-4xl md:text-6xl text-cream leading-[1.05]">
              Everyone who meets what you carry is already being formed by something.
            </h2>
            <p className="mt-6 text-textMuted text-lg leading-relaxed max-w-xl">
              Right now it happens by accident. The heir learns access without duty. The hire learns rules by breaking them.
              The admirer learns to praise from outside. Give the forming a design, and the same people learn the way of the house.
            </p>
            <p className="mt-6 font-display text-2xl text-cream leading-snug max-w-xl">
              The right people know how to enter, and your standard holds when you are not in the room.
            </p>
          </div>
          <div className="lg:col-span-6">
            <img src={CLOCK} alt="" className="w-full h-[440px] object-cover grayscale sepia-[0.25] brightness-105 contrast-95 border border-borderGold" />
          </div>
        </div>
      </section>

      {/* WHAT YOU RECEIVE */}
      <section className="py-24 md:py-32 border-t border-borderGold bg-surface/30">
        <div className="max-w-7xl mx-auto px-6 lg:px-10">
          <div className="overline mb-4">WHAT IS IN THE ROOM</div>
          <h2 className="font-display text-4xl md:text-6xl text-cream max-w-3xl leading-[1.05]">
            A teaching every Saturday. A library. A private room. Your own margin.
          </h2>
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6 mt-16">
            {[
              ["The Saturday Teaching", "One situation, the misread, the distinction, one exact move, and one honest test. Placed in the room every Saturday, in your road order."],
              ["The Founding Nine", "Three teachings for each road, ready on the first day, so you begin with your first matter instead of a blank page."],
              ["Two Books, Yours to Keep", "The Way In and The House That Holds, ready to download the day your seat opens. Read them in one sitting. Keep them near the work."],
              ["The Library", "Deeper pieces for members, written in the same plain words. Read at depth, in private, without a public list."],
              ["The Private Room", "Keepers among keepers. Bring the real situation. No selling, no private pressure, and what is shared in the room stays in the room."],
              ["Your Private Margin", "Notes, bookmarks, and one honest test with each teaching. Save what names your situation, and return when the record has had time to tell the truth."],
              ["Short Teachings, Marked Plainly", "Some teachings take under fifteen minutes. They are marked as such, so a full house can still keep the practice."],
              ["The Monthly Keeping Letter", "What matters this month, what to leave alone, and one resource worth keeping. Plain, brief, and final."],
              ["A Seat You Can Pause", "Pause when the season turns, step down to a quieter tier, or leave cleanly. The price, the renewal, and the no-refund term are stated before you pay."],
            ].map(([h, p], i) => (
              <div key={h} className="panel p-7">
                <div className="overline mb-3">{String(i + 1).padStart(2, "0")}</div>
                <h3 className="font-display text-2xl text-cream mb-2">{h}</h3>
                <p className="text-textMuted text-sm leading-relaxed">{p}</p>
              </div>
            ))}
          </div>
          <p className="text-textMuted mt-10 max-w-2xl leading-relaxed">
            This is not done for you, and it promises no income and no outcome. Robin teaches and keeps the standard of the room.
            You do the work, and the honest test tells the truth.
          </p>
        </div>
      </section>

      {/* ESSAYS + TUESDAY LETTER */}
      <section className="py-24 md:py-32 border-t border-borderGold">
        <div className="max-w-7xl mx-auto px-6 lg:px-10">
          <div className="flex items-end justify-between flex-wrap gap-6 mb-12">
            <div>
              <div className="overline mb-3">ESSAYS FOR THE KEEPER</div>
              <h2 className="font-display text-4xl md:text-6xl text-cream leading-[1.0]">
                Read freely first.<br />Then decide in quiet.
              </h2>
              <p className="text-textMuted text-lg mt-5 max-w-2xl">
                One plain teaching each Tuesday, and essays for each of the three roads. No pressure follows you.
              </p>
            </div>
            <Link to="/blog" data-testid="landing-blog-link" className="btn-ghost">See all essays <ArrowRight className="w-4 h-4" /></Link>
          </div>
          {blog.articles.length > 0 ? (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-px bg-borderGold">
              {blog.articles.slice(0, 6).map((a) => (
                <Link key={a.id} to={`/blog/${a.slug}`} data-testid={`landing-article-${a.slug}`} className="bg-void p-7 group hover:bg-surface transition-colors">
                  {a.cover_image_url && (
                    <div className="h-44 -mx-7 -mt-7 mb-5 overflow-hidden">
                      <img src={a.cover_image_url} alt="" loading="lazy" className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700" />
                    </div>
                  )}
                  <div className="overline mb-3">{a.tags?.[0] || "ESSAY"} · {fmt.date(a.published_at)}</div>
                  <h3 className="font-display text-2xl text-cream group-hover:text-gold transition-colors leading-tight">{a.title}</h3>
                  <p className="text-textMuted text-sm mt-3 line-clamp-3">{a.excerpt}</p>
                </Link>
              ))}
            </div>
          ) : (
            <div className="panel p-10 text-center">
              <div aria-hidden="true" className="text-3xl text-[#7E8B91] mb-3">⚜</div>
              <p className="text-textMuted">The first essays are being placed. The Tuesday letter below is the surest way to receive them.</p>
            </div>
          )}

          <form onSubmit={submitOptin} className="mt-12 panel p-6 md:p-8 max-w-2xl mx-auto" data-testid="landing-optin">
            <div className="overline mb-2 flex items-center gap-2"><Mail className="w-3 h-3" />THE TUESDAY LETTER</div>
            <h3 className="font-display text-2xl md:text-3xl text-cream mb-3">One plain teaching each Tuesday.</h3>
            <p className="text-textMuted mb-4 text-sm">For the Collector, the Steward, and the Worldbuilder. Free, and you may leave in one click.</p>
            <div className="flex flex-wrap gap-3">
              <input data-testid="landing-optin-email" type="email" required value={optinEmail} onChange={(e) => setOptinEmail(e.target.value)} placeholder="your@email.com" className="flex-1 min-w-[220px]" />
              <button data-testid="landing-optin-submit" type="submit" className="btn-gold">Receive the letter</button>
            </div>
          </form>
        </div>
      </section>

      {/* FINAL */}
      <section className="py-32 border-t border-borderGold relative">
        <div className="max-w-5xl mx-auto px-6 lg:px-10 text-center">
          <div aria-hidden="true" className="text-4xl text-[#7E8B91] mb-6">⚜</div>
          <div className="overline mb-6">THREE HUNDRED SEATS · SO THE ROOM STAYS PRIVATE AND EXACT</div>
          <h2 className="font-display text-5xl md:text-7xl text-cream leading-[1.0]">
            The way in can be <span className="bg-gold-grad">designed</span>.
          </h2>
          <p className="mt-8 text-lg text-textMuted max-w-2xl mx-auto leading-relaxed">
            The price is {headlinePrice} a month at founder pricing, stated plainly with its terms before you pay.
            Sit with it in quiet. A Keeper recognizes a worthy room without being pressed.
          </p>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <button data-testid="footer-cta" onClick={() => nav(user ? "/dashboard" : "/pricing")} className="btn-gold">
              {user ? "Open your dashboard" : "See the room and the price"}
            </button>
            <Link data-testid="footer-cta-manifesto" to="/about" className="btn-ghost">Read the manifesto</Link>
          </div>
        </div>
      </section>
    </div>
  );
}
