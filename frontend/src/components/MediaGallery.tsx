import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ImagePlus, Loader2, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { apiDelete, errorMessage } from "@/lib/api";
import { uploadImage, validateImage, type MediaEntityType } from "@/lib/media";
import type { MediaAsset } from "@/types/api";

export function MediaGallery({ images, entityType, entityId, editable = false, label = "Photos" }: {
  images: MediaAsset[]; entityType: MediaEntityType; entityId: string; editable?: boolean; label?: string;
}) {
  const qc = useQueryClient();
  const [previews, setPreviews] = useState<string[]>([]);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const upload = useMutation({
    mutationFn: async (files: File[]) => {
      setUploadError(null);
      const valid = files.filter((file) => !validateImage(file));
      const invalid = files.find((file) => validateImage(file));
      if (invalid) throw new Error(validateImage(invalid) ?? "Unsupported image");
      setPreviews(valid.map((file) => URL.createObjectURL(file)));
      await Promise.all(valid.map((file) => uploadImage(file, entityType, entityId)));
    },
    onSuccess: () => { setPreviews([]); void qc.invalidateQueries(); toast.success("Images uploaded"); },
    onError: (error) => { const message = errorMessage(error); setPreviews([]); setUploadError(message); toast.error(message); },
  });
  const remove = useMutation({
    mutationFn: (id: string) => apiDelete(`/media/${id}`),
    onSuccess: () => { void qc.invalidateQueries(); toast.success("Image removed"); },
    onError: (error) => toast.error(errorMessage(error)),
  });
  return <section className="mt-4" data-testid={`media-gallery-${entityType}-${entityId}`}>
    <div className="mb-2 flex items-center justify-between gap-3"><span className="text-xs font-semibold uppercase tracking-[.12em] text-muted-foreground" data-testid={`media-gallery-label-${entityType}-${entityId}`}>{label}</span>{editable && <label className="inline-flex h-8 cursor-pointer items-center gap-1.5 rounded-md border border-[#B8CEBD] px-2.5 text-xs font-semibold text-[#14532D] transition-[background-color,border-color] hover:border-[#14532D] hover:bg-[#ECFDF5]" data-testid={`media-upload-button-${entityType}-${entityId}`}><ImagePlus className="size-3.5" /> Add photos<input type="file" accept="image/jpeg,image/png,image/webp" multiple className="sr-only" disabled={upload.isPending} onChange={(event) => { const files = Array.from(event.target.files ?? []); if (files.length) upload.mutate(files); event.currentTarget.value = ""; }} data-testid={`media-upload-input-${entityType}-${entityId}`} /></label>}</div>
    {uploadError && <p role="alert" className="mb-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800" data-testid={`media-upload-error-${entityType}-${entityId}`}>{uploadError}</p>}
    {(images.length > 0 || previews.length > 0) ? <div className="grid grid-cols-3 gap-2 sm:grid-cols-4" data-testid={`media-gallery-grid-${entityType}-${entityId}`}>{images.map((image) => <figure key={image.id} className="group relative aspect-square overflow-hidden rounded-lg border bg-muted"><img src={image.secure_url} alt={`${label} uploaded image`} className="size-full object-cover" data-testid={`media-image-${image.id}`} />{editable && <button type="button" onClick={() => remove.mutate(image.id)} disabled={remove.isPending} className="absolute right-1 top-1 grid size-7 place-items-center rounded-md bg-black/70 text-white opacity-0 transition-opacity group-hover:opacity-100 focus:opacity-100" aria-label="Delete image" data-testid={`media-delete-${image.id}`}>{remove.isPending ? <Loader2 className="size-3.5 animate-spin" /> : <Trash2 className="size-3.5" />}</button>}</figure>)}{previews.map((url) => <div key={url} className="relative aspect-square overflow-hidden rounded-lg border border-dashed border-[#D97706]" data-testid="media-upload-preview"><img src={url} alt="Selected image preview" className="size-full object-cover opacity-70" /><Loader2 className="absolute inset-0 m-auto size-5 animate-spin text-[#D97706]" /></div>)}</div> : <p className="rounded-lg border border-dashed px-3 py-2 text-xs text-muted-foreground" data-testid={`media-gallery-empty-${entityType}-${entityId}`}>{editable ? "Add clear JPG, PNG or WEBP photos (up to 5 MB each)." : "No photos have been added."}</p>}
  </section>;
}