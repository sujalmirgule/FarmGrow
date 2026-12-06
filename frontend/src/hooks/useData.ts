import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { apiGet } from "@/lib/api";
import type { Me, Reference } from "@/types/api";

export function useMe(enabled = true) {
  return useQuery({ queryKey: ["me"], queryFn: () => apiGet<Me>("/me"), enabled, retry: 1 });
}

export function useReference() {
  const q = useQuery({ queryKey: ["reference"], queryFn: () => apiGet<Reference>("/reference"), staleTime: 3600_000 });
  const { i18n } = useTranslation();
  const mr = i18n.language === "mr";
  const crop = (id: number | null | undefined) => {
    const c = q.data?.crops.find((x) => x.id === id);
    return c ? (mr ? c.name_mr : c.name_en) : "—";
  };
  const district = (id: number | null | undefined) => {
    const d = q.data?.districts.find((x) => x.id === id);
    return d ? (mr ? d.name_mr : d.name_en) : "—";
  };
  const market = (id: number | null | undefined) => {
    const m = q.data?.markets.find((x) => x.id === id);
    return m ? (mr ? m.name_mr : m.name_en) : "—";
  };
  return { ...q, crop, district, market, mr };
}
