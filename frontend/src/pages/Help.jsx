import { useState } from "react";
import { Link } from "react-router-dom";
import { Search, MessageCircle, BookOpen, Users, Mail } from "lucide-react";

export default function Help() {
  const [step, setStep] = useState(0);
  return (
    <div className="min-h-screen px-4 sm:px-6 lg:px-10 py-16">
      <div className="max-w-3xl mx-auto">
        <div className="overline mb-3">SUPPORT</div>
        <h1 className="font-display text-4xl sm:text-5xl md:text-6xl text-cream">Ask plainly. Be answered plainly.</h1>
        <p className="text-textMuted mt-4 max-w-2xl">Begin with the questions below. Most matters are settled there, and anything left can be written to Robin directly.</p>

        <div className="mt-12 space-y-4">
          <Link to="/faq" className="block panel p-6 hover:border-borderGoldHi" data-testid="help-faq">
            <div className="flex items-center gap-4">
              <BookOpen className="w-6 h-6 text-gold"/>
              <div className="flex-1">
                <h3 className="font-display text-2xl text-cream">1. Read the questions</h3>
                <p className="text-textMuted text-sm mt-1">The roads, the price, pause and leaving, privacy, and bringing a Keeper, all stated plainly.</p>
              </div>
            </div>
          </Link>
          <Link to="/community" className="block panel p-6 hover:border-borderGoldHi" data-testid="help-community">
            <div className="flex items-center gap-4">
              <Users className="w-6 h-6 text-gold"/>
              <div className="flex-1">
                <h3 className="font-display text-2xl text-cream">2. Ask in the room</h3>
                <p className="text-textMuted text-sm mt-1">Keepers answer one another from their own houses, collections, and work.</p>
              </div>
            </div>
          </Link>
          <div className="block panel p-6">
            <div className="flex items-center gap-4">
              <Search className="w-6 h-6 text-gold"/>
              <div className="flex-1">
                <h3 className="font-display text-2xl text-cream">3. Read the terms</h3>
                <p className="text-textMuted text-sm mt-1">For price, renewal, and refund questions, see the <Link to="/legal/terms" className="text-gold hover:underline">Terms</Link> and <Link to="/legal/privacy" className="text-gold hover:underline">Privacy Policy</Link>.</p>
              </div>
            </div>
          </div>

          {step < 1 ? (
            <button data-testid="help-still-stuck" onClick={() => setStep(1)} className="btn-ghost mt-6">I have read these. I still need Robin.</button>
          ) : (
            <div className="panel p-6 border-gold/50 mt-6" data-testid="help-email-block">
              <Mail className="w-6 h-6 text-gold mb-3"/>
              <h3 className="font-display text-2xl text-cream">4. Write to Robin</h3>
              <p className="text-textMuted text-sm mt-2">Robin reads every message and answers in batches. For a billing matter, include the date and the amount.</p>
              <a href="mailto:robinangel700@gmail.com?subject=NOWCOMMAND%20support" className="btn-gold mt-4 inline-flex">robinangel700@gmail.com</a>
              <p className="text-textDim text-xs font-mono mt-3">Expect a reply within three working days.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
