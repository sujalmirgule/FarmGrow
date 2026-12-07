import { useState } from "react";
import { Link, NavLink, Navigate, Outlet, useLocation } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Show, UserButton } from "@clerk/react";
import {
<<<<<<< HEAD
  Bell, Boxes, ClipboardList, Handshake, LayoutDashboard, Menu, PackageSearch, ShieldCheck, Sprout, Tags, Users,
  Warehouse, BookOpenCheck, Snowflake, ScrollText, UsersRound, Calculator, UserCog, Truck, MessagesSquare,
=======
  Bell, Boxes, ClipboardList, Handshake, LayoutDashboard, Menu, PackageSearch, ShieldCheck, Sprout, Users,
  Warehouse, BookOpenCheck, Snowflake, ScrollText, UsersRound, Calculator, Bot, UserCog, Truck, MessagesSquare, LogOut, Repeat,
>>>>>>> Sanjay
} from "lucide-react";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { apiGet, errorMessage } from "@/lib/api";
import { useMe } from "@/hooks/useData";
import { cn } from "@/lib/utils";
<<<<<<< HEAD
import type { NotificationList, Role } from "@/types/api";
import { FloatingAssistant } from "@/components/FloatingAssistant";
=======
import type { NotificationList, Role, Runtime } from "@/types/api";
import { useClerkAvailable } from "@/components/auth/ClerkAuthProvider";
>>>>>>> Sanjay

type NavItem = { to: string; key: string; icon: typeof Bell };
const NAV: Record<Role, NavItem[]> = {
  farmer: [
    { to: "/app", key: "dashboard", icon: LayoutDashboard }, { to: "/app/harvests", key: "harvests", icon: Sprout },
    { to: "/app/requirements", key: "requirements", icon: ClipboardList }, { to: "/app/pools", key: "pools", icon: UsersRound },
    { to: "/app/offers", key: "offers", icon: Handshake }, { to: "/app/storage", key: "storage", icon: Snowflake },
<<<<<<< HEAD
    { to: "/app/sell-vs-store", key: "sellStore", icon: Calculator },
    { to: "/app/deals", key: "deals", icon: ScrollText }, { to: "/app/prices", key: "prices", icon: Tags },
=======
    { to: "/app/sell-vs-store", key: "sellStore", icon: Calculator }, { to: "/app/assistant", key: "assistant", icon: Bot },
    { to: "/app/deals", key: "deals", icon: ScrollText },
    { to: "/app/buyers", key: "connections", icon: Users },
>>>>>>> Sanjay
    { to: "/app/notifications", key: "notifications", icon: Bell }, { to: "/app/profile", key: "profile", icon: UserCog },
  ],
  trader: [
    { to: "/app", key: "dashboard", icon: LayoutDashboard }, { to: "/app/requirements", key: "myRequirements", icon: ClipboardList },
    { to: "/app/supply", key: "findHarvest", icon: PackageSearch }, { to: "/app/pools", key: "pools", icon: UsersRound },
    { to: "/app/offers", key: "offers", icon: Handshake }, { to: "/app/deals", key: "orders", icon: Truck },
<<<<<<< HEAD
    { to: "/app/notifications", key: "messages", icon: MessagesSquare }, { to: "/app/storage", key: "storage", icon: Snowflake },
    { to: "/app/prices", key: "prices", icon: Tags },
=======
    { to: "/app/notifications", key: "notifications", icon: Bell }, { to: "/app/storage", key: "storage", icon: Snowflake },
    { to: "/app/assistant", key: "assistant", icon: Bot },
    { to: "/app/buyers", key: "connections", icon: MessagesSquare },
>>>>>>> Sanjay
    { to: "/app/profile", key: "businessProfile", icon: UserCog },
  ],
  storage_manager: [
    { to: "/app", key: "dashboard", icon: LayoutDashboard }, { to: "/app/storage/facilities", key: "myFacility", icon: Warehouse },
    { to: "/app/storage/bookings", key: "bookings", icon: ClipboardList }, { to: "/app/storage/inventory", key: "activeStorage", icon: Boxes },
<<<<<<< HEAD
    { to: "/app/notifications", key: "notifications", icon: Bell }, { to: "/app/prices", key: "prices", icon: Tags },
    { to: "/app/profile", key: "profile", icon: UserCog },
=======
    { to: "/app/notifications", key: "notifications", icon: Bell },
    { to: "/app/buyers", key: "connections", icon: Users },
    { to: "/app/assistant", key: "assistant", icon: Bot }, { to: "/app/profile", key: "profile", icon: UserCog },
>>>>>>> Sanjay
  ],
  admin: [
    { to: "/app", key: "dashboard", icon: LayoutDashboard }, { to: "/app/admin/verifications", key: "verifications", icon: ShieldCheck },
    { to: "/app/admin/users", key: "users", icon: Users }, { to: "/app/admin/reference", key: "reference", icon: BookOpenCheck },
    { to: "/app/buyers", key: "connections", icon: Users },
    { to: "/app/profile", key: "profile", icon: UserCog },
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
        <NavLink key={n.to} to={n.to} end={n.to === "/app"} onClick={onNavigate} data-testid={`${onNavigate ? 'mobile-' : ''}nav-${n.key.replaceAll(' ', '-').toLowerCase()}`}
          className={({ isActive }) => cn(
            "flex min-h-11 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors",
            isActive ? "bg-sidebar-accent text-sidebar-primary" : "text-sidebar-foreground/80 hover:bg-sidebar-accent/60 hover:text-sidebar-foreground",
          )}>
          <n.icon className="size-4.5 shrink-0" aria-hidden />
          {t(`nav.${n.key}`, { defaultValue: n.key })}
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

function Shell() {
  const { t } = useTranslation();
  const me = useMe();
  const runtime=useQuery({queryKey:['runtime'],queryFn:()=>apiGet<Runtime>('/runtime'),staleTime:60000});
  const [open, setOpen] = useState(false);
  const notifs = useQuery({
    queryKey: ["notifications"], queryFn: () => apiGet<NotificationList>("/notifications"),
    refetchInterval: 3000, enabled: !!me.data?.onboarded,
  });

  if (me.isLoading) return <div className="p-8 text-sm text-muted-foreground">{t("common.loading")}</div>;
  if (me.isError || !me.data) return <div className="space-y-3 p-8 text-sm text-muted-foreground" data-testid="me-error"><p>{errorMessage(me.error)}</p><Button variant="outline" onClick={()=>void me.refetch()} data-testid="profile-load-retry">Retry</Button> <Link to="/sign-in" data-testid="session-restart-link" className="text-primary underline">Return to sign in</Link></div>;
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
            <div data-testid="user-menu"><UserButton /></div>
          </div>
        </header>
        {runtime.data?.mode==='memory' && <p className="border-b bg-amber-50 px-4 py-2 text-xs text-amber-950" data-testid="storage-limitation-notice">{runtime.data.notice}</p>}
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
      {role !== "admin" && <FloatingAssistant role={role} />}
    </div>
  );
}

export function RequireSignIn({ children }: { children: React.ReactNode }) {
  const loc = useLocation();
<<<<<<< HEAD
=======
  const realAuth = useClerkAvailable();
  if (!realAuth) return <Navigate to="/sign-in" replace />;
>>>>>>> Sanjay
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
