import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { CropSelect, DistrictSelect, EmptyState, PageHeader, ToneBadge } from "@/components/common";
import { OfferDialog } from "@/components/OfferDialog";
import { MediaGallery } from "@/components/MediaGallery";
import { apiGet } from "@/lib/api";
import { fmtDate, inr, qtl } from "@/lib/format";
import { useMe, useReference } from "@/hooks/useData";
import type { Declaration, Listing } from "@/types/api";
import { PhotoGallery } from "@/components/Photos";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/common";

export default function Supply() {
  const { t } = useTranslation();
  const ref = useReference();
  const verified = useMe().data?.trader_verification === "verified";
  const [crop, setCrop] = useState("");
  const [district, setDistrict] = useState("");
  const [search,setSearch]=useState('');const [grade,setGrade]=useState('');const [qty,setQty]=useState('');const [date,setDate]=useState('');
  const qs = `?${new URLSearchParams({...(crop ? {crop_id:crop}:{}),...(district ? {district_id:district}:{}),...(grade ? {grade}:{}),...(qty ? {min_qty:qty}:{}),...(date ? {available_on:date}:{}),...(search ? {search}:{})})}`;
  const listings = useQuery({ queryKey: ["listings", "browse", qs], queryFn: () => apiGet<Listing[]>(`/listings${qs}`) });
  const upcoming = useQuery({ queryKey: ["declarations", "upcoming", qs], queryFn: () => apiGet<Declaration[]>(`/declarations/upcoming${qs}`) });
  const [offerFor, setOfferFor] = useState<Listing | null>(null);
  return (
    <div>
      <PageHeader title={t("nav.supply")} action={<div className="grid w-full grid-cols-2 gap-2 sm:w-96">
        <CropSelect value={crop} onChange={setCrop} testid="supply-filter-crop" includeAll />
        <DistrictSelect value={district} onChange={setDistrict} testid="supply-filter-district" includeAll />
      </div>} />
      <div className="mb-4 grid gap-2 sm:grid-cols-4"><Input placeholder="Search farmer, variety or location" aria-label="Search harvest" value={search} onChange={e=>setSearch(e.target.value)} data-testid="supply-search" /><NativeSelect aria-label="Quality grade" value={grade} onChange={e=>setGrade(e.target.value)} data-testid="supply-grade"><option value="">All grades</option>{['A','B','C','FAQ'].map(g=><option key={g}>{g}</option>)}</NativeSelect><Input type="number" min="0" placeholder="Minimum kg" aria-label="Minimum quantity" value={qty} onChange={e=>setQty(e.target.value)} data-testid="supply-min-quantity"/><Input type="date" aria-label="Availability date" value={date} onChange={e=>setDate(e.target.value)} data-testid="supply-date" /></div>
      <Tabs defaultValue="listings">
        <TabsList><TabsTrigger value="listings" data-testid="tab-supply-listings">{t("harvest.listTitle")}</TabsTrigger><TabsTrigger value="upcoming" data-testid="tab-supply-upcoming">{t("harvest.declTitle")}</TabsTrigger></TabsList>
        <TabsContent value="listings" className="mt-4 grid gap-3 md:grid-cols-2">
          {listings.data?.length === 0 && <EmptyState />}
          {listings.data?.map((l) => (
            <div key={l.id} className="rounded-xl border bg-card p-4 transition-transform duration-150 hover:-translate-y-0.5" data-testid={`supply-listing-${l.id}`}>
              <PhotoGallery photos={l.photos} id={`supply-${l.id}`} />
              <div className="flex flex-wrap items-center gap-2"><span className="font-heading font-semibold">{ref.crop(l.crop_id)}</span>{l.variety && <span className="text-sm text-muted-foreground">{l.variety}</span>}{l.grade && <ToneBadge tone="green">{l.grade}</ToneBadge>}</div>
              <div className="mt-1 text-sm text-muted-foreground">{l.farmer_name} · {ref.district(l.district_id)}{l.pickup_location ? ` (${l.pickup_location})` : ""}</div>
              <div className="mt-3 flex items-end justify-between gap-3">
                <div className="text-sm"><div className="font-heading text-lg font-bold">{qtl(l.available_qty_kg)}</div><div className="text-muted-foreground">{inr(l.asking_price_per_qtl)}{t("unit.perQtl")} · {fmtDate(l.available_from)}</div></div>
                <Button size="sm" disabled={!verified} onClick={() => setOfferFor(l)} data-testid={`supply-offer-${l.id}`}>{t("offer.make")}</Button>
              </div>
              <MediaGallery images={l.images} entityType="listing" entityId={l.id} label="Produce photos" />
            </div>
          ))}
        </TabsContent>
        <TabsContent value="upcoming" className="mt-4 grid gap-3 md:grid-cols-2">
          {upcoming.data?.length === 0 && <EmptyState />}
          {upcoming.data?.map((d) => (
            <div key={d.id} className="rounded-xl border bg-card p-4" data-testid={`supply-declaration-${d.id}`}>
              <div className="flex flex-wrap items-center gap-2"><span className="font-heading font-semibold">{ref.crop(d.crop_id)}</span>{d.variety && <span className="text-sm text-muted-foreground">{d.variety}</span>}<ToneBadge tone="blue">{t("req.expectedHarvest")}</ToneBadge></div>
              <div className="mt-1 text-sm text-muted-foreground">{d.farmer_name} · {ref.district(d.district_id)}</div>
              <div className="mt-2 text-sm"><b>{qtl(d.expected_qty_kg)}</b> · {fmtDate(d.expected_from)} – {fmtDate(d.expected_to)}</div>
              <MediaGallery images={d.images} entityType="declaration" entityId={d.id} label="Harvest photos" />
            </div>
          ))}
        </TabsContent>
      </Tabs>
      {offerFor && <OfferDialog key={offerFor.id} open onOpenChange={(o) => !o && setOfferFor(null)} mode="trader" listing={offerFor} />}
    </div>
  );
}
