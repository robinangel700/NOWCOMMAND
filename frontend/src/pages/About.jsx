import { useEffect, useState } from "react";
import { api } from "../lib/api";

export default function About() {
  const [m, setM] = useState(null);
  useEffect(() => { api.get("/public/state").then(() => {}); }, []);
  // Manifesto requires auth in our setup; show static fallback if public
  useEffect(() => { (async () => {
    try { const r = await api.get("/community/feed"); setM(r.data.manifesto?.body_md); } catch (e) { console.error("Could not load manifesto", e); }
  })(); }, []);
  return (
    <div className="min-h-screen px-6 lg:px-10 py-24">
      <div className="max-w-3xl mx-auto">
        <div className="overline mb-4">THE MANIFESTO</div>
        <h1 className="font-display text-5xl md:text-7xl text-cream leading-none">What you carry must be received.</h1>
        <pre className="whitespace-pre-wrap font-display text-2xl md:text-3xl text-cream/90 leading-snug mt-12">{m || `The way in was never designed. Here, we design it.

The Collector learns stewardship. The Steward builds a house that stands. The Worldbuilder makes a path worthy of the work.

The right people know how to enter. The standard holds when you are not in the room.

— Robin Angel`}</pre>
      </div>
    </div>
  );
}
