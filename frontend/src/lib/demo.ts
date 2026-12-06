// One-click mentor demo sessions. A demo token is a short-lived server-signed token for a seeded
// DEMO user; it is kept apart from Clerk sessions so real accounts are never touched.
import { apiPost } from "./api";
import { queryClient } from "./queryClient";
import type { DemoLogin, Role } from "@/types/api";

const KEY = "fg_demo";

export function demoSession(): { token: string; role: Role } | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as { token: string; role: Role }) : null;
  } catch {
    return null;
  }
}

export const isDemo = () => demoSession() !== null;

export async function startDemo(role: Role): Promise<void> {
  localStorage.removeItem(KEY);
  const r = await apiPost<DemoLogin>("/demo/login", { role });
  localStorage.setItem(KEY, JSON.stringify({ token: r.token, role: r.role }));
  queryClient.clear();
}

export function exitDemo(): void {
  localStorage.removeItem(KEY);
  queryClient.clear();
}
