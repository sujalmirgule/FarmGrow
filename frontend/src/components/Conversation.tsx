import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Button } from '@/components/ui/button';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Textarea } from '@/components/ui/textarea';
import { apiGet, apiPost, errorMessage } from '@/lib/api';
import { useAction } from '@/hooks/useAction';
import type { ThreadMessage } from '@/types/api';

export default function Conversation({kind,id}:{kind:'offer'|'connection'|'booking';id:string}){
  const [open,setOpen]=useState(false);const [text,setText]=useState('');const prefix=`conversation-${kind}-${id}`;
  const q=useQuery({queryKey:['conversation',kind,id],queryFn:()=>apiGet<ThreadMessage[]>(`/conversations/${kind}/${id}`),enabled:open});
  const send=useAction(()=>apiPost<ThreadMessage>(`/conversations/${kind}/${id}`,{content:text}),'Message sent',()=>setText(''));
  return <><Button size="sm" variant="outline" data-testid={`${prefix}-open`} onClick={()=>setOpen(true)}>Messages</Button><Dialog open={open} onOpenChange={setOpen}><DialogContent className="max-h-[85vh] overflow-y-auto"><DialogHeader><DialogTitle>Conversation</DialogTitle></DialogHeader><p className="text-xs text-muted-foreground" data-testid={`${prefix}-privacy`}>Visible only to the two participants. Updates refresh every three seconds.</p><div className="max-h-72 space-y-3 overflow-y-auto" data-testid={`${prefix}-messages`}>{q.isPending&&<p>Loading…</p>}{q.isError&&<p role="alert">{errorMessage(q.error)}</p>}{q.data?.length===0&&<p className="text-sm text-muted-foreground">No messages yet.</p>}{q.data?.map(m=><div key={m.id} className="rounded-lg bg-muted p-3" data-testid={`message-${m.id}`}><p className="text-xs text-muted-foreground">{m.sender_name} · {new Date(m.created_at).toLocaleString()}</p><p className="mt-1 whitespace-pre-wrap text-sm">{m.content}</p></div>)}</div><form className="space-y-2" onSubmit={e=>{e.preventDefault();if(text.trim())send.mutate(undefined);}}><Textarea required maxLength={2000} value={text} onChange={e=>setText(e.target.value)} placeholder="Write a message" data-testid={`${prefix}-input`}/><Button type="submit" disabled={send.isPending||!text.trim()} data-testid={`${prefix}-send`}>Send message</Button></form></DialogContent></Dialog></>;
}