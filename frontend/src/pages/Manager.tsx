import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { MapPin, Navigation, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { CapacityBar, DistrictSelect, EmptyState, Field, NativeSelect, PageHeader, StatusBadge, ToneBadge } from "@/components/common";
import Conversation from "@/components/Conversation";
import { LifeBadge } from "@/pages/Storage";
import { MediaGallery } from "@/components/MediaGallery";
import { apiGet, apiPatch, apiPost } from "@/lib/api";
import { directionsUrl } from "@/lib/maps";
import { fmtDate, inr, tonne, todayIso } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useReference } from "@/hooks/useData";
import type { Alert, Booking, Facility, Lot, BookingChange } from "@/types/api";
import { PhotoPicker, PhotoGallery } from "@/components/Photos";

type ChamberDraft = { name: string; capacity_kg: string; temp_c_min: string; temp_c_max: string };
const emptyChamber = (): ChamberDraft => ({ name: "", capacity_kg: "", temp_c_min: "", temp_c_max: "" });
const n = (v: string) => (v === "" ? null : Number(v));

function FacilityDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const { t } = useTranslation();
<<<<<<< HEAD
  const [f, setF] = useState({ name: "", address: "", state: "Maharashtra", city: "", village: "", pincode: "", latitude: "", longitude: "", google_maps_url: "", district_id: "", facility_type: "cold", contact_phone: "", description: "", rate_per_tonne_month: "", min_duration_days: "30" });
=======
  const reference=useReference();const [crops,setCrops]=useState<number[]>([]);
  const [f, setF] = useState({ name: "", address: "", district_id: "", facility_type: "cold", contact_phone: "", description: "", rate_per_tonne_month: "", min_duration_days: "30" });
>>>>>>> Sanjay
  const [chambers, setChambers] = useState<ChamberDraft[]>([emptyChamber()]);
  const [photos,setPhotos]=useState<string[]>([]);
  const save = useAction((b: object) => apiPost<Facility>("/manager/facilities", b), t("storage.newFacility"), () => onOpenChange(false));
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => setF({ ...f, [k]: e.target.value });
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] max-w-2xl overflow-y-auto bg-white" data-testid="facility-dialog">
        <DialogHeader><DialogTitle>{t("storage.newFacility")}</DialogTitle></DialogHeader>
        <form id="fac-form" className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => {
          e.preventDefault();
<<<<<<< HEAD
          save.mutate({ ...f, district_id: Number(f.district_id), latitude: Number(f.latitude), longitude: Number(f.longitude), contact_phone: f.contact_phone || null, description: f.description || null,
=======
          save.mutate({ ...f, photos, supported_crop_ids:crops, district_id: Number(f.district_id), contact_phone: f.contact_phone || null, description: f.description || null,
>>>>>>> Sanjay
            rate_per_tonne_month: Number(f.rate_per_tonne_month), min_duration_days: Number(f.min_duration_days),
            chambers: chambers.map((c) => ({ name: c.name, capacity_kg: Number(c.capacity_kg), temp_c_min: n(c.temp_c_min), temp_c_max: n(c.temp_c_max) })) });
        }}>
          <Field label={t("common.select") + " — " + t("storage.mgrFacilities")}><Input required minLength={3} placeholder="Name" value={f.name} onChange={set("name")} data-testid="facility-name-input" /></Field>
          <Field label={t("common.district")}><DistrictSelect value={f.district_id} onChange={(v) => setF({ ...f, district_id: v })} testid="facility-district-select" /></Field>
          <Field label={t("storage.address")} className="sm:col-span-2"><Input required minLength={5} value={f.address} onChange={set("address")} data-testid="facility-address-input" /></Field>
          <Field label="State"><Input required value={f.state} onChange={set("state")} data-testid="facility-state-input" /></Field>
          <Field label="City"><Input required value={f.city} onChange={set("city")} data-testid="facility-city-input" /></Field>
          <Field label="Village"><Input required value={f.village} onChange={set("village")} data-testid="facility-village-input" /></Field>
          <Field label="PIN code"><Input required inputMode="numeric" pattern="[0-9]{6}" value={f.pincode} onChange={set("pincode")} data-testid="facility-pincode-input" /></Field>
          <Field label="Latitude"><Input required type="number" step="0.000001" min="-90" max="90" value={f.latitude} onChange={set("latitude")} data-testid="facility-latitude-input" /></Field>
          <Field label="Longitude"><Input required type="number" step="0.000001" min="-180" max="180" value={f.longitude} onChange={set("longitude")} data-testid="facility-longitude-input" /></Field>
          <Field label="Google Maps share link" className="sm:col-span-2"><Input required type="url" placeholder="https://maps.app.goo.gl/..." value={f.google_maps_url} onChange={set("google_maps_url")} data-testid="facility-maps-link-input" /></Field>
          <div className="flex flex-wrap gap-2 sm:col-span-2"><Button type="button" size="sm" variant="outline" onClick={() => navigator.geolocation?.getCurrentPosition((position) => setF({ ...f, latitude: position.coords.latitude.toFixed(6), longitude: position.coords.longitude.toFixed(6) }))} data-testid="facility-use-location-button"><MapPin className="size-4" />Use my current location</Button>{directionsUrl(Number(f.latitude), Number(f.longitude)) && <a className="text-sm font-medium text-primary underline" target="_blank" rel="noreferrer" href={directionsUrl(Number(f.latitude), Number(f.longitude))!} data-testid="facility-location-preview">Preview directions</a>}</div>
          <Field label="Type"><NativeSelect value={f.facility_type} onChange={set("facility_type")} data-testid="facility-type-select">
            {["cold", "ambient", "controlled_atmosphere"].map((x) => <option key={x} value={x}>{t(`storage.facilityType.${x}`)}</option>)}</NativeSelect></Field>
          <Field label={`${t("storage.contact")} (${t("common.optional")})`}><Input pattern="[6-9][0-9]{9}" value={f.contact_phone} onChange={set("contact_phone")} data-testid="facility-phone-input" /></Field>
          <Field label={`${t("storage.rate")} (₹${t("unit.perTonneMonth")})`}><Input required type="number" min="1" value={f.rate_per_tonne_month} onChange={set("rate_per_tonne_month")} data-testid="facility-rate-input" /></Field>
          <Field label="Min. days"><Input required type="number" min="1" max="365" value={f.min_duration_days} onChange={set("min_duration_days")} data-testid="facility-min-days-input" /></Field>
          <Field label={`${t("storage.description")} (${t("common.optional")})`} className="sm:col-span-2"><Textarea value={f.description} onChange={set("description")} data-testid="facility-description-input" /></Field>
          <PhotoPicker photos={photos} onChange={setPhotos} id="facility" />
          <Field label="Supported crops" hint="Choose the crops your facility can accept." className="sm:col-span-2"><NativeSelect multiple required className="h-28" value={crops.map(String)} onChange={e=>setCrops(Array.from(e.target.selectedOptions,o=>Number(o.value)))} data-testid="facility-supported-crops">{reference.data?.crops.map(c=><option key={c.id} value={c.id}>{reference.crop(c.id)}</option>)}</NativeSelect></Field>
          <div className="space-y-2 sm:col-span-2">
            <div className="flex items-center justify-between"><span className="font-semibold">{t("storage.chambers")}</span>
              <Button type="button" size="sm" variant="outline" onClick={() => setChambers([...chambers, emptyChamber()])} data-testid="facility-add-chamber-button"><Plus />{t("storage.addChamber")}</Button></div>
            {chambers.map((c, i) => {
              const upd = (k: keyof ChamberDraft) => (e: React.ChangeEvent<HTMLInputElement>) => setChambers(chambers.map((x, j) => (j === i ? { ...x, [k]: e.target.value } : x)));
              return (
                <div key={i} className="grid grid-cols-2 gap-2 rounded-lg border p-2 sm:grid-cols-4">
                  <Input required placeholder={t("storage.chamberName")} value={c.name} onChange={upd("name")} data-testid={`chamber-name-input-${i}`} />
                  <Input required type="number" min="1" placeholder={t("storage.capacityKg")} value={c.capacity_kg} onChange={upd("capacity_kg")} data-testid={`chamber-capacity-input-${i}`} />
                  <Input type="number" step="0.5" placeholder={t("storage.tmin")} value={c.temp_c_min} onChange={upd("temp_c_min")} data-testid={`chamber-tmin-input-${i}`} />
                  <Input type="number" step="0.5" placeholder={t("storage.tmax")} value={c.temp_c_max} onChange={upd("temp_c_max")} data-testid={`chamber-tmax-input-${i}`} />
                </div>
              );
            })}
          </div>
        </form>
        <DialogFooter><Button type="submit" form="fac-form" disabled={save.isPending || !f.district_id} data-testid="facility-submit-button">{t("common.save")}</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export function ManagerFacilities() {
  const { t } = useTranslation();
  const ref = useReference();
  const q = useQuery({ queryKey: ["manager-facilities"], queryFn: () => apiGet<Facility[]>("/manager/facilities") });
  const [open, setOpen] = useState(false);
<<<<<<< HEAD
  const updateLocation = useAction(({ id, body }: { id: string; body: object }) => apiPatch<Facility>(`/manager/facilities/${id}`, body));
=======
  const [photoFor,setPhotoFor]=useState<Facility|null>(null);const [photos,setPhotos]=useState<string[]>([]);
  const savePhotos=useAction(()=>apiPost(`/manager/facilities/${photoFor!.id}/photos`,{photos}),'Photos updated',()=>setPhotoFor(null));
>>>>>>> Sanjay
  return (
    <div>
      <PageHeader title={t("storage.mgrFacilities")} action={<Button onClick={() => setOpen(true)} data-testid="new-facility-button"><Plus />{t("storage.newFacility")}</Button>} />
      <div className="space-y-4">
        {q.data?.length === 0 && <EmptyState />}
        {q.data?.map((f) => (
          <div key={f.id} className="rounded-xl border bg-card p-4" data-testid={`mgr-facility-${f.id}`}>
            <PhotoGallery photos={f.photos} id={`manager-facility-${f.id}`} />
            <Button size="sm" variant="outline" data-testid={`facility-edit-photos-${f.id}`} onClick={()=>{setPhotoFor(f);setPhotos(f.photos||[]);}}>Update photos</Button>
            <div className="flex flex-wrap items-center gap-2"><h3 className="font-heading text-lg font-semibold">{f.name}</h3><StatusBadge status={f.status} /></div>
            <p className="text-sm text-muted-foreground">{ref.district(f.district_id)} · {f.address} · {inr(f.rate_per_tonne_month)}{t("unit.perTonneMonth")}</p>
            <p className="mt-1 text-xs text-muted-foreground" data-testid={`facility-location-${f.id}`}>{f.village}, {f.city} · {f.pincode} · {f.latitude.toFixed(6)}, {f.longitude.toFixed(6)}</p>
            <div className="mt-2 flex flex-wrap gap-2"><a href={directionsUrl(f.latitude, f.longitude)!} target="_blank" rel="noreferrer" data-testid={`manager-facility-directions-${f.id}`} className="inline-flex h-9 items-center gap-2 rounded-md border px-3 text-sm font-medium hover:bg-muted"><Navigation className="size-4" />Open location</a><Button size="sm" variant="ghost" onClick={() => updateLocation.mutate({ id: f.id, body: { google_maps_url: f.google_maps_url } })} disabled={updateLocation.isPending} data-testid={`manager-facility-location-save-${f.id}`}>Confirm location</Button></div>
            {f.status === "pending" && <p className="mt-2 text-sm text-amber-800">{t("storage.awaiting")}</p>}
            {f.status === "rejected" && <p className="mt-2 text-sm text-red-800">{t("storage.rejectedNote", { note: f.review_note ?? "" })}</p>}
            <MediaGallery images={f.images} entityType="facility" entityId={f.id} editable label="Facility photos" />
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              {f.chambers.map((c) => (
                <div key={c.id} className="rounded-lg border p-3" data-testid={`mgr-chamber-${c.id}`}>
                  <div className="mb-2 text-sm font-semibold">{c.name} · {c.temp_c_min ?? "?"}–{c.temp_c_max ?? "?"} °C</div>
                  {c.capacity && <CapacityBar cap={c.capacity} />}
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
      <FacilityDialog open={open} onOpenChange={setOpen} />
      <Dialog open={!!photoFor} onOpenChange={o=>!o&&setPhotoFor(null)}><DialogContent className="max-h-[85vh] overflow-y-auto"><DialogHeader><DialogTitle>Facility photos</DialogTitle></DialogHeader><PhotoPicker photos={photos} onChange={setPhotos} id="existing-facility"/><Button data-testid="facility-save-photos" disabled={savePhotos.isPending} onClick={()=>savePhotos.mutate(undefined)}>Save photos</Button></DialogContent></Dialog>
    </div>
  );
}

export function ManagerBookings() {
  const { t } = useTranslation();
  const ref = useReference();
  const [status, setStatus] = useState("requested");
  const q = useQuery({ queryKey: ["manager-bookings", status], queryFn: () => apiGet<Booking[]>(`/manager/bookings${status ? `?status=${status}` : ""}`) });
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [suggestFor,setSuggestFor]=useState<Booking|null>(null);const [change,setChange]=useState<BookingChange>({start_date:todayIso(),end_date:todayIso(),qty_kg:1,note:''});
  const suggest=useAction(()=>apiPost(`/manager/bookings/${suggestFor!.id}/suggest`,change),'Proposed terms sent',()=>setSuggestFor(null));
  const [intakeFor, setIntakeFor] = useState<Booking | null>(null);
  const [ik, setIk] = useState({ qty_kg: "", received_on: todayIso(), intake_condition: "good", recorded_temp_c: "", recorded_rh: "" });
  const act = useAction(({ path, body }: { path: string; body?: object }) => apiPost(path, body));
  const intake = useAction((b: object) => apiPost(`/manager/bookings/${intakeFor!.id}/intake`, b), t("storage.intake"), () => setIntakeFor(null));
  return (
    <div>
      <PageHeader title={t("storage.queue")} action={<NativeSelect className="w-48" value={status} onChange={(e) => setStatus(e.target.value)} data-testid="mgr-booking-status-filter">
        {["requested", "changes_proposed", "approved", "active", "completed", "rejected", "cancelled", ""].map((s) => <option key={s} value={s}>{s ? t(`status.${s}`) : t("common.all")}</option>)}
      </NativeSelect>} />
      <div className="space-y-3">
        {q.data?.length === 0 && <EmptyState />}
        {q.data?.map((b) => (
          <div key={b.id} className="rounded-xl border bg-card p-4" data-testid={`mgr-booking-${b.id}`}>
            <div className="flex flex-wrap items-center gap-2"><span className="font-semibold">{b.requester_name}</span><span className="text-sm text-muted-foreground">{b.requester_phone}</span><StatusBadge status={b.status} /></div>
            <div className="mt-1 text-sm text-muted-foreground">{b.facility_name} / {b.chamber_name} · {ref.crop(b.crop_id)} · {tonne(b.qty_kg)} · {fmtDate(b.start_date)} – {fmtDate(b.end_date)} · {inr(b.estimated_cost)}</div>
            {(b.status === "approved" || b.status === "active") && <div className="mt-1 text-sm">{t("storage.received")}: <b>{tonne(b.received_qty_kg)}</b> / {tonne(b.qty_kg)}</div>}
            {b.status === "requested" && (
              <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                <Input placeholder={t("storage.decisionNote")} value={notes[b.id] ?? ""} onChange={(e) => setNotes({ ...notes, [b.id]: e.target.value })} data-testid={`mgr-booking-note-${b.id}`} />
                <Button onClick={() => act.mutate({ path: `/manager/bookings/${b.id}/approve`, body: { note: notes[b.id] || null } })} data-testid={`mgr-booking-approve-${b.id}`}>{t("storage.approve")}</Button>
                <Button variant="outline" onClick={() => act.mutate({ path: `/manager/bookings/${b.id}/reject`, body: { note: notes[b.id] || null } })} data-testid={`mgr-booking-reject-${b.id}`}>{t("storage.reject")}</Button>
                <Button variant="outline" onClick={()=>{setSuggestFor(b);setChange({start_date:b.start_date,end_date:b.end_date,qty_kg:b.qty_kg,note:''});}} data-testid={`mgr-booking-suggest-${b.id}`}>Suggest changes</Button>
              </div>
            )}
            {(b.status === "approved" || b.status === "active") && (
              <div className="mt-3 flex gap-2">
                {b.received_qty_kg < b.qty_kg && <Button size="sm" onClick={() => { setIk({ ...ik, qty_kg: String(b.qty_kg - b.received_qty_kg) }); setIntakeFor(b); }} data-testid={`mgr-booking-intake-${b.id}`}>{t("storage.intake")}</Button>}
                {b.status === "active" && <Button size="sm" variant="outline" onClick={() => act.mutate({ path: `/manager/bookings/${b.id}/complete` })} data-testid={`mgr-booking-complete-${b.id}`}>{t("storage.complete")}</Button>}
              </div>
            )}
            {b.suggested_change&&<p className="mt-2 text-sm" data-testid={`mgr-proposed-${b.id}`}>Proposed: {b.suggested_change.qty_kg} kg · {b.suggested_change.start_date} – {b.suggested_change.end_date} · {b.suggested_change.note}</p>}
            <div className="mt-3"><Conversation kind="booking" id={b.id}/></div>
          </div>
        ))}
      </div>
      <Dialog open={!!intakeFor} onOpenChange={(o) => !o && setIntakeFor(null)}>
        <DialogContent className="max-w-md bg-white" data-testid="intake-dialog">
          <DialogHeader><DialogTitle>{t("storage.intake")}</DialogTitle></DialogHeader>
          <form id="intake-form" className="grid grid-cols-2 gap-3" onSubmit={(e) => { e.preventDefault(); intake.mutate({ qty_kg: Number(ik.qty_kg), received_on: ik.received_on, intake_condition: ik.intake_condition, recorded_temp_c: n(ik.recorded_temp_c), recorded_rh: n(ik.recorded_rh) }); }}>
            <Field label={t("common.qtyKg")}><Input required type="number" min="1" value={ik.qty_kg} onChange={(e) => setIk({ ...ik, qty_kg: e.target.value })} data-testid="intake-qty-input" /></Field>
            <Field label={t("storage.receivedOn")}><Input required type="date" max={todayIso()} value={ik.received_on} onChange={(e) => setIk({ ...ik, received_on: e.target.value })} data-testid="intake-date-input" /></Field>
            <Field label={t("storage.condition")}><NativeSelect value={ik.intake_condition} onChange={(e) => setIk({ ...ik, intake_condition: e.target.value })} data-testid="intake-condition-select">{["good", "fair", "poor"].map((c) => <option key={c}>{c}</option>)}</NativeSelect></Field>
            <Field label={t("storage.recordedTemp")}><Input type="number" step="0.1" value={ik.recorded_temp_c} onChange={(e) => setIk({ ...ik, recorded_temp_c: e.target.value })} data-testid="intake-temp-input" /></Field>
            <Field label={t("storage.recordedRh")}><Input type="number" min="0" max="100" value={ik.recorded_rh} onChange={(e) => setIk({ ...ik, recorded_rh: e.target.value })} data-testid="intake-rh-input" /></Field>
          </form>
          <DialogFooter><Button type="submit" form="intake-form" disabled={intake.isPending} data-testid="intake-submit-button">{t("common.save")}</Button></DialogFooter>
        </DialogContent>
      </Dialog>
      <Dialog open={!!suggestFor} onOpenChange={o=>!o&&setSuggestFor(null)}><DialogContent><DialogHeader><DialogTitle>Propose revised booking terms</DialogTitle></DialogHeader><form className="space-y-3" onSubmit={e=>{e.preventDefault();suggest.mutate(undefined);}}><Field label="Quantity (kg)"><Input required type="number" min="1" value={change.qty_kg} onChange={e=>setChange({...change,qty_kg:Number(e.target.value)})} data-testid="booking-change-quantity"/></Field><Field label="Start date"><Input required type="date" min={todayIso()} value={change.start_date} onChange={e=>setChange({...change,start_date:e.target.value})} data-testid="booking-change-start"/></Field><Field label="End date"><Input required type="date" min={change.start_date} value={change.end_date} onChange={e=>setChange({...change,end_date:e.target.value})} data-testid="booking-change-end"/></Field><Field label="Reason for the change"><Textarea required minLength={3} maxLength={1000} value={change.note} onChange={e=>setChange({...change,note:e.target.value})} data-testid="booking-change-note"/></Field><Button type="submit" disabled={suggest.isPending} data-testid="booking-change-submit">Send proposal</Button></form></DialogContent></Dialog>
    </div>
  );
}

export function ManagerInventory() {
  const { t } = useTranslation();
  const ref = useReference();
  const lots = useQuery({ queryKey: ["manager-lots"], queryFn: () => apiGet<Lot[]>("/manager/lots") });
  const alerts = useQuery({ queryKey: ["manager-alerts"], queryFn: () => apiGet<Alert[]>("/manager/alerts") });
  const act = useAction(({ path, body }: { path: string; body?: object }) => apiPost(path, body));
  const [form, setForm] = useState<{ lot: Lot; mode: "release" | "inspect" } | null>(null);
  const [v, setV] = useState({ qty_kg: "", type: "outbound", temp_c: "", rh: "", condition: "good", notes: "" });
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!form) return;
    if (form.mode === "release") act.mutate({ path: `/manager/lots/${form.lot.id}/release`, body: { qty_kg: Number(v.qty_kg), type: v.type, note: v.notes || null } });
    else act.mutate({ path: `/manager/lots/${form.lot.id}/inspections`, body: { inspected_on: todayIso(), temp_c: n(v.temp_c), rh: n(v.rh), condition: v.condition, notes: v.notes || null } });
    setForm(null);
  };
  return (
    <div className="space-y-8">
      <section>
        <PageHeader title={t("storage.alerts")} />
        <div className="space-y-2">
          {alerts.data?.length === 0 && <EmptyState testid="alerts-empty" />}
          {alerts.data?.map((a) => (
            <div key={a.id} className="flex items-center gap-3 rounded-xl border bg-card p-3" data-testid={`alert-${a.id}`}>
              <ToneBadge tone={a.severity === "critical" ? "red" : a.severity === "warning" ? "amber" : "blue"}>{a.severity}</ToneBadge>
              <span className="flex-1 text-sm">{t(`storage.alertType.${a.type}`, { ...a.params, defaultValue: a.type })}</span>
              <Button size="sm" variant="ghost" onClick={() => act.mutate({ path: `/manager/alerts/${a.id}/resolve` })} data-testid={`alert-resolve-${a.id}`}>{t("storage.resolve")}</Button>
            </div>
          ))}
        </div>
      </section>
      <section>
        <PageHeader title={t("storage.lots")} sub={t("storage.lifeNote")} />
        <div className="space-y-3">
          {lots.data?.length === 0 && <EmptyState testid="lots-empty" />}
          {lots.data?.map((l) => (
            <div key={l.id} className="grid gap-3 rounded-xl border bg-card p-4 md:grid-cols-3" data-testid={`lot-${l.id}`}>
              <div><div className="flex items-center gap-2 font-semibold">{l.lot_code}<StatusBadge status={l.status} /></div>
                <div className="text-sm text-muted-foreground">{ref.crop(l.crop_id)} · {l.owner_name} · {l.chamber_name}</div>
                <div className="text-sm">{tonne(l.current_qty_kg)} / {tonne(l.received_qty_kg)} · {fmtDate(l.received_on)}</div>
                <div className="text-xs text-muted-foreground">{t("storage.lastInspected")}: {fmtDate(l.last_inspected_on)}</div></div>
              <LifeBadge life={l.storage_life} />
              <div className="flex flex-wrap items-start gap-2 md:justify-end">
                <Button size="sm" variant="outline" onClick={() => setForm({ lot: l, mode: "inspect" })} data-testid={`lot-inspect-${l.id}`}>{t("storage.inspect")}</Button>
                <Button size="sm" onClick={() => { setV({ ...v, qty_kg: String(l.current_qty_kg) }); setForm({ lot: l, mode: "release" }); }} data-testid={`lot-release-${l.id}`}>{t("storage.release")}</Button>
              </div>
            </div>
          ))}
        </div>
      </section>
      <Dialog open={!!form} onOpenChange={(o) => !o && setForm(null)}>
        <DialogContent className="max-w-md bg-white" data-testid="lot-dialog">
          <DialogHeader><DialogTitle>{form?.mode === "release" ? t("storage.release") : t("storage.inspect")} · {form?.lot.lot_code}</DialogTitle></DialogHeader>
          <form id="lot-form" className="grid grid-cols-2 gap-3" onSubmit={submit}>
            {form?.mode === "release" ? <>
              <Field label={t("common.qtyKg")}><Input required type="number" min="1" max={form.lot.current_qty_kg} value={v.qty_kg} onChange={(e) => setV({ ...v, qty_kg: e.target.value })} data-testid="release-qty-input" /></Field>
              <Field label="Type"><NativeSelect value={v.type} onChange={(e) => setV({ ...v, type: e.target.value })} data-testid="release-type-select">{["outbound", "loss"].map((x) => <option key={x} value={x}>{t(`storage.moveType.${x}`)}</option>)}</NativeSelect></Field>
            </> : <>
              <Field label={t("storage.recordedTemp")}><Input type="number" step="0.1" value={v.temp_c} onChange={(e) => setV({ ...v, temp_c: e.target.value })} data-testid="inspect-temp-input" /></Field>
              <Field label={t("storage.recordedRh")}><Input type="number" min="0" max="100" value={v.rh} onChange={(e) => setV({ ...v, rh: e.target.value })} data-testid="inspect-rh-input" /></Field>
              <Field label={t("storage.condition")}><NativeSelect value={v.condition} onChange={(e) => setV({ ...v, condition: e.target.value })} data-testid="inspect-condition-select">{["good", "watch", "poor"].map((c) => <option key={c}>{c}</option>)}</NativeSelect></Field>
            </>}
            <Field label={t("common.notes")} className="col-span-2"><Input value={v.notes} onChange={(e) => setV({ ...v, notes: e.target.value })} data-testid="lot-notes-input" /></Field>
          </form>
          <DialogFooter><Button type="submit" form="lot-form" data-testid="lot-submit-button">{t("common.save")}</Button></DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
