import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Sprout, Store, Warehouse } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { DistrictSelect, Field, NativeSelect } from "@/components/common";
import { LanguageToggle, RequireSignIn } from "@/components/AppShell";
import { apiPost } from "@/lib/api";
import { useAction } from "@/hooks/useAction";
import { useMe } from "@/hooks/useData";
import { cn } from "@/lib/utils";
import type { Me } from "@/types/api";

type R = "farmer" | "trader" | "storage_manager";

function OnboardingForm() {
  const { t, i18n } = useTranslation();
  const nav = useNavigate();
  const me = useMe();
  const [role, setRole] = useState<R>(()=>{const r=sessionStorage.getItem('fg_registration_role');return r==='trader'||r==='storage_manager'?r:'farmer';});
  const [f, setF] = useState({ full_name: "", phone: "", district_id: "", village: "", taluka: "", land_acres: "", fpo_name: "", business_name: "", gstin: "", apmc_license_no: "",
    pincode: "", main_crops: "", city: "", address: "", business_type: "wholesaler", commodities: "", facility_name: "", storage_type: "cold", supported_commodities: "", capacity_tonnes: "" });
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  const save = useAction((body: object) => apiPost<Me>("/me/onboarding", body), undefined, () => nav("/app", { replace: true }));

  if (me.data?.onboarded) return <Navigate to="/app" replace />;
  const opt = (v: string) => (v.trim() ? v.trim() : null);
  const list = (v: string) => v.split(",").map((x) => x.trim()).filter(Boolean);
  const x = (k: string) => t(`x.${k}`);
  const o = ` (${t("common.optional")})`;
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    save.mutate({
      role, full_name: f.full_name, phone: f.phone, district_id: Number(f.district_id), language: i18n.language === "mr" ? "mr" : "en",
      village: opt(f.village), taluka: opt(f.taluka), land_acres: f.land_acres ? Number(f.land_acres) : null, fpo_name: opt(f.fpo_name),
      business_name: opt(role === "storage_manager" ? f.facility_name : f.business_name), gstin: role === "trader" ? opt(f.gstin.toUpperCase()) : null, apmc_license_no: opt(f.apmc_license_no),
      details: role === "farmer" ? { pincode: opt(f.pincode), main_crops: list(f.main_crops) }
        : role === "trader" ? { business_type: f.business_type, city: opt(f.city), address: opt(f.address), commodities: list(f.commodities) }
        : { facility_name: opt(f.facility_name), city: opt(f.city), address: opt(f.address), storage_type: f.storage_type,
            supported_commodities: list(f.supported_commodities), capacity_tonnes: f.capacity_tonnes ? Number(f.capacity_tonnes) : null },
    });
  };
  const roles: { r: R; icon: typeof Sprout }[] = [{ r: "farmer", icon: Sprout }, { r: "trader", icon: Store }, { r: "storage_manager", icon: Warehouse }];

  return (
    <div className="min-h-dvh bg-background px-4 py-10">
      <form onSubmit={submit} className="mx-auto max-w-2xl space-y-6 rounded-2xl border bg-card p-6 shadow-sm sm:p-8" data-testid="onboarding-form">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">{t("onboarding.title")}</h1>
            <p className="mt-1 text-sm text-muted-foreground">{t("onboarding.subtitle")}</p>
          </div>
          <LanguageToggle />
        </div>
        <div className="grid gap-3 sm:grid-cols-3" role="radiogroup">
          {roles.map(({ r, icon: Icon }) => (
            <button type="button" key={r} role="radio" aria-checked={role === r} data-testid={`onboarding-role-${r}`} onClick={() => setRole(r)}
              className={cn("flex min-h-20 flex-col items-start gap-2 rounded-xl border p-4 text-left transition-colors",
                role === r ? "border-primary bg-[#F0F5EE] ring-2 ring-primary/30" : "hover:bg-muted")}>
              <Icon className="size-5 text-primary" />
              <span className="font-semibold">{t(`role.${r}`)}</span>
            </button>
          ))}
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label={t("onboarding.fullName")}><Input required minLength={2} value={f.full_name} onChange={set("full_name")} data-testid="onboarding-name-input" /></Field>
          <Field label={t("onboarding.phone")}><Input required inputMode="numeric" pattern="[6-9][0-9]{9}" value={f.phone} onChange={set("phone")} data-testid="onboarding-phone-input" /></Field>
          <Field label={t("common.district")}><DistrictSelect value={f.district_id} onChange={(v) => setF({ ...f, district_id: v })} testid="onboarding-district-select" /></Field>
          {role === "farmer" && <>
            <Field label={`${t("onboarding.village")} (${t("common.optional")})`}><Input value={f.village} onChange={set("village")} data-testid="onboarding-village-input" /></Field>
            <Field label={`${t("onboarding.taluka")} (${t("common.optional")})`}><Input value={f.taluka} onChange={set("taluka")} data-testid="onboarding-taluka-input" /></Field>
            <Field label={`${t("onboarding.land")} (${t("common.optional")})`}><Input type="number" min="0.1" step="0.1" value={f.land_acres} onChange={set("land_acres")} data-testid="onboarding-land-input" /></Field>
            <Field label={`${t("onboarding.fpo")} (${t("common.optional")})`}><Input value={f.fpo_name} onChange={set("fpo_name")} data-testid="onboarding-fpo-input" /></Field>
            <Field label={x("pincode") + o}><Input inputMode="numeric" pattern="[1-9][0-9]{5}" value={f.pincode} onChange={set("pincode")} data-testid="onboarding-pincode-input" /></Field>
            <Field label={x("mainCrops")}><Input required placeholder="Onion, Tomato" value={f.main_crops} onChange={set("main_crops")} data-testid="onboarding-main-crops-input" /></Field>
          </>}
          {role !== "farmer" && <>
            <Field label={t("onboarding.taluka") + o}><Input value={f.taluka} onChange={set("taluka")} data-testid="onboarding-taluka-input" /></Field>
            <Field label={x("city")}><Input required value={f.city} onChange={set("city")} data-testid="onboarding-city-input" /></Field>
            <Field label={x("address")} className="sm:col-span-2"><Input required value={f.address} onChange={set("address")} data-testid="onboarding-address-input" /></Field>
          </>}
          {role === "trader" && <>
            <Field label={t("onboarding.business")}><Input required value={f.business_name} onChange={set("business_name")} data-testid="onboarding-business-input" /></Field>
            <Field label={t("onboarding.gstin")}><Input required value={f.gstin} maxLength={15} onChange={(event) => setF({ ...f, gstin: event.target.value.toUpperCase() })} data-testid="onboarding-gstin-input" /></Field>
            <Field label={`${t("onboarding.apmc")} (${t("common.optional")})`}><Input value={f.apmc_license_no} onChange={set("apmc_license_no")} data-testid="onboarding-apmc-input" /></Field>
            <Field label={x("businessType")}>
              <NativeSelect value={f.business_type} onChange={set("business_type")} data-testid="onboarding-business-type-select">
                {["wholesaler", "retailer", "restaurant", "institutional buyer", "exporter", "processor", "commission agent"].map((b) => <option key={b} value={b}>{b}</option>)}
              </NativeSelect>
            </Field>
            <Field label={x("commodities")}><Input required placeholder="Onion, Potato" value={f.commodities} onChange={set("commodities")} data-testid="onboarding-commodities-input" /></Field>
          </>}
          {role === "storage_manager" && <>
            <Field label={x("facilityName")}><Input required value={f.facility_name} onChange={set("facility_name")} data-testid="onboarding-facility-name-input" /></Field>
            <Field label={x("storageType")}>
              <NativeSelect value={f.storage_type} onChange={set("storage_type")} data-testid="onboarding-storage-type-select">
                {["cold", "controlled atmosphere", "onion chawl / ventilated", "warehouse"].map((b) => <option key={b} value={b}>{b}</option>)}
              </NativeSelect>
            </Field>
            <Field label={x("supported")}><Input required placeholder="Onion, Potato" value={f.supported_commodities} onChange={set("supported_commodities")} data-testid="onboarding-supported-input" /></Field>
            <Field label={x("capacity")}><Input required type="number" min="1" value={f.capacity_tonnes} onChange={set("capacity_tonnes")} data-testid="onboarding-capacity-input" /></Field>
            <p className="text-xs text-muted-foreground sm:col-span-2" data-testid="onboarding-document-notice">Facility photos can be added after registration. This version does not collect private identity documents.</p>
          </>}
        </div>
        {role === "trader" && <p className="rounded-lg bg-[#E0F2FE] px-3 py-2 text-sm text-[#0C4A6E]">{t("onboarding.traderNote")}</p>}
        {role === "storage_manager" && <p className="rounded-lg bg-[#E0F2FE] px-3 py-2 text-sm text-[#0C4A6E]">{t("onboarding.managerNote")}</p>}
        <Button type="submit" size="lg" className="h-11 w-full" disabled={save.isPending || !f.district_id} data-testid="onboarding-submit-button">
          {t("onboarding.finish")}
        </Button>
      </form>
    </div>
  );
}

export default function Onboarding() {
  return <RequireSignIn><OnboardingForm /></RequireSignIn>;
}
