import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CropSelect, EmptyState, Field, NativeSelect, PageHeader, StatusBadge } from "@/components/common";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/textarea";
import { apiGet, apiPatch, apiPost } from "@/lib/api";
import { fmtDate, fmtDateTime } from "@/lib/format";
import { useAction } from "@/hooks/useAction";
import { useMe, useReference } from "@/hooks/useData";
import type { AdminUser, CropReference, Facility, NotificationList } from "@/types/api";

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
              <div className="flex-1"><div className="flex items-center gap-2 font-semibold">{f.name}<StatusBadge status={f.status} /></div>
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
                  <NativeSelect className="h-9 w-44" disabled={u.role==='admin'||role.isPending} value={u.role ?? ""} onChange={(e) => role.mutate({ id: u.id, role: e.target.value })} data-testid={`admin-user-role-${u.id}`}>
                    {!u.role && <option value="">—</option>}
                    {(u.role==='admin'?["admin"]:["farmer", "trader", "storage_manager"]).map((r) => <option key={r} value={r}>{t(`role.${r}`)}</option>)}
                  </NativeSelect>
                </TableCell>
                <TableCell><StatusBadge status={u.status} /></TableCell>
                <TableCell><Button size="sm" variant="ghost" disabled={u.role==='admin'||status.isPending} onClick={() => status.mutate({ id: u.id, status: u.status === "active" ? "suspended" : "active" })} data-testid={`admin-user-status-${u.id}`}>{u.status === "active" ? t("admin.suspendUser") : t("admin.activate")}</Button></TableCell>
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
  const [open,setOpen]=useState(false);const [f,setF]=useState({crop_id:'',source_name:'',source_url:'',source_citation:'',maturity_indicators_en:'',maturity_indicators_mr:'',storage_temp_c_min:'',storage_temp_c_max:'',storage_rh_min:'',storage_rh_max:'',storage_life_days_min:'',storage_life_days_max:''});
  const numeric=['storage_temp_c_min','storage_temp_c_max','storage_rh_min','storage_rh_max','storage_life_days_min','storage_life_days_max'] as const;
  const save=useAction(()=>apiPost('/admin/crop-reference',{...f,crop_id:Number(f.crop_id),...Object.fromEntries(numeric.map(k=>[k,f[k]?Number(f[k]):null])),maturity_indicators_mr:f.maturity_indicators_mr||null}),'Reference saved as draft',()=>setOpen(false));
  return (
    <div>
      <PageHeader title={t("admin.refTitle")} sub={t("admin.refSub")} action={<Button data-testid="reference-add" onClick={()=>setOpen(true)}>Add cited reference</Button>} />
      {q.data?.length===0&&<EmptyState text="No crop reference has been provided. Add a cited source and verify it before guidance is shown to users."/>}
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
      <Dialog open={open} onOpenChange={setOpen}><DialogContent className="max-h-[90vh] overflow-y-auto"><DialogHeader><DialogTitle>Add a crop reference</DialogTitle></DialogHeader><p className="text-xs text-muted-foreground" data-testid="reference-source-warning">Use a credible published source. Saving creates a draft; review the actual citation before marking it verified.</p><form className="space-y-3" onSubmit={e=>{e.preventDefault();save.mutate(undefined);}}><Field label="Crop"><CropSelect value={f.crop_id} onChange={v=>setF({...f,crop_id:v})} testid="reference-crop"/></Field>{(['source_name','source_url','source_citation','maturity_indicators_en','maturity_indicators_mr'] as const).map(k=><Field key={k} label={k.replaceAll('_',' ')}><Textarea required={k!=='maturity_indicators_mr'} minLength={k==='source_citation'||k==='maturity_indicators_en'?10:3} maxLength={k==='source_url'?500:2000} value={f[k]} onChange={e=>setF({...f,[k]:e.target.value})} data-testid={`reference-${k.replaceAll('_','-')}`}/></Field>)}<div className="grid grid-cols-2 gap-3">{numeric.map(k=><Field key={k} label={k.replaceAll('_',' ')}><Input type="number" step={k.includes('temp')?'0.1':'1'} min={k.includes('temp')?undefined:0} max={k.includes('rh')?100:undefined} value={f[k]} onChange={e=>setF({...f,[k]:e.target.value})} data-testid={`reference-${k.replaceAll('_','-')}`}/></Field>)}</div><Button type="submit" disabled={save.isPending||!f.crop_id} data-testid="reference-save">Save draft</Button></form></DialogContent></Dialog>
    </div>
  );
}
