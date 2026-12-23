import { useState, useEffect } from "react";
import { CheckSquare, Square } from "lucide-react";
import { api } from "../lib/api";

const LESSONS = [
  { title: "Day 1 · Keep the Room Worthy", body: "The Keeper carries something consequential and wants a room worthy of it. Today, read the manifesto and the house rules as a guest would. Remove one thing that makes the room feel common, hurried, or unclear." },
  { title: "Day 2 · Three Roads, One Standard", body: "Collector, Steward, and Worldbuilder enter by different first matters, and the standard does not change. Today, check that each road is named plainly and that no road is promised what the room does not give." },
  { title: "Day 3 · The Saturday Teaching", body: "One situation, the misread, the distinction, one exact move, and one honest test. Today, place the next teaching early enough that Saturday never depends on your strength that morning." },
  { title: "Day 4 · Privacy Is Part of the Keeping", body: "Members are not listed in public, notes stay private, and what is shared in the room stays in the room. Today, check every public page and email for a name, story, or number that should not be there." },
  { title: "Day 5 · Rest Without Apology", body: "Keep one day truly quiet. The teachings are placed, the letters are written, and the room can hold for a day without your hand on it. Rest is part of the standard, not a reward after it." },
  { title: "Day 6 · Plain Price, Plain Terms", body: "The price, the renewal, the pause, the quieter tier, and the no-refund term stay stated before payment. Today, read the pricing page as a stranger and correct any sentence that presses, hides, or flatters." },
  { title: "Day 7 · No Chasing", body: "Invite plainly once, then let the person sit in quiet. Today, remove one follow-up, reminder, or sentence that exists only because silence felt uncomfortable. The standard holds when you are not in the room." },
];

export default function StewardIdentity() {
  const [done, setDone] = useState({});
  useEffect(() => {
    api.get("/admin/identity-progress").then((r) => {
      if (r.data?.progress && Object.keys(r.data.progress).length) {
        // Normalize numeric keys to lesson titles for stable keys
        const p = r.data.progress || {};
        const normalized = {};
        Object.keys(p).forEach((k) => {
          if (!Number.isNaN(Number(k)) && LESSONS[Number(k)]) {
            normalized[LESSONS[Number(k)].title] = p[k];
          } else {
            normalized[k] = p[k];
          }
        });
        setDone((cur) => ({ ...cur, ...normalized }));
      }
    }).catch((e) => { console.error("Identity progress load failed", e); });
  }, []);
  const toggle = (key) => {
    const n = { ...done, [key]: !done[key] };
    setDone(n);
    api.patch("/admin/identity-progress", n).catch((e) => { console.error("Identity progress save failed", e); });
  };
  const completed = Object.values(done).filter(Boolean).length;
  return (
    <div>
      <div className="overline mb-3">FOR ROBIN · KEEPING THE ROOM</div>
      <h2 className="font-display text-3xl text-cream">Seven days of keeping the standard.</h2>
      <p className="text-textMuted mt-3 max-w-2xl">For Robin only. One plain practice each day, so the room stays reverent, private, exact, and restful. {completed} of {LESSONS.length} kept.</p>
      <div className="h-2 bg-borderGold mt-4 relative overflow-hidden max-w-md"><div className="absolute inset-y-0 left-0 bg-gold" style={{width:`${(completed/LESSONS.length)*100}%`}}/></div>
      <div className="space-y-3 mt-8">
        {LESSONS.map((l) => (
          <div key={l.title} className={`panel p-6 ${done[l.title] ? "opacity-70" : ""}`}>
            <div className="flex items-start gap-4">
              <button onClick={() => toggle(l.title)} className="shrink-0 mt-1">{done[l.title] ? <CheckSquare className="w-5 h-5 text-gold"/> : <Square className="w-5 h-5 text-textMuted"/>}</button>
              <div>
                <h3 className={`font-display text-xl ${done[l.title] ? "line-through text-textMuted" : "text-cream"}`}>{l.title}</h3>
                <p className="text-cream/90 leading-relaxed mt-2">{l.body}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
