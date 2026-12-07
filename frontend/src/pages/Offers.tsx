import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Button, buttonVariants } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Disclaimer, EmptyState, Field, PageHeader, StatusBadge } from "@/components/common";
import { apiGet, apiPost, apiPatch } from "@/lib/api";
import { ReviewButton } from "@/components/Reviews";
import Conversation from "@/components/Conversation";
import { fmtDate, fmtDateTime, inr, qtl } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useMe, useReference } from "@/hooks/useData";
import { cn } from "@/lib/utils";
import { MediaGallery } from "@/components/MediaGallery";
import type { Deal, Offer } from "@/types/api";

export function Offers() {
  const { t } = useTranslation();
  const ref = useReference();
  const me = useMe().data;
  const q = useQuery({ queryKey: ["offers"], queryFn: () => apiGet<Offer[]>("/offers") });
  return (
    <div>
      <PageHeader title={t("offer.title")} sub={t("offer.sub")} />
      <div className="space-y-3">
        {q.data?.length === 0 && <EmptyState />}
        {q.data?.map((o) => (
          <Link key={o.id} to={`/app/offers/${o.id}`} data-testid={`offer-row-${o.id}`}
            className="flex flex-col gap-2 rounded-xl border bg-card p-4 transition-colors hover:bg-muted/50 sm:flex-row sm:items-center">
            <div className="flex-1">
              <div className="flex flex-wrap items-center gap-2"><span className="font-heading font-semibold">{ref.crop(o.crop_id)}</span><StatusBadge status={o.status} />
                {o.can_respond && <span className="rounded-full bg-[#B91C1C] px-2 py-0.5 text-[11px] font-bold text-white">!</span>}</div>
              <div className="text-sm text-muted-foreground">{t("offer.with")} {me?.id === o.farmer_id ? o.trader_name : o.farmer_name} · {o.latest ? `${qtl(o.latest.qty_kg)} @ ${inr(o.latest.price_per_qtl)}${t("unit.perQtl")}` : ""}</div>
            </div>
            <div className="text-xs text-muted-foreground">{fmtDateTime(o.updated_at)}</div>
          </Link>
        ))}
      </div>
    </div>
  );
}

export function OfferDetail() {
  const { id } = useParams();
  const { t } = useTranslation();
  const ref = useReference();
  const me = useMe().data;
  const q = useQuery({ queryKey: ["offer", id], queryFn: () => apiGet<Offer>(`/offers/${id}`) });
  const [qty, setQty] = useState("");
  const [price, setPrice] = useState("");
  const [msg, setMsg] = useState("");
  const act = useAction(({ path, body }: { path: string; body?: object }) => apiPost<Offer>(`/offers/${id}/${path}`, body));
  const o = q.data;
  if (q.isError) return <EmptyState text={t("common.unavailable")} />;
  if (!o) return <p className="text-sm text-muted-foreground">{t("common.loading")}</p>;
  const latest = o.latest!;
  const open = o.status === "pending" || o.status === "countered";
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <div className="lg:col-span-7">
        <PageHeader title={`${ref.crop(o.crop_id)} · ${me?.id === o.farmer_id ? o.trader_name : o.farmer_name}`} action={<StatusBadge status={o.status} testid="offer-status" />} />
<<<<<<< HEAD
        <MediaGallery images={o.listing_images} entityType="listing" entityId={o.listing_id} label="Listed produce photos" />
=======
        <div className="mb-4"><Conversation kind="offer" id={o.id}/></div>
>>>>>>> Sanjay
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-muted-foreground">{t("offer.history")}</h2>
        <ol className="space-y-3" data-testid="offer-history">
          {o.revisions.map((r) => {
            const mine = r.proposed_by === me?.id;
            return (
              <li key={r.id} className={cn("max-w-md rounded-xl border p-3", mine ? "ml-auto bg-[#F0F5EE]" : "bg-card")} data-testid={`offer-revision-${r.revision_no}`}>
                <div className="flex justify-between text-xs text-muted-foreground"><span>{mine ? t("offer.you") : (me?.id === o.farmer_id ? o.trader_name : o.farmer_name)} · {t("offer.rev", { n: r.revision_no })}</span><span>{fmtDateTime(r.created_at)}</span></div>
                <div className="mt-1 font-heading font-semibold">{qtl(r.qty_kg)} @ {inr(r.price_per_qtl)}{t("unit.perQtl")}</div>
                {r.delivery_date && <div className="text-xs">{t("offer.deliveryDate")}: {fmtDate(r.delivery_date)}</div>}
                {r.message && <p className="mt-1 text-sm">{r.message}</p>}
              </li>
            );
          })}
        </ol>
      </div>
      <div className="space-y-4 lg:col-span-5">
        <div className="rounded-xl border bg-card p-4">
          <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{t("offer.latest")}</div>
          <div className="mt-1 font-heading text-2xl font-bold" data-testid="offer-latest-terms">{qtl(latest.qty_kg)} @ {inr(latest.price_per_qtl)}</div>
          {o.expires_at && open && <div className="text-xs text-muted-foreground">{t("offer.expires")}: {fmtDateTime(o.expires_at)}</div>}
          {open && !o.can_respond && (
            <div className="mt-3 space-y-2"><p className="text-sm text-muted-foreground" data-testid="offer-waiting">{t("offer.waiting")}</p>
              <Button variant="outline" onClick={() => act.mutate({ path: "withdraw" })} disabled={act.isPending} data-testid="offer-withdraw-button">{t("offer.withdraw")}</Button></div>
          )}
          {o.can_respond && (
            <div className="mt-4 space-y-3">
              <p className="text-xs text-muted-foreground">{t("offer.acceptConfirm", { qty: qtl(latest.qty_kg), price: inr(latest.price_per_qtl) })}</p>
              <div className="flex gap-2">
                <Button onClick={() => act.mutate({ path: "accept" })} disabled={act.isPending} data-testid="offer-accept-button">{t("offer.accept")}</Button>
                <Button variant="outline" onClick={() => act.mutate({ path: "reject" })} disabled={act.isPending} data-testid="offer-reject-button">{t("offer.reject")}</Button>
              </div>
              <form className="space-y-3 border-t pt-3" onSubmit={(e) => { e.preventDefault(); act.mutate({ path: "counter", body: { qty_kg: Number(qty || latest.qty_kg), price_per_qtl: Number(price || latest.price_per_qtl), message: msg || null } }); setMsg(""); }}>
                <div className="font-semibold">{t("offer.counter")}</div>
                <div className="grid grid-cols-2 gap-2">
                  <Field label={t("common.qtyKg")}><Input type="number" min="1" placeholder={String(latest.qty_kg)} value={qty} onChange={(e) => setQty(e.target.value)} data-testid="counter-qty-input" /></Field>
                  <Field label={t("common.pricePerQtl")}><Input type="number" min="1" placeholder={String(latest.price_per_qtl)} value={price} onChange={(e) => setPrice(e.target.value)} data-testid="counter-price-input" /></Field>
                </div>
                <Textarea placeholder={t("offer.message")} value={msg} onChange={(e) => setMsg(e.target.value)} data-testid="counter-message-input" />
                <Button type="submit" variant="secondary" disabled={act.isPending} data-testid="counter-submit-button">{t("offer.counter")}</Button>
              </form>
            </div>
          )}
          {o.status === "accepted" && <Link to="/app/deals" className={buttonVariants({ className: "mt-3" })} data-testid="offer-view-deals">{t("nav.deals")}</Link>}
        </div>
        <Disclaimer />
      </div>
    </div>
  );
}

export function Deals() {
  const { t } = useTranslation();
  const ref = useReference();
  const me = useMe().data;
  const q = useQuery({ queryKey: ["deals"], queryFn: () => apiGet<Deal[]>("/deals") });
  const progress=useAction(({id,status}:{id:string;status:string})=>apiPatch(`/deals/${id}/status`,{status}));
  return (
    <div>
      <PageHeader title={t("deal.title")} sub={t("deal.sub")} />
      <Disclaimer />
      <div className="mt-4 space-y-3">
        {q.data?.length === 0 && <EmptyState />}
        {q.data?.map((d) => {
          const farmerView = me?.id === d.farmer_id;
          return (
            <div key={d.id} className="grid gap-2 rounded-xl border bg-card p-4 sm:grid-cols-4 sm:items-center" data-testid={`deal-${d.id}`}>
              <div><div className="font-heading font-semibold">{ref.crop(d.crop_id)}</div><div className="text-xs text-muted-foreground">{d.source_type === "pool" ? t("deal.pool") : t("deal.direct")}</div></div>
              <div className="text-sm"><b>{qtl(d.qty_kg)}</b> @ {inr(d.price_per_qtl)}{t("unit.perQtl")}</div>
              <div className="text-sm">{farmerView ? d.trader_name : d.farmer_name}<div className="text-xs text-muted-foreground">{t("deal.contact")}: {(farmerView ? d.trader_phone : d.farmer_phone) ?? "—"}</div></div>
              <div className="flex items-center gap-2 text-sm sm:justify-end"><StatusBadge status={d.status} />{d.delivery_date && <span className="text-xs text-muted-foreground">{fmtDate(d.delivery_date)}</span>}</div>
              <div className="flex flex-wrap gap-2 sm:col-span-4">{d.status==='confirmed'&&d.farmer_id===me?.id&&<Button size="sm" data-testid={`deal-dispatch-${d.id}`} disabled={progress.isPending} onClick={()=>progress.mutate({id:d.id,status:'in_fulfilment'})}>Record dispatch</Button>}{d.status==='in_fulfilment'&&d.trader_id===me?.id&&<Button size="sm" data-testid={`deal-complete-${d.id}`} disabled={progress.isPending} onClick={()=>progress.mutate({id:d.id,status:'completed'})}>Confirm delivery received</Button>}{d.offer_id&&<Conversation kind="offer" id={d.offer_id}/>} {d.status==='completed'&&<ReviewButton transactionId={d.id}/>}</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
