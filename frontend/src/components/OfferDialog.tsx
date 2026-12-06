import { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { ListingDialog } from "@/pages/Harvests";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Disclaimer, Field, NativeSelect } from "@/components/common";
import { apiGet, apiPost } from "@/lib/api";
import { qtl } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useReference } from "@/hooks/useData";
import type { Listing, Offer, Requirement } from "@/types/api";

/** Trader: offer on a given listing (optionally linking one of their requirements).
 *  Farmer: respond to a given requirement with one of their own listings. */
export function OfferDialog({ open, onOpenChange, listing, requirement, mode }: {
  open: boolean; onOpenChange: (o: boolean) => void; mode: "trader" | "farmer"; listing?: Listing; requirement?: Requirement;
}) {
  const { t } = useTranslation();
  const ref = useReference();
  const nav = useNavigate();
  const cropId = listing?.crop_id ?? requirement?.crop_id;
  const myListings = useQuery({ queryKey: ["listings", "mine"], queryFn: () => apiGet<Listing[]>("/listings/mine"), enabled: open && mode === "farmer" });
  const myReqs = useQuery({ queryKey: ["requirements", "mine"], queryFn: () => apiGet<Requirement[]>("/requirements/mine"), enabled: open && mode === "trader" });
  const [listingId, setListingId] = useState(listing?.id ?? "");
  const [reqId, setReqId] = useState(requirement?.id ?? "");
  const [qty, setQty] = useState("");
  const [price, setPrice] = useState(String(requirement?.target_price_per_qtl ?? listing?.asking_price_per_qtl ?? ""));
  const [delivery, setDelivery] = useState("");
  const [msg, setMsg] = useState("");
  const send = useAction((b: object) => apiPost<Offer>("/offers", b), t("offer.make"), (o) => { onOpenChange(false); nav(`/app/offers/${o.id}`); });

  const usable = (myListings.data ?? []).filter((l) => l.status === "active" && l.crop_id === cropId);
  const chosen = listing ?? usable.find((l) => l.id === listingId);
  const [createOpen, setCreateOpen] = useState(false);
  // Auto-select when the farmer has exactly one matching listing.
  useEffect(() => { if (mode === "farmer" && !listingId && usable.length === 1) setListingId(usable[0].id); }, [mode, listingId, usable]);
  const noListing = mode === "farmer" && myListings.isSuccess && usable.length === 0;
  const reqOptions = (myReqs.data ?? []).filter((r) => r.status === "open" && r.crop_id === cropId);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg bg-white" data-testid="offer-dialog">
        <DialogHeader><DialogTitle>{t("offer.make")} · {ref.crop(cropId)}</DialogTitle></DialogHeader>
        <form id="offer-form" className="grid gap-4" onSubmit={(e) => {
          e.preventDefault();
          send.mutate({ listing_id: listing?.id ?? listingId, requirement_id: (requirement?.id ?? reqId) || null, qty_kg: Number(qty),
            price_per_qtl: Number(price), delivery_date: delivery || null, message: msg || null });
        }}>
          {noListing && (
            <div className="rounded-lg border border-dashed border-primary/40 bg-[#F0F5EE] p-3 text-sm" data-testid="offer-no-listing">
              <p>{t("x.noListing", { crop: ref.crop(cropId) })}</p>
              <Button type="button" size="sm" className="mt-2" onClick={() => setCreateOpen(true)} data-testid="offer-create-listing-button">
                <Plus className="size-4" />{t("x.createListing", { crop: ref.crop(cropId) })}
              </Button>
            </div>
          )}
          {mode === "farmer" && !noListing && (
            <Field label={t("offer.chooseListing")}>
              <NativeSelect required value={listingId} onChange={(e) => setListingId(e.target.value)} data-testid="offer-listing-select">
                <option value="">{t("common.select")}</option>
                {usable.map((l) => <option key={l.id} value={l.id}>{ref.crop(l.crop_id)} {l.variety ?? ""} · {qtl(l.available_qty_kg)} {t("harvest.available")}</option>)}
              </NativeSelect>
            </Field>
          )}
          {mode === "trader" && reqOptions.length > 0 && (
            <Field label={`${t("offer.chooseRequirement")} (${t("common.optional")})`}>
              <NativeSelect value={reqId} onChange={(e) => setReqId(e.target.value)} data-testid="offer-requirement-select">
                <option value="">—</option>
                {reqOptions.map((r) => <option key={r.id} value={r.id}>{qtl(r.required_qty_kg)} · {ref.district(r.delivery_district_id)}</option>)}
              </NativeSelect>
            </Field>
          )}
          <div className="grid grid-cols-2 gap-3">
            <Field label={t("common.qtyKg")} hint={chosen ? `${t("harvest.available")}: ${qtl(chosen.available_qty_kg)}` : undefined}>
              <Input required type="number" min="1" max={chosen?.available_qty_kg} value={qty} onChange={(e) => setQty(e.target.value)} data-testid="offer-qty-input" />
            </Field>
            <Field label={t("common.pricePerQtl")}>
              <Input required type="number" min="1" value={price} onChange={(e) => setPrice(e.target.value)} data-testid="offer-price-input" />
            </Field>
          </div>
          <Field label={`${t("offer.deliveryDate")} (${t("common.optional")})`}><Input type="date" value={delivery} onChange={(e) => setDelivery(e.target.value)} data-testid="offer-delivery-input" /></Field>
          <Field label={`${t("offer.message")} (${t("common.optional")})`}><Textarea value={msg} onChange={(e) => setMsg(e.target.value)} maxLength={1000} data-testid="offer-message-input" /></Field>
          <Disclaimer />
        </form>
        <DialogFooter>
          <Button type="submit" form="offer-form" disabled={send.isPending || (mode === "farmer" && !listingId)} data-testid="offer-submit-button">{t("offer.make")}</Button>
        </DialogFooter>
      </DialogContent>
      {mode === "farmer" && createOpen && (
        <ListingDialog open={createOpen} onOpenChange={setCreateOpen} presetCropId={cropId} onCreated={(l) => setListingId(l.id)} />
      )}
    </Dialog>
  );
}
