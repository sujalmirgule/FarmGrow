import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { CapacityBar, CropSelect, DistrictSelect, EmptyState, Field, NativeSelect, PageHeader, StatusBadge, ToneBadge } from "@/components/common";
import Conversation from "@/components/Conversation";
import { apiGet, apiPost } from "@/lib/api";
import { addDaysIso, fmtDate, inr, num, tonne, todayIso } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useReference } from "@/hooks/useData";
import { MediaGallery } from "@/components/MediaGallery";
import { MapPin, Navigation } from "lucide-react";
import { approximateDistanceKm, directionsUrl } from "@/lib/maps";
import type { Booking, Facility, Lot, StorageLife } from "@/types/api";
import { PhotoGallery } from "@/components/Photos";
import { ReviewButton } from "@/components/Reviews";

export function LifeBadge({ life }: { life: StorageLife | null }) {
  const { t } = useTranslation();
  if (!life) return null;
  const tone = life.status === "within_reference_conditions" ? "green" : life.status === "outside_reference_conditions" ? "amber" : "gray";
  const label = life.status === "within_reference_conditions" ? t("storage.lifeWithin") : life.status === "outside_reference_conditions" ? t("storage.lifeOutside") : t("storage.lifeNone");
  return (
    <div className="space-y-1 text-xs" data-testid="storage-life">
      <ToneBadge tone={tone}>{label}</ToneBadge>
      {life.earliest_end && <div>{t("storage.lifeRange", { a: fmtDate(life.earliest_end), b: fmtDate(life.latest_end) })}</div>}
      {life.source_name && <div className="text-muted-foreground">{t("harvest.source")}: {life.source_name}</div>}
    </div>
  );
}

function BookDialog({ facility, onOpenChange, start, end }: { facility: Facility | null; onOpenChange: (o: boolean) => void; start: string; end: string }) {
  const { t } = useTranslation();
  const [f, setF] = useState({ chamber_id: "", crop_id: "", qty_kg: "", start_date: start, end_date: end, requester_note: "" });
  const book = useAction((b: object) => apiPost<Booking>("/storage/bookings", b), t("storage.book"), () => onOpenChange(false));
  const days = Math.max(0, (new Date(f.end_date).getTime() - new Date(f.start_date).getTime()) / 86400000);
  const est = facility && f.qty_kg ? (Number(f.qty_kg) / 1000) * facility.rate_per_tonne_month * (days / 30) : 0;
  return (
    <Dialog open={!!facility} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg bg-white" data-testid="booking-dialog">
        <DialogHeader><DialogTitle>{t("storage.book")} · {facility?.name}</DialogTitle></DialogHeader>
        <form id="book-form" className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); book.mutate({ ...f, facility_id: facility!.id, crop_id: Number(f.crop_id), qty_kg: Number(f.qty_kg), requester_note: f.requester_note || null }); }}>
          <Field label={t("storage.chamber")} className="sm:col-span-2">
            <NativeSelect required value={f.chamber_id} onChange={(e) => setF({ ...f, chamber_id: e.target.value })} data-testid="booking-chamber-select">
              <option value="">{t("common.select")}</option>
              {facility?.chambers.filter((c) => c.status === "active").map((c) => <option key={c.id} value={c.id}>{c.name} · {c.temp_c_min ?? "?"}–{c.temp_c_max ?? "?"} °C · {t("storage.available")} {tonne(c.capacity?.available_kg ?? 0)}</option>)}
            </NativeSelect>
          </Field>
          <Field label={t("common.crop")}><CropSelect value={f.crop_id} onChange={(v) => setF({ ...f, crop_id: v })} testid="booking-crop-select" /></Field>
          <Field label={t("common.qtyKg")}><Input required type="number" min="1" value={f.qty_kg} onChange={(e) => setF({ ...f, qty_kg: e.target.value })} data-testid="booking-qty-input" /></Field>
          <Field label={t("storage.startDate")}><Input required type="date" min={todayIso()} value={f.start_date} onChange={(e) => setF({ ...f, start_date: e.target.value })} data-testid="booking-start-input" /></Field>
          <Field label={t("storage.endDate")} hint={facility ? t("storage.minDuration", { n: facility.min_duration_days }) : undefined}><Input required type="date" min={f.start_date} value={f.end_date} onChange={(e) => setF({ ...f, end_date: e.target.value })} data-testid="booking-end-input" /></Field>
          <div className="rounded-lg bg-[#F0F5EE] p-3 text-sm sm:col-span-2" data-testid="booking-estimate">
            <div className="font-semibold">{t("storage.estimate")}: {inr(est)}</div>
            <div className="text-xs text-muted-foreground">{num(Number(f.qty_kg || 0) / 1000, 2)} t × {inr(facility?.rate_per_tonne_month)} × {num(days / 30, 2)} · {t("storage.estimateNote")}</div>
          </div>
        </form>
        <DialogFooter><Button type="submit" form="book-form" disabled={book.isPending || !f.crop_id || !f.chamber_id} data-testid="booking-submit-button">{t("storage.book")}</Button></DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

export default function Storage() {
  const { t } = useTranslation();
  const ref = useReference();
  const [district, setDistrict] = useState("");
  const [locationQuery, setLocationQuery] = useState("");
  const [farmerLocation, setFarmerLocation] = useState<{ latitude: number; longitude: number } | null>(null);
  const [locationError, setLocationError] = useState<string | null>(null);
  const [start, setStart] = useState(todayIso());
  const [end, setEnd] = useState(addDaysIso(60));
  const qs = `?start=${start}&end=${end}${district ? `&district_id=${district}` : ""}${locationQuery.trim() ? `&location_query=${encodeURIComponent(locationQuery.trim())}` : ""}`;
  const facs = useQuery({ queryKey: ["facilities", qs], queryFn: () => apiGet<Facility[]>(`/storage/facilities${qs}`) });
  const bookings = useQuery({ queryKey: ["bookings", "mine"], queryFn: () => apiGet<Booking[]>("/storage/bookings/mine") });
  const lots = useQuery({ queryKey: ["lots", "mine"], queryFn: () => apiGet<Lot[]>("/storage/lots/mine") });
  const [bookFor, setBookFor] = useState<Facility | null>(null);
  const cancel = useAction((id: string) => apiPost(`/storage/bookings/${id}/cancel`));
  const facilities = useMemo(() => (facs.data ?? []).map((facility) => ({ facility, distance: farmerLocation ? approximateDistanceKm(farmerLocation, facility) : null }))
    .sort((a, b) => a.distance == null || b.distance == null ? 0 : a.distance - b.distance), [facs.data, farmerLocation]);
  const useMyLocation = () => {
    if (!navigator.geolocation) { setLocationError("Location is not supported by this browser. Search by village, city, district or PIN code instead."); return; }
    navigator.geolocation.getCurrentPosition((position) => { setFarmerLocation({ latitude: position.coords.latitude, longitude: position.coords.longitude }); setLocationError(null); }, () => setLocationError("Location permission was not granted. Search by village, city, district or PIN code instead."), { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 });
  };
  return (
    <div>
      <PageHeader title={t("storage.title")} sub={t("storage.sub")} />
      <Tabs defaultValue="discover">
        <TabsList><TabsTrigger value="discover" data-testid="tab-storage-discover">{t("storage.discover")}</TabsTrigger><TabsTrigger value="bookings" data-testid="tab-storage-bookings">{t("storage.myBookings")}</TabsTrigger><TabsTrigger value="lots" data-testid="tab-storage-lots">{t("storage.myLots")}</TabsTrigger></TabsList>
        <TabsContent value="discover" className="mt-4 space-y-4">
          <div className="grid gap-3 sm:grid-cols-4">
            <Field label={t("common.district")}><DistrictSelect value={district} onChange={setDistrict} testid="storage-filter-district" includeAll /></Field>
            <Field label="Village, city or PIN"><Input value={locationQuery} onChange={(e) => setLocationQuery(e.target.value)} placeholder="Search location" data-testid="storage-location-search" /></Field>
            <Field label={`${t("storage.window")} — ${t("common.from")}`}><Input type="date" value={start} onChange={(e) => setStart(e.target.value)} data-testid="storage-filter-start" /></Field>
            <Field label={t("common.to")}><Input type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} data-testid="storage-filter-end" /></Field>
          </div>
          <div className="flex flex-wrap items-center gap-3"><Button type="button" variant="outline" size="sm" onClick={useMyLocation} data-testid="storage-use-location-button"><MapPin className="size-4" />Use my location</Button>{farmerLocation && <span className="text-xs text-muted-foreground" data-testid="storage-location-enabled">Nearby facilities are sorted by approximate straight-line distance.</span>}{locationError && <span className="text-xs text-amber-800" data-testid="storage-location-error">{locationError}</span>}</div>
          {facs.data?.length === 0 && <EmptyState />}
          <div className="grid gap-4 md:grid-cols-2">
            {facilities.map(({ facility: f, distance }) => (
              <div key={f.id} className="rounded-xl border bg-card p-4" data-testid={`facility-card-${f.id}`}>
<<<<<<< HEAD
                <div className="flex flex-wrap items-center gap-2"><h3 className="font-heading font-semibold">{f.name}</h3><ToneBadge tone="blue">{t(`storage.facilityType.${f.facility_type}`)}</ToneBadge><DemoBadge show={f.is_demo} /></div>
                <p className="text-sm text-muted-foreground">{f.village}, {f.city}, {ref.district(f.district_id)} · {f.address} · {f.pincode}</p>
                {distance != null && <p className="mt-1 text-xs text-muted-foreground" data-testid={`facility-distance-${f.id}`}>Approx. {distance.toFixed(1)} km away (straight line)</p>}
=======
                <PhotoGallery photos={f.photos} id={`storage-facility-${f.id}`} />
                <div className="flex flex-wrap items-center gap-2"><h3 className="font-heading font-semibold">{f.name}</h3><ToneBadge tone="blue">{t(`storage.facilityType.${f.facility_type}`)}</ToneBadge></div>
                <p className="text-sm text-muted-foreground">{ref.district(f.district_id)} · {f.address}</p>
                <p className="mt-1 text-xs text-muted-foreground" data-testid={`facility-crop-guidance-${f.id}`}>Supported crops: {f.supported_crop_ids?.map(c=>ref.crop(c)).join(', ') || 'Ask the manager'}. Room temperatures are manager-entered setpoints, not live sensor readings or crop recommendations.</p>
>>>>>>> Sanjay
                <p className="mt-1 text-sm">{t("storage.rate")}: <b>{inr(f.rate_per_tonne_month)}</b>{t("unit.perTonneMonth")} · {t("storage.minDuration", { n: f.min_duration_days })}</p>
                {f.capacity && <div className="mt-3"><CapacityBar cap={f.capacity} testid={`facility-capacity-${f.id}`} /></div>}
                <MediaGallery images={f.images} entityType="facility" entityId={f.id} label="Facility photos" />
                <div className="mt-3 flex flex-wrap gap-2"><Button size="sm" onClick={() => setBookFor(f)} data-testid={`facility-book-${f.id}`}>{t("storage.book")}</Button>{directionsUrl(f.latitude, f.longitude) ? <a href={directionsUrl(f.latitude, f.longitude)!} target="_blank" rel="noreferrer" data-testid={`facility-directions-${f.id}`} className="inline-flex h-9 items-center gap-2 rounded-md border px-3 text-sm font-medium hover:bg-muted"><Navigation className="size-4" />Get directions</a> : <span className="text-xs text-muted-foreground" data-testid={`facility-directions-unavailable-${f.id}`}>Directions unavailable until the facility location is verified.</span>}</div>
              </div>
            ))}
          </div>
        </TabsContent>
        <TabsContent value="bookings" className="mt-4 space-y-3">
          {bookings.data?.length === 0 && <EmptyState />}
          {bookings.data?.map((b) => (
            <div key={b.id} className="flex flex-col gap-2 rounded-xl border bg-card p-4 sm:flex-row sm:items-center" data-testid={`my-booking-${b.id}`}>
              <div className="flex-1"><div className="flex flex-wrap items-center gap-2"><span className="font-semibold">{b.facility_name}</span><StatusBadge status={b.status} /></div>
                <div className="text-sm text-muted-foreground">{ref.crop(b.crop_id)} · {tonne(b.qty_kg)} · {fmtDate(b.start_date)} – {fmtDate(b.end_date)} · {t("storage.estimate")} {inr(b.estimated_cost)}</div>
<<<<<<< HEAD
                {b.facility_address && <div className="mt-1 text-xs text-muted-foreground">{b.facility_address}{b.facility_contact_phone ? ` · ${b.facility_contact_phone}` : ""}</div>}{b.decision_note && <div className="text-xs">{b.decision_note}</div>}</div>
              {directionsUrl(b.facility_latitude, b.facility_longitude) && <a href={directionsUrl(b.facility_latitude, b.facility_longitude)!} target="_blank" rel="noreferrer" data-testid={`booking-directions-${b.id}`} className="inline-flex h-9 items-center gap-2 rounded-md border px-3 text-sm font-medium hover:bg-muted"><Navigation className="size-4" />Get directions</a>}
              {(b.status === "requested" || (b.status === "approved" && b.received_qty_kg === 0)) && <Button size="sm" variant="ghost" onClick={() => cancel.mutate(b.id)} data-testid={`my-booking-cancel-${b.id}`}>{t("storage.cancel")}</Button>}
=======
                {b.decision_note && <div className="text-xs">{b.decision_note}</div>}</div>
              {(b.status === "requested" || b.status==='changes_proposed' || (b.status === "approved" && b.received_qty_kg === 0)) && <Button size="sm" variant="ghost" onClick={() => cancel.mutate(b.id)} data-testid={`my-booking-cancel-${b.id}`}>{t("storage.cancel")}</Button>}
              {b.suggested_change&&<BookingProposal booking={b}/>}
              {b.status === 'completed' && <ReviewButton transactionId={b.id} />}
              <Conversation kind="booking" id={b.id}/>
>>>>>>> Sanjay
            </div>
          ))}
        </TabsContent>
        <TabsContent value="lots" className="mt-4 space-y-3">
          {lots.data?.length === 0 && <EmptyState />}
          {lots.data?.map((l) => (
            <div key={l.id} className="grid gap-2 rounded-xl border bg-card p-4 sm:grid-cols-3" data-testid={`my-lot-${l.id}`}>
              <div><div className="font-semibold">{ref.crop(l.crop_id)} · {l.lot_code}</div><div className="text-sm text-muted-foreground">{tonne(l.current_qty_kg)} · {fmtDate(l.received_on)}</div></div>
              <div className="sm:col-span-2"><LifeBadge life={l.storage_life} /></div>
            </div>
          ))}
          <p className="text-xs text-muted-foreground">{t("storage.lifeNote")}</p>
        </TabsContent>
      </Tabs>
      {bookFor && <BookDialog key={bookFor.id} facility={bookFor} onOpenChange={(o) => !o && setBookFor(null)} start={start} end={end} />}
    </div>
  );
}

function BookingProposal({booking:b}:{booking:Booking}){const accept=useAction(()=>apiPost(`/storage/bookings/${b.id}/accept-change`),'Revised request sent for manager approval');const c=b.suggested_change;if(!c)return null;return <div className="rounded-lg bg-blue-50 p-3 text-sm" data-testid={`booking-proposal-${b.id}`}><p>{c.qty_kg} kg · {c.start_date} – {c.end_date}</p><p>{c.note}</p><Button size="sm" className="mt-2" disabled={accept.isPending} data-testid={`booking-accept-change-${b.id}`} onClick={()=>accept.mutate(undefined)}>Agree & request approval</Button></div>}
