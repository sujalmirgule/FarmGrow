import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Mic, Square, Volume2, Pause, Play } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { NativeSelect } from '@/components/common';
import { apiUpload, errorMessage } from '@/lib/api';

type Language = 'en'|'mr'|'hi';
type Playback = 'idle'|'loading'|'starting'|'speaking'|'paused';
export interface VoiceControlsHandle { prepareForResponse:()=>void; stop:()=>void }
interface Props {
  language:Language; onLanguage:(v:Language)=>void; onTranscript:(v:string)=>void;
  response:string; autoPlayId:string; busy:boolean; onInputBusyChange:(busy:boolean)=>void;
}
const LANGUAGE_NAMES:Record<Language,string>={en:'English',mr:'Marathi',hi:'Hindi'};

function deviceVoice(voices:SpeechSynthesisVoice[],language:Language){
  const matching=voices.filter(v=>v.lang.replaceAll('_','-').toLowerCase().split('-')[0]===language);
  return matching.find(v=>v.lang.replaceAll('_','-').toLowerCase()===`${language}-in`)
    ?? matching.find(v=>v.default) ?? matching.find(v=>v.localService) ?? matching[0];
}

// Short, ordered utterances avoid browsers silently stopping long answers.
// Keep all characters (including mathematical symbols); never translate/rewrite.
export function speechChunks(text:string):string[]{
  const parts=text.match(/[^.!?।\n]+[.!?।\n]*|[.!?।\n]+/gu) ?? [];
  const chunks:string[]=[];
  for(let part of parts){
    while(part.length>180){
      const space=part.lastIndexOf(' ',180);const at=space>0?space+1:180;
      chunks.push(part.slice(0,at));part=part.slice(at);
    }
    if(part)chunks.push(part);
  }
  return chunks.filter(s=>s.trim().length>0);
}

const VoiceControls=forwardRef<VoiceControlsHandle,Props>(function VoiceControls({language,onLanguage,onTranscript,response,autoPlayId,busy,onInputBusyChange},ref) {
  const [recording,setRecording]=useState(false);const [requesting,setRequesting]=useState(false);const [notice,setNotice]=useState('');
  const [playback,setPlayback]=useState<Playback>('idle');const [playbackNotice,setPlaybackNotice]=useState('');
  const [voices,setVoices]=useState<SpeechSynthesisVoice[]>([]);
  const [autoSpeak,setAutoSpeak]=useState(()=>{try{return localStorage.getItem('fg_read_replies_aloud')!=='false';}catch{return true;}});
  const autoRef=useRef(autoSpeak);autoRef.current=autoSpeak;
  const run=useRef(0);const queue=useRef<string[]>([]);const chunkIndex=useRef(0);const resumeOffset=useRef(0);
  const activeVoice=useRef<SpeechSynthesisVoice|null>(null);const activeUtterance=useRef<SpeechSynthesisUtterance|null>(null);
  const primeUtterance=useRef<SpeechSynthesisUtterance|null>(null);const primed=useRef(false);
  const voiceWait=useRef<ReturnType<typeof setTimeout>|null>(null);const startWait=useRef<ReturnType<typeof setTimeout>|null>(null);
  const pending=useRef<{text:string;language:Language;run:number}|null>(null);
  const lastAutomatic=useRef('');const lastAutoId=useRef(autoPlayId);
  const recorder=useRef<MediaRecorder|null>(null);const tracks=useRef<MediaStream|null>(null);const timer=useRef<ReturnType<typeof setTimeout>|null>(null);const mounted=useRef(true);
  const transcribe=useMutation({mutationFn:(form:FormData)=>apiUpload<{text:string;language:string}>('/assistant/transcribe',form),onSuccess:d=>{onTranscript(d.text);setNotice(d.text ? 'Transcript ready. Review or edit it, then press Send.' : 'No speech was recognized. Try again or type your question.');},onError:e=>setNotice(errorMessage(e))});
  const available=()=>typeof window.speechSynthesis!=='undefined' && typeof window.SpeechSynthesisUtterance!=='undefined';
  const clearSpeechTimers=()=>{if(voiceWait.current)clearTimeout(voiceWait.current);if(startWait.current)clearTimeout(startWait.current);voiceWait.current=null;startWait.current=null;};
  const stopPlayback=(updateState=true)=>{
    run.current+=1;pending.current=null;clearSpeechTimers();queue.current=[];chunkIndex.current=0;resumeOffset.current=0;
    activeUtterance.current=null;primeUtterance.current=null;
    try{window.speechSynthesis?.cancel();}catch{/* No speech support must never block text chat. */}
    if(updateState&&mounted.current)setPlayback('idle');
  };
  const setupHelp=(lang:Language)=>`No ${LANGUAGE_NAMES[lang]} speech voice is available in this browser. Add a ${LANGUAGE_NAMES[lang]} voice in your device's language or text-to-speech settings, reopen the browser, then tap Read response. Some browsers do not expose every installed voice. Your answer remains available as text.`;
  const failPlayback=(message:string)=>{stopPlayback();setPlaybackNotice(message);};
  const playChunk=(generation:number)=>{
    if(generation!==run.current||!mounted.current)return;
    const chunk=queue.current[chunkIndex.current];const voice=activeVoice.current;
    if(!chunk||!voice){activeUtterance.current=null;setPlayback('idle');return;}
    const offset=resumeOffset.current;
    const utterance=new SpeechSynthesisUtterance(chunk.slice(offset));
    utterance.voice=voice;utterance.lang=voice.lang;utterance.rate=1;utterance.pitch=1;utterance.volume=1;
    activeUtterance.current=utterance;setPlayback('starting');
    utterance.onstart=()=>{if(generation!==run.current)return;if(startWait.current)clearTimeout(startWait.current);startWait.current=null;setPlayback('speaking');};
    utterance.onboundary=e=>{if(generation===run.current&&e.charIndex>=0)resumeOffset.current=offset+e.charIndex;};
    utterance.onend=()=>{
      if(generation!==run.current)return;
      if(startWait.current)clearTimeout(startWait.current);startWait.current=null;
      activeUtterance.current=null;chunkIndex.current+=1;resumeOffset.current=0;
      if(chunkIndex.current<queue.current.length)playChunk(generation);else setPlayback('idle');
    };
    utterance.onerror=e=>{
      if(generation!==run.current)return;
      if(e.error==='interrupted'||e.error==='canceled'){stopPlayback();return;}
      failPlayback(e.error==='not-allowed'
        ? 'Your browser blocked automatic speech. Tap Read response to allow playback; the text answer is unchanged.'
        : e.error==='language-unavailable'||e.error==='voice-unavailable'
          ? setupHelp(language)
          : 'Speech playback could not start. Check your device volume and audio output, then tap Read response. Text chat is still available.');
    };
    startWait.current=setTimeout(()=>{if(generation===run.current)failPlayback('The device did not start speech playback. Tap Read response to retry, or check the browser and device speech settings. Your text answer is still available.');},5000);
    try{window.speechSynthesis.resume();window.speechSynthesis.speak(utterance);}catch{failPlayback('Speech playback is unavailable in this browser. Your answer remains readable; try a browser with device speech support.');}
  };
  const resolvePending=(loaded:SpeechSynthesisVoice[])=>{
    const request=pending.current;if(!request||request.run!==run.current)return;
    const voice=deviceVoice(loaded,request.language);if(!voice)return;
    pending.current=null;if(voiceWait.current)clearTimeout(voiceWait.current);voiceWait.current=null;
    activeVoice.current=voice;queue.current=speechChunks(request.text);chunkIndex.current=0;resumeOffset.current=0;
    playChunk(request.run);
  };
  // Called directly from Send/tap before the AI network request. Some browsers
  // need an initial user-gesture speech call. Silence is not an audible reply;
  // autoplay can still be denied, in which case the manual button explains it.
  const primeSpeech=()=>{
    if(!available()||primed.current)return;
    try{
      const utterance=new SpeechSynthesisUtterance(' ');utterance.volume=0;utterance.lang=`${language}-IN`;
      primeUtterance.current=utterance;
      utterance.onend=()=>{primeUtterance.current=null;};
      utterance.onerror=()=>{primeUtterance.current=null;primed.current=false;};
      window.speechSynthesis.resume();window.speechSynthesis.speak(utterance);primed.current=true;
    }catch{primed.current=false;}
  };
  const speak=(text:string)=>{
    stopPlayback();setPlaybackNotice('');if(!text.trim())return;
    if(!available()){setPlaybackNotice('This browser does not support device speech playback. Your answer is shown as text. Try a supported browser with an English or Marathi speech voice installed.');return;}
    pending.current={text,language,run:run.current};setPlayback('loading');
    let loaded:SpeechSynthesisVoice[]=[];try{loaded=window.speechSynthesis.getVoices();}catch{/* Wait for voiceschanged or show setup help. */}
    setVoices(loaded);resolvePending(loaded);
    if(pending.current){const generation=run.current;voiceWait.current=setTimeout(()=>{
      if(generation!==run.current)return;
      try{resolvePending(window.speechSynthesis.getVoices());}catch{/* Fall through to the supported text fallback. */}
      if(pending.current)failPlayback(setupHelp(language));
    },3500);}
  };
  const pauseOrResume=()=>{
    if(playback==='paused'){
      if(!available()||!activeVoice.current)return;
      setPlaybackNotice('');playChunk(run.current);return;
    }
    if(playback!=='speaking'&&playback!=='starting')return;
    // Browser-native pause is not reliable on Android. Cancel and retain the
    // word boundary instead; engines without word events repeat this short chunk.
    run.current+=1;clearSpeechTimers();activeUtterance.current=null;window.speechSynthesis.cancel();setPlayback('paused');
    if(resumeOffset.current===0)setPlaybackNotice('Paused. This device may resume from the start of the current sentence.');
  };
  useImperativeHandle(ref,()=>({
    prepareForResponse:()=>{stopPlayback();setPlaybackNotice('');if(autoRef.current)primeSpeech();},
    stop:()=>{stopPlayback();setPlaybackNotice('');},
  }));
  useEffect(()=>{
    if(!autoPlayId||lastAutomatic.current===autoPlayId)return;
    lastAutomatic.current=autoPlayId;
    // Only newly completed replies autoplay; loading saved history never does.
    if(autoRef.current&&response.trim())speak(response);
  },[autoPlayId,response]);
  useEffect(()=>{onInputBusyChange(recording||requesting||transcribe.isPending);},[recording,requesting,transcribe.isPending,onInputBusyChange]);
  useEffect(()=>{
    if(lastAutoId.current&&!autoPlayId)stopPlayback();
    lastAutoId.current=autoPlayId;
  },[autoPlayId]);
  useEffect(()=>{
    mounted.current=true;
    const refreshVoices=()=>{if(!mounted.current||!available())return;try{const loaded=window.speechSynthesis.getVoices();setVoices(loaded);resolvePending(loaded);}catch{/* Explicit playback shows a non-blocking fallback. */}};
    refreshVoices();const synth=available()?window.speechSynthesis:null;
    synth?.addEventListener('voiceschanged',refreshVoices);
    return()=>{mounted.current=false;synth?.removeEventListener('voiceschanged',refreshVoices);stopPlayback(false);if(timer.current)clearTimeout(timer.current);if(recorder.current?.state==='recording'){recorder.current.onstop=null;recorder.current.stop();}tracks.current?.getTracks().forEach(t=>t.stop());};
  },[]);
  const record=async()=>{
    if(recording){recorder.current?.stop();return;}
    setNotice('');stopPlayback();
    if(!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder==='undefined'){setNotice('Microphone recording is unavailable here. Open the HTTPS app in a supported browser, or type below.');return;}
    setRequesting(true);
    try {
      const stream=await navigator.mediaDevices.getUserMedia({audio:true});
      if(!mounted.current){stream.getTracks().forEach(t=>t.stop());return;}
      tracks.current=stream;const mime=['audio/webm;codecs=opus','audio/webm','audio/mp4'].find(m=>MediaRecorder.isTypeSupported(m));
      const rec=new MediaRecorder(stream,mime?{mimeType:mime}:undefined);recorder.current=rec;const chunks:Blob[]=[];
      rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
      rec.onstop=()=>{if(timer.current)clearTimeout(timer.current);stream.getTracks().forEach(t=>t.stop());setRecording(false);recorder.current=null;if(!mounted.current)return;const form=new FormData();form.append('file',new Blob(chunks,{type:rec.mimeType}),rec.mimeType.includes('mp4')?'question.m4a':'question.webm');form.append('language',language);transcribe.mutate(form);};
      rec.onerror=()=>{stream.getTracks().forEach(t=>t.stop());setRecording(false);setNotice('Recording failed. Please use text input.');};rec.start();setRecording(true);timer.current=setTimeout(()=>{if(rec.state==='recording')rec.stop();},60000);
    } catch(e){tracks.current?.getTracks().forEach(t=>t.stop());setNotice(e instanceof DOMException && e.name==='NotAllowedError' ? 'Microphone permission was denied. Allow microphone access in your browser, or type your question.' : 'Microphone could not start. Text chat is still available.');}finally{setRequesting(false);}
  };
  const chosenVoice=deviceVoice(voices,language);
  const status=recording?'Listening — microphone is recording (maximum 60 seconds)':requesting?'Waiting for microphone permission…':transcribe.isPending?'Processing speech with Groq…':busy?'Generating a response…':playback==='loading'?'Loading device voices…':playback==='starting'?'Starting playback…':playback==='speaking'?'Speaking…':playback==='paused'?'Playback paused':'Ready · microphone or text input';
  return <div className="mb-3 shrink-0 space-y-2 rounded-lg border bg-card p-3" data-testid="voice-controls">
    <div className="flex flex-wrap items-center gap-2">
      <NativeSelect className="w-36" aria-label="Assistant language" value={language} onChange={e=>{stopPlayback();setPlaybackNotice('');onLanguage(e.target.value as Language);}} disabled={recording||requesting||transcribe.isPending||busy} data-testid="voice-language"><option value="en">English</option><option value="mr">मराठी</option><option value="hi">हिन्दी</option></NativeSelect>
      <Button type="button" variant={recording?'destructive':'outline'} size="sm" disabled={requesting||transcribe.isPending||busy} onClick={()=>void record()} data-testid="voice-record-button">{recording?<Square className="size-4"/>:<Mic className="size-4"/>}{recording?'Stop & transcribe':requesting?'Allow microphone…':'Speak a question'}</Button>
      <Button type="button" variant="outline" size="sm" disabled={!response.trim()||busy||recording||requesting||transcribe.isPending} onClick={()=>{primeSpeech();speak(response);}} data-testid="voice-play-response"><Volume2 className="size-4"/>Read response</Button>
      <Button type="button" variant="outline" size="sm" disabled={!['speaking','starting','paused'].includes(playback)} onClick={pauseOrResume} data-testid="voice-pause-resume">{playback==='paused'?<Play className="size-4"/>:<Pause className="size-4"/>}{playback==='paused'?'Resume':'Pause'}</Button>
      <Button type="button" variant="outline" size="sm" disabled={playback==='idle'} onClick={()=>{stopPlayback();setPlaybackNotice('');}} data-testid="voice-stop"><Square className="size-4"/>Stop</Button>
      <label className="flex items-center gap-2 text-xs" data-testid="voice-auto-label"><input type="checkbox" checked={autoSpeak} onChange={e=>{const enabled=e.target.checked;autoRef.current=enabled;setAutoSpeak(enabled);try{localStorage.setItem('fg_read_replies_aloud',String(enabled));}catch{/* Device preference is optional. */}if(!enabled){stopPlayback();setPlaybackNotice('');}else primeSpeech();}} data-testid="voice-auto-speak"/>Read replies aloud</label>
    </div>
    <p className="text-xs text-muted-foreground" role="status" aria-live="polite" data-testid="voice-status">{status}</p>
    <p className="text-xs text-muted-foreground" data-testid="voice-selected-name">Speech voice: {chosenVoice?`${chosenVoice.name} (${chosenVoice.lang})`:`waiting for an available ${LANGUAGE_NAMES[language]} device voice`}</p>
    <p className="text-xs text-muted-foreground" data-testid="voice-privacy-note">Microphone audio goes to Groq for transcription. Replies use built-in device speech, with no additional voice API. Available spoken languages depend on your browser and installed voices.</p>
    {notice&&<p className="text-xs text-amber-900" role="status" data-testid="voice-input-notice">{notice}</p>}
    {playbackNotice&&<p className="text-xs text-amber-900" role="status" data-testid="voice-notice">{playbackNotice}</p>}
  </div>;
});
export default VoiceControls;