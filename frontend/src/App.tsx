import { Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import "@/i18n";
import ClerkAuthProvider from "@/components/auth/ClerkAuthProvider";
import AppShell, { useRole } from "@/components/AppShell";
import Landing, { SignInPage, SignUpPage } from "@/pages/Landing";
import Onboarding from "@/pages/Onboarding";
import Dashboard from "@/pages/Dashboard";
import Harvests from "@/pages/Harvests";
import Requirements from "@/pages/Requirements";
import Supply from "@/pages/Supply";
import { Deals, OfferDetail, Offers } from "@/pages/Offers";
import { PoolDetail, Pools } from "@/pages/Pools";
import Storage from "@/pages/Storage";
import { ManagerBookings, ManagerFacilities, ManagerInventory } from "@/pages/Manager";
import { Notifications, Prices, ReferenceAdmin, Users, Verifications } from "@/pages/Misc";
import { Assistant, Profile, SellVsStore } from "@/pages/Extras";
import type { Role } from "@/types/api";

function Only({ roles, children }: { roles: Role[]; children: React.ReactNode }) {
  const role = useRole();
  if (!role) return null;
  return roles.includes(role) ? <>{children}</> : <Navigate to="/app" replace />;
}

export default function App() {
  return (
    <ClerkAuthProvider unconfigured={
      <Routes>
        <Route path="/" element={<Landing redirectSignedIn={false} />} />
        <Route path="*" element={<p className="p-6">Sign-in is unavailable. Configure Clerk to access this page.</p>} />
      </Routes>
    }>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/sign-in/*" element={<SignInPage />} />
        <Route path="/sign-up/*" element={<SignUpPage />} />
        <Route path="/onboarding" element={<Onboarding />} />
        <Route path="/app" element={<AppShell />}>
          <Route index element={<Dashboard />} />
          <Route path="harvests" element={<Only roles={["farmer"]}><Harvests /></Only>} />
          <Route path="requirements" element={<Only roles={["farmer", "trader"]}><Requirements /></Only>} />
          <Route path="supply" element={<Only roles={["trader"]}><Supply /></Only>} />
          <Route path="offers" element={<Only roles={["farmer", "trader"]}><Offers /></Only>} />
          <Route path="offers/:id" element={<Only roles={["farmer", "trader"]}><OfferDetail /></Only>} />
          <Route path="deals" element={<Only roles={["farmer", "trader"]}><Deals /></Only>} />
          <Route path="pools" element={<Only roles={["farmer", "trader"]}><Pools /></Only>} />
          <Route path="sell-vs-store" element={<Only roles={["farmer"]}><SellVsStore /></Only>} />
          <Route path="assistant" element={<Only roles={["farmer", "trader", "storage_manager"]}><Assistant /></Only>} />
          <Route path="profile" element={<Profile />} />
          <Route path="pools/:id" element={<Only roles={["farmer", "trader", "admin"]}><PoolDetail /></Only>} />
          <Route path="storage" element={<Only roles={["farmer", "trader"]}><Storage /></Only>} />
          <Route path="storage/facilities" element={<Only roles={["storage_manager"]}><ManagerFacilities /></Only>} />
          <Route path="storage/bookings" element={<Only roles={["storage_manager"]}><ManagerBookings /></Only>} />
          <Route path="storage/inventory" element={<Only roles={["storage_manager"]}><ManagerInventory /></Only>} />
          <Route path="prices" element={<Prices />} />
          <Route path="notifications" element={<Notifications />} />
          <Route path="admin/verifications" element={<Only roles={["admin"]}><Verifications /></Only>} />
          <Route path="admin/users" element={<Only roles={["admin"]}><Users /></Only>} />
          <Route path="admin/reference" element={<Only roles={["admin"]}><ReferenceAdmin /></Only>} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <Toaster richColors />
    </ClerkAuthProvider>
  );
}
