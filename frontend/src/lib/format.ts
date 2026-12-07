import i18n from "@/i18n";
import { queryClient } from './queryClient';
import type { Runtime } from '@/types/api';

const locale = () => (i18n.language === "mr" ? "mr-IN" : "en-IN");

export const inr = (v: number | null | undefined) =>
  v == null ? "—" : `₹${new Intl.NumberFormat(locale(), { maximumFractionDigits: 0 }).format(v)}`;

export const num = (v: number, digits = 1) =>
  new Intl.NumberFormat(locale(), { maximumFractionDigits: digits }).format(v);

/** Trade quantities: kg stored, quintal (100 kg) shown. */
export const qtl = (kg: number) => `${num(kg / 100)} ${i18n.t("unit.qtl")}`;
/** Storage quantities: tonne (1000 kg). */
export const tonne = (kg: number) => `${num(kg / 1000)} ${i18n.t("unit.t")}`;

export const fmtDate = (iso: string | null | undefined) => {
  if (!iso) return "—";
  const d = iso.length === 10 ? new Date(`${iso}T00:00:00`) : new Date(iso);
  return new Intl.DateTimeFormat(locale(), { day: "2-digit", month: "short", year: "numeric" }).format(d);
};

export const fmtDateTime = (iso: string) =>
  new Intl.DateTimeFormat(locale(), { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }).format(
    new Date(iso),
  );

export const todayIso = () => queryClient.getQueryData<Runtime>(['runtime'])?.today ?? new Date().toISOString().slice(0,10);
export const addDaysIso = (days: number) => new Date(new Date(`${todayIso()}T12:00:00Z`).getTime() + days * 86400000).toISOString().slice(0, 10);
