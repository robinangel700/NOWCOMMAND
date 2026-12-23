import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, CreditCard, PauseCircle, ArrowDownCircle, X } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { toast } from "sonner";

const LOST_LIST = [
  "The Saturday teachings and the library",
  "Your private margin, notes, and teachings you kept",
  "Your place in the private room and What Held This Week",
  "Your honest tests, road order, and marks of keeping",
  "The monthly Keeping Letter",
  "Access to your two books through the room",
  "Your present price, if you return after it has changed",
];

export default function Billing() {
  const { user, refresh } = useAuth();
  const nav = useNavigate();
  const [stage, setStage] = useState("idle"); // idle | choose | confirm
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);

  const pause = async () => {
    setBusy(true);
    try { await api.post("/billing/cancel", { action: "pause" }); await refresh(); toast.success("Paused. Your seat is held in quiet."); setStage("idle"); }
    catch (e) { console.error("Pause request failed", e); toast.error("Couldn't pause"); } finally { setBusy(false); }
  };
  const resume = async () => {
    setBusy(true);
    try { await api.post("/billing/resume"); await refresh(); toast.success("Your seat is open again."); }
    catch (e) { console.error("Resume request failed", e); toast.error("Couldn't resume"); } finally { setBusy(false); }
  };
  const downgrade = async () => {
    setBusy(true);
    try { await api.post("/billing/cancel", { action: "downgrade" }); await refresh(); toast.success("You are on the quieter tier at $11 a month."); setStage("idle"); }
    catch (e) { console.error("Downgrade request failed", e); toast.error("Couldn't downgrade"); } finally { setBusy(false); }
  };
  const cancel = async () => {
    setBusy(true);
    try { await api.post("/billing/cancel", { action: "cancel", reason }); await refresh(); toast.success("Your seat is closed. Thank you for keeping with us."); nav("/"); }
    catch (e) { console.error("Cancellation request failed", e); toast.error("Couldn't cancel"); } finally { setBusy(false); }
  };
  const openPortal = async () => {
    try {
      const { data } = await api.post("/billing/portal", { return_url: window.location.origin + "/billing" });
      if (data.url) window.location.href = data.url;
    } catch (e) { console.error("Billing portal request failed", e); toast.error("The Stripe page is not available right now. Write to Robin if a card must be changed today."); }
  };

  const tier = user?.tier || "none";

  return (
    <div className="min-h-screen px-6 lg:px-10 py-16">
      <div className="max-w-4xl mx-auto">
        <div className="overline mb-3">YOUR SEAT</div>
        <h1 className="font-display text-5xl text-cream">Keep your seat in good order.</h1>
        <p className="text-textMuted mt-3">Your seat: <span className="text-cream uppercase tracking-[0.2em] font-mono text-xs">{tier === "full" ? "Full seat" : tier === "foundational" ? "Quieter tier" : "No open seat"}</span> {user?.paused && <span className="overline ml-3">PAUSED</span>}</p>

        <div className="grid md:grid-cols-2 gap-6 mt-12">
          <div className="panel p-6">
            <CreditCard className="w-5 h-5 text-gold mb-3"/>
            <h3 className="font-display text-2xl text-cream">Card and invoices</h3>
            <p className="text-textMuted text-sm mt-2">Change a card or read an invoice in Stripe. If a payment fails, Stripe tries again and you are written to plainly.</p>
            <button data-testid="portal-btn" onClick={openPortal} className="btn-ghost mt-4">Card and invoices in Stripe</button>
          </div>
          {!user?.paused ? (
            <div className="panel p-6">
              <PauseCircle className="w-5 h-5 text-gold mb-3"/>
              <h3 className="font-display text-2xl text-cream">Pause for a season</h3>
              <p className="text-textMuted text-sm mt-2">Billing stops while you are paused. Your road, margin, books, and place in the room wait for you.</p>
              <button data-testid="pause-btn" onClick={pause} disabled={busy} className="btn-ghost mt-4">Pause my seat</button>
            </div>
          ) : (
            <div className="panel p-6">
              <PauseCircle className="w-5 h-5 text-gold mb-3"/>
              <h3 className="font-display text-2xl text-cream">Your seat is paused.</h3>
              <button data-testid="resume-btn" onClick={resume} disabled={busy} className="btn-gold mt-4">Open my seat again</button>
            </div>
          )}
          {tier === "full" && !user?.paused && (
            <div className="panel p-6">
              <ArrowDownCircle className="w-5 h-5 text-gold mb-3"/>
              <h3 className="font-display text-2xl text-cream">A quieter tier</h3>
              <p className="text-textMuted text-sm mt-2">Step down to $11 a month and keep your two books, the founding teachings, and your private margin. The private room and new Saturday teachings wait for the full seat.</p>
            </div>
          )}
          <div className="panel p-6 border-ruby/40">
            <X className="w-5 h-5 text-ruby mb-3"/>
            <h3 className="font-display text-2xl text-cream">Leave cleanly</h3>
            <p className="text-textMuted text-sm mt-2">Renewal stops and access to the room ends. Purchases already made are final, as stated before payment.</p>
            <button data-testid="cancel-btn" onClick={() => setStage("confirm")} className="btn-ghost mt-4 !border-ruby !text-ruby hover:!bg-ruby/10">See what leaving means</button>
          </div>
        </div>

        {stage === "confirm" && (
          <div className="fixed inset-0 bg-void/95 z-50 flex items-center justify-center p-6 overflow-auto">
            <div className="panel p-10 max-w-2xl w-full animate-fade-up">
              <AlertTriangle className="w-7 h-7 text-ruby mb-4"/>
              <h2 className="font-display text-4xl text-cream">Before you leave, stated plainly.</h2>
              <p className="text-textMuted mt-3">When your seat closes, access to the following ends:</p>
              <ul className="mt-6 space-y-3">
                {LOST_LIST.map((s) => (
                  <li key={s} data-testid={`loss-${s}`} className="flex gap-3 text-cream/80">
                    <X className="w-4 h-4 text-ruby mt-0.5 shrink-0"/> <span>{s}</span>
                  </li>
                ))}
              </ul>
              <div className="gold-line my-8"/>
              <label className="overline">WHAT HAS CHANGED, IF YOU WISH TO SAY</label>
              <textarea data-testid="cancel-reason" rows={3} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="What changed?"/>
              <div className="mt-6 flex flex-wrap gap-3">
                <button data-testid="cancel-stay" onClick={() => setStage("idle")} className="btn-gold">Keep my seat</button>
                <button data-testid="cancel-pause-instead" onClick={pause} disabled={busy} className="btn-ghost">Pause instead</button>
                {tier === "full" && (
                  <div className="w-full mt-4 p-4 border border-borderGold bg-surface">
                    <div className="overline mb-2">A QUIETER TIER</div>
                    <p className="text-cream/90 mb-3">You may step down to <strong className="text-gold">$11 a month</strong> and keep your two books, the founding teachings, and your private margin.</p>
                    <button data-testid="cancel-downgrade-instead" onClick={downgrade} disabled={busy} className="btn-ghost">Step down to $11 a month</button>
                  </div>
                )}
                <button data-testid="cancel-final" onClick={cancel} disabled={busy} className="btn-ghost !border-ruby !text-ruby">Close my seat</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
