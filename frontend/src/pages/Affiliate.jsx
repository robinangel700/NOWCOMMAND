import { useEffect, useState } from "react";
import { Copy, ExternalLink, Share2, Target, MessageCircle, Megaphone, ShieldQuestion, Repeat, Flame, ChevronRight } from "lucide-react";
import { api, fmt } from "../lib/api";
import { toast } from "sonner";

export default function Affiliate() {
  const [data, setData] = useState(null);
  const [step, setStep] = useState(0);
  useEffect(() => { api.get("/affiliate/me").then((r) => setData(r.data)); }, []);
  if (!data) return null;
  const copy = (t) => { navigator.clipboard.writeText(t); toast.success("Copied"); };
  const link = data.link;

  return (
    <div className="min-h-screen px-6 lg:px-10 py-16">
      <div className="max-w-5xl mx-auto">
        <div className="overline mb-3">BRING A KEEPER &middot; HALF CREDITED TO YOU</div>
        <h1 className="font-display text-5xl text-cream">Invite one Keeper, plainly once.</h1>
        <p className="text-textMuted mt-3 max-w-2xl leading-relaxed">If a Keeper enters through your link, <span className="text-gold">half of each payment</span> is credited to you under the published terms while they remain a member. Say so plainly when you invite them.</p>

        <div className="grid md:grid-cols-3 gap-px bg-borderGold mt-12">
          <div className="bg-void p-8">
            <div className="overline mb-3">YOUR INVITATION MARK</div>
            <div className="font-display text-4xl text-gold">{data.code}</div>
          </div>
          <div className="bg-void p-8">
            <div className="overline mb-3">CREDITED TO YOU</div>
            <div className="font-display text-4xl text-cream">{fmt.money(data.earnings_cents)}</div>
            <div className="text-xs font-mono text-textMuted mt-1">{data.referrals.length} Keepers brought</div>
          </div>
          <div className="bg-void p-8">
            <div className="overline mb-3">YOUR INVITATION LINK</div>
            <div className="text-cream text-sm break-all" data-testid="affiliate-link">{link}</div>
            <button data-testid="copy-affiliate" onClick={() => copy(link)} className="btn-ghost mt-4 text-xs"><Copy className="w-3 h-3"/> Copy</button>
          </div>
        </div>

        {/* Invite plainly */}
        <InvitePlainly link={link} step={step} setStep={setStep} copy={copy} earnings={data.earnings_cents} />

        <h2 className="font-display text-2xl text-cream mt-16 mb-4">Keepers you brought</h2>
        <div className="space-y-2">
          {data.referrals.map((r) => (
            <div key={r.id} className="panel p-4 flex items-center justify-between">
              <div>
                <div className="text-cream">{r.referred_email}</div>
                <div className="text-xs font-mono text-textDim">{fmt.datetime(r.created_at)}</div>
              </div>
              <div className="font-display text-2xl text-gold">{fmt.money(r.payout_cents)}</div>
            </div>
          ))}
          {data.referrals.length === 0 && <p className="text-textMuted">No Keeper has entered through you yet. Invite plainly once, then let them sit in quiet.</p>}
        </div>
      </div>
    </div>
  );
}

/* Plain invitation guidance. One Keeper, one invitation, then quiet. */
function InvitePlainly({ link, step, setStep, copy, earnings }) {
  const milestones = [10000, 50000, 100000];
  const nextMilestone = milestones.find((m) => earnings < m) || null;

  const STEPS = [
    {
      icon: Target, title: "1 · Name one true Keeper",
      lead: "Choose one Collector, Steward, or Worldbuilder who truly carries something consequential. A crowd is not the aim. Recognition is.",
      points: [
        "Someone whose estate, house, payroll, or body of work must be received by other people.",
        "Someone who answers to beauty, exactness, privacy, and lineage.",
        "Write their name and road down. Invite that one person plainly.",
      ],
    },
    {
      icon: MessageCircle, title: "2 · Invite plainly once",
      lead: "State what the room is and that half of their payment is credited to you. Then let them decide in quiet.",
      scripts: [
        { label: "A plain invitation", text: "[Name], I thought of you because of what you keep. NOWCOMMAND is a private room for Keepers, with a teaching every Saturday and three roads. Half of your payment would be credited to me if you entered through my link. I can send it once if you wish." },
        { label: "If they ask what it is", text: "A private Christian membership by Robin Angel. A teaching every Saturday, a library, a private room, a private margin, and two books from the first day. The price and terms are stated before payment. Here is my link, and half of your payment would be credited to me: " + link },
      ],
    },
    {
      icon: Megaphone, title: "3 · One true sentence, if you post",
      lead: "Speak from your own keeping. Do not promise an outcome, invent proof, or press a stranger.",
      scripts: [
        { label: "From your own house", text: "What I carry must be received by someone else, and the way in was never designed. That is the work I am doing inside NOWCOMMAND: " + link },
        { label: "One exact sentence", text: "People admire the work and cannot find the way in. Admire is not enter. NOWCOMMAND is where that path is designed: " + link },
      ],
    },
    {
      icon: ShieldQuestion, title: "4 · Answer plainly, then be quiet",
      lead: "Answer what is asked. Do not argue a Keeper into the room.",
      objections: [
        { q: "What is it, plainly?", a: "A private Christian membership by Robin Angel for the Collector, the Steward, and the Worldbuilder. A teaching every Saturday, a library, a private room, and two books from the first day." },
        { q: "What does it cost?", a: "The price and terms are stated on the pricing page before payment. It renews until cancelled, purchases are final, and you may pause, step down, or leave cleanly." },
        { q: "I need to think.", a: "Of course. Sit with it in quiet. I will not press you." },
      ],
    },
    {
      icon: Repeat, title: "5 · Let them sit in quiet",
      lead: "After one plain invitation, silence is not a problem to solve. Do not chase, stack messages, or manufacture urgency.",
      scripts: [
        { label: "Leave it with them", text: "I will leave this with you in quiet. The link is here if the room is right for what you keep: " + link },
      ],
    },
    {
      icon: Flame, title: "6 · Thank them plainly",
      lead: "If they enter, thank them once and let them find their road in quiet.",
      points: [
        "Welcome them by name if you meet in the room.",
        "Do not make their keeping into your proof.",
        nextMilestone ? `Half of each payment is credited to you under the published terms. ${fmt.money(nextMilestone - earnings)} remains to ${fmt.money(nextMilestone)} credited in all.` : "Half of each payment is credited to you under the published terms while they remain a member.",
        "Return to your own house, collection, or work.",
      ],
    },
  ];

  const s = STEPS[step];
  const Icon = s.icon;
  return (
    <div className="mt-16 panel p-6 md:p-8" data-testid="invite-plainly">
      <div className="overline mb-2">INVITE PLAINLY ONCE</div>
      <h2 className="font-display text-3xl text-cream">One Keeper. One invitation. Then quiet.</h2>
      <p className="text-textMuted mt-2 max-w-2xl leading-relaxed">Use your own words where you can. State the credit plainly, promise no outcome, and never chase.</p>

      {/* progress dots */}
      <div className="flex items-center gap-2 mt-6 flex-wrap">
        {STEPS.map((st, i) => (
          <button key={st.title} data-testid={`wizard-step-${i}`} onClick={() => setStep(i)}
            className={`h-2 rounded-full transition-all ${i === step ? "w-10 bg-gold" : "w-6 bg-borderGold hover:bg-goldHi"}`} aria-label={`Step ${i + 1}`} />
        ))}
        <span className="overline ml-2">{step + 1} / {STEPS.length}</span>
      </div>

      <div className="mt-8">
        <div className="flex items-center gap-3 mb-3">
          <Icon className="w-6 h-6 text-gold" />
          <h3 className="font-display text-2xl text-cream">{s.title}</h3>
        </div>
        <p className="text-cream/90 leading-relaxed">{s.lead}</p>

        {s.points && (
          <ul className="mt-4 space-y-2">
            {s.points.map((p, i) => <li key={p} className="flex gap-3 text-textMuted"><ChevronRight className="w-4 h-4 text-gold shrink-0 mt-1"/><span>{p}</span></li>)}
          </ul>
        )}

        {s.scripts && (
          <div className="mt-5 space-y-4">
            {s.scripts.map((sc) => (
              <div key={sc.label} className="bg-void border border-borderGold p-4">
                <div className="overline mb-2">{sc.label}</div>
                <p className="text-cream/95 text-sm whitespace-pre-wrap leading-relaxed">{sc.text}</p>
                <button data-testid={`wizard-copy-${step}-${sc.label.slice(0,8)}`} onClick={() => copy(sc.text)} className="btn-ghost text-xs mt-3"><Copy className="w-3 h-3"/> Copy</button>
              </div>
            ))}
          </div>
        )}

        {s.objections && (
          <div className="mt-5 space-y-3">
            {s.objections.map((o) => (
              <div key={o.q} className="bg-void border border-borderGold p-4">
                <div className="font-display text-lg text-gold">{o.q}</div>
                <p className="text-cream/90 text-sm mt-2 leading-relaxed">{o.a}</p>
                <button onClick={() => copy(o.a)} className="btn-ghost text-xs mt-3"><Copy className="w-3 h-3"/> Copy answer</button>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="flex justify-between mt-8 pt-6 border-t border-borderGold">
        <button onClick={() => setStep(Math.max(0, step - 1))} disabled={step === 0} className="btn-ghost text-xs disabled:opacity-30">← Back</button>
        {step < STEPS.length - 1
          ? <button data-testid="wizard-next" onClick={() => setStep(step + 1)} className="btn-gold text-xs">Next step <ChevronRight className="w-3 h-3"/></button>
          : <button onClick={() => setStep(0)} className="btn-gold text-xs">Begin again <Repeat className="w-3 h-3"/></button>}
      </div>
    </div>
  );
}
