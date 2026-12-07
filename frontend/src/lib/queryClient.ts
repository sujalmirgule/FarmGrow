import { QueryClient } from "@tanstack/react-query";

// Exported so lib/session can wipe it at session boundaries — cached data outlives logout.
export const queryClient = new QueryClient({ defaultOptions: { queries: {
  retry: false, refetchOnWindowFocus: true,
  refetchInterval: (q) => !["reference", "runtime", "clerk-config", "assistant", "guidance", "calc"].includes(String(q.queryKey[0])) && !q.state.error ? 3000 : false,
} } });
