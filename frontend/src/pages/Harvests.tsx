import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { CropSelect, DistrictSelect, EmptyState, Field, NativeSelect, PageHeader, StatusBadge } from "@/components/common";
import { MatchList } from "@/components/MatchList";
import { MediaGallery } from "@/components/MediaGallery";
import { apiGet, apiPatch, apiPost } from "@/lib/api";
import { fmtDate, inr, qtl, todayIso } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useMe, useReference } from "@/hooks/useData";
<<<<<<< HEAD
import type { CropReference, Declaration, Listing, Match, MaturityEstimate } from "@/types/api";
=======
import type { CropReference, Declaration, Listing, Match } from "@/types/api";
import { PhotoPicker, PhotoGallery } from "@/components/Photos";
>>>>>>> Sanjay

export function Guidance({ cropId }: { cropId: number | null }) {
  const { t } = useTranslation();
  const ref = useReference();
  const q = useQuery({ queryKey: ["guidance", cropId], queryFn: () => apiGet<CropReference | null>(`/crops/${cropId}/guidance`), enabled: !!cropId });
  if (!cropId) return null;
  const g = q.data;
  return (
    <div className="rounded-lg border bg-[#F0F5EE] p-3 text-sm" data-testid="crop-guidance">
      <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{t("harvest.guidance")}</div>
      {!g ? <p className="mt-1 text-muted-foreground" data-testid="crop-guidance-none">{t("harvest.noGuidance")}</p> : (
        <div className="mt-1 space-y-1">
          {(ref.mr ? g.maturity_indicators_mr : g.maturity_indicators_en) && <p>{ref.mr ? g.maturity_indicators_mr : g.maturity_indicators_en}</p>}
          {g.storage_life_days_min != null && <p>{t("harvest.guidanceStorage", { tmin: g.storage_temp_c_min, tmax: g.storage_temp_c_max, rhmin: g.storage_rh_min, rhmax: g.storage_rh_max, lmin: g.storage_life_days_min, lmax: g.storage_life_days_max })}</p>}
          <p className="text-xs text-muted-foreground">{t("harvest.source")}: {g.source_name} (v{g.version})</p>
        </div>
      )}
    </div>
  );
}

function DeclarationDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const { t } = useTranslation();
  const me = useMe().data;
  const [f, setF] = useState({ crop_id: "", variety: "", sowing_date: "", area_acres: "", expected_qty_kg: "", expected_from: "", expected_to: "", expected_grade: "", district_id: String(me?.district_id ?? "") });
  const [visible, setVisible] = useState(true);
  const maturity = useQuery({ queryKey: ["maturity", f.crop_id, f.variety, f.sowing_date], queryFn: () => apiGet<MaturityEstimate>(`/harvest/maturity-estimate?crop_id=${f.crop_id}&sowing_date=${f.sowing_date}${f.variety ? `&variety=${encodeURIComponent(f.variety)}` : ""}`), enabled: !!f.crop_id && !!f.sowing_date });
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const save = useAction((b: object) => apiPost<Declaration>("/declarations", b), t("harvest.newDecl"), () => onOpenChange(false));
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg bg-white" data-testid="declaration-dialog">
        <DialogHeader><DialogTitle>{t("harvest.newDecl")}</DialogTitle></DialogHeader>
        <form id="decl-form" className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => {
          e.preventDefault();
          save.mutate({ crop_id: Number(f.crop_id), variety: f.variety || null, sowing_date: f.sowing_date || null, area_acres: f.area_acres ? Number(f.area_acres) : null,
            expected_qty_kg: Number(f.expected_qty_kg), expected_from: f.expected_from, expected_to: f.expected_to, expected_grade: f.expected_grade || null,
            district_id: Number(f.district_id), visible_to_buyers: visible });
        }}>
          <Field label={t("common.crop")}><CropSelect value={f.crop_id} onChange={(v) => setF({ ...f, crop_id: v })} testid="decl-crop-select" /></Field>
          <Field label={`${t("common.variety")} (${t("common.optional")})`}><Input value={f.variety} onChange={set("variety")} data-testid="decl-variety-input" /></Field>
          <Field label={t("harvest.expectedQty")}><Input required type="number" min="1" value={f.expected_qty_kg} onChange={set("expected_qty_kg")} data-testid="decl-qty-input" /></Field>
          <Field label={`${t("common.grade")} (${t("common.optional")})`}>
            <NativeSelect value={f.expected_grade} onChange={set("expected_grade")} data-testid="decl-grade-select"><option value="">—</option>{["A", "B", "C", "FAQ"].map((g) => <option key={g}>{g}</option>)}</NativeSelect>
          </Field>
          <Field label={t("harvest.expectedFrom")}><Input required type="date" min={todayIso()} value={f.expected_from} onChange={set("expected_from")} data-testid="decl-from-input" /></Field>
          <Field label={t("harvest.expectedTo")}><Input required type="date" min={f.expected_from || todayIso()} value={f.expected_to} onChange={set("expected_to")} data-testid="decl-to-input" /></Field>
          <Field label={`${t("harvest.sowing")} (${t("common.optional")})`}><Input type="date" value={f.sowing_date} onChange={set("sowing_date")} data-testid="decl-sowing-input" /></Field>
          <Field label={`${t("harvest.area")} (${t("common.optional")})`}><Input type="number" min="0.1" step="0.1" value={f.area_acres} onChange={set("area_acres")} data-testid="decl-area-input" /></Field>
          <Field label={t("common.district")}><DistrictSelect value={f.district_id} onChange={(v) => setF({ ...f, district_id: v })} testid="decl-district-select" /></Field>
          <label className="flex items-center gap-2 self-end pb-2 text-sm"><Checkbox checked={visible} onCheckedChange={(v) => setVisible(!!v)} data-testid="decl-visible-checkbox" />{t("harvest.visible")}</label>
          <div className="sm:col-span-2"><Guidance cropId={f.crop_id ? Number(f.crop_id) : null} /><p className="mt-2 text-xs text-muted-foreground">{t("harvest.yourDates")}</p></div>
          {maturity.data && <div className="rounded-lg border border-[#B8CEBD] bg-[#ECFDF5] p-3 text-sm sm:col-span-2" data-testid="maturity-estimate-panel"><div className="font-semibold">{maturity.data.available && maturity.data.estimated_from && maturity.data.estimated_to ? `Planning window: ${fmtDate(maturity.data.estimated_from)} – ${fmtDate(maturity.data.estimated_to)}` : "Maturity estimate unavailable"}</div><p className="mt-1 text-xs text-muted-foreground">{maturity.data.explanation}</p>{maturity.data.source_name && <p className="mt-1 text-xs text-muted-foreground">Source: {maturity.data.source_name}{maturity.data.last_reviewed_at ? ` · reviewed ${fmtDate(maturity.data.last_reviewed_at)}` : ""}</p>}</div>}
        </form>
        <DialogFooter><Button type="submit" form="decl-form" disabled={save.isPending || !f.crop_id || !f.district_id} data-testid="decl-submit-button">{t("common.save")}</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function ListingDialog({ open, onOpenChange, fromDecl, presetCropId, onCreated, edit }: {
  open: boolean; onOpenChange: (o: boolean) => void; fromDecl?: Declaration | null; presetCropId?: number; onCreated?: (l: Listing) => void; edit?: Listing | null;
}) {
  const { t } = useTranslation();
  const me = useMe().data;
  const init = () => ({ crop_id: String(fromDecl?.crop_id ?? presetCropId ?? ""), variety: fromDecl?.variety ?? "", grade: fromDecl?.expected_grade ?? "", total_qty_kg: String(fromDecl?.expected_qty_kg ?? ""),
    asking_price_per_qtl: "", available_from: todayIso(), available_to: "", district_id: String(fromDecl?.district_id ?? me?.district_id ?? ""), pickup_location: "" });
  const [f, setF] = useState(() => edit ? {crop_id:String(edit.crop_id),variety:edit.variety||'',grade:edit.grade||'',total_qty_kg:String(edit.total_qty_kg),asking_price_per_qtl:String(edit.asking_price_per_qtl||''),available_from:edit.available_from,available_to:edit.available_to||'',district_id:String(edit.district_id),pickup_location:edit.pickup_location||''} : init());
  const [photos,setPhotos] = useState<string[]>(edit?.photos || []);
  const [neg, setNeg] = useState(edit?.negotiable ?? true);
  const [lastDecl, setLastDecl] = useState<string | undefined>(fromDecl?.id);
  if (fromDecl?.id !== lastDecl) { setLastDecl(fromDecl?.id); setF(init()); }
  const set = (k: keyof ReturnType<typeof init>) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const save = useAction((b: object) => edit ? apiPatch<Listing>(`/listings/${edit.id}`, b) : apiPost<Listing>("/listings", b), edit ? 'Listing updated' : t("harvest.newListing"), (l) => { onOpenChange(false); onCreated?.(l); });
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto max-w-lg bg-white" data-testid="listing-dialog">
        <DialogHeader><DialogTitle>{edit?'Edit harvest listing':t("harvest.newListing")}</DialogTitle></DialogHeader>
        <form id="listing-form" className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => {
          e.preventDefault();
          save.mutate({ crop_id: Number(f.crop_id), declaration_id: edit?.declaration_id ?? fromDecl?.id ?? null, variety: f.variety || null, grade: f.grade || null, total_qty_kg: Number(f.total_qty_kg),
            asking_price_per_qtl: f.asking_price_per_qtl ? Number(f.asking_price_per_qtl) : null, negotiable: neg, available_from: f.available_from,
            available_to: f.available_to || null, district_id: Number(f.district_id), pickup_location: f.pickup_location || null, photos });
        }}>
          <Field label={t("common.crop")}><CropSelect value={f.crop_id} onChange={(v) => setF({ ...f, crop_id: v })} testid="listing-crop-select" /></Field>
          <Field label={`${t("common.variety")} (${t("common.optional")})`}><Input value={f.variety} onChange={set("variety")} data-testid="listing-variety-input" /></Field>
          <Field label={t("harvest.totalQty")}><Input required type="number" min="1" value={f.total_qty_kg} onChange={set("total_qty_kg")} data-testid="listing-qty-input" /></Field>
          <Field label={`${t("common.grade")} (${t("common.optional")})`}>
            <NativeSelect value={f.grade} onChange={set("grade")} data-testid="listing-grade-select"><option value="">—</option>{["A", "B", "C", "FAQ"].map((g) => <option key={g}>{g}</option>)}</NativeSelect>
          </Field>
          <Field label={`${t("harvest.asking")} (${t("common.optional")})`}><Input type="number" min="1" value={f.asking_price_per_qtl} onChange={set("asking_price_per_qtl")} data-testid="listing-price-input" /></Field>
          <label className="flex items-center gap-2 self-end pb-2 text-sm"><Checkbox checked={neg} onCheckedChange={(v) => setNeg(!!v)} data-testid="listing-negotiable-checkbox" />{t("harvest.negotiable")}</label>
          <Field label={t("harvest.availFrom")}><Input required type="date" value={f.available_from} onChange={set("available_from")} data-testid="listing-from-input" /></Field>
          <Field label={`${t("harvest.availTo")} (${t("common.optional")})`}><Input type="date" min={f.available_from} value={f.available_to} onChange={set("available_to")} data-testid="listing-to-input" /></Field>
          <Field label={t("common.district")}><DistrictSelect value={f.district_id} onChange={(v) => setF({ ...f, district_id: v })} testid="listing-district-select" /></Field>
          <Field label={`${t("harvest.pickup")} (${t("common.optional")})`}><Input value={f.pickup_location} onChange={set("pickup_location")} data-testid="listing-pickup-input" /></Field>
          <PhotoPicker photos={photos} onChange={setPhotos} id="listing" />
        </form>
        <DialogFooter><Button type="submit" form="listing-form" disabled={save.isPending || !f.crop_id || !f.district_id} data-testid="listing-submit-button">{t("common.save")}</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export default function Harvests() {
  const { t } = useTranslation();
  const ref = useReference();
  const decls = useQuery({ queryKey: ["declarations", "mine"], queryFn: () => apiGet<Declaration[]>("/declarations/mine") });
  const listings = useQuery({ queryKey: ["listings", "mine"], queryFn: () => apiGet<Listing[]>("/listings/mine") });
  const [declOpen, setDeclOpen] = useState(false);
  const [listOpen, setListOpen] = useState(false);
  const [fromDecl, setFromDecl] = useState<Declaration | null>(null);
  const [matchFor, setMatchFor] = useState<Listing | null>(null);
  const [edit,setEdit] = useState<Listing | null>(null);
  const status = useAction(({ id, status }: { id: string; status: string }) => apiPatch(`/declarations/${id}/status`, { status }));
  const withdraw = useAction((id: string) => apiPost(`/listings/${id}/withdraw`));
  const matches = useQuery({ queryKey: ["listing-matches", matchFor?.id], queryFn: () => apiGet<Match[]>(`/listings/${matchFor!.id}/matches`), enabled: !!matchFor });

  return (
    <div>
      <PageHeader title={t("nav.harvests")} action={<>
        <Button onClick={() => setDeclOpen(true)} variant="outline" data-testid="new-declaration-button"><Plus />{t("harvest.newDecl")}</Button>
        <Button onClick={() => { setFromDecl(null); setListOpen(true); }} data-testid="new-listing-button"><Plus />{t("harvest.newListing")}</Button>
      </>} />
      <Tabs defaultValue="declarations">
        <TabsList><TabsTrigger value="declarations" data-testid="tab-declarations">{t("harvest.declTitle")}</TabsTrigger><TabsTrigger value="listings" data-testid="tab-listings">{t("harvest.listTitle")}</TabsTrigger></TabsList>
        <TabsContent value="declarations" className="mt-4 space-y-3">
          <p className="text-sm text-muted-foreground">{t("harvest.declSub")}</p>
          {decls.data?.length === 0 && <EmptyState testid="declarations-empty" />}
          {decls.data?.map((d) => (
            <div key={d.id} className="rounded-xl border bg-card p-4" data-testid={`declaration-${d.id}`}>
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <div className="flex-1">
                <div className="flex flex-wrap items-center gap-2"><span className="font-heading font-semibold">{ref.crop(d.crop_id)}</span>{d.variety && <span className="text-sm text-muted-foreground">{d.variety}</span>}<StatusBadge status={d.status} /></div>
                <div className="mt-1 text-sm text-muted-foreground">{qtl(d.expected_qty_kg)} · {fmtDate(d.expected_from)} – {fmtDate(d.expected_to)} · {ref.district(d.district_id)}</div>
              </div>
              {d.status === "declared" && <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => status.mutate({ id: d.id, status: "harvested" })} data-testid={`decl-harvested-${d.id}`}>{t("harvest.markHarvested")}</Button>
                <Button size="sm" onClick={() => { setFromDecl(d); setListOpen(true); }} data-testid={`decl-list-${d.id}`}>{t("harvest.listIt")}</Button>
              </div>}
              {d.status === "harvested" && <Button size="sm" onClick={() => { setFromDecl(d); setListOpen(true); }} data-testid={`decl-list-${d.id}`}>{t("harvest.listIt")}</Button>}
              </div>
              <MediaGallery images={d.images} entityType="declaration" entityId={d.id} editable label="Harvest confirmation photos" />
            </div>
          ))}
        </TabsContent>
        <TabsContent value="listings" className="mt-4 space-y-3">
          <p className="text-sm text-muted-foreground">{t("harvest.listSub")}</p>
          {listings.data?.length === 0 && <EmptyState testid="listings-empty" />}
          {listings.data?.map((l) => (
            <div key={l.id} className="rounded-xl border bg-card p-4" data-testid={`listing-${l.id}`}>
              <PhotoGallery photos={l.photos} id={`listing-${l.id}`} />
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                <div className="flex-1">
                  <div className="flex flex-wrap items-center gap-2"><span className="font-heading font-semibold">{ref.crop(l.crop_id)}</span>{l.variety && <span className="text-sm text-muted-foreground">{l.variety}</span>}{l.grade && <span className="text-xs font-semibold">{t("common.grade")} {l.grade}</span>}<StatusBadge status={l.status} /></div>
                  <div className="mt-1 text-sm text-muted-foreground">{t("harvest.available")}: <b className="text-foreground" data-testid={`listing-available-${l.id}`}>{qtl(l.available_qty_kg)}</b> / {qtl(l.total_qty_kg)} · {t("harvest.committed")}: {qtl(l.committed_qty_kg)} · {inr(l.asking_price_per_qtl)}{t("unit.perQtl")} · {fmtDate(l.available_from)}</div>
                </div>
                {l.status === "active" && <div className="flex gap-2">
                  <Button size="sm" variant="outline" data-testid={`listing-edit-${l.id}`} onClick={() => setEdit(l)}>Edit</Button>
                  <Button size="sm" variant="outline" onClick={() => setMatchFor(l)} data-testid={`listing-matches-${l.id}`}>{t("harvest.matches")}</Button>
                  {l.committed_qty_kg === 0 && <Button size="sm" variant="ghost" onClick={() => withdraw.mutate(l.id)} data-testid={`listing-withdraw-${l.id}`}>{t("harvest.withdraw")}</Button>}
                </div>}
              </div>
              <MediaGallery images={l.images} entityType="listing" entityId={l.id} editable label="Produce photos" />
            </div>
          ))}
        </TabsContent>
      </Tabs>
      <DeclarationDialog open={declOpen} onOpenChange={setDeclOpen} />
      <ListingDialog open={listOpen} onOpenChange={setListOpen} fromDecl={fromDecl} />
      {edit && <ListingDialog key={edit.id} open edit={edit} onOpenChange={o => !o && setEdit(null)} />}
      <Dialog open={!!matchFor} onOpenChange={(o) => !o && setMatchFor(null)}>
        <DialogContent className="max-w-2xl bg-white" data-testid="listing-matches-dialog">
          <DialogHeader><DialogTitle>{t("harvest.matches")}</DialogTitle></DialogHeader>
          <MatchList matches={matches.data} loading={matches.isLoading} />
        </DialogContent>
      </Dialog>
    </div>
  );
}
