import { useEffect, useState } from "react";
import { X, ArrowRight, Check, User as UserIcon, BookOpen, Download, MessageCircle } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { toast } from "sonner";
import { Link } from "react-router-dom";

const STEPS = [
  { id: "welcome", label: "Welcome" },
  { id: "road", label: "Your Road" },
  { id: "profile", label: "Profile" },
  { id: "codes", label: "Your Books" },
  { id: "manifesto", label: "Manifesto" },
  { id: "win", label: "First Note" },
  { id: "done", label: "Done" },
];

const ROADS = [
  { key: "collector", name: "The Collector-Patron", line: "You keep an estate, a collection, land, or a name. Your first matter is possession: what have I been given to keep?" },
  { key: "steward", name: "The Kingdom Steward", line: "You carry payroll, family, and a house. Your first matter is entrustment: what must I release so it holds after me?" },
  { key: "worldbuilder", name: "The Aesthete Worldbuilder", line: "Your taste is the product. Your first matter is fascination: how do I make my world encounterable?" },
];

export default function SetupWizard({ onClose }) {
  const { user, refresh } = useAuth();
  const [step, setStep] = useState(0);
  const [profile, setProfile] = useState({ name: user?.name || "", avatar_url: user?.avatar_url || "", bio: user?.bio || "" });
  const [win, setWin] = useState("");
  const [road, setRoad] = useState(user?.keeper_road || sessionStorage.getItem("keeper_road") || "collector");
  const next = () => setStep((s) => Math.min(s + 1, STEPS.length - 1));
  const back = () => setStep((s) => Math.max(s - 1, 0));

  const saveRoad = async () => {
    try { await api.patch("/me/profile", { keeper_road: road }); sessionStorage.setItem("keeper_road", road); await refresh(); next(); }
    catch (e) { console.error("Save road failed", e); toast.error("Could not save your road"); }
  };
  const saveProfile = async () => {
    try { await api.patch("/me/profile", profile); await refresh(); next(); }
    catch (e) { console.error("Save profile failed", e); toast.error("Couldn't save profile"); }
  };
  const downloadCodes = async () => {
    try {
      const resp = await api.get("/downloads/the_way_in", { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([resp.data], { type: "application/pdf" }));
      const a = document.createElement("a"); a.href = url;
      a.download = "NOWCOMMAND_The_Way_In.pdf"; a.click();
      window.URL.revokeObjectURL(url); toast.success("Downloaded");
    } catch (e) { console.error("Wizard download failed", e); toast.error("Could not download"); }
  };
  const postWin = async () => {
    if (!win.trim()) { next(); return; }
    try { await api.post("/community/posts", { body: win, kind: "win" }); toast.success("Placed in the room"); next(); }
    catch (e) { console.error("Wizard win post failed", e); toast.error("Could not post"); }
  };
  const complete = async () => {
    try { await api.patch("/me/profile", { setup_completed: true }); await refresh(); onClose?.(); }
    catch (e) { console.error("Wizard completion failed", e); onClose?.(); }
  };

  return (
    <div className="fixed inset-0 bg-void/95 z-[60] flex items-center justify-center p-4 overflow-auto" data-testid="setup-wizard">
      <div className="panel max-w-2xl w-full p-8 md:p-12 relative animate-fade-up">
        <button onClick={() => { onClose?.(); }} data-testid="wizard-close" className="absolute top-4 right-4 text-textMuted hover:text-cream"><X className="w-5 h-5"/></button>

        <div className="flex items-center gap-2 mb-8">
          {STEPS.map((s, i) => (
            <div key={s.id} className={`flex-1 h-1 ${i <= step ? "bg-gold" : "bg-borderGold"}`}></div>
          ))}
        </div>

        {step === 0 && (
          <div>
            <div className="overline mb-3">STEP 1 OF 6</div>
            <h2 className="font-display text-5xl text-cream leading-tight">Welcome to the room, {user?.name?.split(" ")[0] || "Keeper"}.</h2>
            <p className="text-textMuted mt-4 text-lg leading-relaxed">What you carry must be received, and the way in was never designed. These first steps choose your road, name your place in the room, and put your two books in your hands.</p>
            <button data-testid="wizard-next" onClick={next} className="btn-gold mt-8">Begin <ArrowRight className="w-4 h-4"/></button>
          </div>
        )}
        {step === 4 && (
          <div>
            <div className="overline mb-3">STEP 3 OF 6 · PROFILE</div>
            <h2 className="font-display text-4xl text-cream">Name your place in the room.</h2>
            <p className="text-textMuted mt-2">A photo and one plain line about what you keep. You can change this at any time in your profile. The room is private and members are not listed in public.</p>
            <div className="mt-6 space-y-4">
              <div><label className="overline">// NAME</label><input data-testid="wiz-name" value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })}/></div>
              <div><label className="overline">// AVATAR URL (paste an image link)</label><input data-testid="wiz-avatar" value={profile.avatar_url} onChange={(e) => setProfile({ ...profile, avatar_url: e.target.value })} placeholder="https://..."/></div>
              <div><label className="overline">// ONE-LINE BIO</label><input data-testid="wiz-bio" value={profile.bio} onChange={(e) => setProfile({ ...profile, bio: e.target.value })} placeholder="I keep..."/></div>
            </div>
            <div className="flex gap-3 mt-8">
              <button onClick={back} className="btn-ghost">Back</button>
              <button data-testid="wiz-save-profile" onClick={saveProfile} className="btn-gold">Save & continue <ArrowRight className="w-4 h-4"/></button>
            </div>
          </div>
        )}
        {step === 1 && (
          <div>
            <div className="overline mb-3">STEP 2 OF 6 · YOUR ROAD</div>
            <h2 className="font-display text-4xl text-cream">Which road are you truly on?</h2>
            <p className="text-textMuted mt-2">One room, one membership. The road changes your first matter and the order of your teachings. You may change it later in your profile.</p>
            <div className="mt-6 space-y-3">
              {ROADS.map((r) => (
                <button
                  key={r.key}
                  data-testid={`wizard-road-${r.key}`}
                  onClick={() => setRoad(r.key)}
                  className={`block w-full text-left panel p-5 ${road === r.key ? "border-gold" : ""}`}
                >
                  <div className="font-display text-2xl text-cream">{r.name}</div>
                  <p className="text-textMuted text-sm mt-1 leading-relaxed">{r.line}</p>
                </button>
              ))}
            </div>
            <div className="flex gap-3 mt-8">
              <button onClick={back} className="btn-ghost">Back</button>
              <button data-testid="wiz-save-road" onClick={saveRoad} className="btn-gold">This is my road <ArrowRight className="w-4 h-4"/></button>
            </div>
          </div>
        )}
        {step === 2 && (
          <div>
            <div className="overline mb-3">STEP 4 OF 6 · YOUR BOOKS</div>
            <h2 className="font-display text-4xl text-cream">Your two books are ready.</h2>
            <p className="text-textMuted mt-2">The Way In first, then The House That Holds. Read your road first. The other two roads will matter in time.</p>
            <div className="flex gap-3 mt-8">
              <button onClick={back} className="btn-ghost">Back</button>
              <button data-testid="wiz-download" onClick={downloadCodes} className="btn-ghost"><Download className="w-4 h-4"/> Download PDF</button>
              <button data-testid="wiz-next-3" onClick={next} className="btn-gold">Continue <ArrowRight className="w-4 h-4"/></button>
            </div>
          </div>
        )}
        {step === 3 && (
          <div>
            <div className="overline mb-3">STEP 5 OF 6 · MANIFESTO</div>
            <h2 className="font-display text-4xl text-cream">Read the Manifesto.</h2>
            <p className="text-textMuted mt-2">It is pinned in the room and short enough to read standing. It governs how we speak and keep here.</p>
            <div className="flex gap-3 mt-8">
              <button onClick={back} className="btn-ghost">Back</button>
              <Link data-testid="wiz-manifesto-link" to="/community" className="btn-ghost"><BookOpen className="w-4 h-4"/> Open Manifesto</Link>
              <button data-testid="wiz-next-4" onClick={next} className="btn-gold">Continue <ArrowRight className="w-4 h-4"/></button>
            </div>
          </div>
        )}
        {step === 5 && user?.tier === "full" && (
          <div>
            <div className="overline mb-3">STEP 6 OF 6 · YOUR FIRST NOTE</div>
            <h2 className="font-display text-4xl text-cream">Name what held this week.</h2>
            <p className="text-textMuted mt-2">One true sentence about the house, the collection, or the work. Plain is enough. You may also keep it private and skip this step.</p>
            <textarea data-testid="wiz-win" rows={3} className="mt-4" value={win} onChange={(e) => setWin(e.target.value)} placeholder="This week, what held was..."/>
            <div className="flex gap-3 mt-8">
              <button onClick={back} className="btn-ghost">Back</button>
              <button data-testid="wiz-post-win" onClick={postWin} className="btn-gold"><MessageCircle className="w-4 h-4"/>{win.trim() ? "Post & continue" : "Skip"}</button>
            </div>
          </div>
        )}
        {step === 5 && user?.tier !== "full" && (
          <div>
            <div className="overline mb-3">STEP 6 OF 6</div>
            <h2 className="font-display text-4xl text-cream">You're ready.</h2>
            <p className="text-textMuted mt-2">Your quieter seat keeps the books, the founding teachings, and your private margin. The room waits for your return to the full seat.</p>
            <div className="flex gap-3 mt-8">
              <button onClick={back} className="btn-ghost">Back</button>
              <button data-testid="wiz-next-5b" onClick={next} className="btn-gold">Continue <ArrowRight className="w-4 h-4"/></button>
            </div>
          </div>
        )}
        {step === 6 && (
          <div className="text-center">
            <Check className="w-12 h-12 text-gold mx-auto mb-4 animate-glow"/>
            <h2 className="font-display text-5xl text-cream">Your road is set.</h2>
            <p className="text-textMuted mt-3">Read the first teaching on your road. On Saturday, the next teaching will be placed in the room.</p>
            <button data-testid="wiz-complete" onClick={complete} className="btn-gold mt-8">Open your dashboard</button>
          </div>
        )}
      </div>
    </div>
  );
}
