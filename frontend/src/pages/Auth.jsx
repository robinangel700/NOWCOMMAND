import { useState, useEffect } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { useAuth } from "../lib/auth";
import { Hourglass } from "lucide-react";

export default function Auth({ mode = "login" }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const { login, signup } = useAuth();
  const nav = useNavigate();
  const [params] = useSearchParams();
  const plan = params.get("plan");

  // Capture affiliate referral code from URL on signup page
  useEffect(() => {
    const ref = params.get("ref");
    if (ref) {
      sessionStorage.setItem("affiliate_ref", ref.trim().toUpperCase());
    }
  }, [params]);

  const onSubmit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      if (mode === "login") await login(email, password);
      else {
        const ref = sessionStorage.getItem("affiliate_ref") || undefined;
        await signup(email, password, name, ref);
      }
      toast.success(mode === "login" ? "Welcome back to the room" : "Your account is made. The price and terms come next.");
      if (plan) nav(`/pricing?auto=${plan}`); else nav("/dashboard");
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Something went wrong");
    } finally { setBusy(false); }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-6">
      <div className="w-full max-w-md">
        <div className="flex items-center gap-3 mb-8">
          <Hourglass className="w-5 h-5 text-gold animate-glow" />
          <div className="overline">NOWCOMMAND</div>
        </div>
        <h1 className="font-display text-5xl text-cream leading-none mb-3">{mode === "login" ? "Return to the room" : "Begin with your road"}</h1>
        <p className="text-textMuted mb-4">{mode === "login" ? "Your road, your margin, and the Saturday teachings are where you left them." : "Make your account. The price and the terms are stated plainly before any payment."}</p>
        {plan && (
          <div className="mb-6 rounded border border-gold/20 bg-gold/5 p-4 text-sm text-cream">
            {mode === "login"
              ? "After signing in, you will be taken to Stripe to complete payment. Your seat opens when payment is confirmed."
              : "After your account is made, you will be taken to Stripe to complete payment. Nothing is charged before that step."}
          </div>
        )}
        <form onSubmit={onSubmit} className="space-y-6">
          {mode === "signup" && (
            <div>
              <label className="overline">YOUR NAME</label>
              <input data-testid="auth-name" value={name} onChange={(e) => setName(e.target.value)} placeholder="Your full name" required />
            </div>
          )}
          <div>
            <label className="overline">EMAIL</label>
            <input data-testid="auth-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="your@email.com" required />
          </div>
          <div>
            <label className="overline">PASSWORD</label>
            <input data-testid="auth-password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" minLength={6} required />
          </div>
          <button data-testid="auth-submit" type="submit" disabled={busy} className="btn-gold w-full justify-center disabled:opacity-60">
            {busy ? "Working..." : mode === "login" ? "Sign in" : "Make my account"}
          </button>
        </form>
        <div className="mt-8 text-sm text-textMuted">
          {mode === "login" ? (
            <>No account yet? <Link to="/signup" data-testid="auth-switch" className="text-gold hover:underline">Begin here</Link></>
          ) : (
            <>Already a member? <Link to="/login" data-testid="auth-switch" className="text-gold hover:underline">Sign in</Link></>
          )}
        </div>
      </div>
    </div>
  );
}
