// Clear private state at identity boundaries, but NEVER remove the public Clerk
// configuration: removing it unmounts ClerkProvider during signup/sign-in.
import { createElement, Fragment, useLayoutEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { useAuth } from "@clerk/react";
import { queryClient } from "./queryClient";
import { setTokenGetter } from "./api";

const PUBLIC_QUERIES = new Set(["clerk-config", "runtime", "reference"]);

export function AuthTokenBridge({ children }: { children?: ReactNode }) {
  const { getToken, isSignedIn, isLoaded, userId } = useAuth();
  const lastUser = useRef<string | null | undefined>(undefined);
  const [readyUser, setReadyUser] = useState<string | null | undefined>(undefined);
  const currentUser = userId ?? null;

  if (isSignedIn) setTokenGetter(() => getToken());
  else setTokenGetter(null);

  useLayoutEffect(() => {
    if (!isLoaded) return;
    if (lastUser.current !== currentUser) {
      const filters = { predicate: (query: { queryKey: readonly unknown[] }) => !PUBLIC_QUERIES.has(String(query.queryKey[0])) };
      void queryClient.cancelQueries(filters);
      queryClient.removeQueries(filters);
      queryClient.getMutationCache().clear();
    }
    lastUser.current = currentUser;
    setReadyUser(currentUser);
  }, [currentUser, isLoaded]);

  // Don't mount the next user's screens until the previous user's cache is gone.
  // Keying descendants also resets private form state when accounts change.
  if (isLoaded && readyUser !== currentUser) return null;
  return createElement(Fragment, { key: currentUser ?? "signed-out" }, children);
}
