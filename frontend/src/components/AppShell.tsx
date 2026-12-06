import { useState } from "react";
import { Link, NavLink, Navigate, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Show, UserButton } from "@clerk/react";
import {
  Bell, Boxes, ClipboardList, Handshake, LayoutDashboard, Menu, PackageSearch, ShieldCheck, Sprout, Tags, Users,
  Warehouse, BookOpenCheck, Snowflake, ScrollText, UsersRound, Calculator, Bot, UserCog, Truck, MessagesSquare, LogOut, Repeat,
} from "lucide-react";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { apiGet } from "@/lib/api";
import { useMe } from "@/hooks/useData";
import { demoSession, exitDemo, startDemo } from "@/lib/demo";
import { DropdownMenu, DropdownMenuContent, DropdownMenuGroup, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { toast } from "sonner";
import { cn } from "@/lib/utils";
import type { NotificationList, Role } from "@/types/api";

type NavItem = { to: string; key: string; icon: typeof Bell };
const NAV: Record<Role, NavItem[]> = {
  farmer: [
    { to: "/app", key: "dashboard", icon: LayoutDashboard }, { to: "/app/harvests", key: "harvests", icon: Sprout },
    { to: "/app/requirements", key: "requirements", icon: ClipboardList }, { to: "/app/pools", key: "pools", icon: UsersRound },
    { to: "/app/offers", key: "offers", icon: Handshake }, { to: "/app/storage", key: "storage", icon: Snowflake },
    { to: "/app/sell-vs-store", key: "sellStore", icon: Calculator }, { to: "/app/assistant", key: "assistant", icon: Bot },
    { to: "/app/deals", key: "deals", icon: ScrollText }, { to: "/app/prices", key: "prices", icon: Tags },
    { to: "/app/notifications", key: "notifications", icon: Bell }, { to: "/app/profile", key: "profile", icon: UserCog },
  ],
  trader: [
    { to: "/app", key: "dashboard", icon: LayoutDashboard }, { to: "/app/requirements", key: "myRequirements", icon: ClipboardList },
    { to: "/app/supply", key: "findHarvest", icon: PackageSearch }, { to: "/app/pools", key: "pools", icon: UsersRound },
    { to: "/app/offers", key: "offers", icon: Handshake }, { to: "/app/deals", key: "orders", icon: Truck },
    { to: "/app/notifications", key: "messages", icon: MessagesSquare }, { to: "/app/storage", key: "storage", icon: Snowflake },
    { to: "/app/prices", key: "prices", icon: Tags }, { to: "/app/assistant", key: "assistant", icon: Bot },
    { to: "/app/profile", key: "businessProfile", icon: UserCog },
  ],
  storage_manager: [
    { to: "/app", key: "dashboard", icon: LayoutDashboard }, { to: "/app/storage/facilities", key: "myFacility", icon: Warehouse },
    { to: "/app/storage/bookings", key: "bookings", icon: ClipboardList }, { to: "/app/storage/inventory", key: "activeStorage", icon: Boxes },
    { to: "/app/notifications", key: "notifications", icon: Bell }, { to: "/app/prices", key: "prices", icon: Tags },
    { to: "/app/assistant", key: "assistant", icon: Bot }, { to: "/app/profile", key: "profile", icon: UserCog },
  ],
  admin: [
    { to: "/app", key: "dashboard", icon: LayoutDashboard }, { to: "/app/admin/verifications", key: "verifications", icon: ShieldCheck },
    { to: "/app/admin/users", key: "users", icon: Users }, { to: "/app/admin/reference", key: "reference", icon: BookOpenCheck },
    { to: "/app/prices", key: "prices", icon: Tags }, { to: "/app/profile", key: "profile", icon: UserCog },
  ],
};

export function LanguageToggle({ className }: { className?: string }) {
  const { i18n } = useTranslation();
  return (
    <div className={cn("inline-flex rounded-lg border bg-card p-0.5 text-sm", className)} role="group" aria-label="Language">
      {(["en", "mr"] as const).map((l) => (
        <button key={l} type="button" data-testid={`lang-toggle-${l}`} onClick={() => void i18n.changeLanguage(l)}
          className={cn("min-h-9 rounded-md px-3 font-medium transition-colors",
            i18n.language === l ? "bg-primary text-primary-foreground" : "text-muted-foreground hover:text-foreground")}>
          {l === "en" ? "English" : "मराठी"}
        </button>
      ))}
    </div>
  );
}

function SideNav({ role, onNavigate }: { role: Role; onNavigate?: () => void }) {
  const { t } = useTranslation();
  return (
    <nav className="flex flex-col gap-1" aria-label="Main">
      {NAV[role].map((n) => (
        <NavLink key={n.to} to={n.to} end={n.to === "/app"} onClick={onNavigate} data-testid={`nav-${n.key}`}
          className={({ isActive }) => cn(
            "flex min-h-11 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors",
            isActive ? "bg-sidebar-accent text-sidebar-primary" : "text-sidebar-foreground/80 hover:bg-sidebar-accent/60 hover:text-sidebar-foreground",
          )}>
          <n.icon className="size-4.5 shrink-0" aria-hidden />
          {t(`nav.${n.key}`)}
        </NavLink>
      ))}
    </nav>
  );
}

function Brand() {
  return (
    <Link to="/app" className="flex items-center gap-2" data-testid="brand-link">
      <span className="grid size-8 place-items-center rounded-lg bg-[#4ADE80] text-[#132315]"><Sprout className="size-4.5" /></span>
      <span className="font-heading text-lg font-bold tracking-tight">FarmGrow</span>
    </Link>
  );
}

const DEMO_ROLES: Role[] = ["farmer", "trader", "storage_manager", "admin"];

function DemoControls() {
  const { t } = useTranslation();
  const nav = useNavigate();
  const current = demoSession()?.role;
  const switchTo = async (r: Role) => {
    // Full reload: guarantees no component or cache keeps the previous role's data.
    try { await startDemo(r); window.location.assign("/app"); } catch { toast.error(t("errors.generic")); }
  };
  return (
    <DropdownMenu>
      <DropdownMenuTrigger render={<Button variant="outline" size="sm" className="gap-1.5" data-testid="demo-switch-role-button" />}>
        <Repeat className="size-4" /><span className="hidden sm:inline">{t("demo.switchRole")}</span>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-60">
        <DropdownMenuGroup>
          <DropdownMenuLabel>{t("demo.switchRole")}</DropdownMenuLabel>
          {DEMO_ROLES.map((r) => (
            <DropdownMenuItem key={r} disabled={r === current} onClick={() => void switchTo(r)} data-testid={`demo-switch-${r}`}>{t(`role.${r}`)}</DropdownMenuItem>
          ))}
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={() => { exitDemo(); nav("/", { replace: true }); }} data-testid="demo-exit-button">
          <LogOut className="size-4" />{t("demo.exit")}
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function Shell() {
  const { t } = useTranslation();
  const me = useMe();
  const [open, setOpen] = useState(false);
  const notifs = useQuery({
    queryKey: ["notifications"], queryFn: () => apiGet<NotificationList>("/notifications"),
    refetchInterval: 60_000, enabled: !!me.data?.onboarded,
  });

  if (me.isLoading) return <div className="p-8 text-sm text-muted-foreground">{t("common.loading")}</div>;
  if (me.isError || !me.data) return <div className="p-8 text-sm text-muted-foreground" data-testid="me-error">{t("common.unavailable")}</div>;
  if (!me.data.onboarded || !me.data.role) return <Navigate to="/onboarding" replace />;
  const role = me.data.role;

  return (
    <div className="min-h-dvh lg:grid lg:grid-cols-[248px_1fr]">
      <aside className="sticky top-0 hidden h-dvh flex-col gap-6 bg-sidebar p-4 text-sidebar-foreground lg:flex">
        <div className="text-sidebar-foreground"><Brand /></div>
        <div className="rounded-lg bg-sidebar-accent/60 px-3 py-2 text-xs">
          <div className="text-sidebar-foreground/60">{t(`role.${role}`)}</div>
          <div className="truncate font-semibold" data-testid="sidebar-user-name">{me.data.full_name}</div>
        </div>
        <SideNav role={role} />
      </aside>
      <div className="min-w-0">
        <header className="sticky top-0 z-40 flex h-16 items-center gap-3 border-b bg-white/95 px-4 backdrop-blur-md sm:px-6">
          <Button variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)} data-testid="mobile-menu-button" aria-label="Menu">
            <Menu />
          </Button>
          <div className="lg:hidden"><Brand /></div>
          {me.data.is_demo && (
            <span data-testid="demo-mode-indicator" className="rounded-full bg-[#F59E0B] px-2.5 py-1 text-[11px] font-bold tracking-wider text-[#1C1917]">{t("demo.mode")}</span>
          )}
          <div className="ml-auto flex items-center gap-2">
            <LanguageToggle className="hidden sm:inline-flex" />
            <Link to="/app/notifications" data-testid="notification-bell" aria-label={t("nav.notifications")}
              className="relative grid size-10 place-items-center rounded-lg transition-colors hover:bg-muted">
              <Bell className="size-5" />
              {!!notifs.data?.unread && (
                <span data-testid="notification-unread-count" className="absolute -right-0.5 -top-0.5 grid min-w-5 place-items-center rounded-full bg-[#B91C1C] px-1 text-[11px] font-bold text-white">
                  {notifs.data.unread}
                </span>
              )}
            </Link>
            {me.data.is_demo ? <DemoControls /> : <div data-testid="user-menu"><UserButton /></div>}
          </div>
        </header>
        <main className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent side="left" className="w-72 bg-sidebar p-4 text-sidebar-foreground">
          <SheetTitle className="sr-only">Menu</SheetTitle>
          <div className="mb-4 mt-2"><Brand /></div>
          <LanguageToggle className="mb-4" />
          <SideNav role={role} onNavigate={() => setOpen(false)} />
        </SheetContent>
      </Sheet>
    </div>
  );
}

export function RequireSignIn({ children }: { children: React.ReactNode }) {
  const loc = useLocation();
  if (demoSession()) return <>{children}</>;
  return (
    <>
      <Show when="signed-in">{children}</Show>
      <Show when="signed-out"><Navigate to="/sign-in" replace state={{ from: loc.pathname }} /></Show>
    </>
  );
}

export default function AppShell() {
  return <RequireSignIn><Shell /></RequireSignIn>;
}

export function useRole(): Role | null {
  return useMe().data?.role ?? null;
}
