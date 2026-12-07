import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ImageIcon } from "lucide-react";

export function PhotoGallery({ photos, id }: { photos?: string[]; id: string }) {
  const [failed, setFailed] = useState<Record<number, boolean>>({});
  if (!photos?.length) return <div className="my-2 flex items-center gap-2 rounded-lg bg-muted px-3 py-3 text-xs text-muted-foreground" data-testid={`${id}-no-photo`}><ImageIcon className="size-4" />No photo supplied</div>;
  return <div className="my-3 flex gap-2 overflow-x-auto" data-testid={`${id}-photos`}>{photos.map((src,i) => failed[i] ? <span key={i} data-testid={`${id}-photo-unavailable-${i}`} className="text-xs">Photo unavailable</span> : <img key={i} src={src} alt={`Produce or facility photo ${i+1}`} className="h-28 w-36 rounded-lg border object-cover" data-testid={`${id}-photo-${i}`} onError={() => setFailed(v => ({...v,[i]:true}))} />)}</div>;
}

export function PhotoPicker({ photos, onChange, id }: { photos: string[]; onChange: (v: string[]) => void; id: string }) {
  const [error,setError] = useState(''); const [busy,setBusy] = useState(false);
  const select = async (files: FileList | null) => {
    if (!files) return; setError('');setBusy(true);
    try {
      if (files.length + photos.length > 3) throw new Error('Choose at most three photos.');
      const result: string[] = [];
      for (const f of Array.from(files)) {
        if (!['image/jpeg','image/png','image/webp'].includes(f.type) || f.size > 8_000_000) throw new Error('Use JPEG, PNG or WebP images smaller than 8 MB.');
        const url=URL.createObjectURL(f);
        try {
          const image = new Image(); image.src=url; await image.decode();
          const ratio=Math.min(1,1000/Math.max(image.width,image.height));
          const canvas=document.createElement('canvas');canvas.width=image.width*ratio;canvas.height=image.height*ratio;
          canvas.getContext('2d')!.drawImage(image,0,0,canvas.width,canvas.height);
          const data=canvas.toDataURL('image/jpeg',0.72);
          if(data.length>700000) throw new Error('This photo is still too large. Choose a smaller image.');
          result.push(data);
        } finally {URL.revokeObjectURL(url);}
      }
      onChange([...photos,...result]);
    } catch(e) {setError(e instanceof Error ? e.message : 'Photo could not be read');} finally {setBusy(false);}
  };
  return <div className="space-y-2 sm:col-span-2" data-testid={`${id}-picker`}><label className="text-sm font-medium" htmlFor={`${id}-upload`}>Photos</label><input id={`${id}-upload`} data-testid={`${id}-upload`} type="file" accept="image/jpeg,image/png,image/webp" multiple disabled={busy} onChange={e => {void select(e.target.files);e.target.value='';}} className="block w-full rounded-lg border p-2 text-sm" /><p className="text-xs text-muted-foreground" data-testid={`${id}-photo-note`}>Up to 3 JPEG, PNG or WebP photos (8 MB each before compression). Location metadata is removed. Images follow the current application storage limitation; do not upload private identity documents.</p><PhotoGallery photos={photos} id={`${id}-preview`} />{photos.length>0 && <Button type="button" size="sm" variant="outline" data-testid={`${id}-clear-photos`} onClick={() => onChange([])}>Remove photos</Button>}{busy && <p data-testid={`${id}-photo-loading`}>Preparing preview…</p>}{error && <p role="alert" className="text-sm text-red-700" data-testid={`${id}-photo-error`}>{error}</p>}</div>;
}