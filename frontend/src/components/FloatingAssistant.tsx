import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Loader2, MessageCircle, Minimize2, Send, Sparkles, X } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { apiGet, apiStream, errorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { AssistantMessage, Role } from "@/types/api";

const ROLE_PROMPT: Record<Exclude<Role, "admin">, string> = {
  farmer: "Ask about harvest plans, buyers, offers, storage or Sell vs Store.",
  trader: "Ask about requirements, harvest matches, negotiations or deliveries.",
  storage_manager: "Ask about capacity, bookings, active storage or review dates.",
};

export function FloatingAssistant({ role }: { role: Exclude<Role, "admin"> }) {
  const qc = useQueryClient();
  const history = useQuery({ queryKey: ["assistant"], queryFn: () => apiGet<AssistantMessage[]>("/assistant/messages") });
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [live, setLive] = useState<{ question: string; answer: string; thinking: boolean } | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  useEffect(() => { if (open) endRef.current?.scrollIntoView({ behavior: "smooth" }); }, [open, history.data, live]);
  const send = async () => {
    const question = text.trim();
    if (!question || live) return;
    setText("");
    setLive({ question, answer: "", thinking: true });
    try {
      await apiStream("/assistant/chat", { message: question }, (event) => {
        if (typeof event.delta === "string") setLive((current) => current ? { ...current, answer: current.answer + event.delta, thinking: false } : current);
        if (typeof event.tool === "string") setLive((current) => current ? { ...current, thinking: true } : current);
        if (typeof event.error === "string") throw new Error(event.error);
      });
      await qc.invalidateQueries({ queryKey: ["assistant"] });
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setLive(null);
    }
  };
  const rows = [...(history.data ?? []).slice(-8), ...(live ? [{ id: "live-question", role: "user", content: live.question }, { id: "live-answer", role: "assistant", content: live.answer }] : [])];
  return <div className="fixed bottom-4 right-4 z-50 sm:bottom-6 sm:right-6" data-testid="floating-assistant">
    {open && <section className="mb-3 flex h-[min(590px,calc(100dvh-6rem))] w-[calc(100vw-2rem)] max-w-sm flex-col overflow-hidden rounded-2xl border border-[#B8CEBD] bg-[#FBF9F4] shadow-[0_24px_60px_rgba(14,36,23,.24)]" data-testid="floating-assistant-panel" aria-label="FarmGrow text assistant">
      <header className="flex items-center gap-3 border-b border-[#D7E0D5] bg-[#163927] px-4 py-3 text-white"><span className="grid size-9 place-items-center rounded-xl bg-[#D96B27]"><Bot className="size-5" /></span><div className="min-w-0 flex-1"><p className="text-sm font-bold" data-testid="floating-assistant-title">FarmGrow Assistant</p><p className="text-xs text-[#C9DBCE]" data-testid="floating-assistant-mode">Text assistant · Marathi & English</p></div><button type="button" onClick={() => setOpen(false)} className="grid size-8 place-items-center rounded-md transition-colors hover:bg-white/10" aria-label="Minimize assistant" data-testid="floating-assistant-minimize"><Minimize2 className="size-4" /></button><button type="button" onClick={() => setOpen(false)} className="grid size-8 place-items-center rounded-md transition-colors hover:bg-white/10" aria-label="Close assistant" data-testid="floating-assistant-close"><X className="size-4" /></button></header>
      <div className="flex-1 space-y-3 overflow-y-auto p-4" data-testid="floating-assistant-messages">{rows.length === 0 && <div className="rounded-xl border border-[#D7E0D5] bg-white p-4 text-sm text-[#415A4B]" data-testid="floating-assistant-welcome"><Sparkles className="mb-2 size-4 text-[#D96B27]" />{ROLE_PROMPT[role]}<p className="mt-2 text-xs">Ask in Marathi or English. I use your authorized FarmGrow records and cite verified guidance when available.</p></div>}{rows.map((row) => <div key={row.id} className={cn("max-w-[90%] rounded-2xl px-3 py-2 text-sm leading-6", row.role === "user" ? "ml-auto bg-[#1A432F] text-white" : "bg-[#EAEFEA] text-[#12261A]")} data-testid={`floating-assistant-message-${row.role}`}>{row.content || (row.id === "live-answer" && live?.thinking ? <span className="inline-flex items-center gap-2 text-[#415A4B]"><Loader2 className="size-4 animate-spin" />Checking your records…</span> : "…")}</div>)}<div ref={endRef} /></div>
      <form className="flex gap-2 border-t border-[#D7E0D5] bg-white p-3" onSubmit={(event) => { event.preventDefault(); void send(); }}><Input value={text} onChange={(event) => setText(event.target.value)} placeholder="Ask in Marathi or English…" maxLength={2000} disabled={!!live} data-testid="floating-assistant-input" /><Button type="submit" size="icon" disabled={!text.trim() || !!live} aria-label="Send assistant message" data-testid="floating-assistant-send"><Send className="size-4" /></Button></form>
    </section>}
    <Button type="button" onClick={() => setOpen((value) => !value)} className="ml-auto grid size-13 rounded-full bg-[#D96B27] p-0 text-white shadow-[0_10px_28px_rgba(217,107,39,.35)] transition-[background-color,transform] hover:-translate-y-0.5 hover:bg-[#BC541B]" aria-label={open ? "Hide assistant" : "Open FarmGrow assistant"} data-testid="floating-assistant-toggle">{open ? <X className="size-5" /> : <MessageCircle className="size-5" />}</Button>
  </div>;
}