import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Disclaimer, EmptyState, Field, NativeSelect, PageHeader, PoolProgress, StatusBadge } from "@/components/common";
import { apiGet, apiPost } from "@/lib/api";
import { fmtDate, inr, qtl } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useMe, useReference } from "@/hooks/useData";
import type { Listing, Pool } from "@/types/api";

export function Pools() {
  const { t } = useTranslation();
  const ref = useReference();
  const q = useQuery({ queryKey: ["pools", "mine"], queryFn: () => apiGet<Pool[]>("/pools/mine") });
  return (
    <div>
      <PageHeader title={t("pool.title")} sub={t("pool.sub")} />
      <div className="space-y-3">
        {q.data?.length === 0 && <EmptyState />}
        {q.data?.map((p) => (
          <Link key={p.id} to={`/app/pools/${p.id}`} className="block rounded-xl border bg-card p-4 transition-colors hover:bg-muted/40" data-testid={`pool-row-${p.id}`}>
            <div className="mb-2 flex flex-wrap items-center gap-2"><span className="font-heading font-semibold">{ref.crop(p.requirement?.crop_id)}</span><StatusBadge status={p.status} />
              {p.my_contribution && <span className="text-sm text-muted-foreground">{t("pool.my")}: {qtl(p.my_contribution.qty_kg)} · {t(`status.${p.my_contribution.status}`)}</span>}</div>
            <PoolProgress target={p.target_qty_kg} committed={p.committed_qty_kg} interested={p.interested_qty_kg} />
          </Link>
        ))}
      </div>
    </div>
  );
}

export function PoolDetail() {
  const { id } = useParams();
  const { t } = useTranslation();
  const ref = useReference();
  const me = useMe().data!;
  const q = useQuery({ queryKey: ["pool", id], queryFn: () => apiGet<Pool>(`/pools/${id}`) });
  const listings = useQuery({ queryKey: ["listings", "mine"], queryFn: () => apiGet<Listing[]>("/listings/mine"), enabled: me.role === "farmer" });
  const act = useAction(({ path, body }: { path: string; body?: object }) => apiPost<Pool>(path, body));
  const [listingId, setListingId] = useState("");
  const [qty, setQty] = useState("");
  const [ack, setAck] = useState(false);
  const p = q.data;
  if (q.isError) return <EmptyState text={t("common.unavailable")} />;
  if (!p || !p.requirement) return <p className="text-sm text-muted-foreground">{t("common.loading")}</p>;
  const r = p.requirement;
  const isOwner = r.trader_id === me.id;
  const remaining = Math.max(0, p.target_qty_kg - p.committed_qty_kg);
  const mine = p.my_contribution;
  const usable = (listings.data ?? []).filter((l) => l.status === "active" && l.crop_id === r.crop_id);
  return (
    <div className="space-y-6">
      <PageHeader title={`${t("pool.title")} · ${ref.crop(r.crop_id)}`} sub={`${r.trader_name ?? ""} · ${ref.district(r.delivery_district_id)} · ${fmtDate(r.delivery_from)} – ${fmtDate(r.delivery_to)} · ${inr(r.target_price_per_qtl)}${t("unit.perQtl")}`}
        action={<StatusBadge status={p.status} testid="pool-status" />} />
      <div className="grid gap-4 sm:grid-cols-4">
        {[["pool.target", qtl(p.target_qty_kg)], ["pool.committedQty", qtl(p.committed_qty_kg)], ["pool.remaining", qtl(remaining)], ["pool.contributors", p.contributor_count]].map(([k, v]) => (
          <div key={k as string} className="rounded-xl border bg-card p-4"><div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{t(k as string)}</div><div className="mt-1 font-heading text-xl font-bold" data-testid={`pool-stat-${(k as string).split(".")[1]}`}>{v}</div></div>
        ))}
      </div>
      <PoolProgress target={p.target_qty_kg} committed={p.committed_qty_kg} interested={p.interested_qty_kg} testid="pool-detail-progress" />
      {p.commit_deadline && <p className="text-sm text-muted-foreground">{t("pool.deadline")}: {fmtDate(p.commit_deadline)}</p>}

      {me.role === "farmer" && mine && (
        <div className="rounded-xl border bg-card p-4" data-testid="my-contribution">
          <div className="flex flex-wrap items-center gap-2"><span className="font-semibold">{t("pool.my")}</span><span>{qtl(mine.qty_kg)}</span><StatusBadge status={mine.status} testid="my-contribution-status" /></div>
          {mine.status === "interested" && <p className="mt-2 text-sm text-muted-foreground">{t("pool.interestHint")}</p>}
          {mine.status === "invited" && (
            <form className="mt-3 grid gap-3 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); act.mutate({ path: `/contributions/${mine.id}/commit`, body: { listing_id: listingId, qty_kg: Number(qty || mine.qty_kg), acknowledge: ack } }); }}>
              <Field label={t("offer.chooseListing")}>
                <NativeSelect required value={listingId} onChange={(e) => setListingId(e.target.value)} data-testid="commit-listing-select">
                  <option value="">{t("common.select")}</option>
                  {usable.map((l) => <option key={l.id} value={l.id}>{l.variety ?? ref.crop(l.crop_id)} · {qtl(l.available_qty_kg)}</option>)}
                </NativeSelect>
              </Field>
              <Field label={t("common.qtyKg")} hint={`${t("pool.remaining")}: ${qtl(remaining)}`}><Input type="number" min="1" placeholder={String(mine.qty_kg)} value={qty} onChange={(e) => setQty(e.target.value)} data-testid="commit-qty-input" /></Field>
              <label className="flex items-start gap-2 text-sm sm:col-span-2"><Checkbox checked={ack} onCheckedChange={(v) => setAck(!!v)} data-testid="commit-ack-checkbox" /><span>{t("pool.ack")}</span></label>
              <p className="text-xs text-muted-foreground sm:col-span-2">{t("pool.commitHint")}</p>
              <Button type="submit" disabled={!ack || !listingId || act.isPending} data-testid="commit-submit-button">{t("pool.commit")}</Button>
            </form>
          )}
          {["interested", "invited", "committed"].includes(mine.status) && (
            <Button variant="ghost" className="mt-2" onClick={() => act.mutate({ path: `/contributions/${mine.id}/withdraw` })} data-testid="contribution-withdraw-button">{t("pool.withdraw")}</Button>
          )}
        </div>
      )}

      {isOwner && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-semibold">{t("pool.roster")}</h2>
            {(p.status === "forming" || p.status === "target_reached") && p.committed_qty_kg > 0 && (
              <Button onClick={() => act.mutate({ path: `/pools/${p.id}/confirm` })} disabled={act.isPending} data-testid="pool-confirm-button">{t("pool.confirm")}</Button>
            )}
          </div>
          <p className="text-xs text-muted-foreground">{t("pool.confirmHint")}</p>
          {p.contributions.length === 0 && <EmptyState />}
          {p.contributions.map((c) => (
            <div key={c.id} className="flex flex-col gap-2 rounded-xl border bg-card p-3 sm:flex-row sm:items-center" data-testid={`contribution-${c.id}`}>
              <div className="flex-1"><span className="font-semibold">{c.farmer_name}</span> <span className="text-sm text-muted-foreground">· {ref.district(c.farmer_district_id)} · {qtl(c.qty_kg)}</span></div>
              <StatusBadge status={c.status} />
              {c.status === "interested" && <Button size="sm" onClick={() => act.mutate({ path: `/contributions/${c.id}/invite` })} data-testid={`contribution-invite-${c.id}`}>{t("pool.invite")}</Button>}
              {(c.status === "interested" || c.status === "invited") && <Button size="sm" variant="ghost" onClick={() => act.mutate({ path: `/contributions/${c.id}/decline` })} data-testid={`contribution-decline-${c.id}`}>{t("pool.decline")}</Button>}
            </div>
          ))}
        </div>
      )}
      <Disclaimer />
    </div>
  );
}
