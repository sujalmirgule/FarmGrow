import { useEffect, useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Send, Trash2, TriangleAlert, User as UserIcon } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { DemoBadge, Field, PageHeader, ToneBadge } from "@/components/common";
import { apiDelete, apiGet, apiPatch, apiStream, errorMessage } from "@/lib/api";
import { inr } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useMe, useReference } from "@/hooks/useData";
import { cn } from "@/lib/utils";
import type { AssistantMessage, Me } from "@/types/api";

/* ------------------------------------------------------------------ Sell vs Store */
const SS_DEFAULT = { qty: "50", now: "1800", later: "2300", months: "3", rate: "45", transport: "4000", handling: "1500", wastage: "8" };

export function SellVsStore() {
  const { t } = useTranslation();
  const [v, setV] = useState(SS_DEFAULT);
  const n = (k: keyof typeof v) => Math.max(0, Number(v[k]) || 0);
  const r = useMemo(() => {
    const qty = n("qty"), wastage = Math.min(n("wastage"), 100);
    const sellGross = qty * n("now");
    const sellNet = sellGross - n("transport");
    const keptQty = qty * (1 - wastage / 100);
    const storeGross = keptQty * n("later");
    const storageCost = qty * n("rate") * n("months");
    const storeNet = storeGross - storageCost - n("transport") - n("handling");
    const breakeven = keptQty > 0 ? (sellNet + storageCost + n("transport") + n("handling")) / keptQty : 0;
    return { sellGross, sellNet, storeGross, storageCost, storeNet, lost: qty - keptQty, diff: storeNet - sellNet, breakeven };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [v]);
  const field = (k: keyof typeof v, label: string, max?: number) => (
    <Field label={label}>
      <Input type="number" min="0" max={max} step="any" value={v[k]} onChange={(e) => setV({ ...v, [k]: e.target.value })} data-testid={`ss-${k}-input`} />
    </Field>
  );
  const better = r.diff > 0;
  return (
    <div>
      <PageHeader title={t("x.ssTitle")} sub={t("x.ssSub")} testid="sell-vs-store-header"
        action={<Button variant="outline" onClick={() => setV(SS_DEFAULT)} data-testid="ss-reset-button">{t("x.reset")}</Button>} />
      <div className="mb-5 flex gap-2 rounded-lg border border-[#F59E0B]/40 bg-[#FFFBEB] px-3 py-2 text-sm text-[#78350F]" data-testid="ss-assumption-note">
        <TriangleAlert className="mt-0.5 size-4 shrink-0" />{t("x.ssAssume")}
      </div>
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="grid gap-4 rounded-xl border bg-card p-5 sm:grid-cols-2 lg:col-span-7">
          {field("qty", t("x.qty"))}{field("now", t("x.priceNow"))}
          {field("later", t("x.priceLater"))}{field("months", t("x.months"))}
          {field("rate", t("x.rate"))}{field("wastage", t("x.wastage"), 100)}
          {field("transport", t("x.transport"))}{field("handling", t("x.handling"))}
        </div>
        <div className="space-y-4 lg:col-span-5">
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-xl border bg-card p-4" data-testid="ss-sell-now-card">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{t("x.sellNow")}</div>
              <div className="mt-2 font-heading text-2xl font-bold tabular-nums" data-testid="ss-sell-net">{inr(r.sellNet)}</div>
              <div className="mt-1 text-xs text-muted-foreground">{t("x.gross")} {inr(r.sellGross)} − {t("x.transport").split(" (")[0]}</div>
            </div>
            <div className="rounded-xl border bg-card p-4" data-testid="ss-store-card">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{t("x.store")}</div>
              <div className="mt-2 font-heading text-2xl font-bold tabular-nums" data-testid="ss-store-net">{inr(r.storeNet)}</div>
              <div className="mt-1 text-xs text-muted-foreground">{t("x.storageCost")} {inr(r.storageCost)} · {t("x.lost")} {r.lost.toFixed(1)}</div>
            </div>
          </div>
          <div className={cn("rounded-xl p-4", better ? "bg-[#DCFCE7] text-[#14532D]" : "bg-[#FEE2E2] text-[#7F1D1D]")} data-testid="ss-verdict">
            <div className="text-sm">{better ? t("x.better") : t("x.worse")}</div>
            <div className="font-heading text-2xl font-bold tabular-nums">{inr(Math.abs(r.diff))}</div>
          </div>
          <div className="rounded-xl border bg-card p-4 text-sm" data-testid="ss-breakeven">
            {t("x.breakeven")}: <span className="font-semibold tabular-nums">{inr(r.breakeven)}{t("unit.perQtl")}</span>
          </div>
          <p className="text-xs text-muted-foreground">{t("common.disclaimer")}</p>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ AI Assistant */
// Minimal markdown: **bold** and "# " headings; everything else stays plain text (no HTML injection).
function Md({ text }: { text: string }) {
  return (
    <>
      {text.split("\n").map((line, i) => {
        const heading = /^#{1,4}\s+/.test(line);
        const parts = line.replace(/^#{1,4}\s+/, "").split("**");
        return (
          <div key={i} className={cn(heading && "mt-1 font-semibold", !line.trim() && "h-2")}>
            {parts.map((p, j) => (j % 2 ? <strong key={j}>{p}</strong> : <span key={j}>{p}</span>))}
          </div>
        );
      })}
    </>
  );
}

export function Assistant() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const hist = useQuery({ queryKey: ["assistant"], queryFn: () => apiGet<AssistantMessage[]>("/assistant/messages") });
  const [live, setLive] = useState<{ q: string; a: string } | null>(null);
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [hist.data, live]);

  const send = async () => {
    const q = text.trim();
    if (!q || live) return;
    setText(""); setLive({ q, a: "" });
    try {
      await apiStream("/assistant/chat", { message: q }, (e) => {
        if (typeof e.delta === "string") setLive((l) => (l ? { ...l, a: l.a + (e.delta as string) } : l));
        if (typeof e.error === "string") toast.error(e.error);
      });
    } catch (e) { toast.error(errorMessage(e)); }
    await qc.invalidateQueries({ queryKey: ["assistant"] });
    setLive(null);
  };
  const clear = useAction(() => apiDelete("/assistant/messages"));
  const msgs = [...(hist.data ?? []), ...(live ? [{ id: "live-q", role: "user", content: live.q }, { id: "live-a", role: "assistant", content: live.a || t("x.thinking") }] : [])];

  return (
    <div className="flex h-[calc(100dvh-8rem)] flex-col">
      <PageHeader title={t("x.aiTitle")} sub={t("x.aiSub")} testid="assistant-header"
        action={<Button variant="outline" onClick={() => clear.mutate(undefined)} disabled={!hist.data?.length || !!live} data-testid="assistant-clear-button"><Trash2 className="size-4" />{t("x.clear")}</Button>} />
      <div className="mb-3 rounded-lg bg-[#E0F2FE] px-3 py-2 text-xs text-[#0C4A6E]" data-testid="assistant-rules-note">{t("x.aiRule")}</div>
      <div className="flex-1 space-y-3 overflow-y-auto rounded-xl border bg-card p-4" data-testid="assistant-messages">
        {msgs.length === 0 && <p className="text-sm text-muted-foreground" data-testid="assistant-empty">{t("x.aiEmpty")}</p>}
        {msgs.map((m) => (
          <div key={m.id} className={cn("flex gap-2", m.role === "user" && "flex-row-reverse")} data-testid={`assistant-msg-${m.role}`}>
            <span className={cn("grid size-8 shrink-0 place-items-center rounded-full", m.role === "user" ? "bg-primary text-primary-foreground" : "bg-[#DCFCE7] text-[#14532D]")}>
              {m.role === "user" ? <UserIcon className="size-4" /> : <Bot className="size-4" />}
            </span>
            <div className={cn("max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed", m.role === "user" ? "bg-primary text-primary-foreground" : "bg-muted")}><Md text={m.content} /></div>
          </div>
        ))}
        <div ref={end} />
      </div>
      <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); void send(); }}>
        <Input value={text} onChange={(e) => setText(e.target.value)} placeholder={t("x.aiPlaceholder")} maxLength={2000} className="h-11" data-testid="assistant-input" />
        <Button type="submit" className="h-11" disabled={!text.trim() || !!live} data-testid="assistant-send-button"><Send className="size-4" />{t("x.send")}</Button>
      </form>
    </div>
  );
}

/* ------------------------------------------------------------------ Profile */
const DETAIL_FIELDS: Record<string, { k: string; label: string; list?: boolean; textarea?: boolean }[]> = {
  farmer: [{ k: "pincode", label: "pincode" }, { k: "main_crops", label: "mainCrops", list: true }],
  trader: [{ k: "business_type", label: "businessType" }, { k: "city", label: "city" }, { k: "commodities", label: "commodities", list: true }, { k: "address", label: "address", textarea: true }],
  storage_manager: [{ k: "facility_name", label: "facilityName" }, { k: "storage_type", label: "storageType" }, { k: "city", label: "city" },
    { k: "supported_commodities", label: "supported", list: true }, { k: "capacity_tonnes", label: "capacity" }, { k: "address", label: "address", textarea: true }],
  admin: [],
};

export function Profile() {
  const { t, i18n } = useTranslation();
  const me = useMe().data!;
  const ref = useReference();
  const fields = DETAIL_FIELDS[me.role ?? "admin"];
  const init = () => ({
    full_name: me.full_name ?? "", phone: me.phone ?? "",
    ...Object.fromEntries(fields.map((f) => { const val = me.details?.[f.k]; return [f.k, Array.isArray(val) ? val.join(", ") : String(val ?? "")]; })),
  }) as Record<string, string>;
  const [f, setF] = useState<Record<string, string>>(init);
  const save = useAction((body: object) => apiPatch<Me>("/me", body), t("x.saved"));
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const details = Object.fromEntries(fields.map((d) => [d.k, d.list ? f[d.k].split(",").map((x) => x.trim()).filter(Boolean)
      : d.k === "capacity_tonnes" ? (f[d.k] ? Number(f[d.k]) : null) : f[d.k].trim() || null]));
    save.mutate({ full_name: f.full_name.trim(), phone: f.phone.trim(), language: i18n.language === "mr" ? "mr" : "en", details });
  };
  return (
    <div className="max-w-3xl">
      <PageHeader title={t("x.profTitle")} sub={t("x.profSub")} testid="profile-header" />
      {me.is_demo && <div className="mb-4 flex items-center gap-2 rounded-lg bg-[#FFFBEB] px-3 py-2 text-sm text-[#78350F]" data-testid="profile-demo-note"><DemoBadge />{t("x.demoAccount")}</div>}
      <div className="mb-4 grid gap-3 rounded-xl border bg-card p-4 text-sm sm:grid-cols-3">
        <div><div className="text-xs text-muted-foreground">{t("x.accountType")}</div><div className="font-semibold" data-testid="profile-role">{me.role ? t(`role.${me.role}`) : "—"}</div></div>
        <div><div className="text-xs text-muted-foreground">{t("x.email")}</div><div className="truncate font-semibold" data-testid="profile-email">{me.email ?? "—"}</div></div>
        <div><div className="text-xs text-muted-foreground">{t("common.district")}</div><div className="font-semibold" data-testid="profile-district">{ref.district(me.district_id ?? undefined)}</div></div>
        {me.role === "trader" && <div className="sm:col-span-3"><ToneBadge tone={me.trader_verification === "verified" ? "green" : "amber"} testid="profile-verification">{t(`status.${me.trader_verification ?? "pending"}`)}</ToneBadge></div>}
      </div>
      <form onSubmit={submit} className="grid gap-4 rounded-xl border bg-card p-5 sm:grid-cols-2" data-testid="profile-form">
        <Field label={t("onboarding.fullName")}><Input required minLength={2} value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} data-testid="profile-name-input" /></Field>
        <Field label={t("onboarding.phone")}><Input required pattern="[6-9][0-9]{9}" value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} data-testid="profile-phone-input" /></Field>
        {fields.map((d) => (
          <Field key={d.k} label={t(`x.${d.label}`)} className={d.textarea ? "sm:col-span-2" : undefined}>
            {d.textarea
              ? <Textarea value={f[d.k]} onChange={(e) => setF({ ...f, [d.k]: e.target.value })} data-testid={`profile-${d.k}-input`} />
              : <Input value={f[d.k]} type={d.k === "capacity_tonnes" ? "number" : "text"} onChange={(e) => setF({ ...f, [d.k]: e.target.value })} data-testid={`profile-${d.k}-input`} />}
          </Field>
        ))}
        <div className="sm:col-span-2"><Button type="submit" disabled={save.isPending} data-testid="profile-save-button">{t("x.save")}</Button></div>
      </form>
    </div>
  );
}
