import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { Crown, LogOut, Menu, X, Compass, Users, BookOpen, Bookmark, Sparkles, Settings as SettingsIcon, CreditCard, Hourglass, MessageCircle } from "lucide-react";
import { useAuth } from "../lib/auth";

export default function Shell({ children }) {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const [open, setOpen] = useState(false);

  const isAdmin = user?.role === "admin";
  const isMember = user?.tier === "full" || user?.tier === "foundational" || isAdmin;

  const memberLinks = [
    { to: "/dashboard", label: "Your Road", icon: Compass },
    { to: "/drops", label: "Teachings", icon: Sparkles },
    { to: "/vault", label: "Library", icon: BookOpen },
    { to: "/community", label: "The Room", icon: Users },
    { to: "/dm", label: "Messages", icon: MessageCircle },
    { to: "/notes", label: "Your Margin", icon: BookOpen },
    { to: "/stewardship", label: "Stewardship", icon: Crown },
    { to: "/profile", label: "Profile", icon: Compass },
  ];
  const adminLink = { to: "/admin", label: "Admin", icon: SettingsIcon };
  const links = isMember ? (isAdmin ? [...memberLinks, adminLink] : memberLinks) : [];

  return (
    <div className="App grain min-h-screen">
      <nav className="fixed top-0 inset-x-0 z-50 bg-void/90 backdrop-blur-md border-b border-borderGold">
        <div className="max-w-7xl mx-auto px-6 lg:px-10 flex items-center justify-between h-16">
          <Link to="/" data-testid="brand-link" className="flex items-center gap-3 group">
            <span aria-hidden="true" className="text-[22px] leading-none text-[#7E8B91] drop-shadow-[0_1px_0_rgba(255,255,255,0.9)]">⚜</span>
            <span className="brand-wordmark text-[30px] text-cream group-hover:text-gold transition-colors">NOWCOMMAND</span>
            <span className="hidden md:inline overline text-[10px] tracking-[0.4em] ml-2">ROBIN ANGEL</span>
          </Link>

          <div className="hidden lg:flex items-center gap-1">
            {user ? (
              <>
                {links.map((l) => (
                  <Link
                    key={l.to}
                    to={l.to}
                    data-testid={`nav-${l.label.toLowerCase()}`}
                    className={`px-3 py-2 text-[19px] font-display font-bold tracking-wide transition-colors ${
                      loc.pathname.startsWith(l.to) ? "text-gold" : "text-textMuted hover:text-cream"
                    }`}
                  >
                    {l.label}
                  </Link>
                ))}
                <button
                  data-testid="logout-button"
                  onClick={() => { logout(); nav("/"); }}
                  className="ml-3 text-textMuted hover:text-gold flex items-center gap-2 text-[19px] font-display font-bold tracking-wide"
                >
                  <LogOut className="w-4 h-4" /> Logout
                </button>
              </>
            ) : (
              <>
                <Link to="/blog" data-testid="nav-blog" className="px-3 py-2 text-[19px] font-display font-bold tracking-wide text-textMuted hover:text-cream">Essays</Link>
                <Link to="/testimonials" data-testid="nav-testimonies" className="px-3 py-2 text-[19px] font-display font-bold tracking-wide text-textMuted hover:text-cream">Witnesses</Link>
                <Link to="/about" data-testid="nav-about" className="px-3 py-2 text-[19px] font-display font-bold tracking-wide text-textMuted hover:text-cream">Manifesto</Link>
                <Link to="/pricing" data-testid="nav-pricing" className="px-3 py-2 text-[19px] font-display font-bold tracking-wide text-textMuted hover:text-cream">The Price</Link>
                <Link to="/login" data-testid="nav-login" className="px-3 py-2 text-[19px] font-display font-bold tracking-wide text-textMuted hover:text-cream">Sign in</Link>
                <Link to="/pricing" data-testid="nav-cta" className="btn-gold btn-sm ml-2">Enter the room</Link>
              </>
            )}
          </div>
          <button data-testid="mobile-menu-toggle" className="lg:hidden text-cream" onClick={() => setOpen(!open)}>
            {open ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
        {open && (
          <div className="lg:hidden border-t border-borderGold bg-void">
            <div className="px-6 py-4 flex flex-col gap-3">
              {user ? (
                <>
                  {links.map((l) => (
                    <Link key={l.to} to={l.to} onClick={() => setOpen(false)} className="text-textMuted hover:text-gold text-[22px] font-display font-bold tracking-wide">{l.label}</Link>
                  ))}
                  <button data-testid="mobile-logout" onClick={() => { logout(); nav("/"); setOpen(false); }} className="text-left text-textMuted hover:text-gold text-[22px] font-display font-bold tracking-wide">Logout</button>
                </>
              ) : (
                <>
                  <Link to="/blog" onClick={() => setOpen(false)} className="text-textMuted hover:text-gold text-[22px] font-display font-bold tracking-wide">Essays</Link>
                  <Link to="/about" onClick={() => setOpen(false)} className="text-textMuted hover:text-gold text-[22px] font-display font-bold tracking-wide">Manifesto</Link>
                  <Link to="/pricing" onClick={() => setOpen(false)} className="text-textMuted hover:text-gold text-[22px] font-display font-bold tracking-wide">The Price</Link>
                  <Link to="/login" onClick={() => setOpen(false)} className="text-textMuted hover:text-gold text-[22px] font-display font-bold tracking-wide">Sign in</Link>
                </>
              )}
            </div>
          </div>
        )}
      </nav>
      <main className="pt-16 relative z-10">{children}</main>
      <footer className="border-t border-borderGold mt-32 py-12 px-6 lg:px-10 relative z-10">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row md:items-center md:justify-between gap-6">
          <div className="flex items-center gap-3">
            <span aria-hidden="true" className="text-lg leading-none text-[#7E8B91]">⚜</span>
            <span className="brand-wordmark text-[26px] text-cream">NOWCOMMAND</span>
            <span className="overline text-[10px]">Robin Angel</span>
          </div>
          <p className="font-display font-bold text-[19px] tracking-wide text-textDim">What you carry must be received. The way in, designed.</p>
        </div>
        <div className="max-w-7xl mx-auto mt-8 flex flex-wrap gap-x-6 gap-y-2 text-[11px] font-mono uppercase tracking-[0.25em] text-textDim">
          <Link to="/faq" className="hover:text-gold">Questions</Link>
          <Link to="/help" className="hover:text-gold">Support</Link>
          <Link to="/legal/privacy" className="hover:text-gold">Privacy</Link>
          <Link to="/legal/terms" className="hover:text-gold">Terms</Link>
          <Link to="/legal/disclaimer" className="hover:text-gold">Disclaimer</Link>
          <Link to="/legal/cookies" className="hover:text-gold">Cookies</Link>
          <span className="ml-auto">© Robin Angel LLC</span>
        </div>
      </footer>
    </div>
  );
}
