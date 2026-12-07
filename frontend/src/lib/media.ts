import { apiPost } from "@/lib/api";
import type { MediaAsset } from "@/types/api";

export type MediaEntityType = "declaration" | "listing" | "facility";

interface UploadSignature {
  signature: string;
  timestamp: number;
  folder: string;
  cloud_name: string;
  api_key: string;
  allowed_formats: string[];
  max_bytes: number;
}

const MAX_BYTES = 5 * 1024 * 1024;
const ALLOWED_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

export function validateImage(file: File): string | null {
  if (!ALLOWED_TYPES.has(file.type)) return "Use a JPG, PNG or WEBP image.";
  if (file.size > MAX_BYTES) return "Each image must be 5 MB or smaller.";
  return null;
}

export async function uploadImage(file: File, entityType: MediaEntityType, entityId: string): Promise<MediaAsset> {
  const invalid = validateImage(file);
  if (invalid) throw new Error(invalid);
  const signed = await apiPost<UploadSignature>("/media/upload-signature", { entity_type: entityType, entity_id: entityId });
  const form = new FormData();
  form.append("file", file);
  form.append("api_key", signed.api_key);
  form.append("timestamp", String(signed.timestamp));
  form.append("signature", signed.signature);
  form.append("folder", signed.folder);
  form.append("allowed_formats", signed.allowed_formats.join(","));
  form.append("max_file_size", String(signed.max_bytes));
  const result = await fetch(`https://api.cloudinary.com/v1_1/${signed.cloud_name}/image/upload`, { method: "POST", body: form });
  const payload = await result.json() as Record<string, unknown>;
  if (!result.ok) throw new Error(typeof payload.error === "object" && payload.error && "message" in payload.error ? String((payload.error as { message: string }).message) : "Image upload failed");
  return apiPost<MediaAsset>("/media", {
    entity_type: entityType, entity_id: entityId, public_id: payload.public_id, secure_url: payload.secure_url,
    format: payload.format, bytes: payload.bytes, width: payload.width, height: payload.height,
    version: payload.version, signature: payload.signature,
  });
}