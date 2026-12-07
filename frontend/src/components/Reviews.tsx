import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { Field, NativeSelect } from '@/components/common';
import { useAction } from '@/hooks/useAction';
import { apiGet, apiPost } from '@/lib/api';
import type { Review } from '@/types/api';

export function ReviewButton({ transactionId }: { transactionId: string }) {
  const [open,setOpen]=useState(false);const [rating,setRating]=useState('5');const [comment,setComment]=useState('');
  const save=useAction(()=>apiPost('/reviews',{transaction_id:transactionId,rating:Number(rating),comment}),'Review recorded',()=>setOpen(false));
  return <><Button size="sm" variant="outline" data-testid={`review-open-${transactionId}`} onClick={()=>setOpen(true)}>Rate interaction</Button><Dialog open={open} onOpenChange={setOpen}><DialogContent><DialogHeader><DialogTitle>Review this completed interaction</DialogTitle></DialogHeader><p className="text-xs text-muted-foreground" data-testid="review-disclaimer">One review per participant per completed interaction. FarmGrow records participant feedback; it does not independently verify delivery quality.</p><form className="space-y-3" onSubmit={e=>{e.preventDefault();save.mutate(undefined);}}><Field label="Rating"><NativeSelect value={rating} onChange={e=>setRating(e.target.value)} data-testid="review-rating">{[5,4,3,2,1].map(n=><option key={n} value={n}>{n} / 5</option>)}</NativeSelect></Field><Textarea value={comment} onChange={e=>setComment(e.target.value)} maxLength={500} placeholder="Optional feedback" data-testid="review-comment"/><Button type="submit" disabled={save.isPending} data-testid="review-submit">Submit review</Button></form></DialogContent></Dialog></>;
}

export function RatingSummary({subjectId}:{subjectId:string}) {
  const q=useQuery({queryKey:['reviews',subjectId],queryFn:()=>apiGet<Review[]>(`/reviews/${subjectId}`)});
  const reviews=q.data||[];
  return <div className="text-xs text-muted-foreground" data-testid={`rating-${subjectId}`}>{reviews.length ? `${(reviews.reduce((n,r)=>n+r.rating,0)/reviews.length).toFixed(1)} / 5 · ${reviews.length} review(s)` : 'New — no ratings yet'}</div>;
}