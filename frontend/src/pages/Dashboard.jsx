import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { Download, Sparkles, Users, BookOpen, Clock, TrendingUp, Hourglass, Lock,
  Crown, Feather, Target, Bookmark, MessageSquare, MessagesSquare, Trophy, Calendar,
  Moon, Flame, Headphones, BookMarked } from "lucide-react";
import { api, fmt, BACKEND_URL } from "../lib/api";
import { useAuth } from "../lib/auth";
import { toast } from "sonner";
import SetupWizard from "../components/SetupWizard";

const BADGE_ICONS = {
  crown: Crown, book: BookOpen, feather: Feather, target: Target, bookmark: Bookmark,
  message: MessageSquare, messages: MessagesSquare, trophy: Trophy, sparkles: Sparkles,
  users: Users, calendar: Calendar, moon: Moon, flame: Flame,
};

export default function Dashboard() {
  const { user } = useAuth();
  const location = useLocation();
  const [progress, setProgress] = useState(null);
  const [drops, setDrops] = useState([]);
  const [upsell, setUpsell] = useState(null);
  const [showWizard, setShowWizard] = useState(false);
  const [badges, setBadges] = useState(null);
  const [dominion, setDominion] = useState(null);

  useEffect(() => {
    api.get("/progress").then((r) => setProgress(r.data)).catch((e) => { console.error("Progress load failed", e); });
    api.get("/drops").then((r) => setDrops(r.data.drops || [])).catch((e) => { console.error("Drops load failed", e); setDrops([]); });
    api.get("/public/state").then(() => {}).catch((e) => { console.error("Public state load failed", e); });
    api.get("/me/badges").then((r) => setBadges(r.data)).catch((e) => { console.error("Badges load failed", e); });
    api.get("/dominion").then((r) => setDominion(r.data)).catch((e) => { console.error("Dominion load failed", e); });
    const params = new URLSearchParams(location.search);
    if (params.get("wizard") === "1") {
      setShowWizard(true);
    } else if (user && user.tier === "full" && !user.setup_completed) {
      setShowWizard(true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const closeWizard = () => setShowWizard(false);

  const downloadPDF = async () => {
    try {
      const resp = await api.get("/downloads/the_way_in", { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([resp.data], { type: "application/pdf" }));
      const a = document.createElement("a"); a.href = url;
      a.download = "NOWCOMMAND_The_Way_In.pdf";
      a.click(); window.URL.revokeObjectURL(url);
      toast.success("The Way In is downloading");
    } catch (e) { console.error("PDF download failed", e); toast.error("Unable to download"); }
  };

  const downloadBook = async () => {
    try {
      // If admin uploaded a custom book file, open it directly; else stream the generated PDF.
      const customUrl = dominion?.book?.url;
      if (customUrl) {
        window.open(customUrl.startsWith("http") ? customUrl : `${BACKEND_URL}${customUrl}`, "_blank");
        return;
      }
      const resp = await api.get("/downloads/welcome_book", { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([resp.data], { type: "application/pdf" }));
      const a = document.createElement("a"); a.href = url; a.download = "NOWCOMMAND_The_House_That_Holds.pdf"; a.click(); window.URL.revokeObjectURL(url);
      toast.success("The House That Holds is downloading");
    } catch (e) { console.error("Book download failed", e); toast.error("Could not download"); }
  };

  const published = drops.filter((d) => d.published && !d.locked);
  const upcoming = drops.filter((d) => d.preview);
  const locked = drops.filter((d) => d.locked);
  const quickWins = published.filter((d) => d.quick_win);

  const tierLabel = {
    full: "FULL SEAT", foundational: "QUIETER SEAT", admin: "ROBIN",
    canceled: "CLOSED", none: "NOT OPEN", paused: "PAUSED",
  }[user?.tier] || "KEEPER";
  const roadLabel = {
    collector: "The Collector-Patron · first matter: possession",
    steward: "The Kingdom Steward · first matter: entrustment",
    worldbuilder: "The Aesthete Worldbuilder · first matter: fascination",
  }[user?.keeper_road] || "Choose your road in your profile";
  const roadTeachings = published.filter((d) => (d.tags || []).some((t) => String(t).toLowerCase().includes(
    user?.keeper_road === "collector" ? "collector" : user?.keeper_road === "steward" ? "steward" : user?.keeper_road === "worldbuilder" ? "worldbuilder" : "___none___"
  )));
  const orderedPublished = [...roadTeachings, ...published.filter((d) => !roadTeachings.includes(d))];

  if (user?.tier === "none" || user?.tier === "canceled") {
    return (
      <div className="min-h-screen px-6 lg:px-10 py-24">
        <div className="max-w-3xl">
          <div className="overline mb-4">YOUR SEAT IS NOT OPEN</div>
          <h1 className="font-display text-5xl text-cream">Your seat is not open yet.</h1>
          <p className="text-textMuted mt-4">The price and the terms are stated plainly. When your seat opens, your road and your books will be here.</p>
          <Link to="/pricing" data-testid="upgrade-cta" className="btn-gold mt-8 inline-flex">See the room and the price</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen px-6 lg:px-10 py-12 lg:py-16">
      {showWizard && <SetupWizard onClose={closeWizard} />}
      <div className="max-w-7xl mx-auto">
        <div className="flex flex-wrap items-end justify-between gap-6 mb-12">
          <div>
            <div className="overline mb-3">YOUR ROAD &middot; {tierLabel}</div>
            <h1 className="font-display text-5xl md:text-6xl text-cream leading-none">Welcome back, {user?.name?.split(" ")[0] || "Keeper"}.</h1>
            <p className="text-textMuted mt-3">{roadLabel}. Pick up the teaching where you left it. One exact move is enough for today.</p>
          </div>
          <button data-testid="dashboard-download" onClick={downloadPDF} className="btn-gold">
            <Download className="w-4 h-4" /> The Way In
          </button>
          <button data-testid="dashboard-book" onClick={downloadBook} className="btn-ghost">
            <Download className="w-4 h-4" /> The House That Holds
          </button>
        </div>

        {/* Stats grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-px bg-borderGold mb-12">
          {[
            { icon: Sparkles, label: "Teachings in the room", v: progress?.total_drops ?? 0 },
            { icon: BookOpen, label: "Notes in your margin", v: progress?.notes_count ?? 0 },
            { icon: TrendingUp, label: "Honest tests taken", v: progress?.quizzes_taken ?? 0 },
            { icon: Clock, label: "Days since you last visited", v: progress?.days_since_last_login ?? 0 },
          ].map((s) => (
            <div key={s.label} className="bg-void p-6 md:p-8">
              <s.icon className="w-5 h-5 text-gold mb-3" />
              <div className="font-display text-4xl text-cream">{s.v}</div>
              <div className="overline mt-2 text-[10px]">{s.label}</div>
            </div>
          ))}
        </div>

        <div className="grid lg:grid-cols-3 gap-8">
          {/* Drops feed */}
          <div className="lg:col-span-2">
            <div className="flex items-baseline justify-between mb-6">
              <h2 className="font-display text-3xl text-cream">The Saturday Teachings</h2>
              <Link to="/drops" data-testid="view-all-drops" className="overline hover:text-goldHi">View all &rarr;</Link>
            </div>
            <div className="space-y-4">
              {orderedPublished.slice(0, 5).map((d) => (
                <Link key={d.id} to={`/drops/${d.id}`} data-testid={`drop-card-${d.id}`} className="block panel p-6 hover:translate-y-[-2px] transition-transform">
                  <div className="flex items-center gap-3 mb-2">
                    <span className="overline">{d.tags?.[0] || (d.foundational ? "ALL ROADS" : "FULL SEAT")}</span>
                    {d.quick_win && <span className="overline text-cream">SHORT TEACHING &middot; UNDER 15 MIN</span>}
                  </div>
                  <h3 className="font-display text-2xl text-cream">{d.title}</h3>
                  <p className="text-textMuted text-sm mt-2 line-clamp-2">{d.insight_preview || (d.body_md || "").slice(0, 160)}</p>
                  <div className="text-xs font-mono text-textDim mt-3">{fmt.datetime(d.published_at || d.scheduled_for)}</div>
                </Link>
              ))}
              {published.length === 0 && (
                <div className="panel p-8 text-center">
                  <p className="text-textMuted">No teaching has been placed yet. The next one arrives on Saturday.</p>
                </div>
              )}
            </div>

            {quickWins.length > 0 && (
              <div className="mt-12">
                <h2 className="font-display text-3xl text-cream mb-6">Short Teachings for a Full House</h2>
                <div className="grid sm:grid-cols-2 gap-4">
                  {quickWins.slice(0, 4).map((d) => (
                    <Link key={d.id} to={`/drops/${d.id}`} className="panel p-5">
                      <span className="overline">UNDER 15 MIN</span>
                      <h4 className="font-display text-xl text-cream mt-2">{d.title}</h4>
                    </Link>
                  ))}
                </div>
              </div>
            )}

            {badges && (
              <div className="mt-12" data-testid="badges-section">
                <div className="flex items-baseline justify-between mb-6">
                  <h2 className="font-display text-3xl text-cream">Marks of Keeping</h2>
                  <span className="overline">{badges.earned_count} of {badges.total} kept</span>
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                  {badges.badges.map((b) => {
                    const Icon = BADGE_ICONS[b.icon] || Sparkles;
                    const pct = b.goal ? Math.min(100, Math.round(((b.progress || 0) / b.goal) * 100)) : (b.earned ? 100 : 0);
                    return (
                      <div key={b.id} data-testid={`badge-${b.id}`} title={b.desc}
                        className={`panel p-4 transition-all ${b.earned ? "border-gold" : "opacity-50"}`}>
                        <Icon className={`w-6 h-6 mb-2 ${b.earned ? "text-gold" : "text-textDim"}`} />
                        <div className={`font-display text-base leading-tight ${b.earned ? "text-cream" : "text-textMuted"}`}>{b.label}</div>
                        <p className="text-textMuted text-[11px] mt-1 line-clamp-2">{b.desc}</p>
                        {!b.earned && b.goal > 1 && (
                          <div className="h-1 bg-borderGold mt-2 relative overflow-hidden">
                            <div className="absolute inset-y-0 left-0 bg-gold/60" style={{ width: `${pct}%` }} />
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* Sidebar */}
          <div className="space-y-6">
            {dominion && (
              <div className="panel p-6" data-testid="dominion-library">
                <div className="overline mb-3">YOUR BOOKS</div>
                <div className="flex items-start gap-3 pb-4 border-b border-borderGold">
                  <BookMarked className="w-5 h-5 text-gold shrink-0 mt-1" />
                  <div className="flex-1">
                    <div className="font-display text-lg text-cream">The House That Holds</div>
                    <p className="text-textMuted text-xs mt-1">{dominion.book.note}</p>
                    {dominion.book.status === "available" ? (
                      <button data-testid="dominion-book-download" onClick={downloadBook} className="btn-ghost text-xs mt-3"><Download className="w-3 h-3"/> Download book</button>
                    ) : (
                      <span className="overline text-textDim mt-3 inline-block"><Hourglass className="w-3 h-3 inline"/> Forthcoming</span>
                    )}
                  </div>
                </div>
                <div className="flex items-start gap-3 pt-4">
                  <Headphones className="w-5 h-5 text-gold shrink-0 mt-1" />
                  <div className="flex-1">
                    <div className="font-display text-lg text-cream">The Audiobook</div>
                    <p className="text-textMuted text-xs mt-1">{dominion.audiobook.note}</p>
                    {dominion.audiobook.status === "available" && dominion.audiobook.url ? (
                      <audio data-testid="dominion-audio" controls preload="none" className="mt-3 w-full"
                        src={dominion.audiobook.url.startsWith("http") ? dominion.audiobook.url : `${BACKEND_URL}${dominion.audiobook.url}`} />
                    ) : (
                      <span className="overline text-textDim mt-3 inline-block" data-testid="dominion-audio-forthcoming"><Hourglass className="w-3 h-3 inline"/> Forthcoming</span>
                    )}
                  </div>
                </div>
              </div>
            )}

            <div className="panel p-6">
              <div className="overline mb-3">PLACED NEXT</div>
              {upcoming.length === 0 && <p className="text-textMuted text-sm">The next Saturday teaching has not been named yet.</p>}
              <div className="space-y-3">
                {upcoming.slice(0, 4).map((d) => (
                  <div key={d.id} data-testid={`upcoming-${d.id}`} className="border-l border-gold pl-4 py-1">
                    <div className="text-xs font-mono text-gold uppercase tracking-[0.2em]">{fmt.date(d.scheduled_for)}</div>
                    <div className="font-display text-xl text-cream">{d.title}</div>
                    {d.insight_preview && <p className="text-textMuted text-xs mt-1 line-clamp-2">{d.insight_preview}</p>}
                  </div>
                ))}
              </div>
            </div>

            {locked.length > 0 && (
              <div className="panel p-6">
                <div className="overline mb-3">SINGLE TEACHINGS</div>
                <div className="space-y-4">
                  {locked.slice(0, 3).map((d) => (
                    <div key={d.id} className="flex gap-3">
                      <Lock className="w-4 h-4 text-gold shrink-0 mt-1" />
                      <div>
                        <Link to={`/drops/${d.id}`} className="font-display text-lg text-cream hover:text-gold">{d.title}</Link>
                        <div className="text-xs font-mono text-textMuted">{fmt.money(d.alacarte_price_cents)} · yours to keep</div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="panel p-6">
              <div className="overline mb-3">THE PRIVATE LIBRARY</div>
              <h3 className="font-display text-2xl text-cream mb-2">The Royal Codes</h3>
              <p className="text-textMuted text-sm mb-4">NOWCOMMAND is the room where Keepers practice the way in. The Royal Codes is the private library behind it, kept whole for the house, the standard, and the keeping.</p>
              <a href="https://unlockroyalcodes.com" target="_blank" rel="noreferrer" className="btn-ghost text-xs">See the library →</a>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
