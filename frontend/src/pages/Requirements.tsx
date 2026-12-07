import { useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { CropSelect, DistrictSelect, EmptyState, Field, NativeSelect, PageHeader, PoolProgress, StatusBadge, ToneBadge } from "@/components/common";
import { MatchList } from "@/components/MatchList";
import { OfferDialog } from "@/components/OfferDialog";
import { apiGet, apiPost } from "@/lib/api";
import { fmtDate, inr, qtl, todayIso } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useMe, useReference } from "@/hooks/useData";
import type { Listing, Match, Requirement } from "@/types/api";

function RequirementDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const { t } = useTranslation();
  const me = useMe().data;
  const [f, setF] = useState({ crop_id: "", variety: "", grade: "", required_qty_kg: "", min_contribution_kg: "", target_price_per_qtl: "", delivery_district_id: String(me?.district_id ?? ""), delivery_from: "", delivery_to: "", notes: "" });
  const [collective, setCollective] = useState(false);
  const [range,setRange]=useState({min:'',max:''});
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => setF({ ...f, [k]: e.target.value });
  const save = useAction((b: object) => apiPost<Requirement>("/requirements", b), t("req.new"), () => onOpenChange(false));
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto max-w-lg bg-white" data-testid="requirement-dialog">
        <DialogHeader><DialogTitle>{t("req.new")}</DialogTitle></DialogHeader>
        <form id="req-form" className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => {
          e.preventDefault();
          save.mutate({ crop_id: Number(f.crop_id), variety: f.variety || null, grade: f.grade || null, required_qty_kg: Number(f.required_qty_kg),
            min_contribution_kg: f.min_contribution_kg ? Number(f.min_contribution_kg) : null, target_price_per_qtl: f.target_price_per_qtl ? Number(f.target_price_per_qtl) : null,
            delivery_district_id: Number(f.delivery_district_id), delivery_from: f.delivery_from, delivery_to: f.delivery_to, allow_collective: collective, notes: f.notes || null,price_min_per_qtl:range.min?Number(range.min):null,price_max_per_qtl:range.max?Number(range.max):null });
        }}>
          <Field label={t("common.crop")}><CropSelect value={f.crop_id} onChange={(v) => setF({ ...f, crop_id: v })} testid="req-crop-select" /></Field>
          <Field label={`${t("common.variety")} (${t("common.optional")})`}><Input value={f.variety} onChange={set("variety")} data-testid="req-variety-input" /></Field>
          <Field label={t("req.requiredQty")}><Input required type="number" min="1" value={f.required_qty_kg} onChange={set("required_qty_kg")} data-testid="req-qty-input" /></Field>
          <Field label={`${t("common.grade")} (${t("common.optional")})`}>
            <NativeSelect value={f.grade} onChange={set("grade")} data-testid="req-grade-select"><option value="">—</option>{["A", "B", "C", "FAQ"].map((g) => <option key={g}>{g}</option>)}</NativeSelect>
          </Field>
          <Field label={`${t("req.target")}${collective ? "" : ` (${t("common.optional")})`}`}><Input required={collective} type="number" min="1" value={f.target_price_per_qtl} onChange={set("target_price_per_qtl")} data-testid="req-price-input" /></Field>
          <Field label={`${t("req.minContribution")} (${t("common.optional")})`}><Input type="number" min="1" value={f.min_contribution_kg} onChange={set("min_contribution_kg")} data-testid="req-min-input" /></Field>
          <Field label="Minimum price ₹/quintal (optional)"><Input type="number" min="0" value={range.min} onChange={e=>setRange({...range,min:e.target.value})} data-testid="req-price-min"/></Field><Field label="Maximum price ₹/quintal (optional)"><Input type="number" min={range.min||'0'} value={range.max} onChange={e=>setRange({...range,max:e.target.value})} data-testid="req-price-max"/></Field>
          <Field label={t("req.deliveryFrom")}><Input required type="date" min={todayIso()} value={f.delivery_from} onChange={set("delivery_from")} data-testid="req-from-input" /></Field>
          <Field label={t("req.deliveryTo")}><Input required type="date" min={f.delivery_from || todayIso()} value={f.delivery_to} onChange={set("delivery_to")} data-testid="req-to-input" /></Field>
          <Field label={t("req.deliveryDistrict")}><DistrictSelect value={f.delivery_district_id} onChange={(v) => setF({ ...f, delivery_district_id: v })} testid="req-district-select" /></Field>
          <label className="flex items-start gap-2 self-end pb-1 text-sm"><Checkbox checked={collective} onCheckedChange={(v) => setCollective(!!v)} data-testid="req-collective-checkbox" /><span>{t("req.collective")}<span className="block text-xs text-muted-foreground">{t("req.collectiveHint")}</span></span></label>
          <Field label={`${t("common.notes")} (${t("common.optional")})`} className="sm:col-span-2"><Textarea value={f.notes} onChange={set("notes")} data-testid="req-notes-input" /></Field>
        </form>
        <DialogFooter><Button type="submit" form="req-form" disabled={save.isPending || !f.crop_id || !f.delivery_district_id} data-testid="req-submit-button">{t("common.save")}</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function JoinPoolDialog({ req, onOpenChange }: { req: Requirement | null; onOpenChange: (o: boolean) => void }) {
  const { t } = useTranslation();
  const [qty, setQty] = useState("");
  const join = useAction((b: { qty_kg: number }) => apiPost(`/pools/${req!.pool_id}/interest`, b), t("pool.interest"), () => onOpenChange(false));
  return (
    <Dialog open={!!req} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md bg-white" data-testid="join-pool-dialog">
        <DialogHeader><DialogTitle>{t("req.joinPool")}</DialogTitle></DialogHeader>
        <form id="join-form" className="space-y-3" onSubmit={(e) => { e.preventDefault(); join.mutate({ qty_kg: Number(qty) }); }}>
          <Field label={t("common.qtyKg")} hint={req?.min_contribution_kg ? `${t("req.minContribution")}: ${req.min_contribution_kg} kg` : undefined}>
            <Input required type="number" min={req?.min_contribution_kg ?? 1} value={qty} onChange={(e) => setQty(e.target.value)} data-testid="join-pool-qty-input" />
          </Field>
          <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-900">{t("pool.interestHint")}</p>
        </form>
        <DialogFooter><Button type="submit" form="join-form" disabled={join.isPending} data-testid="join-pool-submit-button">{t("pool.interest")}</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function RequirementCard({ r, children }: { r: Requirement; children?: React.ReactNode }) {
  const { t } = useTranslation();
  const ref = useReference();
  const done = r.contracted_qty_kg;
  return (
    <div className="rounded-xl border bg-card p-4" data-testid={`requirement-${r.id}`}>
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start">
        <div className="flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-heading font-semibold">{ref.crop(r.crop_id)}</span>{r.variety && <span className="text-sm text-muted-foreground">{r.variety}</span>}
            {r.grade && <span className="text-xs font-semibold">{t("common.grade")} {r.grade}</span>}
            <StatusBadge status={r.status} />{r.allow_collective && <ToneBadge tone="blue">{t("req.collectiveBadge")}</ToneBadge>}
          </div>
          <div className="mt-1 text-sm text-muted-foreground">
            {qtl(r.required_qty_kg)} · {r.target_price_per_qtl ? `${inr(r.target_price_per_qtl)}${t("unit.perQtl")}` : "—"} · {ref.district(r.delivery_district_id)} · {fmtDate(r.delivery_from)} – {fmtDate(r.delivery_to)}
            {r.trader_name && <> · {t("req.by")} {r.trader_name}</>}
          </div>
          {r.notes && <p className="mt-1 text-sm">{r.notes}</p>}
          {(r.price_min_per_qtl!=null||r.price_max_per_qtl!=null)&&<p className="mt-1 text-xs" data-testid={`req-price-range-${r.id}`}>Price range: {r.price_min_per_qtl!=null?inr(r.price_min_per_qtl):'Not specified'} – {r.price_max_per_qtl!=null?inr(r.price_max_per_qtl):'Not specified'} / quintal</p>}
          <div className="mt-2 text-xs text-muted-foreground">{t("req.contracted")}: <b className="text-foreground">{qtl(done)}</b></div>
        </div>
        <div className="flex flex-wrap gap-2">{children}</div>
      </div>
      {r.allow_collective && <div className="mt-3"><PoolProgress target={r.required_qty_kg} committed={r.pool_committed_qty_kg + done} interested={r.pool_interested_qty_kg} testid={`req-pool-progress-${r.id}`} /></div>}
    </div>
  );
}

function FarmerRequirements() {
  const { t } = useTranslation();
  const [crop, setCrop] = useState("");
  const q = useQuery({ queryKey: ["requirements", "open", crop], queryFn: () => apiGet<Requirement[]>(`/requirements${crop ? `?crop_id=${crop}` : ""}`) });
  const [offerFor, setOfferFor] = useState<Requirement | null>(null);
  const [joinFor, setJoinFor] = useState<Requirement | null>(null);
  return (
    <div>
      <PageHeader title={t("req.browseTitle")} sub={t("req.browseSub")} action={<div className="w-56"><CropSelect value={crop} onChange={setCrop} testid="req-filter-crop" includeAll /></div>} />
      <div className="space-y-3">
        {q.data?.length === 0 && <EmptyState />}
        {q.data?.map((r) => (
          <RequirementCard key={r.id} r={r}>
            <Button size="sm" variant="outline" onClick={() => setOfferFor(r)} data-testid={`req-respond-${r.id}`}>{t("req.respond")}</Button>
            {r.pool_id && <Button size="sm" onClick={() => setJoinFor(r)} data-testid={`req-join-pool-${r.id}`}>{t("req.joinPool")}</Button>}
          </RequirementCard>
        ))}
      </div>
      {offerFor && <OfferDialog key={offerFor.id} open={!!offerFor} onOpenChange={(o) => !o && setOfferFor(null)} mode="farmer" requirement={offerFor} />}
      <JoinPoolDialog req={joinFor} onOpenChange={(o) => !o && setJoinFor(null)} />
    </div>
  );
}

function TraderRequirements() {
  const { t } = useTranslation();
  const me = useMe().data;
  const verified = me?.trader_verification === "verified";
  const q = useQuery({ queryKey: ["requirements", "mine"], queryFn: () => apiGet<Requirement[]>("/requirements/mine") });
  const [open, setOpen] = useState(false);
  const [matchFor, setMatchFor] = useState<Requirement | null>(null);
  const [offerListing, setOfferListing] = useState<Listing | null>(null);
  const matches = useQuery({ queryKey: ["req-matches", matchFor?.id], queryFn: () => apiGet<Match[]>(`/requirements/${matchFor!.id}/matches`), enabled: !!matchFor });
  const close = useAction((id: string) => apiPost(`/requirements/${id}/close`));
  const openOffer = async (m: Match) => setOfferListing(await apiGet<Listing>(`/listings/${m.id}`));
  return (
    <div>
      <PageHeader title={t("req.mineTitle")} sub={t("req.mineSub")}
        action={<Button onClick={() => setOpen(true)} disabled={!verified} data-testid="new-requirement-button"><Plus />{t("req.new")}</Button>} />
      {!verified && <p className="mb-4 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900" data-testid="trader-pending-banner">{t("dash.pendingVerification")}</p>}
      <div className="space-y-3">
        {q.data?.length === 0 && <EmptyState />}
        {q.data?.map((r) => (
          <RequirementCard key={r.id} r={r}>
            {r.status === "open" && <Button size="sm" variant="outline" onClick={() => setMatchFor(r)} data-testid={`req-matches-${r.id}`}>{t("req.matches")}</Button>}
            {r.pool_id && <Link to={`/app/pools/${r.pool_id}`} className={buttonVariants({ size: "sm" })} data-testid={`req-open-pool-${r.id}`}>{t("req.openPool")}</Link>}
            {r.status === "open" && <Button size="sm" variant="ghost" onClick={() => close.mutate(r.id)} data-testid={`req-close-${r.id}`}>{t("req.closeReq")}</Button>}
          </RequirementCard>
        ))}
      </div>
      <RequirementDialog open={open} onOpenChange={setOpen} />
      <Dialog open={!!matchFor} onOpenChange={(o) => !o && setMatchFor(null)}>
        <DialogContent className="max-w-2xl bg-white" data-testid="req-matches-dialog">
          <DialogHeader><DialogTitle>{t("req.matches")}</DialogTitle></DialogHeader>
          <MatchList matches={matches.data} loading={matches.isLoading}
            action={(m) => m.kind === "listing" && verified ? <Button size="sm" onClick={() => void openOffer(m)} data-testid={`match-offer-${m.id}`}>{t("offer.make")}</Button> : null} />
        </DialogContent>
      </Dialog>
      {offerListing && <OfferDialog key={offerListing.id} open onOpenChange={(o) => !o && setOfferListing(null)} mode="trader" listing={offerListing} requirement={matchFor ?? undefined} />}
    </div>
  );
}

export default function Requirements() {
  const role = useMe().data?.role;
  return role === "trader" ? <TraderRequirements /> : <FarmerRequirements />;
}
