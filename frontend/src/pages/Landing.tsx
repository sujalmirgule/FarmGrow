import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Show, SignIn, SignUp } from "@clerk/react";
import { Snowflake, Sprout, UsersRound, CalendarClock, Store, Warehouse, ShieldCheck, PlayCircle, Loader2 } from "lucide-react";
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog";
import { demoSession, startDemo } from "@/lib/demo";
import { errorMessage } from "@/lib/api";
import { toast } from "sonner";
import type { Role } from "@/types/api";
import { buttonVariants } from "@/components/ui/button";
import { LanguageToggle } from "@/components/AppShell";
import { DemoBadge, ToneBadge } from "@/components/common";
import { apiGet } from "@/lib/api";
import { fmtDate, inr } from "@/lib/format";
import { useReference } from "@/hooks/useData";
import type { Price } from "@/types/api";

const HERO = "https://images.unsplash.com/photo-1620901433789-1d2f85a93653?crop=entropy&cs=srgb&fm=jpg&q=80&w=1600";

const DEMO_OPTIONS: { r: Role; icon: typeof Sprout }[] = [
  { r: "farmer", icon: Sprout }, { r: "trader", icon: Store }, { r: "storage_manager", icon: Warehouse }, { r: "admin", icon: ShieldCheck },
];

export function DemoPicker({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const { t } = useTranslation();
  const nav = useNavigate();
  const [busy, setBusy] = useState<Role | null>(null);
  const go = async (r: Role) => {
    setBusy(r);
    try { await startDemo(r); nav("/app", { replace: true }); } catch (e) { toast.error(errorMessage(e)); } finally { setBusy(null); }
  };
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-xl" data-testid="demo-picker-dialog">
        <DialogTitle className="font-heading text-xl">{t("demo.pickTitle")}</DialogTitle>
        <DialogDescription>{t("demo.pickSub")}</DialogDescription>
        <div className="mt-2 grid gap-3 sm:grid-cols-2">
          {DEMO_OPTIONS.map(({ r, icon: Icon }) => (
            <button key={r} type="button" disabled={!!busy} onClick={() => void go(r)} data-testid={`demo-login-${r}`}
              className="flex min-h-28 flex-col items-start gap-2 rounded-xl border bg-card p-4 text-left transition-[background-color,border-color,transform] hover:border-primary hover:bg-[#F0F5EE] active:scale-[0.99] disabled:opacity-60">
              <span className="flex w-full items-center justify-between">
                <Icon className="size-5 text-primary" />
                {busy === r && <Loader2 className="size-4 animate-spin text-muted-foreground" />}
              </span>
              <span className="font-heading font-semibold">{t(`demo.as_${r}`)}</span>
              <span className="text-xs text-muted-foreground">{t(`demo.d_${r}`)}</span>
            </button>
          ))}
        </div>
        <div className="mt-2 rounded-lg bg-muted/60 p-3 text-sm">
          <div className="font-medium">{t("demo.orReal")}</div>
          <p className="text-xs text-muted-foreground">{t("demo.realNote")}</p>
          <div className="mt-2 flex gap-2">
            <Link to="/sign-up" className={buttonVariants({ size: "sm" })} data-testid="demo-picker-signup-link">{t("landing.getStarted")}</Link>
            <Link to="/sign-in" className={buttonVariants({ size: "sm", variant: "outline" })} data-testid="demo-picker-signin-link">{t("landing.signIn")}</Link>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
}

function DemoButton({ className, testid }: { className?: string; testid: string }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)} data-testid={testid}
        className={buttonVariants({ size: "lg", className: `h-12 gap-2 bg-[#F59E0B] px-6 font-semibold text-[#1C1917] hover:bg-[#FBBF24] ${className ?? ""}` })}>
        <PlayCircle className="size-5" />{t("demo.explore")}
      </button>
      <DemoPicker open={open} onOpenChange={setOpen} />
    </>
  );
}

function TopBar() {
  const { t } = useTranslation();
  return (
    <header className="sticky top-0 z-40 border-b bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center gap-3 px-4 sm:px-6 lg:px-8">
        <Link to="/" className="flex items-center gap-2" data-testid="landing-brand">
          <span className="grid size-8 place-items-center rounded-lg bg-primary text-primary-foreground"><Sprout className="size-4.5" /></span>
          <span className="font-heading text-lg font-bold">FarmGrow</span>
        </Link>
        <div className="ml-auto flex items-center gap-2">
          <LanguageToggle className="hidden sm:inline-flex" />
          <Link to="/sign-in" className={buttonVariants({ variant: "ghost" })} data-testid="landing-signin-link">{t("landing.signIn")}</Link>
          <DemoButton testid="topbar-explore-demo-button" className="hidden h-9 px-3 sm:inline-flex" />
        </div>
      </div>
    </header>
  );
}

export function SignInPage() {
  return (
    <div className="min-h-dvh bg-background">
      <TopBar />
      <div className="flex flex-col items-center justify-center gap-6 px-4 py-10">
        <SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp />
        <DemoButton testid="auth-explore-demo-button" />
      </div>
    </div>
  );
}

export function SignUpPage() {
  return (
    <div className="min-h-dvh bg-background">
      <TopBar />
      <div className="flex flex-col items-center justify-center gap-6 px-4 py-10">
        <SignUp routing="path" path="/sign-up" signInUrl="/sign-in" />
        <DemoButton testid="auth-explore-demo-button" />
      </div>
    </div>
  );
}

function PriceStrip() {
  const { t } = useTranslation();
  const ref = useReference();
  const q = useQuery({ queryKey: ["prices", "public"], queryFn: () => apiGet<Price[]>("/prices") });
  if (q.isError) return <p className="text-sm text-muted-foreground">{t("common.unavailable")}</p>;
  return (
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" data-testid="landing-price-strip">
      {(q.data ?? []).slice(0, 6).map((p) => (
        <div key={p.id} className="rounded-xl border bg-card p-4" data-testid={`landing-price-${p.id}`}>
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="font-heading font-semibold">{ref.crop(p.crop_id)}</div>
              <div className="text-xs text-muted-foreground">{ref.market(p.market_id)}</div>
            </div>
            {p.source === "demo" ? <DemoBadge /> : <ToneBadge tone={p.source === "agmarknet" ? "green" : "blue"}>{t(`prices.src.${p.source}`)}</ToneBadge>}
          </div>
          <div className="mt-3 font-heading text-xl font-bold tabular-nums">{inr(p.modal_price)}<span className="text-sm font-normal text-muted-foreground">{t("unit.perQtl")}</span></div>
          <div className="mt-1 text-xs text-muted-foreground">{t("prices.priceDate")}: {fmtDate(p.price_date)}</div>
        </div>
      ))}
    </div>
  );
}

export default function Landing() {
  const { t } = useTranslation();
  const features = [
    { icon: CalendarClock, title: t("landing.f1"), body: t("landing.f1b") },
    { icon: UsersRound, title: t("landing.f2"), body: t("landing.f2b") },
    { icon: Snowflake, title: t("landing.f3"), body: t("landing.f3b") },
  ];
  return (
    <div className="min-h-dvh bg-background">
      {demoSession() ? <Navigate to="/app" replace /> : <Show when="signed-in"><Navigate to="/app" replace /></Show>}
      <TopBar />
      <section className="relative overflow-hidden">
        <img src={HERO} alt="" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0" style={{ background: "linear-gradient(135deg, rgba(13,30,16,0.94) 0%, rgba(20,48,25,0.86) 60%, rgba(28,68,36,0.72) 100%)" }} />
        <div className="relative mx-auto grid max-w-7xl gap-10 px-4 py-16 sm:px-6 sm:py-24 lg:grid-cols-12 lg:px-8">
          <div className="lg:col-span-7 animate-rise">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#A7F3D0]">{t("landing.eyebrow")}</p>
            <h1 className="mt-4 text-4xl font-bold leading-tight text-white sm:text-5xl" data-testid="landing-title">{t("landing.title")}</h1>
            <p className="mt-5 max-w-xl text-base text-[#D8E6DA]">{t("landing.body")}</p>
            <div className="mt-8 flex flex-wrap gap-3">
              <DemoButton testid="landing-explore-demo-button" />
              <Link to="/sign-up" data-testid="landing-get-started" className={buttonVariants({ size: "lg", className: "h-12 bg-[#4ADE80] px-6 text-[#132315] hover:bg-[#86EFAC]" })}>{t("landing.getStarted")}</Link>
              <Link to="/sign-in" data-testid="landing-signin-button" className={buttonVariants({ size: "lg", variant: "outline", className: "h-12 border-white/40 bg-white/10 px-6 text-white hover:bg-white/20" })}>{t("landing.signIn")}</Link>
            </div>
            <LanguageToggle className="mt-6 sm:hidden" />
          </div>
          <div className="space-y-3 lg:col-span-5">
            {features.map((f) => (
              <div key={f.title} className="flex gap-4 rounded-xl border border-white/15 bg-white/10 p-4 text-white backdrop-blur-md">
                <f.icon className="mt-0.5 size-5 shrink-0 text-[#86EFAC]" />
                <div><div className="font-heading font-semibold">{f.title}</div><p className="mt-1 text-sm text-[#D8E6DA]">{f.body}</p></div>
              </div>
            ))}
          </div>
        </div>
      </section>
      <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <h2 className="text-2xl font-bold">{t("landing.pricesTitle")}</h2>
        <p className="mb-6 mt-1 text-sm text-muted-foreground">{t("landing.pricesNote")}</p>
        <PriceStrip />
        <p className="mt-8 text-xs text-muted-foreground">{t("common.disclaimer")}</p>
      </section>
    </div>
  );
}
