import { Fragment, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Check, Database, FileCheck2, Loader2, Send, Trash2, TriangleAlert, User as UserIcon, X } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
<<<<<<< HEAD
import { DemoBadge, Field, PageHeader, ToneBadge } from "@/components/common";
import { apiDelete, apiGet, apiPatch, apiPost, apiPut, apiStream, errorMessage } from "@/lib/api";
=======
import { Field, PageHeader, ToneBadge } from "@/components/common";
import { apiDelete, apiGet, apiPatch, apiPost, apiStream, errorMessage } from "@/lib/api";
>>>>>>> Sanjay
import { inr } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useMe, useReference } from "@/hooks/useData";
import { cn } from "@/lib/utils";
import type { AssistantDraft, AssistantMessage, Me, Offer, Requirement, SellStoreIn, SellStoreOut } from "@/types/api";
import VoiceControls from "@/components/VoiceControls";
import type { VoiceControlsHandle } from "@/components/VoiceControls";
import { PhotoPicker } from "@/components/Photos";
import { RatingSummary } from "@/components/Reviews";

/* ------------------------------------------------------------------ Sell vs Store */
const SS_DEFAULT = { qty: "50", now: "1800", later: "2300", months: "3", rate: "45", transport: "4000", handling: "1500", wastage: "8" };

export function SellVsStore() {
  const { t } = useTranslation();
  const [v, setV] = useState(SS_DEFAULT);
  const n = (k: keyof typeof v) => Math.max(0, Number(v[k]) || 0);
  // Deterministic backend calculator (same one the AI assistant uses). Debounced so typing doesn't spam the API.
  const [debounced, setDebounced] = useState(v);
  useEffect(() => { const h = setTimeout(() => setDebounced(v), 250); return () => clearTimeout(h); }, [v]);
  const body: SellStoreIn = {
    qty_qtl: Math.max(0.01, Number(debounced.qty) || 0), price_now_per_qtl: Number(debounced.now) || 0,
    assumed_future_price_per_qtl: Number(debounced.later) || 0, storage_months: Math.min(24, Number(debounced.months) || 0),
    storage_rate_per_qtl_month: Number(debounced.rate) || 0, transport_cost: Number(debounced.transport) || 0,
    handling_cost: Number(debounced.handling) || 0, wastage_pct: Math.min(100, Number(debounced.wastage) || 0),
  };
  const calc = useQuery({ queryKey: ["calc", "sell-vs-store", body], queryFn: () => apiPost<SellStoreOut>("/calc/sell-vs-store", body), placeholderData: keepPreviousData });
  const c = calc.data;
  const r = { sellGross: c?.sell_now_gross ?? 0, sellNet: c?.sell_now_net ?? 0, storageCost: c?.storage_cost ?? 0, storeNet: c?.store_net ?? 0,
    lost: c?.wastage_qty_qtl ?? 0, diff: c?.difference ?? 0, breakeven: c?.breakeven_future_price_per_qtl ?? 0 };
  void n;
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
            {calc.isError && <div className="mt-1 text-xs text-destructive" data-testid="ss-error">{t("x.calcError")}</div>}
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

const humanTool = (n: string) => n.replace(/^(get|find|match|calculate)_/, "").replaceAll("_", " ");

function DraftCard({ msgId, idx, d }: { msgId: string; idx: number; d: AssistantDraft }) {
  const { t } = useTranslation();
  const ref = useReference();
  const qc = useQueryClient();
  const [busy, setBusy] = useState(false);
  const p = d.payload;
  const num = (k: string) => (typeof p[k] === "number" ? (p[k] as number) : null);
  const rows: [string, string][] = d.kind === "requirement"
    ? [[t("common.crop"), `${ref.crop(num("crop_id") ?? undefined)}${p.variety ? ` · ${p.variety}` : ""}${p.grade ? ` · ${p.grade}` : ""}`],
       [t("common.qtyKg"), `${num("required_qty_kg")?.toLocaleString("en-IN")} kg`],
       [t("common.pricePerQtl"), num("target_price_per_qtl") ? inr(num("target_price_per_qtl")!) : "—"],
       [t("common.district"), ref.district(num("delivery_district_id") ?? undefined)],
       ["📅", `${p.delivery_from} → ${p.delivery_to}`], ...(p.allow_collective ? [["👥", "Collective supply allowed"] as [string, string]] : [])]
    : [[t("common.qtyKg"), `${num("qty_kg")?.toLocaleString("en-IN")} kg`], [t("common.pricePerQtl"), inr(num("price_per_qtl") ?? 0)],
       ...(p.delivery_date ? [["📅", String(p.delivery_date)] as [string, string]] : []), ...(p.message ? [["✉", String(p.message)] as [string, string]] : [])];

  const mark = (status: "submitted" | "discarded", result_id?: string) =>
    apiPatch(`/assistant/messages/${msgId}/drafts/${idx}`, { status, result_id: result_id ?? null });
  const confirm = async () => {
    setBusy(true);
    try {
      const res = d.kind === "requirement" ? await apiPost<Requirement>("/requirements", p) : await apiPost<Offer>("/offers", p);
      await mark("submitted", res.id);
      toast.success(t("x.submitted"));
      await qc.invalidateQueries();
    } catch (e) { toast.error(errorMessage(e)); } finally { setBusy(false); }
  };
  const discard = async () => {
    setBusy(true);
    try { await mark("discarded"); await qc.invalidateQueries({ queryKey: ["assistant"] }); } catch (e) { toast.error(errorMessage(e)); } finally { setBusy(false); }
  };
  const link = d.result_id ? (d.kind === "requirement" ? "/app/requirements" : `/app/offers/${d.result_id}`) : null;
  return (
    <div className="mt-3 rounded-xl border border-[#F59E0B]/50 bg-white p-3 text-sm text-foreground" data-testid={`assistant-draft-${idx}`}>
      <div className="mb-2 flex items-center gap-2 font-semibold"><FileCheck2 className="size-4 text-[#B45309]" />
        {d.kind === "requirement" ? t("x.draftTitleRequirement") : t("x.draftTitleOffer")}</div>
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
        {rows.map(([k, v], i) => <Fragment key={i}><dt className="text-muted-foreground">{k}</dt><dd className="font-medium">{v}</dd></Fragment>)}
      </dl>
      {d.status === "pending" ? (
        <>
          <p className="mt-2 text-xs text-muted-foreground">{t("x.draftNote")}</p>
          <div className="mt-2 flex gap-2">
            <Button size="sm" onClick={() => void confirm()} disabled={busy} data-testid={`assistant-draft-confirm-${idx}`}>
              {busy ? <Loader2 className="size-4 animate-spin" /> : <Check className="size-4" />}{t("x.confirmSubmit")}</Button>
            <Button size="sm" variant="outline" onClick={() => void discard()} disabled={busy} data-testid={`assistant-draft-discard-${idx}`}><X className="size-4" />{t("x.discard")}</Button>
          </div>
        </>
      ) : (
        <div className="mt-2 flex items-center gap-2 text-xs" data-testid={`assistant-draft-status-${idx}`}>
          <ToneBadge tone={d.status === "submitted" ? "green" : "gray"}>{d.status === "submitted" ? t("x.submitted") : t("x.discarded")}</ToneBadge>
          {link && <Link to={link} className="font-medium text-primary hover:underline" data-testid={`assistant-draft-link-${idx}`}>{t("x.viewItem")}</Link>}
        </div>
      )}
    </div>
  );
}

export function Assistant() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const role = useMe().data?.role;
  const hist = useQuery({ queryKey: ["assistant"], queryFn: () => apiGet<AssistantMessage[]>("/assistant/messages") });
  const [live, setLive] = useState<{ q: string; a: string; tools: string[] } | null>(null);
  const [text, setText] = useState("");
  const [language,setLanguage]=useState<'en'|'mr'|'hi'>('en');
  const [reply,setReply]=useState<{id:string;text:string}|null>(null);
  const voiceControls=useRef<VoiceControlsHandle>(null);
  const [voiceInputBusy,setVoiceInputBusy]=useState(false);
  const replySequence=useRef(0);
  const [chatError,setChatError]=useState('');
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [hist.data, live]);

  const send = async (override?: string) => {
    const q = (override ?? text).trim();
    if (!q || live || voiceInputBusy) return;
    voiceControls.current?.prepareForResponse();
    setText(""); setChatError(''); setLive({ q, a: "", tools: [] });
    let answer='';let messageId='';let completed=false;
    try {
      await apiStream("/assistant/chat", { message: q, language }, (e) => {
        if (typeof e.delta === 'string') answer+=e.delta;
        if(e.done===true){completed=true;if(typeof e.message_id==='string')messageId=e.message_id;}
        if (typeof e.delta === "string") setLive((l) => (l ? { ...l, a: l.a + (e.delta as string) } : l));
        if (typeof e.tool === "string") setLive((l) => (l ? { ...l, tools: [...l.tools, e.tool as string] } : l));
        if (typeof e.error === "string") toast.error(e.error);
      });
    } catch (e) { setChatError(errorMessage(e)); setText(q); }
    await qc.invalidateQueries({ queryKey: ["assistant"] });
    setLive(null);
    if(answer&&completed)setReply({id:messageId||`reply-${++replySequence.current}`,text:answer});
  };
  const clear = useAction(() => apiDelete("/assistant/messages"),undefined,()=>{voiceControls.current?.stop();setReply(null);});
  const latestSaved=hist.data?.filter(m=>m.role==='assistant').at(-1);
  const readableReply=reply?.text??latestSaved?.content??'';
  const suggestions = role === "trader" ? ["aiSuggestT1", "aiSuggestT2", "aiSuggestT3"] : role === "storage_manager" ? ["aiSuggestM1", "aiSuggestM2", "aiSuggestM3"] : ["aiSuggest1", "aiSuggest2", "aiSuggest3"];
  type Row = { id: string; role: string; content: string; meta?: AssistantMessage["meta"]; liveTools?: string[] };
  const msgs: Row[] = [...(hist.data ?? []), ...(live ? [{ id: "live-q", role: "user", content: live.q }, { id: "live-a", role: "assistant", content: live.a, liveTools: live.tools }] : [])];

  return (
    <div className="flex h-[calc(100dvh-8rem)] flex-col">
      <PageHeader title={t("x.aiTitle")} sub={t("x.aiSub")} testid="assistant-header"
        action={<Button variant="outline" onClick={() => clear.mutate(undefined)} disabled={!hist.data?.length || !!live} data-testid="assistant-clear-button"><Trash2 className="size-4" />{t("x.clear")}</Button>} />
      <div className="mb-3 rounded-lg bg-[#E0F2FE] px-3 py-2 text-xs text-[#0C4A6E]" data-testid="assistant-rules-note">{t("x.aiRule")}</div>
      <VoiceControls ref={voiceControls} language={language} onLanguage={setLanguage} onTranscript={setText} response={readableReply} autoPlayId={reply?.id??''} busy={!!live} onInputBusyChange={setVoiceInputBusy}/>
      {chatError && <p role="alert" className="mb-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-900" data-testid="assistant-error">{chatError} Your question is kept below; you can retry.</p>}
      <div className="min-h-24 flex-1 space-y-3 overflow-y-auto rounded-xl border bg-card p-4" data-testid="assistant-messages">
        {msgs.length === 0 && (
          <div data-testid="assistant-empty">
            <p className="text-sm text-muted-foreground">{t("x.aiEmpty")}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {suggestions.map((k) => (
                <button key={k} type="button" disabled={voiceInputBusy} onClick={() => void send(t(`x.${k}`))} data-testid={`assistant-suggestion-${k}`}
                  className="rounded-full border bg-background px-3 py-1.5 text-sm transition-colors hover:border-primary hover:bg-[#F0F5EE]">{t(`x.${k}`)}</button>
              ))}
            </div>
          </div>
        )}
        {msgs.map((m) => {
          const tools = m.liveTools ?? m.meta?.tools ?? [];
          const pendingLive = m.id === "live-a" && !m.content;
          return (
            <div key={m.id} className={cn("flex gap-2", m.role === "user" && "flex-row-reverse")} data-testid={`assistant-msg-${m.role}-${m.id}`}>
              <span className={cn("grid size-8 shrink-0 place-items-center rounded-full", m.role === "user" ? "bg-primary text-primary-foreground" : "bg-[#DCFCE7] text-[#14532D]")}>
                {m.role === "user" ? <UserIcon className="size-4" /> : <Bot className="size-4" />}
              </span>
              <div className={cn("max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed", m.role === "user" ? "bg-primary text-primary-foreground" : "bg-muted")}>
                {m.role === "assistant" && tools.length > 0 && (
                  <div className="mb-2 flex flex-wrap items-center gap-1.5 text-[11px] text-muted-foreground" data-testid="assistant-sources">
                    <Database className="size-3.5" />{m.id === "live-a" && !m.content ? t("x.checking") : t("x.basedOn")}
                    {[...new Set(tools)].map((n) => <span key={n} className="rounded-full bg-background px-2 py-0.5">{humanTool(n)}</span>)}
                  </div>
                )}
                {pendingLive ? <span className="inline-flex items-center gap-2 text-muted-foreground"><Loader2 className="size-4 animate-spin" />{tools.length ? t("x.checking") : t("x.thinking")}</span> : <Md text={m.content} />}
                {(m.meta?.drafts ?? []).map((d, i) => <DraftCard key={i} msgId={m.id} idx={i} d={d} />)}
              </div>
            </div>
          );
        })}
        <div ref={end} />
      </div>
      <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); void send(); }}>
        <Input value={text} onChange={(e) => setText(e.target.value)} placeholder={t("x.aiPlaceholder")} maxLength={2000} className="h-11" data-testid="assistant-input" />
        <Button type="submit" className="h-11" disabled={!text.trim() || !!live || voiceInputBusy} data-testid="assistant-send-button"><Send className="size-4" />{t("x.send")}</Button>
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
    full_name: me.full_name ?? "", phone: me.phone ?? "", gstin: me.trader_gstin ?? "",
    ...Object.fromEntries(fields.map((f) => { const val = me.details?.[f.k]; return [f.k, Array.isArray(val) ? val.join(", ") : String(val ?? "")]; })),
  }) as Record<string, string>;
  const [f, setF] = useState<Record<string, string>>(init);
  const [photos,setPhotos]=useState<string[]>(Array.isArray(me.details.photos) ? me.details.photos : []);
  const photoSave=useAction(()=>apiPost<Me>('/me/photos',{photos}),'Profile photos saved');
  const save = useAction((body: object) => apiPatch<Me>("/me", body), t("x.saved"));
  const retryGstin = useAction(() => apiPost<Me>("/me/trader/gstin/retry"));
  const updateGstin = useAction((body: { gstin: string }) => apiPut<Me>("/me/trader/gstin", body));
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const details = Object.fromEntries(fields.map((d) => [d.k, d.list ? f[d.k].split(",").map((x) => x.trim()).filter(Boolean)
      : d.k === "capacity_tonnes" ? (f[d.k] ? Number(f[d.k]) : null) : f[d.k].trim() || null]));
    save.mutate({ full_name: f.full_name.trim(), phone: f.phone.trim(), language: i18n.language === "mr" ? "mr" : "en", details });
  };
  return (
    <div className="max-w-3xl">
      <PageHeader title={t("x.profTitle")} sub={t("x.profSub")} testid="profile-header" />
      <div className="mb-4 rounded-xl border bg-card p-4"><RatingSummary subjectId={me.id}/><PhotoPicker photos={photos} onChange={setPhotos} id="profile"/><Button className="mt-2" size="sm" data-testid="profile-save-photos" disabled={photoSave.isPending} onClick={()=>photoSave.mutate(undefined)}>Save profile photos</Button></div>
      <div className="mb-4 grid gap-3 rounded-xl border bg-card p-4 text-sm sm:grid-cols-3">
        <div><div className="text-xs text-muted-foreground">{t("x.accountType")}</div><div className="font-semibold" data-testid="profile-role">{me.role ? t(`role.${me.role}`) : "—"}</div></div>
        <div><div className="text-xs text-muted-foreground">{t("x.email")}</div><div className="truncate font-semibold" data-testid="profile-email">{me.email ?? "—"}</div></div>
        <div><div className="text-xs text-muted-foreground">{t("common.district")}</div><div className="font-semibold" data-testid="profile-district">{ref.district(me.district_id ?? undefined)}</div></div>
        {me.role === "trader" && <div className="flex flex-wrap items-center gap-3 sm:col-span-3"><ToneBadge tone={me.trader_verification === "verified" ? "green" : me.trader_verification === "invalid" ? "red" : "amber"} testid="profile-verification">{t(`status.${me.trader_verification ?? "pending"}`)}</ToneBadge><span className="text-xs text-muted-foreground" data-testid="profile-gstin-verification-note">{me.trader_verification_note ?? (me.trader_verification === "verified" ? "Verified through an administrative exception; no GST provider result is recorded." : "GSTIN verification is pending.")}</span>{me.trader_verification !== "verified" && me.trader_verification !== "invalid" && <Button size="sm" variant="outline" onClick={() => retryGstin.mutate(undefined)} disabled={retryGstin.isPending} data-testid="profile-gstin-retry-button">Retry GST verification</Button>}</div>}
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
        {me.role === "trader" && <div className="sm:col-span-2"><Field label={t("onboarding.gstin")}><div className="flex gap-2"><Input value={f.gstin} maxLength={15} onChange={(e) => setF({ ...f, gstin: e.target.value.toUpperCase() })} data-testid="profile-gstin-input" /><Button type="button" variant="outline" onClick={() => updateGstin.mutate({ gstin: f.gstin })} disabled={updateGstin.isPending} data-testid="profile-gstin-update-button">Update GSTIN</Button></div></Field></div>}
        <div className="sm:col-span-2"><Button type="submit" disabled={save.isPending} data-testid="profile-save-button">{t("x.save")}</Button></div>
      </form>
    </div>
  );
}
