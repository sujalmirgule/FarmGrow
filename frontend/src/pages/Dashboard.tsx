import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { buttonVariants } from "@/components/ui/button";
import { CapacityBar, Disclaimer, EmptyState, PageHeader, StatCard, StatusBadge } from "@/components/common";
import { apiGet } from "@/lib/api";
import { fmtDateTime, inr, qtl } from "@/lib/format";
import { useMe, useReference } from "@/hooks/useData";
import type { AdminOverview, Dashboard as DashboardT, ManagerDashboard, NotificationList, Offer } from "@/types/api";

const KEYS: Record<string, string[]> = {
  farmer: ["declarations", "active_listings", "open_offers", "pool_contributions", "deals", "bookings"],
  trader: ["open_requirements", "open_offers", "deals", "contracted_kg", "active_listings_market"],
  storage_manager: ["facilities", "pending_bookings", "active_lots", "open_alerts"],
};
const QUICK: Record<string, { to: string; key: string }[]> = {
  farmer: [{ to: "/app/harvests", key: "nav.harvests" }, { to: "/app/requirements", key: "nav.requirements" }, { to: "/app/storage", key: "nav.storage" }],
  trader: [{ to: "/app/requirements", key: "req.new" }, { to: "/app/supply", key: "nav.supply" }, { to: "/app/offers", key: "nav.offers" }],
  storage_manager: [{ to: "/app/storage/bookings", key: "nav.bookings" }, { to: "/app/storage/inventory", key: "nav.inventory" }, { to: "/app/storage/facilities", key: "storage.newFacility" }],
  admin: [{ to: "/app/admin/verifications", key: "nav.verifications" }, { to: "/app/admin/reference", key: "nav.reference" }, { to: "/app/prices", key: "prices.add" }],
};

function AdminDash() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["admin-overview"], queryFn: () => apiGet<AdminOverview>("/admin/overview") });
  const d = q.data;
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      <StatCard testid="admin-stat-pending-traders" label={t("admin.traders")} value={d?.pending_traders ?? "—"} tone={d?.pending_traders ? "warn" : "default"} />
      <StatCard testid="admin-stat-pending-facilities" label={t("admin.facilitiesQ")} value={d?.pending_facilities ?? "—"} tone={d?.pending_facilities ? "warn" : "default"} />
      <StatCard testid="admin-stat-draft-refs" label={t("admin.draftRefs")} value={d?.draft_references ?? "—"} />
      <StatCard testid="admin-stat-deals" label={t("dash.deals")} value={d?.deals ?? "—"} />
      <StatCard testid="admin-stat-requirements" label={t("dash.open_requirements")} value={d?.open_requirements ?? "—"} />
      <StatCard testid="admin-stat-listings" label={t("dash.active_listings_market")} value={d?.active_listings ?? "—"} />
      {d && Object.entries(d.users_by_role).map(([r, n]) => (
        <StatCard key={r} testid={`admin-stat-role-${r}`} label={t(`role.${r}`, { defaultValue: r })} value={n} />
      ))}
    </div>
  );
}

function ManagerCapacity() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["manager-dashboard"], queryFn: () => apiGet<ManagerDashboard>("/manager/dashboard") });
  return (
    <div className="mt-6 grid gap-4 md:grid-cols-2">
      {q.data?.facilities.map((f) => (
        <div key={f.id} className="rounded-xl border bg-card p-4" data-testid={`dash-facility-${f.id}`}>
          <div className="mb-3 flex items-center justify-between"><h3 className="font-semibold">{f.name}</h3><span className="text-xs text-muted-foreground">{t(`status.${f.status}`, { defaultValue: f.status })}</span></div>
          {f.capacity && <CapacityBar cap={f.capacity} />}
        </div>
      ))}
    </div>
  );
}

function RecentOffers({ isFarmer }: { isFarmer: boolean }) {
  const { t } = useTranslation();
  const ref = useReference();
  const q = useQuery({ queryKey: ["offers"], queryFn: () => apiGet<Offer[]>("/offers") });
  const rows = (q.data ?? []).slice(0, 5);
  return (
    <section className="rounded-xl border bg-card p-4" data-testid="dash-recent-offers">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="font-heading text-base font-semibold">{t("nav.offers")}</h2>
        <Link to="/app/offers" className="text-sm font-medium text-primary hover:underline" data-testid="dash-offers-view-all">{t("common.viewAll", { defaultValue: "View all" })}</Link>
      </div>
      {rows.length === 0 && <EmptyState />}
      <div className="divide-y">
        {rows.map((o) => (
          <Link key={o.id} to={`/app/offers/${o.id}`} className="flex items-center gap-3 py-2.5 text-sm transition-colors hover:bg-muted/40" data-testid={`dash-offer-${o.id}`}>
            <div className="min-w-0 flex-1">
              <div className="truncate font-medium">{ref.crop(o.crop_id)} · {isFarmer ? o.trader_name : o.farmer_name}</div>
              {o.latest && <div className="text-xs text-muted-foreground tabular-nums">{qtl(o.latest.qty_kg)} @ {inr(o.latest.price_per_qtl)}{t("unit.perQtl")}</div>}
            </div>
            <StatusBadge status={o.status} />
          </Link>
        ))}
      </div>
    </section>
  );
}

function RecentActivity() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["notifications"], queryFn: () => apiGet<NotificationList>("/notifications") });
  const items = (q.data?.items ?? []).slice(0, 6);
  return (
    <section className="rounded-xl border bg-card p-4" data-testid="dash-recent-activity">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="font-heading text-base font-semibold">{t("nav.notifications")}</h2>
        <Link to="/app/notifications" className="text-sm font-medium text-primary hover:underline" data-testid="dash-activity-view-all">{t("common.viewAll", { defaultValue: "View all" })}</Link>
      </div>
      {items.length === 0 && <EmptyState text={t("notif.empty")} />}
      <ul className="space-y-2">
        {items.map((n) => (
          <li key={n.id} className="flex gap-2 text-sm" data-testid={`dash-activity-${n.id}`}>
            <span className={`mt-1.5 size-2 shrink-0 rounded-full ${n.read_at ? "bg-muted-foreground/30" : "bg-primary"}`} />
            <span className="flex-1">{t(`notif.t.${n.type}`, { ...n.params, status: n.params.status ? t(`status.${n.params.status}`) : "", defaultValue: n.type })}</span>
            <span className="shrink-0 text-xs text-muted-foreground">{fmtDateTime(n.created_at)}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function Dashboard() {
  const { t } = useTranslation();
  const me = useMe().data!;
  const role = me.role!;
  const q = useQuery({ queryKey: ["dashboard"], queryFn: () => apiGet<DashboardT>("/dashboard"), enabled: role !== "admin" });
  const sub = { farmer: t("dash.farmerSub"), trader: t("dash.traderSub"), storage_manager: t("dash.managerSub"), admin: t("dash.adminSub") }[role];
  return (
    <div>
      <PageHeader title={t("dash.hello", { name: me.full_name ?? "" })} sub={sub} testid="dashboard-header"
        action={QUICK[role].map((a) => <Link key={a.to + a.key} to={a.to} className={buttonVariants({ variant: "outline" })} data-testid={`quick-${a.key.replace(/\./g, "-")}`}>{t(a.key)}</Link>)} />
      {role === "trader" && me.trader_verification === "pending" && (
        <p data-testid="trader-pending-banner" className="mb-5 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">{t("dash.pendingVerification")}</p>
      )}
      {role === "trader" && me.trader_verification === "rejected" && (
        <p data-testid="trader-rejected-banner" className="mb-5 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-900">{t("dash.rejected", { note: me.trader_verification_note ?? "" })}</p>
      )}
      {role === "trader" && (me.trader_verification === "invalid" || me.trader_verification === "unable_to_verify") && (
        <p data-testid="trader-gstin-status-banner" className="mb-5 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">{me.trader_verification_note ?? "GSTIN verification could not be completed. FarmGrow has not marked this GSTIN as verified."}</p>
      )}
      {role === "admin" ? <AdminDash /> : (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
          {KEYS[role].map((k) => {
            const v = q.data?.counts[k];
            return <StatCard key={k} testid={`dash-stat-${k}`} label={t(`dash.${k}`)} value={v == null ? "—" : k.endsWith("_kg") ? qtl(v) : v} />;
          })}
        </div>
      )}
      {role === "storage_manager" && <ManagerCapacity />}
      {role !== "admin" && (
        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          {role === "storage_manager" ? <div className="lg:col-span-2"><RecentActivity /></div> : <><RecentOffers isFarmer={role === "farmer"} /><RecentActivity /></>}
        </div>
      )}
      {(role === "farmer" || role === "trader") && <div className="mt-6"><Disclaimer /></div>}
    </div>
  );
}
