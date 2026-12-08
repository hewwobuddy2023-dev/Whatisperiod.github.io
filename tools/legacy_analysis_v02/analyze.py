"""Producer Analysis Lab: offline analysis; mixed-audio pitch candidates, NOT isolated notes."""
import argparse,csv,hashlib,json,subprocess,sys,traceback
from pathlib import Path
import numpy as np
from scipy import signal,ndimage
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import mido
SR=22050; HOP=512; MIDI=np.arange(24,97); NAMES='C C# D D# E F F# G G# A A# B'.split(); BANDS=[25,60,120,250,500,2000,5000,10000]; VERSION='0.1.0'
def name(n):return NAMES[n%12]+str(n//12) # FL Studio C5=MIDI60
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def writecsv(p,rows,fields):
 with p.open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def decode(p):
 y=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-vn','-ac','1','-ar',str(SR),'-f','f32le','-']),np.float32)
 if len(y)<SR or not np.isfinite(y).all():raise ValueError('Invalid audio or shorter than one second')
 return y

def features(y):
 n=int(np.ceil(len(y)/HOP));t=np.arange(n)*HOP/SR;b=np.zeros((7,n));f=np.zeros((3,n));p=np.zeros((len(MIDI),n));r=np.zeros(n)
 long=8192;short=2048;fft=16384; x=np.lib.stride_tricks.sliding_window_view(np.pad(y,(long//2,long//2+HOP)),long)[::HOP][:n];fs=np.fft.rfftfreq(short,1/SR); bins=440*2**((MIDI-69)/12)*fft/SR;prev=None
 def interp(s,idx):
  lo=np.floor(idx).astype(int);q=idx-lo;return s[:,lo]*(1-q)+s[:,lo+1]*q
 for i in range(0,n,128):
  z=x[i:i+128];j=i+len(z);v=z[:,(long-short)//2:(long+short)//2];r[i:j]=np.sqrt(np.mean(v*v,axis=1));s=abs(np.fft.rfft(v*np.hanning(short),axis=1));power=s*s
  for k,(a,c) in enumerate(zip(BANDS,BANDS[1:])):b[k,i:j]=power[:,(fs>=a)&(fs<c)].sum(axis=1)
  log=np.log1p(s*10);d=np.maximum(0,np.diff(log,axis=0,prepend=log[:1] if prev is None else prev[None,:]));prev=log[-1]
  for k,(a,c) in enumerate([(25,150),(150,2500),(2500,10000)]):f[k,i:j]=d[:,(fs>=a)&(fs<c)].mean(axis=1)
  s=abs(np.fft.rfft(z*np.hanning(long),n=fft,axis=1));fund=interp(s,bins);side=(interp(s,bins*2**(-.5/12))+interp(s,bins*2**(.5/12)))/2
  p[:,i:j]=(np.maximum(0,fund-.65*side)*(1+.22*np.log1p(interp(s,2*bins)/(fund+1e-7)))).T
 return t,b,f,p,r

def tempos(t,f):
 e=(f/(np.percentile(f,90,axis=1,keepdims=True)+1e-8)).mean(axis=0);dt=HOP/SR;out=[]
 for a in np.arange(0,max(t[-1]-6,0)+.001,4):
  v=e[(t>=a)&(t<a+12)];v=v-v.mean()
  if len(v)<6/dt or np.std(v)<1e-7:continue
  ac=signal.correlate(v,v,mode='full',method='fft')[len(v)-1:];ac/=max(ac[0],1e-9);ls=np.arange(round(60/180/dt),round(60/60/dt)+1);pk=signal.find_peaks(ac[ls])[0];c=ls[pk] if len(pk) else [ls[np.argmax(ac[ls])]]
  for rank,l in enumerate(sorted(c,key=lambda l:ac[l],reverse=True)[:3],1):
   den=ac[l-1]-2*ac[l]+ac[l+1];off=np.clip(.5*(ac[l-1]-ac[l+1])/den,-.5,.5) if abs(den)>1e-8 else 0;out.append(dict(start_s=float(a),end_s=round(min(a+12,t[-1]),3),rank=rank,bpm=round(60/((l+off)*dt),2),periodicity=round(float(ac[l]),4)))
 return out

def notes(t,p,r):
 out=[]
 for role,lo,hi in [('low',24,53),('upper',54,96)]:
  mask=(MIDI>=lo)&(MIDI<=hi);q=p[mask];ids=MIDI[mask];ix=ndimage.median_filter(q.argmax(axis=0),size=5);s=q[ix,np.arange(len(t))];state=np.where((s>max(np.percentile(s,85)*.12,1e-7))&(r>max(np.percentile(r,90)*.025,1e-6)),ids[ix],-1);edges=np.r_[0,np.flatnonzero(np.diff(state))+1,len(state)]
  for a,b in zip(edges[:-1],edges[1:]):
   if state[a]<0 or (b-a)*HOP/SR<.115:continue
   n=int(state[a]);out.append(dict(register=role,start_s=round(float(t[a]),4),end_s=round(float(t[b-1]+HOP/SR),4),midi=n,fl_note=name(n),relative_salience=round(float(np.median(s[a:b]/(q[:,a:b].sum(axis=0)+1e-8))),4)))
 return out

def keys(ch):
 out=[]
 for mode,profile in [('major',[6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]),('minor',[6.33,2.68,3.52,5.38,2.6,3.53,2.54,4.75,3.98,2.69,3.34,3.17])]:
  for i in range(12):
   a=ch-ch.mean();b=np.roll(profile,i)-np.mean(profile);out.append(dict(key=NAMES[i]+' '+mode,correlation=round(float(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9)),4)))
 return sorted(out,key=lambda x:x['correlation'],reverse=True)

def windows(t,b,f,p,r,grid):
 end=t[-1]+HOP/SR
 if grid:
  if grid[0][0]!=0 or any(x[1]<=0 or x[0]>=end for x in grid) or any(x[0]>=y[0] for x,y in zip(grid,grid[1:])):raise ValueError('Invalid grid')
  edges=[e for i,(a,bpm) in enumerate(grid) for e in np.arange(a,grid[i+1][0] if i+1<len(grid) else end,240/bpm)];edges=np.r_[edges,end]
 else:edges=np.r_[np.arange(0,end,2),end]
 ch=np.stack([p[MIDI%12==k].sum(axis=0) for k in range(12)]);rows=[];ft=[]
 for k,(a,z) in enumerate(zip(edges[:-1],edges[1:])):
  ix=(t>=a)&(t<z)
  if not ix.any():continue
  c=ch[:,ix].mean(axis=1);c/=c.sum()+1e-9;band=b[:,ix].sum(axis=1);band/=band.sum()+1e-9;rr=[]
  for j in range(16):
   q=(t>=a+(z-a)*j/16)&(t<a+(z-a)*(j+1)/16);rr.extend(f[:,q].mean(axis=1) if q.any() else [0]*3)
  rr=np.array(rr);ft.append(np.r_[c/(np.linalg.norm(c)+1e-9),band/(np.linalg.norm(band)+1e-9),rr/(np.linalg.norm(rr)+1e-9)])
  cs=sorted([(float(c[(n+np.array(iv))%12].sum()),NAMES[n]+mode) for n in range(12) for mode,iv in [('maj',[0,4,7]),('min',[0,3,7])]],reverse=True)
  rows.append(dict(window=k+1,start_s=round(float(a),4),end_s=round(float(z),4),rms_db=round(float(20*np.log10(np.sqrt(np.mean(r[ix]**2))+1e-9)),2),bass_pct=round(float(100*band[:2].sum()),2),upper_pct=round(float(100*band[5:].sum()),2),chord_candidate=cs[0][1],chord_coverage=round(cs[0][0],4),chord_margin=round(cs[0][0]-cs[1][0],4),pitch_classes=' '.join(NAMES[i] for i in np.argsort(c)[-3:][::-1])))
 ft=np.array(ft);ft/=np.linalg.norm(ft,axis=1,keepdims=True)+1e-9;sim=ft@ft.T
 for i,row in enumerate(rows):row['previous_similarity']=round(float(sim[i,i-1]),4) if i else '';row['lag4_similarity']=round(float(sim[i,i-4]),4) if i>=4 else ''
 return rows,sim,ch

def midi(events,path):
 m=mido.MidiFile(type=1,ticks_per_beat=480);tr=m.add_track('120 BPM absolute time base');tr.append(mido.MetaMessage('set_tempo',tempo=500000))
 for role in ['low','upper']:
  tr=m.add_track(role+' register candidate');last=0
  for e in [x for x in events if x['register']==role]:
   a=max(last,round(e['start_s']*960));b=max(a+1,round(e['end_s']*960));tr.append(mido.Message('note_on',note=e['midi'],velocity=75,time=a-last));tr.append(mido.Message('note_off',note=e['midi'],velocity=0,time=b-a));last=b
 m.save(path)

def analyze(p,out,grid=None):
 out.mkdir(parents=True,exist_ok=True);y=decode(p);t,b,f,s,r=features(y);tp=tempos(t,f);ev=notes(t,s,r);rows,sim,ch=windows(t,b,f,s,r,grid);tr=[]
 for k,v in enumerate(f):
  th=max(np.percentile(v,85),1e-8);pk,_=signal.find_peaks(v,height=th,distance=3,prominence=th*.15)
  tr.extend(dict(time_s=round(float(t[i]),4),band=['low','mid','high'][k],strength=round(float(v[i]),5)) for i in pk)
 writecsv(out/'transients.csv',sorted(tr,key=lambda x:x['time_s']),['time_s','band','strength']);writecsv(out/'candidate_notes.csv',ev,['register','start_s','end_s','midi','fl_note','relative_salience']);writecsv(out/'tempo_candidates.csv',tp,['start_s','end_s','rank','bpm','periodicity']);writecsv(out/'windows.csv',rows,list(rows[0]));midi(ev,out/'candidate_registers.mid');np.savez_compressed(out/'features.npz',time=t,pitch=s.astype('f'),chroma=ch.astype('f'),bands=b.astype('f'),flux=f.astype('f'),similarity=sim.astype('f'))
 total=b.sum(axis=1);total/=total.sum()+1e-9;adj=[x['previous_similarity'] for x in rows[1:]];lag=[x['lag4_similarity'] for x in rows[4:]]
 res=dict(version=VERSION,source=p.name,sha256=sha(p),duration_s=round(len(y)/SR,3),grid=grid,window_type='supplied grid, phase unverified' if grid else 'fixed 2-second windows, NOT bars',key_candidates=keys(ch.mean(axis=1))[:5],candidate_note_count=len(ev),transient_count=len(tr),median_adjacent_similarity=round(float(np.median(adj)),4) if adj else None,median_lag4_similarity=round(float(np.median(lag)),4) if lag else None,bass_pct=round(float(total[:2].sum()*100),2),upper_pct=round(float(total[5:].sum()*100),2),strongest_change_windows=sorted(rows[1:],key=lambda x:x['previous_similarity'])[:6],limitations=['Mixed-register candidates may be harmonics or drum resonances; no isolated instruments.','Chord template coverage is not a verified chord transcription.','Tempo can be half/double time; grid phase requires manual confirmation.','Band transients are not classified drums.','Similarity is not a quality score.'])
 fig,ax=plt.subplots(4,1,figsize=(12,10),layout='constrained');ax[0].plot(t,20*np.log10(r+1e-8),lw=.6);ax[0].set(title=p.name,ylabel='RMS dBFS');ax[1].imshow(20*np.log10(s/(s.max()+1e-8)+1e-6),origin='lower',aspect='auto',extent=[0,t[-1],23.5,96.5],vmin=-55,vmax=0);ax[1].set(ylabel='MIDI pitch salience');ax[2].plot(t,100*b[:2].sum(axis=0)/(b.sum(axis=0)+1e-8),lw=.6);ax[2].set(ylabel='Bass energy %',xlabel='Seconds');ax[3].imshow(sim,vmin=0,vmax=1,origin='lower',aspect='auto');ax[3].set(title='Window similarity',xlabel='Window index',ylabel='Window index');fig.savefig(out/'analysis.png',dpi=110);plt.close(fig);(out/'summary.json').write_text(json.dumps(res,indent=2),encoding='utf-8');return res

def main():
 ap=argparse.ArgumentParser();ap.add_argument('inputs',nargs='+');ap.add_argument('--out',default='results');ap.add_argument('--grids');ap.add_argument('--force',action='store_true');a=ap.parse_args();root=Path(a.out);root.mkdir(parents=True,exist_ok=True);grids=json.loads(Path(a.grids).read_text()) if a.grids else {};inputs=[]
 for n in a.inputs:
  p=Path(n);inputs.extend(sorted(x for x in p.rglob('*') if x.is_file() and x.suffix.lower() in ('.wav','.mp3','.flac','.m4a','.ogg') and '__MACOSX' not in x.parts and not x.name.startswith('._')) if p.is_dir() else [p])
 summaries=[];errors=[]
 for p in inputs:
  try:
   o=root/(p.stem[:65]+'_'+sha(p)[:8]);g=grids.get(p.name);old=o/'summary.json'
   if old.exists() and not a.force:
    prev=json.loads(old.read_text());required=['analysis.png','candidate_notes.csv','candidate_registers.mid','features.npz','windows.csv','tempo_candidates.csv','transients.csv']
    if prev['version']==VERSION and prev['grid']==g and all((o/x).is_file() for x in required):summaries.append(prev);print('CACHED',p.name,flush=True);continue
   summaries.append(analyze(p,o,g));print('OK',p.name,flush=True)
  except Exception as e:errors.append({'source':str(p),'error':str(e)});traceback.print_exc()
 (root/'batch.json').write_text(json.dumps(dict(tracks=summaries,errors=errors),indent=2),encoding='utf-8');fields=['source','duration_s','window_type','candidate_note_count','median_adjacent_similarity','median_lag4_similarity','bass_pct','upper_pct'];writecsv(root/'comparison.csv',[{k:s[k] for k in fields} for s in summaries],fields);return bool(errors)
if __name__=='__main__':sys.exit(main())
