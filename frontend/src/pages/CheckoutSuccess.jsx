import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Hourglass, Download, Check } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { toast } from "sonner";

export default function CheckoutSuccess() {
  const [params] = useSearchParams();
  const [status, setStatus] = useState("polling");
  const [tx, setTx] = useState(null);
  const { refresh, user } = useAuth();
  const nav = useNavigate();
  const sessionId = params.get("session_id");

  useEffect(() => {
    if (!sessionId) { nav("/"); return; }
    let attempts = 0;
    const poll = async () => {
      try {
        const { data } = await api.get(`/checkout/status/${sessionId}`);
        setTx(data);
        if (data.payment_status === "paid") {
          setStatus("paid");
          await refresh();
          return;
        }
        if (data.status === "expired") { setStatus("expired"); return; }
        if (attempts++ < 10) setTimeout(poll, 2000);
        else setStatus("timeout");
      } catch (e) {
        if (attempts++ < 10) setTimeout(poll, 2500);
        else setStatus("error");
      }
    };
    poll();
  }, [sessionId, refresh, nav]);

  const downloadPDF = async () => {
    try {
      const resp = await api.get("/downloads/the_way_in", { responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([resp.data], { type: "application/pdf" }));
      const a = document.createElement("a");
      a.href = url;
      a.download = "NOWCOMMAND_The_Way_In.pdf";
      a.click();
      window.URL.revokeObjectURL(url);
      toast.success("The Way In is downloading");
    } catch (e) { console.error("PDF download failed", e); toast.error("Could not download — try the dashboard"); }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-6 py-32">
      <div className="max-w-2xl w-full">
        {status === "polling" && (
          <div className="text-center">
            <Hourglass className="w-8 h-8 text-gold animate-glow mx-auto mb-6" />
            <h1 className="font-display text-4xl text-cream">Opening your seat…</h1>
            <p className="text-textMuted mt-3">Stripe is confirming your payment. This takes a few seconds.</p>
          </div>
        )}
        {status === "paid" && tx && (
          <div className="panel p-10 animate-fade-up" data-testid="checkout-success-panel">
            <div className="overline mb-4">WELCOME TO THE ROOM</div>
            <h1 className="font-display text-5xl text-cream leading-none">Your seat is open.</h1>
            <p className="text-textMuted mt-4 leading-relaxed">
              Your two books, <em>The Way In</em> and <em>The House That Holds</em>, are ready to download.
              A welcome note has also been sent to <span className="text-cream">{user?.email}</span>.
            </p>
            <div className="gold-line my-8" />
            <div className="flex flex-wrap gap-4">
              <button data-testid="download-pdf-now" onClick={downloadPDF} className="btn-gold"><Download className="w-4 h-4" /> The Way In</button>
              <button data-testid="download-book-now" onClick={async () => {
                try {
                  const resp = await api.get("/downloads/welcome_book", { responseType: "blob" });
                  const url = window.URL.createObjectURL(new Blob([resp.data], { type: "application/pdf" }));
                  const a = document.createElement("a"); a.href = url; a.download = "NOWCOMMAND_The_House_That_Holds.pdf"; a.click(); window.URL.revokeObjectURL(url);
                  toast.success("The House That Holds is downloading");
                } catch (e) { console.error("Book download failed", e); toast.error("Could not download"); }
              }} className="btn-ghost"><Download className="w-4 h-4" /> The House That Holds</button>
              <button data-testid="go-dashboard" onClick={() => nav("/dashboard")} className="btn-ghost">Enter your dashboard</button>
            </div>
            <ul className="mt-10 space-y-3 text-sm text-textMuted">
              {["Choose your road in your dashboard.","Read the manifesto and the house rules.","Read the first teaching on your road and write one private note.","On Saturday, the next teaching will be placed in the room."].map((s) => (
                <li key={s} className="flex gap-3"><Check className="w-4 h-4 text-gold mt-0.5"/>{s}</li>
              ))}
            </ul>
          </div>
        )}
        {(status === "expired" || status === "timeout" || status === "error") && (
          <div className="text-center">
            <h1 className="font-display text-4xl text-cream">Your payment was not confirmed.</h1>
            <p className="text-textMuted mt-3">Nothing more will be charged from this attempt. Return to the pricing page when you are ready, or write to Robin if a charge appears.</p>
            <button onClick={() => nav("/pricing")} className="btn-gold mt-6">Return to the price</button>
          </div>
        )}
      </div>
    </div>
  );
}
