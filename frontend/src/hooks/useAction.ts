import { useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { errorMessage } from "@/lib/api";

/** Mutation with toast feedback; refreshes all cached queries on success so every view stays consistent. */
export function useAction<TVars, TRes = unknown>(fn: (v: TVars) => Promise<TRes>, successMsg?: string, onDone?: (r: TRes) => void) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: fn,
    onSuccess: (r) => {
      void qc.invalidateQueries();
      if (successMsg) toast.success(successMsg);
      onDone?.(r);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
}
