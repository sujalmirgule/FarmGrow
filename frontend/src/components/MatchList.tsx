import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { DemoBadge, EmptyState, ToneBadge } from "@/components/common";
import { fmtDate, inr, qtl } from "@/lib/format";
import { useReference } from "@/hooks/useData";
import type { Match } from "@/types/api";
import { MediaGallery } from "@/components/MediaGallery";

export function MatchList({ matches, loading, action }: { matches?: Match[]; loading?: boolean; action?: (m: Match) => ReactNode }) {
  const { t } = useTranslation();
  const ref = useReference();
  if (loading) return <p className="text-sm text-muted-foreground">{t("common.loading")}</p>;
  if (!matches?.length) return <EmptyState testid="matches-empty" />;
  return (
    <div className="max-h-[65vh] space-y-3 overflow-y-auto pr-1" data-testid="match-list">
      {matches.map((m) => (
        <div key={m.kind + m.id} className="rounded-xl border p-3" data-testid={`match-${m.id}`}>
          <div className="flex items-start gap-3">
            <div className="grid size-12 shrink-0 place-items-center rounded-lg bg-[#F0F5EE] font-heading text-lg font-bold text-primary" title={t("req.matchScore")} data-testid={`match-score-${m.id}`}>{m.score}</div>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-semibold">{m.counterparty_name ?? "—"}</span>
                <ToneBadge tone={m.kind === "declaration" ? "blue" : "green"}>{m.kind === "declaration" ? t("req.expectedHarvest") : m.kind === "listing" ? t("req.listingKind") : t("nav.requirements")}</ToneBadge>
                <DemoBadge show={m.is_demo} />
              </div>
              <div className="mt-0.5 text-sm text-muted-foreground">{ref.crop(m.crop_id)}{m.variety ? ` · ${m.variety}` : ""}{m.grade ? ` · ${m.grade}` : ""} · {qtl(m.qty_kg)} · {m.price_per_qtl ? `${inr(m.price_per_qtl)}${t("unit.perQtl")}` : "—"} · {ref.district(m.district_id)} · {fmtDate(m.date_from)}{m.date_to ? ` – ${fmtDate(m.date_to)}` : ""}</div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {Object.entries(m.breakdown).map(([k, v]) => <span key={k} className="rounded-full bg-muted px-2 py-0.5 text-[11px]">{t(`req.breakdown.${k}`)} {v}</span>)}
              </div>
              {m.images.length > 0 && <MediaGallery images={m.images} entityType={m.kind === "declaration" ? "declaration" : "listing"} entityId={m.id} label="Harvest photos" />}
            </div>
            {action?.(m)}
          </div>
        </div>
      ))}
    </div>
  );
}
