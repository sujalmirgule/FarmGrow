import { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Show, SignIn, SignUp } from "@clerk/react";
import {
  ArrowRight, BadgeCheck, CalendarClock, Check, ChevronRight, Headphones, Leaf,
  Mic, PackageCheck, Play, ShieldCheck, Snowflake, Sprout, Store, Thermometer,
  Tractor, UsersRound, Warehouse,
} from "lucide-react";
import { LanguageToggle } from "@/components/AppShell";
<<<<<<< HEAD
import { ToneBadge } from "@/components/common";
import { apiGet } from "@/lib/api";
import { fmtDate, inr } from "@/lib/format";
import { useReference } from "@/hooks/useData";
import type { Price } from "@/types/api";
=======
import { useClerkAvailable, useSignInStatus } from "@/components/auth/ClerkAuthProvider";
import { Button } from "@/components/ui/button";
>>>>>>> Sanjay

const HERO = "https://images.unsplash.com/photo-1707811179851-c1f93698ad46?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NTYxODd8MHwxfHNlYXJjaHw0fHxNYWhhcmFzaHRyYSUyMEluZGlhJTIwZmFybWVyJTIwaGFydmVzdCUyMGZpZWxkfGVufDB8fHx8MTc5NjU2NzE4NXww&ixlib=rb-4.1.0&q=85";
const FARMER_IMAGE = "https://images.unsplash.com/photo-1530507629858-e4977d30e9e0?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200";
const MARKET_IMAGE = "https://images.unsplash.com/photo-1688013753619-deb0a2fd6fc5?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200";
const STORAGE_IMAGE = "https://images.unsplash.com/photo-1655575900119-2f19ba5718d0?crop=entropy&cs=srgb&fm=jpg&q=85&w=1200";


function TopBar() {
  const { t } = useTranslation();
  return (
    <header className="sticky top-0 z-40 border-b border-[#E4DDCF] bg-[#FBF9F4]/95 backdrop-blur-md">
      <div className="mx-auto flex h-[72px] max-w-7xl items-center gap-3 px-4 sm:px-6 lg:px-8">
        <Link to="/" className="flex items-center gap-2 text-[#12261A]" data-testid="nav-logo-link">
          <span className="grid size-9 place-items-center rounded-xl bg-[#1A432F] text-white"><Sprout className="size-4.5" /></span>
          <span className="font-heading text-xl font-semibold">FarmGrow</span>
        </Link>
        <nav className="ml-auto hidden items-center gap-5 text-sm font-medium text-[#415A4B] lg:flex" aria-label="Public site navigation">
          <a href="#problem" data-testid="nav-problem-link" className="transition-colors hover:text-[#1A432F]">The challenge</a>
          <a href="#solution" data-testid="nav-solution-link" className="transition-colors hover:text-[#1A432F]">How it works</a>
          <a href="#workflow" data-testid="nav-workflow-link" className="transition-colors hover:text-[#1A432F]">Workflow</a>
          <a href="#roles" data-testid="nav-roles-link" className="transition-colors hover:text-[#1A432F]">For your role</a>
          <a href="#voice" data-testid="nav-voice-ai-link" className="transition-colors hover:text-[#1A432F]">Assistant</a>
        </nav>
        <div className="ml-auto flex items-center gap-2 lg:ml-2">
          <LanguageToggle className="hidden sm:inline-flex" />
          <Link to="/sign-in" className="hidden px-2 text-sm font-semibold text-[#1A432F] transition-colors hover:text-[#D96B27] sm:inline-flex" data-testid="nav-login-button">{t("landing.signIn")}</Link>
          <Link to="/sign-up" className="inline-flex h-10 items-center rounded-lg bg-[#1A432F] px-4 text-sm font-semibold text-white transition-[background-color,transform] hover:-translate-y-0.5 hover:bg-[#0E2417]" data-testid="nav-register-button">Register</Link>
        </div>
      </div>
    </header>
  );
}

export function SignInPage() {
  const realAuth = useClerkAvailable();
  return (
    <div className="min-h-dvh bg-background">
      <TopBar />
      <div className="flex flex-col items-center justify-center gap-6 px-4 py-10" data-testid="sign-in-page">
<<<<<<< HEAD
        <SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp />
=======
        {realAuth ? <SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp /> : <SignInUnavailable />}
>>>>>>> Sanjay
      </div>
    </div>
  );
}

export function SignUpPage() {
  const realAuth = useClerkAvailable();
  const [role,setRole]=useState(()=>sessionStorage.getItem('fg_registration_role')||'farmer');
  return (
    <div className="min-h-dvh bg-background">
      <TopBar />
      <div className="flex flex-col items-center justify-center gap-6 px-4 py-10" data-testid="sign-up-page">
<<<<<<< HEAD
        <SignUp routing="path" path="/sign-up" signInUrl="/sign-in" />
=======
        <div className="w-full max-w-lg space-y-3" data-testid="registration-role-picker"><h1 className="font-heading text-2xl font-semibold" data-testid="registration-title">Join FarmGrow</h1><p className="text-sm text-muted-foreground" data-testid="registration-explanation">Choose your role. Create or verify your email account, then complete the details for your farm or business. Admin access is invitation-only.</p><div className="flex flex-wrap gap-2">{(['farmer','trader','storage_manager'] as const).map(r=><Button key={r} variant={r===role?'default':'outline'} data-testid={`register-role-${r}`} aria-pressed={role===r} onClick={()=>{setRole(r);sessionStorage.setItem('fg_registration_role',r);}}>{r==='farmer'?'Farmer':r==='trader'?'Trader / Buyer':'Cold Storage Manager'}</Button>)}</div></div>
        {realAuth ? <SignUp routing="path" path="/sign-up" signInUrl="/sign-in" /> : <SignInUnavailable />}
>>>>>>> Sanjay
      </div>
    </div>
  );
}

<<<<<<< HEAD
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

type RoleKey = "farmer" | "trader" | "storage_manager";

// Kept only to preserve the approved role-card layout; it now leads to real registration.
function RoleDemoLink({ className }: { role: RoleKey; testid: string; className?: string }) {
  return <Link to="/sign-up" data-testid="role-action-register-secondary" className={className}>Create account <ArrowRight className="size-4" /></Link>;
}
=======
type RoleKey = "farmer" | "trader" | "storage_manager";

function RoleAccountLink({ className }: { className?: string }) {
  return <Link to="/sign-in" data-testid="role-action-login" className={className}>Sign in <ArrowRight className="size-4" /></Link>;
}

function SignInUnavailable(){const status=useSignInStatus();return <div className="w-full max-w-lg rounded-xl border bg-card p-6" data-testid="auth-unavailable"><h2 className="font-heading text-xl font-semibold" data-testid="auth-unavailable-title">{status.loading?'Connecting to secure sign-in…':'Sign-in needs attention'}</h2><p className="mt-3 text-sm text-muted-foreground" data-testid="auth-unavailable-message">{status.loading?'Please wait while we connect to the original account provider.':'The original sign-in service is not configured correctly or is unavailable. The application owner must reconnect it before registration or login can continue. Your account has not been created or changed.'}</p><div className="mt-4 flex gap-3"><Button variant="outline" data-testid="auth-retry" disabled={status.loading} onClick={status.retry}>Retry connection</Button><Link to="/" className="self-center text-sm text-primary underline" data-testid="auth-return-home">Return home</Link></div></div>}
>>>>>>> Sanjay

const ROLE_CONTENT: Record<RoleKey, { label: string; title: string; body: string; image: string; icon: typeof Sprout; points: string[] }> = {
  farmer: { label: "For farmers", title: "Declare earlier. Decide with more options.", body: "Share your expected harvest, find suitable buyer requirements and reserve cold storage before the rush.", image: FARMER_IMAGE, icon: Sprout, points: ["Harvest declarations and listings", "Buyer requirement matching", "Storage booking and sell-versus-store support"] },
  trader: { label: "For traders", title: "See supply before it reaches the mandi.", body: "Post grade and delivery requirements, assess matching lots and coordinate offers directly with growers.", image: MARKET_IMAGE, icon: Store, points: ["Grade-wise requirement posting", "Direct offer negotiation", "Collective supply visibility"] },
  storage_manager: { label: "For cold storage", title: "Put verified capacity to work.", body: "Publish rooms and pricing, approve bookings, record intake and keep active lots visible to the right people.", image: STORAGE_IMAGE, icon: Warehouse, points: ["Facility and room capacity", "Booking approvals and intake", "Active storage monitoring"] },
};

<<<<<<< HEAD
export default function Landing() {
  const [activeSolution, setActiveSolution] = useState<"preharvest" | "marketplace" | "coldchain">("preharvest");
  const [activeRole, setActiveRole] = useState<RoleKey>("farmer");
  const [voicePlaying, setVoicePlaying] = useState(false);
  const [voicePrompt, setVoicePrompt] = useState<"price" | "storage">("price");
=======
export default function Landing({ redirectSignedIn = true }: { redirectSignedIn?: boolean }) {
  const realAuth = useClerkAvailable();
  const [activeSolution, setActiveSolution] = useState<"preharvest" | "marketplace" | "coldchain">("preharvest");
  const [activeRole, setActiveRole] = useState<RoleKey>("farmer");
>>>>>>> Sanjay
  const role = ROLE_CONTENT[activeRole];
  const solution = {
    preharvest: { kicker: "30 days before harvest", title: "Declare what is coming", body: "A crop declaration gives you a planning window—not a promise of a sale. FarmGrow surfaces relevant requirements and storage options around it.", icon: Tractor },
    marketplace: { kicker: "When quality is clear", title: "Coordinate the right conversation", body: "Requirements, harvest listings and offers make grade, quantity, delivery windows and price expectations visible before a decision is made.", icon: UsersRound },
    coldchain: { kicker: "When timing matters", title: "Hold value with planned storage", body: "Facilities publish capacity and pricing. Bookings are confirmed by the manager before intake, so there is no assumed availability.", icon: Snowflake },
  }[activeSolution];
  const SolutionIcon = solution.icon;
  return (
    <div className="min-h-dvh overflow-x-hidden bg-[#FBF9F4] text-[#12261A]">
<<<<<<< HEAD
      <Show when="signed-in"><Navigate to="/app" replace /></Show>
=======
      {redirectSignedIn && realAuth && <Show when="signed-in"><Navigate to="/app" replace /></Show>}
>>>>>>> Sanjay
      <TopBar />

      <main>
        <section className="relative isolate overflow-hidden bg-[#0E2417]" data-testid="hero-section">
          <img src={HERO} alt="Farmer walking through a green field" className="absolute inset-0 -z-20 h-full w-full object-cover opacity-60" data-testid="hero-agriculture-image" />
          <div className="absolute inset-0 -z-10 bg-[linear-gradient(96deg,rgba(8,22,14,.98)_8%,rgba(14,36,23,.91)_48%,rgba(14,36,23,.42)_100%)]" />
          <div className="absolute inset-x-0 bottom-0 h-40 bg-[linear-gradient(transparent,#0E2417)]" />
          <div className="relative mx-auto grid max-w-7xl gap-12 px-4 py-20 sm:px-6 sm:py-28 lg:grid-cols-12 lg:px-8 lg:py-32">
            <div className="lg:col-span-7">
              <p className="font-mono text-xs font-medium uppercase tracking-[.2em] text-[#E48B4D]" data-testid="hero-eyebrow">Intelligent harvest-to-market coordination</p>
              <h1 className="mt-5 max-w-4xl font-heading text-5xl font-semibold leading-[1.05] tracking-[-.045em] text-[#FBF9F4] sm:text-6xl lg:text-7xl" data-testid="hero-title">Plan better.<br />Connect earlier.<br /><span className="text-[#F2A161]">Preserve more.</span></h1>
              <p className="mt-7 max-w-2xl text-base leading-7 text-[#CAD7CF] sm:text-lg" data-testid="hero-tagline">FarmGrow connects farmers, buyers and cold-storage facilities before and after harvest—so every decision has more time, context and care behind it.</p>
              <div className="mt-9 flex flex-wrap gap-3">
                <a href="#roles" data-testid="hero-cta-explore-roles" className="inline-flex h-12 items-center gap-2 rounded-lg bg-[#D96B27] px-5 text-sm font-bold text-white shadow-[0_10px_26px_rgba(217,107,39,.24)] transition-[background-color,transform] hover:-translate-y-0.5 hover:bg-[#BC541B]">Explore platform roles <ArrowRight className="size-4" /></a>
<<<<<<< HEAD
                <Link to="/sign-up" data-testid="hero-cta-register" className="inline-flex h-12 items-center gap-2 rounded-lg border border-[#C4D1C8]/45 bg-white/5 px-5 text-sm font-bold text-white transition-[background-color,border-color] hover:border-white hover:bg-white/10">Start real registration <ChevronRight className="size-4" /></Link>
=======
                <Link to="/sign-up" data-testid="hero-cta-register" className="inline-flex h-12 items-center gap-2 rounded-lg border border-[#C4D1C8]/45 bg-white/5 px-5 text-sm font-bold text-white transition-[background-color,border-color] hover:border-white hover:bg-white/10">Create your account <ChevronRight className="size-4" /></Link>
>>>>>>> Sanjay
              </div>
            </div>
            <div className="hidden self-end lg:col-span-5 lg:block" data-testid="hero-context-panel">
              <div className="marketing-float ml-auto max-w-sm rounded-2xl border border-white/15 bg-[#173525]/90 p-5 shadow-2xl backdrop-blur-sm">
                <div className="flex items-center justify-between border-b border-white/10 pb-4"><span className="font-mono text-[10px] uppercase tracking-[.16em] text-[#B2C5B8]">Planning window</span><BadgeCheck className="size-5 text-[#F2A161]" /></div>
                <div className="mt-5 grid grid-cols-3 gap-3" data-testid="hero-context-steps">
                  {["Declare crop", "Match need", "Book storage"].map((item, index) => <div key={item} className="border-l border-[#E48B4D] pl-3 text-sm text-[#FBF9F4]" data-testid={`hero-context-step-${index + 1}`}><span className="block font-mono text-[10px] text-[#B2C5B8]">0{index + 1}</span>{item}</div>)}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section id="problem" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8" data-testid="problem-section-container">
          <div className="max-w-2xl"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#D96B27]" data-testid="problem-eyebrow">The post-harvest reality</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="problem-heading">When timing is uncertain, value is difficult to protect.</h2><p className="mt-4 leading-7 text-[#415A4B]" data-testid="problem-description">Harvest, demand and cold-chain availability are often discovered too late and in different places. FarmGrow makes the planning conversation visible earlier.</p></div>
          <div className="mt-10 grid gap-4 lg:grid-cols-12">
            {[{ icon: CalendarClock, title: "Harvest uncertainty", body: "Expected yield, harvest dates and grade can change quickly. Without an early signal, options narrow at the field gate.", id: "uncertainty", tone: "bg-[#FDF4EC] border-[#F3D8C3]" }, { icon: UsersRound, title: "Buyer discovery", body: "Finding a suitable buyer should not mean restarting the conversation after produce is already ready.", id: "buyer-discovery", tone: "bg-white border-[#E8E2D5]" }, { icon: Snowflake, title: "Storage pressure", body: "Cold storage capacity and pricing require a confirmed booking—not a last-minute assumption.", id: "cold-storage", tone: "bg-[#EAEFEA] border-[#CFDACF]" }].map((item, index) => <article key={item.id} data-testid={`problem-card-${item.id}`} className={`group relative overflow-hidden rounded-2xl border p-6 transition-[border-color,transform] hover:-translate-y-1 hover:border-[#1A432F] ${item.tone} ${index === 0 ? "lg:col-span-5" : "lg:col-span-3"} ${index === 2 ? "lg:col-span-4" : ""}`}><item.icon className="size-6 text-[#D96B27]" /><span className="absolute right-5 top-5 font-mono text-xs text-[#7A4522]">0{index + 1}</span><h3 className="mt-12 font-heading text-xl font-semibold">{item.title}</h3><p className="mt-3 text-sm leading-6 text-[#415A4B]">{item.body}</p></article>)}
          </div>
        </section>

        <section id="solution" className="marketing-grid border-y border-[#DDE5DC] bg-[#EAEFEA] py-20" data-testid="solution-section">
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8"><div className="grid gap-10 lg:grid-cols-12"><div className="lg:col-span-5"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#D96B27]" data-testid="solution-eyebrow">One connected system</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="solution-heading">A better decision path from field to market.</h2><p className="mt-4 max-w-lg leading-7 text-[#415A4B]" data-testid="solution-description">FarmGrow does not promise a price or capacity. It brings planning details into one place, where the right people can act on them.</p><div className="mt-8 flex flex-wrap gap-2" role="tablist" aria-label="FarmGrow process stages" data-testid="solution-interactive-tabs">{(["preharvest", "marketplace", "coldchain"] as const).map((key) => <button type="button" key={key} role="tab" aria-selected={activeSolution === key} onClick={() => setActiveSolution(key)} data-testid={`solution-${key === "coldchain" ? "coldchain" : key}-tab`} className={`rounded-full px-4 py-2 text-sm font-semibold transition-[background-color,color] ${activeSolution === key ? "bg-[#1A432F] text-white" : "bg-white text-[#415A4B] hover:bg-[#D7E3D8]"}`}>{key === "preharvest" ? "Before harvest" : key === "marketplace" ? "Marketplace" : "Cold chain"}</button>)}</div></div><div className="lg:col-span-7"><article className="relative overflow-hidden rounded-2xl bg-[#0E2417] p-7 text-[#FBF9F4] shadow-[0_20px_50px_rgba(14,36,23,.16)]" data-testid="solution-active-panel"><div className="absolute right-0 top-0 h-40 w-40 rounded-full bg-[#D96B27]/15 blur-3xl" /><div className="relative"><SolutionIcon className="size-8 text-[#F2A161]" /><p className="mt-10 font-mono text-xs uppercase tracking-[.16em] text-[#B2C5B8]" data-testid="solution-active-kicker">{solution.kicker}</p><h3 className="mt-3 max-w-md font-heading text-3xl font-semibold" data-testid="solution-active-title">{solution.title}</h3><p className="mt-4 max-w-xl leading-7 text-[#CAD7CF]" data-testid="solution-active-description">{solution.body}</p><div className="mt-10 grid grid-cols-3 gap-3 border-t border-white/10 pt-5">{["Crop details", "People aligned", "Next step clear"].map((label) => <div key={label} className="text-xs text-[#B2C5B8]" data-testid={`solution-detail-${label.toLowerCase().replaceAll(" ", "-")}`}><Check className="mb-2 size-4 text-[#F2A161]" />{label}</div>)}</div></div></article></div></div></div>
        </section>

        <section id="workflow" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8" data-testid="workflow-section"><div className="flex flex-col justify-between gap-6 md:flex-row md:items-end"><div><p className="font-mono text-xs uppercase tracking-[.18em] text-[#D96B27]" data-testid="workflow-eyebrow">Harvest-to-market workflow</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="workflow-heading">Four steps, each grounded in a real action.</h2></div><p className="max-w-sm text-sm leading-6 text-[#415A4B]" data-testid="workflow-description">The platform keeps every stage distinct: planning, matching, booking and delivery remain accountable to the people doing the work.</p></div><div className="mt-12 grid gap-5 md:grid-cols-2 lg:grid-cols-4">{[{ icon: Sprout, title: "Declare", text: "Share expected crop, quantity and harvest window.", image: FARMER_IMAGE }, { icon: UsersRound, title: "Connect", text: "Match relevant buyer requirements and make offers.", image: MARKET_IMAGE }, { icon: Snowflake, title: "Reserve", text: "Request confirmed storage around your timing.", image: STORAGE_IMAGE }, { icon: PackageCheck, title: "Dispatch", text: "Track agreed activity through the next hand-off.", image: HERO }].map((step, index) => <article key={step.title} className="group overflow-hidden rounded-2xl border border-[#E4DDCF] bg-white transition-[border-color,transform,box-shadow] hover:-translate-y-1 hover:border-[#1A432F] hover:shadow-lg" data-testid={`workflow-step-${index + 1}`}><div className="h-32 overflow-hidden"><img src={step.image} alt="" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105" /></div><div className="p-5"><span className="font-mono text-xs text-[#D96B27]">0{index + 1}</span><step.icon className="mt-5 size-5 text-[#1A432F]" /><h3 className="mt-4 font-heading text-xl font-semibold">{step.title}</h3><p className="mt-2 text-sm leading-6 text-[#415A4B]">{step.text}</p></div></article>)}</div></section>

<<<<<<< HEAD
        <section id="roles" className="bg-[#12261A] py-20 text-[#FBF9F4]" data-testid="role-portals-section"><div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8"><div className="max-w-2xl"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#F2A161]" data-testid="roles-eyebrow">Built for the people who move harvests</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="roles-heading">One platform, three clear perspectives.</h2></div><div className="mt-8 flex flex-wrap gap-2" role="tablist" aria-label="FarmGrow role portals" data-testid="role-tab-list">{(Object.keys(ROLE_CONTENT) as RoleKey[]).map((key) => <button key={key} type="button" role="tab" aria-selected={activeRole === key} onClick={() => setActiveRole(key)} data-testid={`role-tab-${key === "storage_manager" ? "storage" : key}`} className={`rounded-full border px-4 py-2 text-sm font-semibold transition-[background-color,color,border-color] ${activeRole === key ? "border-[#D96B27] bg-[#D96B27] text-white" : "border-[#3B5947] text-[#CAD7CF] hover:bg-white/10"}`}>{ROLE_CONTENT[key].label}</button>)}</div><article className="mt-8 grid overflow-hidden rounded-2xl border border-[#294735] bg-[#173525] lg:grid-cols-2" data-testid="role-active-panel"><img src={role.image} alt={`${role.label} field context`} className="h-72 w-full object-cover lg:h-full" data-testid="role-active-image" /><div className="p-7 sm:p-10"><role.icon className="size-7 text-[#F2A161]" /><p className="mt-8 font-mono text-xs uppercase tracking-[.18em] text-[#B2C5B8]" data-testid="role-active-label">{role.label}</p><h3 className="mt-3 font-heading text-3xl font-semibold" data-testid="role-active-title">{role.title}</h3><p className="mt-4 max-w-xl leading-7 text-[#CAD7CF]" data-testid="role-active-body">{role.body}</p><ul className="mt-7 space-y-3">{role.points.map((point, index) => <li key={point} className="flex items-start gap-3 text-sm text-[#FBF9F4]" data-testid={`role-active-point-${index + 1}`}><Check className="mt-0.5 size-4 shrink-0 text-[#F2A161]" />{point}</li>)}</ul><div className="mt-9 flex flex-wrap gap-3"><Link to="/sign-up" data-testid={`role-action-signup-${activeRole === "storage_manager" ? "storage" : activeRole}`} className="inline-flex h-11 items-center gap-2 rounded-lg bg-[#FBF9F4] px-4 text-sm font-bold text-[#12261A] transition-[background-color,transform] hover:-translate-y-0.5 hover:bg-[#F2A161]">Register as {activeRole === "storage_manager" ? "Cold Storage Manager" : role.label.replace("For ", "")} <ArrowRight className="size-4" /></Link><RoleDemoLink role={activeRole} testid={`role-action-demo-${activeRole === "storage_manager" ? "storage" : activeRole}`} className="inline-flex h-11 items-center gap-2 rounded-lg border border-[#5E7968] px-4 text-sm font-bold text-white transition-[background-color,border-color] hover:border-[#F2A161] hover:bg-white/10" /></div></div></article></div></section>

        <section id="voice" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8" data-testid="voice-ai-interactive-widget"><div className="grid gap-10 lg:grid-cols-12 lg:items-center"><div className="lg:col-span-5"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#D96B27]" data-testid="voice-ai-eyebrow">Assistant preview</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="voice-ai-heading">A field-friendly assistant, shown as a sample interaction.</h2><p className="mt-4 leading-7 text-[#415A4B]" data-testid="voice-ai-description">The existing FarmGrow AI assistant is text-based. This visual preview illustrates a future multilingual voice experience; it does not submit an order or make a booking.</p><Link to="/sign-in" data-testid="voice-ai-login-link" className="mt-7 inline-flex items-center gap-2 text-sm font-bold text-[#1A432F] underline decoration-[#D96B27] decoration-2 underline-offset-4">Sign in to use the current assistant <ArrowRight className="size-4" /></Link></div><article className="overflow-hidden rounded-2xl border border-[#D9D2C5] bg-[#0E2417] p-6 text-[#FBF9F4] shadow-[0_20px_44px_rgba(14,36,23,.13)] sm:p-8 lg:col-span-7" data-testid="voice-ai-sample-card"><div className="flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-3"><span className="grid size-10 place-items-center rounded-full bg-[#D96B27] text-white"><Mic className="size-5" /></span><div><p className="font-semibold" data-testid="voice-ai-card-title">Voice assistant concept</p><p className="text-xs text-[#B2C5B8]" data-testid="voice-ai-card-status">Clearly labelled simulated sample</p></div></div><select value={voicePrompt} onChange={(event) => setVoicePrompt(event.target.value as "price" | "storage")} className="rounded-lg border border-[#42604D] bg-[#173525] px-3 py-2 text-sm text-white outline-none focus:ring-2 focus:ring-[#D96B27]" aria-label="Choose a simulated voice question" data-testid="voice-ai-prompt-select"><option value="price">Market price question</option><option value="storage">Storage question</option></select></div><div className="mt-9 flex items-center gap-2" data-testid="voice-ai-waveform">{Array.from({ length: 24 }).map((_, index) => <span key={index} className={`voice-wave-bar block w-1 rounded-full bg-[#F2A161] ${voicePlaying ? "" : "[animation-play-state:paused]"}`} style={{ height: `${12 + ((index * 13) % 30)}px` }} />)}</div><div className="mt-8 rounded-xl bg-white/8 p-5" data-testid="voice-ai-transcript-box"><p className="font-mono text-[10px] uppercase tracking-[.16em] text-[#F2A161]">Sample transcript</p><p className="mt-3 text-lg leading-8" data-testid="voice-ai-transcript">{voicePrompt === "price" ? "“What is the modal price of Nashik Red Onions today?”" : "“Show a sample storage request for next Tuesday.”"}</p><div className="mt-5 border-l-2 border-[#40916C] pl-4 text-sm leading-6 text-[#CAD7CF]" data-testid="voice-ai-sample-response">{voicePrompt === "price" ? "Illustrative answer: FarmGrow would show currently available reference prices and their source, rather than inventing a market quote." : "Illustrative answer: FarmGrow would collect availability details and request a manager confirmation before any booking."}</div></div><button type="button" onClick={() => setVoicePlaying((value) => !value)} data-testid="voice-ai-play-toggle" className="mt-6 inline-flex h-10 items-center gap-2 rounded-lg bg-[#D96B27] px-4 text-sm font-bold text-white transition-[background-color,transform] hover:-translate-y-0.5 hover:bg-[#BC541B]" aria-pressed={voicePlaying}>{voicePlaying ? <><Headphones className="size-4" /> Pause simulation</> : <><Play className="size-4 fill-current" /> Play simulation</>}</button></article></div></section>

        <section id="verification" className="border-y border-[#E4DDCF] bg-[#F2EFE9] py-20" data-testid="trust-grid-container"><div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8"><div className="max-w-2xl"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#D96B27]" data-testid="trust-eyebrow">Trust and verification</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="trust-heading">Useful coordination needs clear boundaries.</h2><p className="mt-4 leading-7 text-[#415A4B]" data-testid="trust-description">FarmGrow keeps quality notes, booking actions and reference-data sources visible in the right workflow. It never treats a sample, estimate or request as a confirmed outcome.</p></div><div className="mt-10 grid gap-4 md:grid-cols-3">{[{ icon: BadgeCheck, title: "Clear status", body: "Declarations, listings, offers and bookings each have their own lifecycle—not a generic ‘done’ state.", id: "status" }, { icon: Thermometer, title: "Storage conditions", body: "Recorded lot conditions can surface operational alerts. Sample telemetry is labelled until it comes from a connected device.", id: "telematics" }, { icon: ShieldCheck, title: "Source-aware references", body: "Market reference data shows its source and date, so a planning signal is not mistaken for a guaranteed price.", id: "fpo-badge-info" }].map((item) => <article key={item.id} className="rounded-2xl border border-[#E0D9CB] bg-[#FBF9F4] p-6" data-testid={`trust-${item.id === "telematics" ? "telematics-preview" : item.id}`}><item.icon className="size-6 text-[#1A432F]" /><h3 className="mt-7 font-heading text-xl font-semibold">{item.title}</h3><p className="mt-3 text-sm leading-6 text-[#415A4B]">{item.body}</p></article>)}</div></div></section>

        <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8" data-testid="market-reference-section"><div className="rounded-2xl border border-[#E4DDCF] bg-white p-6 sm:p-8"><div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end"><div><p className="font-mono text-xs uppercase tracking-[.18em] text-[#D96B27]" data-testid="market-reference-eyebrow">Reference market information</p><h2 className="mt-3 font-heading text-2xl font-semibold" data-testid="market-reference-heading">Prices are reference points, not promises.</h2><p className="mt-2 max-w-2xl text-sm leading-6 text-[#415A4B]" data-testid="market-reference-description">Available public reference data is shown with its source and date. Verify current local terms before agreeing to a sale.</p></div><Link to="/sign-in" data-testid="market-reference-login-link" className="inline-flex items-center gap-2 text-sm font-bold text-[#1A432F] hover:text-[#D96B27]">See platform market prices <ArrowRight className="size-4" /></Link></div><div className="mt-7"><PriceStrip /></div></div></section>

        <section className="mx-auto max-w-7xl px-4 pb-20 sm:px-6 lg:px-8" data-testid="final-cta-container"><div className="relative overflow-hidden rounded-3xl bg-[#0E2417] px-6 py-14 text-[#FBF9F4] sm:px-10 lg:px-14"><Leaf className="absolute -right-10 -top-10 size-52 rotate-[-20deg] text-[#40916C]/20" /><div className="relative max-w-2xl"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#F2A161]" data-testid="final-cta-eyebrow">Start where you are</p><h2 className="mt-4 font-heading text-4xl font-semibold tracking-tight" data-testid="final-cta-heading">Make the next harvest a little more deliberate.</h2><p className="mt-4 leading-7 text-[#CAD7CF]" data-testid="final-cta-description">Create a real account for your role, or enter the separate demo workspace to explore the platform without changing a real account.</p><div className="mt-8 flex flex-wrap gap-3"><Link to="/sign-up" data-testid="final-cta-register-farmer" className="inline-flex h-11 items-center rounded-lg bg-[#FBF9F4] px-4 text-sm font-bold text-[#12261A] transition-[background-color,transform] hover:-translate-y-0.5 hover:bg-[#F2A161]">Register as farmer</Link><Link to="/sign-up" data-testid="final-cta-register-trader" className="inline-flex h-11 items-center rounded-lg border border-[#5E7968] px-4 text-sm font-bold text-white transition-[background-color,border-color] hover:border-[#F2A161] hover:bg-white/10">Register as trader</Link><Link to="/sign-up" data-testid="final-cta-register-storage" className="inline-flex h-11 items-center rounded-lg border border-[#5E7968] px-4 text-sm font-bold text-white transition-[background-color,border-color] hover:border-[#F2A161] hover:bg-white/10">Register as cold storage manager</Link></div></div></div></section>
      </main>
      <footer className="border-t border-[#294735] bg-[#0E2417] text-[#CAD7CF]" data-testid="footer-container"><div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 sm:px-6 md:grid-cols-4 lg:px-8"><div className="md:col-span-2"><div className="flex items-center gap-2 text-[#FBF9F4]" data-testid="footer-brand"><span className="grid size-8 place-items-center rounded-lg bg-[#40916C]"><Sprout className="size-4" /></span><span className="font-heading text-lg font-semibold">FarmGrow</span></div><p className="mt-4 max-w-md text-sm leading-6" data-testid="footer-description">Intelligent harvest-to-market coordination for farmers, traders and cold-storage facilities.</p></div><div><h3 className="font-mono text-[10px] uppercase tracking-[.16em] text-[#F2A161]" data-testid="footer-platform-heading">Platform</h3><div className="mt-4 grid gap-3 text-sm"><a href="#problem" data-testid="footer-problem-link" className="hover:text-white">The challenge</a><a href="#roles" data-testid="footer-roles-link" className="hover:text-white">Role experiences</a><Link to="/sign-in" data-testid="footer-signin-link" className="hover:text-white">Sign in</Link></div></div><div><h3 className="font-mono text-[10px] uppercase tracking-[.16em] text-[#F2A161]" data-testid="footer-disclosure-heading">Disclosure</h3><p className="mt-4 text-sm leading-6" data-testid="footer-disclosure-text">Market references, estimates and sample interactions are not a guarantee of price, availability or settlement.</p></div></div><div className="border-t border-[#294735]"><div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-5 text-xs sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8"><span data-testid="footer-copyright">© {new Date().getFullYear()} FarmGrow. All rights reserved.</span><div className="flex gap-4"><a href="#verification" data-testid="footer-privacy-link" className="hover:text-white">Privacy</a><a href="#verification" data-testid="footer-terms-link" className="hover:text-white">Terms</a></div></div></div></footer>
=======
        <section id="roles" className="bg-[#12261A] py-20 text-[#FBF9F4]" data-testid="role-portals-section"><div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8"><div className="max-w-2xl"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#F2A161]" data-testid="roles-eyebrow">Built for the people who move harvests</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="roles-heading">One platform, three clear perspectives.</h2></div><div className="mt-8 flex flex-wrap gap-2" role="tablist" aria-label="FarmGrow role portals" data-testid="role-tab-list">{(Object.keys(ROLE_CONTENT) as RoleKey[]).map((key) => <button key={key} type="button" role="tab" aria-selected={activeRole === key} onClick={() => setActiveRole(key)} data-testid={`role-tab-${key === "storage_manager" ? "storage" : key}`} className={`rounded-full border px-4 py-2 text-sm font-semibold transition-[background-color,color,border-color] ${activeRole === key ? "border-[#D96B27] bg-[#D96B27] text-white" : "border-[#3B5947] text-[#CAD7CF] hover:bg-white/10"}`}>{ROLE_CONTENT[key].label}</button>)}</div><article className="mt-8 grid overflow-hidden rounded-2xl border border-[#294735] bg-[#173525] lg:grid-cols-2" data-testid="role-active-panel"><img src={role.image} alt={`${role.label} field context`} className="h-72 w-full object-cover lg:h-full" data-testid="role-active-image" /><div className="p-7 sm:p-10"><role.icon className="size-7 text-[#F2A161]" /><p className="mt-8 font-mono text-xs uppercase tracking-[.18em] text-[#B2C5B8]" data-testid="role-active-label">{role.label}</p><h3 className="mt-3 font-heading text-3xl font-semibold" data-testid="role-active-title">{role.title}</h3><p className="mt-4 max-w-xl leading-7 text-[#CAD7CF]" data-testid="role-active-body">{role.body}</p><ul className="mt-7 space-y-3">{role.points.map((point, index) => <li key={point} className="flex items-start gap-3 text-sm text-[#FBF9F4]" data-testid={`role-active-point-${index + 1}`}><Check className="mt-0.5 size-4 shrink-0 text-[#F2A161]" />{point}</li>)}</ul><div className="mt-9 flex flex-wrap gap-3"><Link to="/sign-up" onClick={()=>sessionStorage.setItem('fg_registration_role',activeRole)} data-testid={`role-action-signup-${activeRole === "storage_manager" ? "storage" : activeRole}`} className="inline-flex h-11 items-center gap-2 rounded-lg bg-[#FBF9F4] px-4 text-sm font-bold text-[#12261A] transition-[background-color,transform] hover:-translate-y-0.5 hover:bg-[#F2A161]">Register as {activeRole === "storage_manager" ? "Cold Storage Manager" : role.label.replace("For ", "")} <ArrowRight className="size-4" /></Link><RoleAccountLink className="inline-flex h-11 items-center gap-2 rounded-lg border border-[#5E7968] px-4 text-sm font-bold text-white transition-[background-color,border-color] hover:border-[#F2A161] hover:bg-white/10" /></div></div></article></div></section>

        <section id="voice" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8" data-testid="voice-ai-interactive-widget">
          <div className="grid gap-10 lg:grid-cols-12 lg:items-center"><div className="lg:col-span-5"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#D96B27]" data-testid="voice-ai-eyebrow">FarmGrow voice assistant</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="voice-ai-heading">Ask in your language. Decide with context.</h2><p className="mt-4 leading-7 text-[#415A4B]" data-testid="voice-ai-description">Speak or type in English, Marathi or Hindi. Groq transcribes your question and answers using the application data your account can access. Review the transcript before sending; the assistant never places orders or bookings for you.</p><Link to="/app/assistant" data-testid="voice-ai-login-link" className="mt-7 inline-flex items-center gap-2 text-sm font-bold text-[#1A432F] underline decoration-[#D96B27] decoration-2 underline-offset-4">Open the voice assistant <ArrowRight className="size-4" /></Link></div>
          <article className="overflow-hidden rounded-2xl border border-[#D9D2C5] bg-[#0E2417] p-6 text-[#FBF9F4] shadow-[0_20px_44px_rgba(14,36,23,.13)] sm:p-8 lg:col-span-7" data-testid="voice-ai-feature-card"><Mic className="size-8 text-[#F2A161]"/><h3 className="mt-5 font-heading text-2xl" data-testid="voice-ai-card-title">Your question. Your records. Your next step.</h3><ul className="mt-6 space-y-4 text-sm text-[#CAD7CF]" data-testid="voice-ai-capabilities"><li>1. Allow microphone access and record a question</li><li>2. Review your editable transcript and press Send</li><li>3. Read the answer, or hear it with an installed device voice</li></ul><p className="mt-6 text-xs text-[#B2C5B8]" data-testid="voice-ai-limits">Microphone support and spoken languages depend on your browser and device. Text chat remains available. FarmGrow does not guarantee prices, profit or food safety.</p></article></div>
        </section>

        <section id="verification" className="border-y border-[#E4DDCF] bg-[#F2EFE9] py-20" data-testid="trust-grid-container"><div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8"><div className="max-w-2xl"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#D96B27]" data-testid="trust-eyebrow">Trust and verification</p><h2 className="mt-4 font-heading text-3xl font-semibold tracking-tight sm:text-4xl" data-testid="trust-heading">Useful coordination needs clear boundaries.</h2><p className="mt-4 leading-7 text-[#415A4B]" data-testid="trust-description">FarmGrow keeps quality notes, booking actions and reference-data sources visible in the right workflow. It never treats a sample, estimate or request as a confirmed outcome.</p></div><div className="mt-10 grid gap-4 md:grid-cols-3">{[{ icon: BadgeCheck, title: "Clear status", body: "Declarations, listings, offers and bookings each have their own lifecycle—not a generic ‘done’ state.", id: "status" }, { icon: Thermometer, title: "Storage conditions", body: "Recorded lot conditions can surface operational alerts. Sample telemetry is labelled until it comes from a connected device.", id: "telematics" }, { icon: ShieldCheck, title: "Source-aware references", body: "Crop handling guidance shows its source, so farmers can check the context before acting.", id: "fpo-badge-info" }].map((item) => <article key={item.id} className="rounded-2xl border border-[#E0D9CB] bg-[#FBF9F4] p-6" data-testid={`trust-${item.id === "telematics" ? "telematics-preview" : item.id}`}><item.icon className="size-6 text-[#1A432F]" /><h3 className="mt-7 font-heading text-xl font-semibold">{item.title}</h3><p className="mt-3 text-sm leading-6 text-[#415A4B]">{item.body}</p></article>)}</div></div></section>


        <section className="mx-auto max-w-7xl px-4 pb-20 sm:px-6 lg:px-8" data-testid="final-cta-container"><div className="relative overflow-hidden rounded-3xl bg-[#0E2417] px-6 py-14 text-[#FBF9F4] sm:px-10 lg:px-14"><Leaf className="absolute -right-10 -top-10 size-52 rotate-[-20deg] text-[#40916C]/20" /><div className="relative max-w-2xl"><p className="font-mono text-xs uppercase tracking-[.18em] text-[#F2A161]" data-testid="final-cta-eyebrow">Start where you are</p><h2 className="mt-4 font-heading text-4xl font-semibold tracking-tight" data-testid="final-cta-heading">Make the next harvest a little more deliberate.</h2><p className="mt-4 leading-7 text-[#CAD7CF]" data-testid="final-cta-description">Create a secure FarmGrow account for the role you perform in the harvest-to-market journey.</p><div className="mt-8 flex flex-wrap gap-3"><Link to="/sign-up" data-testid="final-cta-register-farmer" className="inline-flex h-11 items-center rounded-lg bg-[#FBF9F4] px-4 text-sm font-bold text-[#12261A] transition-[background-color,transform] hover:-translate-y-0.5 hover:bg-[#F2A161]">Register as farmer</Link><Link to="/sign-up" data-testid="final-cta-register-trader" className="inline-flex h-11 items-center rounded-lg border border-[#5E7968] px-4 text-sm font-bold text-white transition-[background-color,border-color] hover:border-[#F2A161] hover:bg-white/10">Register as trader</Link><Link to="/sign-up" data-testid="final-cta-register-storage" className="inline-flex h-11 items-center rounded-lg border border-[#5E7968] px-4 text-sm font-bold text-white transition-[background-color,border-color] hover:border-[#F2A161] hover:bg-white/10">Register as cold storage manager</Link></div></div></div></section>
      </main>
      <footer className="border-t border-[#294735] bg-[#0E2417] text-[#CAD7CF]" data-testid="footer-container"><div className="mx-auto grid max-w-7xl gap-8 px-4 py-12 sm:px-6 md:grid-cols-4 lg:px-8"><div className="md:col-span-2"><div className="flex items-center gap-2 text-[#FBF9F4]" data-testid="footer-brand"><span className="grid size-8 place-items-center rounded-lg bg-[#40916C]"><Sprout className="size-4" /></span><span className="font-heading text-lg font-semibold">FarmGrow</span></div><p className="mt-4 max-w-md text-sm leading-6" data-testid="footer-description">Intelligent harvest-to-market coordination for farmers, traders and cold-storage facilities.</p></div><div><h3 className="font-mono text-[10px] uppercase tracking-[.16em] text-[#F2A161]" data-testid="footer-platform-heading">Platform</h3><div className="mt-4 grid gap-3 text-sm"><a href="#problem" data-testid="footer-problem-link" className="hover:text-white">The challenge</a><a href="#roles" data-testid="footer-roles-link" className="hover:text-white">Role experiences</a><Link to="/sign-in" data-testid="footer-signin-link" className="hover:text-white">Sign in</Link></div></div><div><h3 className="font-mono text-[10px] uppercase tracking-[.16em] text-[#F2A161]" data-testid="footer-disclosure-heading">Disclosure</h3><p className="mt-4 text-sm leading-6" data-testid="footer-disclosure-text">Estimates and sample interactions are not a guarantee of availability or settlement.</p></div></div><div className="border-t border-[#294735]"><div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-5 text-xs sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8"><span data-testid="footer-copyright">© {new Date().getFullYear()} FarmGrow. All rights reserved.</span><div className="flex gap-4"><a href="#verification" data-testid="footer-privacy-link" className="hover:text-white">Privacy</a><a href="#verification" data-testid="footer-terms-link" className="hover:text-white">Terms</a></div></div></div></footer>
>>>>>>> Sanjay
    </div>
  );
}
