import { Link, Navigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Show, SignIn, SignUp } from "@clerk/react";
import { Snowflake, Sprout, UsersRound, CalendarClock } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { LanguageToggle } from "@/components/AppShell";
import { ToneBadge } from "@/components/common";
import { apiGet } from "@/lib/api";
import { fmtDate, inr } from "@/lib/format";
import { useReference } from "@/hooks/useData";
import type { Price } from "@/types/api";

const HERO = "https://images.unsplash.com/photo-1620901433789-1d2f85a93653?crop=entropy&cs=srgb&fm=jpg&q=80&w=1600";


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
            <ToneBadge tone={p.source === "agmarknet" ? "green" : "blue"}>{t(`prices.src.${p.source}`)}</ToneBadge>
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
      <Show when="signed-in"><Navigate to="/app" replace /></Show>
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
