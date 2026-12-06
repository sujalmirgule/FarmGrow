import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CropSelect, DemoBadge, EmptyState, Field, NativeSelect, PageHeader, StatusBadge, ToneBadge } from "@/components/common";
import { apiGet, apiPatch, apiPost } from "@/lib/api";
import { fmtDate, fmtDateTime, inr } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useMe, useReference } from "@/hooks/useData";
import type { AdminUser, CropReference, Facility, NotificationList, Price } from "@/types/api";

export function Prices() {
  const { t } = useTranslation();
  const ref = useReference();
  const isAdmin = useMe().data?.role === "admin";
  const [crop, setCrop] = useState("");
  const q = useQuery({ queryKey: ["prices", crop], queryFn: () => apiGet<Price[]>(`/prices${crop ? `?crop_id=${crop}` : ""}`) });
  const [f, setF] = useState({ crop_id: "", market_id: "", variety: "", price_date: "", min_price: "", max_price: "", modal_price: "", source_ref: "" });
  const add = useAction((b: object) => apiPost<Price>("/admin/prices", b), t("prices.add"));
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setF({ ...f, [k]: e.target.value });
  return (
    <div>
      <PageHeader title={t("prices.title")} sub={t("prices.sub")} action={<div className="w-56"><CropSelect value={crop} onChange={setCrop} testid="prices-filter-crop" includeAll /></div>} />
      <p className="mb-4 text-xs text-muted-foreground" data-testid="agmarknet-pending-note">{t("prices.agmarkPending")}</p>
      {isAdmin && (
        <form className="mb-6 grid gap-3 rounded-xl border bg-card p-4 sm:grid-cols-4" data-testid="admin-price-form" onSubmit={(e) => {
          e.preventDefault();
          add.mutate({ ...f, crop_id: Number(f.crop_id), market_id: Number(f.market_id), min_price: Number(f.min_price), max_price: Number(f.max_price), modal_price: Number(f.modal_price) });
        }}>
          <Field label={t("common.crop")}><CropSelect value={f.crop_id} onChange={(v) => setF({ ...f, crop_id: v })} testid="price-crop-select" /></Field>
          <Field label={t("prices.market")}><NativeSelect required value={f.market_id} onChange={set("market_id")} data-testid="price-market-select"><option value="">{t("common.select")}</option>{ref.data?.markets.map((m) => <option key={m.id} value={m.id}>{ref.mr ? m.name_mr : m.name_en}</option>)}</NativeSelect></Field>
          <Field label={t("prices.priceDate")}><Input required type="date" value={f.price_date} onChange={set("price_date")} data-testid="price-date-input" /></Field>
          <Field label={`${t("common.variety")} (${t("common.optional")})`}><Input value={f.variety} onChange={set("variety")} data-testid="price-variety-input" /></Field>
          <Field label={`${t("prices.min")} ₹`}><Input required type="number" min="1" value={f.min_price} onChange={set("min_price")} data-testid="price-min-input" /></Field>
          <Field label={`${t("prices.modal")} ₹`}><Input required type="number" min="1" value={f.modal_price} onChange={set("modal_price")} data-testid="price-modal-input" /></Field>
          <Field label={`${t("prices.max")} ₹`}><Input required type="number" min="1" value={f.max_price} onChange={set("max_price")} data-testid="price-max-input" /></Field>
          <Field label={t("prices.sourceRef")}><Input required minLength={3} value={f.source_ref} onChange={set("source_ref")} data-testid="price-source-input" /></Field>
          <Button type="submit" className="sm:col-span-4 sm:w-fit" disabled={add.isPending || !f.crop_id} data-testid="price-submit-button">{t("prices.add")}</Button>
        </form>
      )}
      {q.data?.length === 0 ? <EmptyState /> : (
        <div className="rounded-xl border bg-card">
          <Table>
            <TableHeader><TableRow><TableHead>{t("common.crop")}</TableHead><TableHead>{t("prices.market")}</TableHead><TableHead className="text-right">{t("prices.min")}</TableHead><TableHead className="text-right">{t("prices.modal")}</TableHead><TableHead className="text-right">{t("prices.max")}</TableHead><TableHead>{t("prices.priceDate")}</TableHead><TableHead>{t("prices.source")}</TableHead><TableHead>{t("prices.updated")}</TableHead></TableRow></TableHeader>
            <TableBody>
              {q.data?.map((p) => (
                <TableRow key={p.id} data-testid={`price-row-${p.id}`}>
                  <TableCell className="font-medium">{ref.crop(p.crop_id)}{p.variety ? ` · ${p.variety}` : ""}</TableCell>
                  <TableCell>{ref.market(p.market_id)}</TableCell>
                  <TableCell className="text-right tabular-nums">{inr(p.min_price)}</TableCell>
                  <TableCell className="text-right font-semibold tabular-nums">{inr(p.modal_price)}</TableCell>
                  <TableCell className="text-right tabular-nums">{inr(p.max_price)}</TableCell>
                  <TableCell>{fmtDate(p.price_date)}</TableCell>
                  <TableCell title={p.source_ref ?? ""}>{p.source === "demo" ? <DemoBadge /> : <ToneBadge tone={p.source === "agmarknet" ? "green" : "blue"}>{t(`prices.src.${p.source}`)}</ToneBadge>}</TableCell>
                  <TableCell className="text-xs text-muted-foreground">{fmtDateTime(p.last_updated_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <p className="mt-2 text-xs text-muted-foreground">₹{t("unit.perQtl")}</p>
    </div>
  );
}

export function Notifications() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const q = useQuery({ queryKey: ["notifications"], queryFn: () => apiGet<NotificationList>("/notifications") });
  const readAll = useAction(() => apiPost("/notifications/read-all"));
  const read = useAction((id: string) => apiPost(`/notifications/${id}/read`));
  return (
    <div>
      <PageHeader title={t("notif.title")} action={<Button variant="outline" onClick={() => readAll.mutate(undefined)} data-testid="notifications-read-all">{t("notif.markAll")}</Button>} />
      <div className="space-y-2">
        {q.data?.items.length === 0 && <EmptyState text={t("notif.empty")} />}
        {q.data?.items.map((n) => (
          <button key={n.id} type="button" data-testid={`notification-${n.id}`} onClick={() => { if (!n.read_at) read.mutate(n.id); if (n.link_path) nav(n.link_path); }}
            className={`flex w-full items-start gap-3 rounded-xl border p-3 text-left transition-colors hover:bg-muted/50 ${n.read_at ? "bg-card" : "border-primary/40 bg-[#F0F5EE]"}`}>
            {!n.read_at && <span className="mt-1.5 size-2 shrink-0 rounded-full bg-primary" />}
            <span className="flex-1 text-sm">{t(`notif.t.${n.type}`, { ...n.params, status: n.params.status ? t(`status.${n.params.status}`) : "", defaultValue: n.type })}</span>
            <span className="text-xs text-muted-foreground">{fmtDateTime(n.created_at)}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

export function Verifications() {
  const { t } = useTranslation();
  const ref = useReference();
  const traders = useQuery({ queryKey: ["admin-traders"], queryFn: () => apiGet<AdminUser[]>("/admin/users?role=trader") });
  const facs = useQuery({ queryKey: ["admin-facilities"], queryFn: () => apiGet<Facility[]>("/admin/facilities") });
  const [notes, setNotes] = useState<Record<string, string>>({});
  const act = useAction(({ path, id }: { path: string; id: string }) => apiPost(path, { note: notes[id] || null }));
  return (
    <div className="space-y-8">
      <section>
        <PageHeader title={t("admin.traders")} />
        <div className="space-y-3">
          {traders.data?.length === 0 && <EmptyState />}
          {traders.data?.map((u) => (
            <div key={u.id} className="flex flex-col gap-2 rounded-xl border bg-card p-4 lg:flex-row lg:items-center" data-testid={`admin-trader-${u.id}`}>
              <div className="flex-1"><div className="flex items-center gap-2 font-semibold">{u.business_name}<StatusBadge status={u.trader_verification ?? "pending"} /></div>
                <div className="text-sm text-muted-foreground">{u.full_name} · {u.email ?? "—"} · {u.phone} · {ref.district(u.district_id)} · GSTIN {u.gstin ?? "—"} · APMC {u.apmc_license_no ?? "—"}</div></div>
              <Input className="lg:w-56" placeholder={t("admin.note")} value={notes[u.id] ?? ""} onChange={(e) => setNotes({ ...notes, [u.id]: e.target.value })} data-testid={`admin-trader-note-${u.id}`} />
              {u.trader_verification !== "verified" && <Button onClick={() => act.mutate({ path: `/admin/traders/${u.id}/verify`, id: u.id })} data-testid={`admin-trader-verify-${u.id}`}>{t("admin.verify")}</Button>}
              {u.trader_verification !== "rejected" && <Button variant="outline" onClick={() => act.mutate({ path: `/admin/traders/${u.id}/reject`, id: u.id })} data-testid={`admin-trader-reject-${u.id}`}>{t("admin.reject")}</Button>}
            </div>
          ))}
        </div>
      </section>
      <section>
        <PageHeader title={t("admin.facilitiesQ")} />
        <div className="space-y-3">
          {facs.data?.length === 0 && <EmptyState />}
          {facs.data?.map((f) => (
            <div key={f.id} className="flex flex-col gap-2 rounded-xl border bg-card p-4 lg:flex-row lg:items-center" data-testid={`admin-facility-${f.id}`}>
              <div className="flex-1"><div className="flex items-center gap-2 font-semibold">{f.name}<StatusBadge status={f.status} /><DemoBadge show={f.is_demo} /></div>
                <div className="text-sm text-muted-foreground">{f.manager_name} · {ref.district(f.district_id)} · {f.address} · {f.chambers.length} {t("storage.chambers")}</div></div>
              <Input className="lg:w-56" placeholder={t("admin.note")} value={notes[f.id] ?? ""} onChange={(e) => setNotes({ ...notes, [f.id]: e.target.value })} data-testid={`admin-facility-note-${f.id}`} />
              {f.status !== "approved" && <Button onClick={() => act.mutate({ path: `/admin/facilities/${f.id}/approve`, id: f.id })} data-testid={`admin-facility-approve-${f.id}`}>{t("admin.approve")}</Button>}
              {f.status === "pending" && <Button variant="outline" onClick={() => act.mutate({ path: `/admin/facilities/${f.id}/reject`, id: f.id })} data-testid={`admin-facility-reject-${f.id}`}>{t("admin.reject")}</Button>}
              {f.status === "approved" && <Button variant="outline" onClick={() => act.mutate({ path: `/admin/facilities/${f.id}/suspend`, id: f.id })} data-testid={`admin-facility-suspend-${f.id}`}>{t("admin.suspend")}</Button>}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

export function Users() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["admin-users"], queryFn: () => apiGet<AdminUser[]>("/admin/users") });
  const role = useAction(({ id, role }: { id: string; role: string }) => apiPatch(`/admin/users/${id}/role`, { role }));
  const status = useAction(({ id, status }: { id: string; status: string }) => apiPatch(`/admin/users/${id}/status`, { status }));
  return (
    <div>
      <PageHeader title={t("nav.users")} />
      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader><TableRow><TableHead>Name</TableHead><TableHead>Email</TableHead><TableHead>{t("admin.role")}</TableHead><TableHead>{t("common.status")}</TableHead><TableHead /></TableRow></TableHeader>
          <TableBody>
            {q.data?.map((u) => (
              <TableRow key={u.id} data-testid={`admin-user-${u.id}`}>
                <TableCell className="font-medium">{u.full_name ?? "—"}</TableCell>
                <TableCell className="text-sm">{u.email ?? "—"}</TableCell>
                <TableCell>
                  <NativeSelect className="h-9 w-44" value={u.role ?? ""} onChange={(e) => role.mutate({ id: u.id, role: e.target.value })} data-testid={`admin-user-role-${u.id}`}>
                    {!u.role && <option value="">—</option>}
                    {["farmer", "trader", "storage_manager", "admin"].map((r) => <option key={r} value={r}>{t(`role.${r}`)}</option>)}
                  </NativeSelect>
                </TableCell>
                <TableCell><StatusBadge status={u.status} /></TableCell>
                <TableCell><Button size="sm" variant="ghost" onClick={() => status.mutate({ id: u.id, status: u.status === "active" ? "suspended" : "active" })} data-testid={`admin-user-status-${u.id}`}>{u.status === "active" ? t("admin.suspendUser") : t("admin.activate")}</Button></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}

export function ReferenceAdmin() {
  const { t } = useTranslation();
  const ref = useReference();
  const q = useQuery({ queryKey: ["admin-refs"], queryFn: () => apiGet<CropReference[]>("/admin/crop-reference") });
  const verify = useAction((id: string) => apiPost(`/admin/crop-reference/${id}/verify`), t("admin.verifyRef"));
  return (
    <div>
      <PageHeader title={t("admin.refTitle")} sub={t("admin.refSub")} />
      <div className="grid gap-3 md:grid-cols-2">
        {q.data?.map((r) => (
          <div key={r.id} className="rounded-xl border bg-card p-4" data-testid={`ref-${r.id}`}>
            <div className="flex items-center gap-2"><span className="font-heading font-semibold">{ref.crop(r.crop_id)}</span><span className="text-xs text-muted-foreground">v{r.version}</span><StatusBadge status={r.status} /></div>
            <div className="mt-2 text-sm">{r.storage_temp_c_min}–{r.storage_temp_c_max} °C · {r.storage_rh_min}–{r.storage_rh_max}% · {r.storage_life_days_min}–{r.storage_life_days_max} d</div>
            <p className="mt-1 text-sm text-muted-foreground">{ref.mr ? r.maturity_indicators_mr : r.maturity_indicators_en}</p>
            <p className="mt-2 text-xs text-muted-foreground">{r.source_citation}</p>
            {r.source_url && <a href={r.source_url} target="_blank" rel="noreferrer" className="text-xs text-primary underline" data-testid={`ref-source-${r.id}`}>{r.source_name}</a>}
            {r.status === "draft" && <Button size="sm" className="mt-3 block" onClick={() => verify.mutate(r.id)} data-testid={`ref-verify-${r.id}`}>{t("admin.verifyRef")}</Button>}
            {r.verified_at && <p className="mt-1 text-xs text-muted-foreground">{fmtDate(r.verified_at)}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}
