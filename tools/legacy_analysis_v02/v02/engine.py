"""Offline v0.2. Estimated musical events, not verified stem transcription."""
import argparse,csv,hashlib,json,time,sys
from pathlib import Path
import numpy as np
from scipy import fft,signal,ndimage
import mido
SR=22050; H=256; DT=H/SR; PH=512; PD=PH/SR
MIDI=np.arange(28,97); NAMES='C C# D D# E F F# G G# A A# B'.split(); VERSION='0.2.0'
# Import original decoder without changing v0.1.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analyze import decode, keys

def csvout(path,rows,fields):
 with path.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def jsonout(path,x):path.write_text(json.dumps(x,indent=2,allow_nan=False),encoding='utf-8')
def norm(x,axis=0):return x/(np.linalg.norm(x,axis=axis,keepdims=True)+1e-9)
def fl(n):return NAMES[n%12]+str(n//12)
def frames(y,n,hop):return np.lib.stride_tricks.sliding_window_view(np.pad(y,(n//2,n//2)),n)[::hop][:int(np.ceil(len(y)/hop))]
def rhythm_features(y):
 x=frames(y,1024,H); f=fft.rfftfreq(1024,1/SR); edges=[30,150,500,2500,6000,10500]; bands=[]; flux=[]; rms=[];prev=None
 for i in range(0,len(x),512):
  z=x[i:i+512];s=abs(fft.rfft(z*np.hanning(1024).astype('f'),axis=1));log=np.log1p(s*3);d=np.maximum(0,np.diff(log,axis=0,prepend=log[:1] if prev is None else prev[None]));prev=log[-1:][0]
  bands.append(np.stack([(s[:,(f>=a)&(f<b)]**2).sum(1) for a,b in zip(edges,edges[1:])],axis=1));flux.append(np.stack([d[:,(f>=a)&(f<b)].mean(1) for a,b in zip(edges,edges[1:])],axis=1));rms.extend(np.sqrt(np.mean(z*z,axis=1)))
 b=np.concatenate(bands).T; raw=np.concatenate(flux).T; r=np.asarray(rms); q=np.minimum(raw/(np.percentile(raw,92,axis=1,keepdims=True)+1e-6),4);e=(q*np.array([1.4,1,.8,1,1])[:,None]).mean(0);e=ndimage.gaussian_filter1d(e,.7)
 return b,q,r,e

BPM=np.arange(55.,181.,.5)
def tempo_score(e):
 if len(e)<4/DT or np.std(e)<.012:return np.zeros(len(BPM))
 v=e-e.mean(); ac=signal.correlate(v,v,mode='full',method='fft')[len(v)-1:]; ac/=max(ac[0],1e-9); l=60/BPM/DT; j=np.arange(len(ac)); val=lambda k:np.interp(l*k,j,ac,right=0)
 # Prefer beat-range pulses, but retain alternative metrical interpretations.
 return .52*val(1)+.27*val(2)+.13*val(3)+.08*val(4)+.045*np.exp(-.5*(np.log(BPM/100)/.28)**2)

def rhythm(e,q,duration,prior=None,band=None):
 if len(e)<4/DT or np.std(e)<.012:return [],[],[],[]
 centers=np.arange(0,duration,2.); scores=[]
 for c in centers:
  l=max(0,round((c-5)/DT));z=min(len(e),round((c+5)/DT)); scores.append(.58*tempo_score(e[l:z])+.42*tempo_score(q[0,l:z])+.075*np.exp(-.5*(np.log(BPM/100)/.26)**2))
 scores=np.stack(scores);
 if not np.any(scores):return [],[],[],[]
 # Dynamic programming: modest continuity penalty; abrupt switches remain possible.
 dist=np.abs(np.log(BPM[:,None]/BPM[None,:])); cost=np.minimum(.36,dist*1.4); dp=scores[0].copy(); back=[]
 for row in scores[1:]:
  z=dp[:,None]-cost; back.append(z.argmax(0));dp=row+z.max(0)
 path=[int(dp.argmax())]
 for b in back[::-1]:path.append(int(b[path[-1]]))
 path=np.array(path[::-1]); chosen=BPM[path]; local=[]
 for i,c in enumerate(centers):
  pk=signal.find_peaks(scores[i])[0];pk=np.unique(np.r_[pk,scores[i].argmax()]);top=pk[np.argsort(scores[i,pk])[::-1][:4]]
  local.append(dict(time_s=round(float(c),3),bpm=float(chosen[i]),score=round(float(scores[i,path[i]]),4),alternatives=';'.join(f'{BPM[j]:.1f}:{scores[i,j]:.3f}' for j in top)))
 cuts=np.r_[0,np.flatnonzero(np.abs(np.diff(np.log(chosen)))>.055)+1,len(centers)]; segments=[];beats=[]
 # Manual priors are explicit overrides, never used in blind evaluation.
 specs=[(float(centers[a]-1) if a else 0.,float(centers[z]-1) if z<len(centers) else duration,float(np.median(chosen[a:z])),float(np.median(scores[a:z,path[a:z]]))) for a,z in zip(cuts[:-1],cuts[1:])]
 if prior and (prior[0][0]!=0 or any(not (0<=a<duration and 30<=b<=300) for a,b in prior) or any(x[0]>=z[0] for x,z in zip(prior,prior[1:]))):raise ValueError('Invalid tempo prior: must start at zero, increasing time, BPM 30–300')
 if prior:specs=[(float(a),float(prior[i+1][0]) if i+1<len(prior) else duration,float(b),None) for i,(a,b) in enumerate(prior)]
 for sid,(a,z,bpm,score) in enumerate(specs):
  if z-a<2:continue
  ts=np.arange(max(0,int(a/DT)),min(len(e),int(z/DT)))*DT; ids=(ts/DT).round().astype(int);v=.25*e[ids]+.75*q[0,ids];
  if not len(ts):continue
  # Frequency refinement by comb coherence at beat and half-beat; fit phase independently per section.
  best=None
  for b in ([bpm] if prior else np.arange(bpm-1,bpm+1.01,.05)):
   per=60/b;ang=2*np.pi*ts/per; c1=np.sum(v*np.exp(1j*ang));c2=np.sum(v*np.exp(2j*ang)); quality=(abs(c1)+.25*abs(c2))/(1.25*v.sum()+1e-8)
   if best is None or quality>best[0]:best=(quality,b,np.angle(c1)/(2*np.pi)*per%per)
  quality,b,phase=best;per=60/b; grid=np.arange(phase+np.ceil((a-phase)/per)*per,z,per);idx=np.clip(np.rint(grid/DT).astype(int),0,len(e)-1)
  # Phase offsets use nearby low-band attacks; a 4/4 assumption, not meter recognition.
  accent=np.array([q[0,max(0,j-3):j+4].max(initial=0)+.35*q[1,max(0,j-3):j+4].max(initial=0) for j in idx]); accent=np.array([np.log1p(band[0,max(0,j-3):j+9].max(initial=0)) for j in idx]) if band is not None else accent; opts=np.array([accent[k::4].mean() if len(accent[k::4]) else 0 for k in range(4)]); k=int(opts.argmax()); margin=float((np.sort(opts)[-1]-np.sort(opts)[-2])/(opts.max()+1e-9));
  segments.append(dict(segment=sid,start_s=round(a,3),end_s=round(z,3),bpm=round(float(b),3),periodicity=round(score,4) if score is not None else None,phase_coherence=round(float(quality),4),downbeat_margin=round(margin,4),source='manual tempo prior' if prior else 'estimated'))
  for i,t in enumerate(grid):beats.append(dict(segment=sid,time_s=round(float(t),5),beat_in_bar=(i-k)%4+1,downbeat=(i-k)%4==0,phase_margin=round(margin,4)))
 return local,segments,beats,chosen.tolist()

def pitches(y):
 # Peak frequency interpolation + harmonic suppression. Multiple simultaneous candidates.
 n=4096; nfft=16384; x=frames(y,n,PH); out=np.zeros((len(MIDI),len(x)),dtype='f'); win=np.hanning(n).astype('f'); minbin=int(35*nfft/SR);maxbin=int(3500*nfft/SR)
 for start in range(0,len(x),128):
  sp=abs(fft.rfft(x[start:start+128]*win,n=nfft,axis=1));
  for j,s in enumerate(sp):
   hi=s.max();
   if hi<.035:continue
   ix=signal.find_peaks(s[minbin:maxbin],height=max(.035,hi*.055),prominence=max(.02,hi*.035),distance=2)[0]+minbin
   if not len(ix):continue
   a,b,c=np.log(s[ix-1]+1e-8),np.log(s[ix]+1e-8),np.log(s[ix+1]+1e-8);off=np.clip(.5*(a-c)/(a-2*b+c+1e-12),-.5,.5); freq=(ix+off)*SR/nfft; ns=69+12*np.log2(freq/440); rounded=np.rint(ns).astype(int); amps=s[ix]
   # Suppress likely overtone when a lower peak is present; preserve ambiguous overlaps as candidates only.
   for k,(nn,ff,amp) in enumerate(zip(rounded,freq,amps)):
    if nn<MIDI[0] or nn>MIDI[-1] or abs(ns[k]-nn)>.40:continue
    ratios=ff/freq[:k]; harmonic=np.rint(ratios); match=(harmonic>=2)&(harmonic<=8)&(np.abs(12*np.log2(np.maximum(ratios,1e-6)/np.maximum(harmonic,1)))<.22)
    lower=amps[:k][match]; h=harmonic[match]; penalty=np.max(lower*np.minimum(.62,.95/h),initial=0); val=max(0.,float(amp-penalty));
    if val>=hi*.095:out[nn-MIDI[0],start+j]=max(out[nn-MIDI[0],start+j],val)
 return ndimage.median_filter(out,size=(1,3))

def events(p):
 if not p.size:return []
 mx=p.max(0); globalmax=p.max(); active=(p>np.maximum(mx*.14,globalmax*.012))&(p>.04);active=ndimage.binary_closing(active,structure=np.ones((1,2)));rows=[]
 for j,n in enumerate(MIDI):
  ed=np.flatnonzero(np.diff(np.r_[False,active[j],False]));
  for a,z in zip(ed[::2],ed[1::2]):
   if (z-a)*PD<.093:continue
   rows.append(dict(start_s=round(a*PD,5),end_s=round(z*PD,5),midi=int(n),fl_note=fl(int(n)),relative_salience=round(float(np.median(p[j,a:z]/(mx[a:z]+1e-8))),4)))
 return sorted(rows,key=lambda r:(r['start_s'],r['midi']))

def write_midi(rows,path):
 m=mido.MidiFile(ticks_per_beat=480);tr=m.add_track('Estimated polyphony - absolute seconds at 120 BPM');tr.append(mido.MetaMessage('set_tempo',tempo=500000));es=[]
 for r in rows:
  a=round(r['start_s']*960);z=max(a+1,round(r['end_s']*960));es.extend([(a,1,r['midi']),(z,0,r['midi'])])
 last=0
 for t,on,n in sorted(es):tr.append(mido.Message('note_on' if on else 'note_off',note=n,velocity=75 if on else 0,time=t-last));last=t
 m.save(path)

def chords(p,edges):
 # Weighted pitch-class coverage, template completeness and modest bass evidence.
 ch=np.stack([p[MIDI%12==i].sum(0) for i in range(12)]); names=[];templates=[]; roots=[]
 for root in range(12):
  for label,iv in [('maj',[0,4,7]),('min',[0,3,7]),('sus2',[0,2,7]),('sus4',[0,5,7]),('7',[0,4,7,10]),('m7',[0,3,7,10]),('maj7',[0,4,7,11])]:
   t=np.zeros(12);t[(root+np.array(iv))%12]=1;templates.append(t);names.append(NAMES[root]+':'+label);roots.append(root)
 T=np.array(templates); rows=[]
 for a,z in zip(edges[:-1],edges[1:]):
  l=max(0,round(a/PD));r=min(p.shape[1],max(l+1,round(z/PD)));c=ch[:,l:r].mean(1) if r>l else np.zeros(12); raw=c.sum();c=c/(raw+1e-8); bass=p[MIDI<54,l:r].sum(1);bc=np.bincount(MIDI[MIDI<54]%12,weights=bass,minlength=12);bc/=bc.sum()+1e-8
  coverage=T@c; completeness=(T@np.minimum(c/.10,1))/T.sum(1); score=.7*coverage+.3*completeness+.07*bc[roots]-.025*(T.sum(1)-3); ix=np.argsort(score)[::-1]; k=ix[0]; label=names[k] if raw>.035 and coverage[k]>.55 and completeness[k]>.59 else 'N';
  rows.append(dict(start_s=round(float(a),4),end_s=round(float(z),4),chord=label,score=round(float(score[k]),4),margin=round(float(score[k]-score[ix[1]]),4),alternative=names[ix[1]],pitch_classes=' '.join(NAMES[i] for i in np.argsort(c)[-3:][::-1]) if raw>.035 else ''))
 # Remove isolated one-beat label disagreements when identical surrounding labels and weak margin.
 for i in range(1,len(rows)-1):
  if rows[i-1]['chord']==rows[i+1]['chord']!=rows[i]['chord'] and rows[i]['margin']<.04:rows[i]['chord']=rows[i-1]['chord'];rows[i]['smoothed']=True
 for r in rows:r.setdefault('smoothed',False)
 return rows,ch

def structure(p,b,q,r,beats,duration,ch):
 # Use complete detected bars, or fixed 2s if no valid grid. Explicit proxy labels.
 down=[(x['time_s'],x['segment']) for x in beats if x['downbeat']]; spans=[(a,z,'estimated_bar') for (a,s),(z,t) in zip(down,down[1:]) if s==t and 1<z-a<5]
 if not spans:spans=[(a,min(a+2,duration),'fixed_2s') for a in np.arange(0,duration,2)]
 rows=[]; vec=[];patterns=[];motifs=[]
 for i,(a,z,kind) in enumerate(spans):
  l=max(0,round(a/DT));h=max(l+1,round(z/DT));u=max(0,round(a/PD));v=max(u+1,round(z/PD));bp=b[:,l:h]; pp=p[:,u:v];cc=ch[:,u:v].mean(1);band=bp.mean(1);sub=[];seq=[]
  for k in range(16):
   lo=round((a+(z-a)*k/16)/DT);hi=max(lo+1,round((a+(z-a)*(k+1)/16)/DT));sub.append(q[:,lo:hi].max(1,initial=0));pl=round((a+(z-a)*k/16)/PD);pr=max(pl+1,round((a+(z-a)*(k+1)/16)/PD));ps=p[MIDI>=54,pl:pr].mean(1) if pr>pl and pl<p.shape[1] else np.zeros(sum(MIDI>=54));seq.append(int(MIDI[MIDI>=54][ps.argmax()]) if ps.max(initial=0)>max(.04,p.max()*.015) else None)
  sub=np.asarray(sub); patterns.append(sub); seq0=next((x for x in seq if x is not None),None); motif=tuple(x-seq0 if x is not None else None for x in seq) if seq0 is not None else tuple(seq);motifs.append(motif)
  vec.append(np.r_[norm(cc),norm(np.log1p(band)),norm(sub.ravel())]);total=band.sum()+1e-9;rows.append(dict(index=i,start_s=round(float(a),4),end_s=round(float(z),4),window_type=kind,rms_dbfs=round(float(20*np.log10(np.sqrt(np.mean(r[l:h]**2))+1e-9)),2),low_band_fraction=round(float(band[:2].sum()/total),4),high_band_fraction=round(float(band[3:].sum()/total),4),low_pitch_activity=round(float(np.mean(pp[MIDI<54].max(0)>max(.04,p.max()*.015))),4),upper_pitch_activity=round(float(np.mean(pp[MIDI>=54].max(0)>max(.04,p.max()*.015))),4),transient_activity=round(float(np.mean(q[:,l:h])),4),dominant_upper_pitch_pattern=' '.join('-' if x is None else str(x) for x in seq)))
 X=norm(np.array(vec),axis=1);sim=X@X.T; pairs=[]; mp=[]; changes=[]
 for i,row in enumerate(rows):
  row['previous_similarity']=round(float(sim[i,i-1]),4) if i else None
  if i>=2:
   j=int(np.argmax(sim[i,:i-1]));pairs.append(dict(first_index=j,second_index=i,first_s=rows[j]['start_s'],second_s=row['start_s'],similarity=round(float(sim[i,j]),4)))
   if sum(x is not None for x in motifs[i])>=4 and len(set(x for x in motifs[i] if x is not None))>=2:
    for j in range(i-1):
     valid=[(a,b) for a,b in zip(motifs[j],motifs[i]) if a is not None or b is not None]; score=sum(a==b for a,b in valid)/max(1,len(valid))
     if score>=.75:mp.append(dict(first_index=j,second_index=i,first_s=rows[j]['start_s'],second_s=row['start_s'],interval_pattern_similarity=round(score,4)))
  if i>=2 and i+1<len(rows):
   # sustained cross-boundary contrast compared with within-neighborhood recurrence
   contrast=float((sim[i-2,i-1]+sim[i,i+1])/2-np.mean(sim[i-2:i,i:i+2]));
   if contrast>.14:changes.append(dict(time_s=row['start_s'],contrast=round(contrast,4),kind='arrangement contrast candidate'))
   left=norm(np.mean(patterns[i-2:i],axis=0).ravel());right=norm(np.mean(patterns[i:i+2],axis=0).ravel());rhcontrast=float(1-left@right)
   if rhcontrast>.23:changes.append(dict(time_s=row['start_s'],contrast=round(rhcontrast,4),kind='rhythmic pattern change candidate'))
 dr=[]
 for i,sub in enumerate(patterns):
  for step,x in enumerate(sub):dr.append(dict(index=i,subdivision=step+1,time_s=round(rows[i]['start_s']+(rows[i]['end_s']-rows[i]['start_s'])*step/16,4),low_flux=round(float(x[0]),4),mid_flux=round(float(x[1:3].mean()),4),high_flux=round(float(x[3:].mean()),4)))
 return rows,sim,sorted(pairs,key=lambda x:-x['similarity']),sorted(mp,key=lambda x:-x['interval_pattern_similarity']),changes,dr

def analyze_audio(y,out,source='synthetic',sha=None,prior=None):
 out.mkdir(parents=True,exist_ok=True); start=time.monotonic();duration=len(y)/SR;b,q,r,e=rhythm_features(y);local,segments,beats,_=rhythm(e,q,duration,prior,band=b);p=pitches(y);ev=events(p);
 for n in ev:n["end_s"]=min(n["end_s"],round(duration,5))
 edges=np.unique(np.r_[0,[x['time_s'] for x in beats],duration]) if beats else np.r_[np.arange(0,duration,1),duration]; cr,ch=chords(p,edges);rows,sim,rep,mot,changes,dr=structure(p,b,q,r,beats,duration,ch)
 for s in segments[1:]:changes.append(dict(time_s=s['start_s'],contrast=None,kind='tempo regime candidate'))
 tables={'tempo_windows':(local,'time_s bpm score alternatives'),'tempo_segments':(segments,'segment start_s end_s bpm periodicity phase_coherence downbeat_margin source'),'beats':(beats,'segment time_s beat_in_bar downbeat phase_margin'),'polyphonic_notes':(ev,'start_s end_s midi fl_note relative_salience'),'chords':(cr,'start_s end_s chord score margin alternative pitch_classes smoothed'),'activity':(rows,'index start_s end_s window_type rms_dbfs low_band_fraction high_band_fraction low_pitch_activity upper_pitch_activity transient_activity dominant_upper_pitch_pattern previous_similarity'),'repetition':(rep,'first_index second_index first_s second_s similarity'),'motifs':(mot,'first_index second_index first_s second_s interval_pattern_similarity'),'changes':(sorted(changes,key=lambda x:x['time_s']),'time_s contrast kind'),'drum_proxies':(dr,'index subdivision time_s low_flux mid_flux high_flux')}
 progression=[]
 for c in cr:
  if progression and progression[-1]['chord']==c['chord']:
   progression[-1]['end_s']=c['end_s'];progression[-1]['windows']+=1
  else:progression.append(dict(start_s=c['start_s'],end_s=c['end_s'],chord=c['chord'],windows=1))
 tables['chord_progression']=(progression,'start_s end_s chord windows')
 for name,(data,fields) in tables.items():csvout(out/(name+'.csv'),data,fields.split())
 write_midi(ev,out/'polyphonic_candidates.mid');np.savez_compressed(out/'features_v02.npz',pitch=p,chroma=ch,band=b,flux=q,similarity=sim,rms=r,beat_times=np.array([x['time_s'] for x in beats]),pitch_hop_s=PD,rhythm_hop_s=DT,midi=MIDI)
 summary=dict(version=VERSION,source=source,sha256=sha,duration_s=round(duration,3),runtime_s=round(time.monotonic()-start,2),tempo_segments=segments,note_count=len(ev),beat_count=len(beats),chord_count=len(cr),motif_matches=len(mot),window_count=len(rows),key_candidates=keys(ch.mean(1))[:5],top_repetition=rep[:8],top_motifs=mot[:8],changes=sorted(changes,key=lambda x:x['time_s']),limitations=['Mixed-audio peak-based pitch candidates; overlapping harmonics may be misassigned.','4/4 assumed; grid is estimated and phase margin is not a probability.','Chord templates and upper-register motif patterns are hypotheses.','Activity and drum proxies are not instrument identities or classified drum hits.','No neural inference or objective musical-quality score.'])
 plot_report(out,b,r,p,sim,beats,segments,duration);jsonout(out/'summary.json',summary);return summary

def plot_report(out,b,r,p,sim,beats,segments,duration):
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 fig,ax=plt.subplots(4,1,figsize=(12,10),layout='constrained')
 ts=np.arange(len(r))*DT;ax[0].plot(ts,20*np.log10(r+1e-8),lw=.6);ax[0].set(ylabel='RMS dBFS',title='Offline estimated musical structure')
 for s in segments:ax[0].axvline(s['start_s'],color='gray',ls='--');ax[0].text(s['start_s'],ax[0].get_ylim()[1],f"{s['bpm']:.1f} BPM",fontsize=8,va='top')
 ax[1].imshow(20*np.log10(p/(p.max()+1e-8)+1e-6),origin='lower',aspect='auto',extent=[0,duration,MIDI[0]-.5,MIDI[-1]+.5],vmin=-45,vmax=0);ax[1].set(ylabel='MIDI candidate pitch')
 ax[2].plot(ts,b[:2].sum(0)/(b.sum(0)+1e-8),lw=.6);ax[2].set(ylabel='Low-band fraction',xlabel='Time (seconds)')
 ax[3].imshow(sim,vmin=0,vmax=1,origin='lower',aspect='auto');ax[3].set(xlabel='Window index',ylabel='Window index',title='Arrangement recurrence (not a quality score)')
 fig.savefig(out/'analysis_v02.png',dpi=110);plt.close(fig)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('inputs',nargs='+',type=Path);ap.add_argument('--out',type=Path,default=Path('results_v02'));ap.add_argument('--tempo-priors',type=Path);a=ap.parse_args();pri=json.loads(a.tempo_priors.read_text()) if a.tempo_priors else {}; a.out.mkdir(parents=True,exist_ok=True);results=[];errors=[]
 for f in a.inputs:
  for path in (sorted(x for x in f.rglob('*') if x.suffix.lower() in {'.wav','.mp3','.flac','.m4a','.ogg'} and x.is_file() and not x.name.startswith('._') and '__MACOSX' not in x.parts) if f.is_dir() else [f]):
   try:
    h=hashlib.sha256(path.read_bytes()).hexdigest();prior=pri.get(h);o=a.out/(path.stem[:60]+'_'+h[:8]+('_prior' if prior else ''));print('Analyzing',path.name,flush=True);s=analyze_audio(decode(path),o,path.name,h,prior);results.append(s);print('Done',s['runtime_s'],[(r['start_s'],r['bpm']) for r in s['tempo_segments']],flush=True)
   except Exception as ex:errors.append({'source':str(path),'error':repr(ex)});print('ERROR',repr(ex),flush=True)
 jsonout(a.out/'batch.json',{'results':results,'errors':errors});return int(bool(errors))
if __name__=='__main__':raise SystemExit(main())
