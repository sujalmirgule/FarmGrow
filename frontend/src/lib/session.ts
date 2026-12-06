// Session boundary with Clerk: wipe the react-query cache whenever the signed-in user changes,
// so one account's data never renders for the next.
import { useEffect, useRef } from "react";
import { useAuth } from "@clerk/react";
import { queryClient } from "./queryClient";
import { setTokenGetter } from "./api";

export function AuthTokenBridge() {
  const { getToken, isSignedIn, userId } = useAuth();
  const lastUser = useRef<string | null | undefined>(undefined);

  if (isSignedIn) setTokenGetter(() => getToken());
  else setTokenGetter(null);

  useEffect(() => {
    if (lastUser.current !== undefined && lastUser.current !== (userId ?? null)) {
      queryClient.clear();
    }
    lastUser.current = userId ?? null;
  }, [userId]);

  return null;
}
