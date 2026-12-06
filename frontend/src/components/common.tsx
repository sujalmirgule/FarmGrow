import type { ReactNode, SelectHTMLAttributes } from "react";
import { useTranslation } from "react-i18next";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import { qtl, tonne } from "@/lib/format";
import { useReference } from "@/hooks/useData";
import type { Capacity } from "@/types/api";

export function PageHeader({ title, sub, action, testid }: { title: string; sub?: string; action?: ReactNode; testid?: string }) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between animate-rise" data-testid={testid ?? "page-header"}>
      <div>
        <h1 className="text-2xl font-bold text-foreground sm:text-3xl">{title}</h1>
        {sub && <p className="mt-1 max-w-2xl text-sm text-muted-foreground">{sub}</p>}
      </div>
      {action && <div className="flex flex-wrap gap-2">{action}</div>}
    </div>
  );
}

export function StatCard({ label, value, testid, tone = "default" }: { label: string; value: ReactNode; testid: string; tone?: "default" | "warn" }) {
  return (
    <div data-testid={testid} className={cn(
      "rounded-xl border bg-card p-4 shadow-[0_1px_3px_rgba(20,40,25,0.06)] transition-transform duration-150 hover:-translate-y-0.5",
      tone === "warn" && "border-amber-300 bg-amber-50",
    )}>
      <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">{label}</div>
      <div className="mt-2 font-heading text-2xl font-bold tabular-nums">{value}</div>
    </div>
  );
}

const TONE: Record<string, string> = {
  green: "bg-[#DCFCE7] text-[#14532D] border-transparent",
  amber: "bg-[#FEF3C7] text-[#78350F] border-transparent",
  blue: "bg-[#E0F2FE] text-[#0C4A6E] border-transparent",
  red: "bg-[#FEE2E2] text-[#7F1D1D] border-transparent",
  gray: "bg-muted text-muted-foreground border-transparent",
  purple: "bg-[#F3E8FF] text-[#581C87] border-transparent",
};
const STATUS_TONE: Record<string, keyof typeof TONE> = {
  active: "green", open: "green", accepted: "green", approved: "green", verified: "green", confirmed: "green",
  committed: "green", buyer_confirmed: "green", fulfilled: "green", completed: "blue", in_storage: "green",
  pending: "amber", countered: "amber", requested: "amber", interested: "amber", invited: "blue", declared: "blue",
  forming: "blue", target_reached: "green", draft: "amber", partially_released: "blue", listed: "blue", harvested: "blue",
};

export function StatusBadge({ status, testid }: { status: string; testid?: string }) {
  const { t } = useTranslation();
  return (
    <Badge data-testid={testid ?? `status-${status}`} className={cn("rounded-full font-semibold", TONE[STATUS_TONE[status] ?? "gray"])}>
      {t(`status.${status}`, { defaultValue: status })}
    </Badge>
  );
}

export function DemoBadge({ show = true }: { show?: boolean }) {
  const { t } = useTranslation();
  if (!show) return null;
  return <Badge data-testid="demo-badge" className={cn("rounded-full font-semibold", TONE.purple)}>{t("common.demo")}</Badge>;
}

export function ToneBadge({ tone, children, testid }: { tone: keyof typeof TONE; children: ReactNode; testid?: string }) {
  return <Badge data-testid={testid} className={cn("rounded-full font-semibold", TONE[tone])}>{children}</Badge>;
}

export function EmptyState({ text, testid }: { text?: string; testid?: string }) {
  const { t } = useTranslation();
  return (
    <div data-testid={testid ?? "empty-state"} className="rounded-xl border border-dashed bg-card/60 px-6 py-10 text-center text-sm text-muted-foreground">
      {text ?? t("common.none")}
    </div>
  );
}

export function Field({ label, children, hint, className }: { label: string; children: ReactNode; hint?: string; className?: string }) {
  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <Label className="text-sm font-medium">{label}</Label>
      {children}
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

export function NativeSelect({ className, children, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      {...props}
      className={cn(
        "h-10 w-full rounded-lg border border-input bg-background px-3 text-sm outline-none transition-colors focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/30",
        className,
      )}
    >
      {children}
    </select>
  );
}

export function CropSelect({ value, onChange, testid, includeAll }: { value: string; onChange: (v: string) => void; testid: string; includeAll?: boolean }) {
  const ref = useReference();
  const { t } = useTranslation();
  return (
    <NativeSelect data-testid={testid} value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">{includeAll ? t("common.all") : t("common.select")}</option>
      {ref.data?.crops.map((c) => <option key={c.id} value={c.id}>{ref.mr ? c.name_mr : c.name_en}</option>)}
    </NativeSelect>
  );
}

export function DistrictSelect({ value, onChange, testid, includeAll }: { value: string; onChange: (v: string) => void; testid: string; includeAll?: boolean }) {
  const ref = useReference();
  const { t } = useTranslation();
  return (
    <NativeSelect data-testid={testid} value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">{includeAll ? t("common.all") : t("common.select")}</option>
      {ref.data?.districts.map((d) => <option key={d.id} value={d.id}>{ref.mr ? d.name_mr : d.name_en}</option>)}
    </NativeSelect>
  );
}

/** Capacity / Occupied / Reserved / Available as separate segments. */
export function CapacityBar({ cap, testid }: { cap: Capacity; testid?: string }) {
  const { t } = useTranslation();
  const pct = (v: number) => (cap.capacity_kg > 0 ? Math.min(100, (v / cap.capacity_kg) * 100) : 0);
  return (
    <div data-testid={testid ?? "capacity-bar"} className="space-y-2">
      <div className="flex h-3 w-full overflow-hidden rounded-full bg-[#DCFCE7]" role="img"
        aria-label={`${t("storage.occupied")} ${tonne(cap.occupied_kg)}, ${t("storage.reserved")} ${tonne(cap.reserved_kg)}, ${t("storage.available")} ${tonne(cap.available_kg)}`}>
        <div className="h-full bg-[#1E6B38]" style={{ width: `${pct(cap.occupied_kg)}%` }} />
        <div className="h-full bg-[#0369A1]" style={{ width: `${pct(cap.reserved_kg)}%` }} />
      </div>
      <dl className="grid grid-cols-2 gap-x-3 gap-y-1 text-xs sm:grid-cols-4">
        <div><dt className="text-muted-foreground">{t("storage.capacity")}</dt><dd className="font-semibold tabular-nums">{tonne(cap.capacity_kg)}</dd></div>
        <div><dt className="flex items-center gap-1 text-muted-foreground"><span className="size-2 rounded-full bg-[#1E6B38]" />{t("storage.occupied")}</dt><dd className="font-semibold tabular-nums">{tonne(cap.occupied_kg)}</dd></div>
        <div><dt className="flex items-center gap-1 text-muted-foreground"><span className="size-2 rounded-full bg-[#0369A1]" />{t("storage.reserved")}</dt><dd className="font-semibold tabular-nums">{tonne(cap.reserved_kg)}</dd></div>
        <div><dt className="flex items-center gap-1 text-muted-foreground"><span className="size-2 rounded-full bg-[#86EFAC]" />{t("storage.available")}</dt><dd data-testid="capacity-available" className="font-semibold tabular-nums text-[#15803D]">{tonne(cap.available_kg)}</dd></div>
      </dl>
      {cap.pending_kg > 0 && <p className="text-xs text-amber-700">{t("storage.pending")}: {tonne(cap.pending_kg)}</p>}
    </div>
  );
}

/** Committed (solid) vs interested (hatched, never counted). */
export function PoolProgress({ target, committed, interested, testid }: { target: number; committed: number; interested: number; testid?: string }) {
  const { t } = useTranslation();
  const c = target > 0 ? Math.min(100, (committed / target) * 100) : 0;
  const i = target > 0 ? Math.min(100 - c, (interested / target) * 100) : 0;
  return (
    <div data-testid={testid ?? "pool-progress"} className="space-y-1.5">
      <div className="flex h-3 w-full overflow-hidden rounded-full bg-muted">
        <div className="h-full bg-[#1E6B38] transition-[width] duration-500" style={{ width: `${c}%` }} />
        <div className="hatch h-full opacity-70" style={{ width: `${i}%` }} />
      </div>
      <div className="flex flex-wrap justify-between gap-2 text-xs">
        <span className="flex items-center gap-1"><span className="size-2 rounded-full bg-[#1E6B38]" />{t("pool.legendCommitted")}: <b data-testid="pool-committed" className="tabular-nums">{qtl(committed)}</b></span>
        <span className="flex items-center gap-1"><span className="hatch size-2 rounded-full" />{t("pool.legendInterested")}: <b className="tabular-nums">{qtl(interested)}</b></span>
        <span className="text-muted-foreground">{t("pool.target")}: <b className="tabular-nums text-foreground">{qtl(target)}</b></span>
      </div>
    </div>
  );
}

export function Disclaimer() {
  const { t } = useTranslation();
  return <p data-testid="disclaimer" className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">{t("common.disclaimer")}</p>;
}
