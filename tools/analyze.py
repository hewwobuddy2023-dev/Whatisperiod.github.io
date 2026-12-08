"""Offline, reproducible stereo mix measurement and conservative pitch candidates.
Usage: python analyze.py input.wav --bpm 100 --out results. No neural weights or network.
FL Studio octave convention C5=60. This is not stem separation or polyphonic ground truth.
"""
import argparse,csv,hashlib,json,math
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal

def db(v): return float(20*np.log10(max(float(v),1e-12)))
def note(m): return ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'][m%12]+str(m//12)
def midi(f):return int(round(69+12*np.log2(f/440)))
def f0(m):return 440*2**((m-69)/12)
def peak_freq(x,sr,lo=30,hi=120):
    if len(x)<64 or np.std(x)<1e-6:return None
    nfft=2**math.ceil(math.log2(max(len(x)*4,16384)))
    s=np.abs(np.fft.rfft(x*signal.windows.hann(len(x),sym=False),nfft));freq=np.fft.rfftfreq(nfft,1/sr)
    k=np.flatnonzero((freq>=lo)&(freq<=hi));i=k[np.argmax(s[k])]
    if not 0<i<len(s)-1:return None
    a,b,c=np.log(s[i-1:i+2]+1e-12);d=np.clip(.5*(a-c)/(a-2*b+c+1e-18),-.5,.5)
    f=(i+d)*sr/nfft
    return f,float(s[i]/(np.sum(s[k]**2)**.5+1e-12))
def analyze(path,bpm,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);x,sr=sf.read(path,always_2d=True); y=x.mean(axis=1); peak=np.max(abs(x)); n=len(y)
    f,p=signal.welch(y,sr,nperseg=min(8192,n),noverlap=min(4096,n//2),scaling='spectrum'); ranges=[(0,30),(30,60),(60,120),(120,250),(250,500),(500,2000),(2000,5000),(5000,sr/2+1)]
    bands={f'{lo}-{hi:g}':float(p[(f>=lo)&(f<hi)].sum()/p.sum()*100) for lo,hi in ranges}
    rms=np.sqrt(np.mean(x*x));stereo_corr=float(np.corrcoef(x[:,0],x[:,-1])[0,1]) if x.shape[1]>1 else 1.
    info={'file':Path(path).name,'sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'duration_s':n/sr,'sr':sr,'channels':x.shape[1],'subtype':sf.info(path).subtype,'sample_peak_dbfs':db(peak),'rms_dbfs':db(rms),'crest_db':db(peak)-db(rms),'clipped_samples':int((abs(x)>=.999969).sum()),'correlation_lr':stereo_corr,'mono_welch_power_percent':bands,'bpm_user_supplied':bpm,'warnings':['Peak is sample peak not true peak.','Mono Welch spectral power is not loudness or an isolated stem.','Bass and upper spectral peaks are hypotheses, not a MIDI transcription.']}
    try:
        import pyloudnorm as pyln
        info['integrated_lufs']=float(pyln.Meter(sr).integrated_loudness(x))
    except Exception:pass
    step=60/bpm/2; window=int(sr*step*.88); rows=[]; bass=signal.sosfiltfilt(signal.butter(4,[25,115],fs=sr,btype='bandpass',output='sos'),y)
    # Mid/side and frequency candidates in eighth-note windows, not asserted onsets.
    for i in range(int(n/sr/step)):
        start=int(i*step*sr); seg=bass[start:start+window]; raw=y[start:start+window];r=db(np.std(seg));p0=peak_freq(seg,sr,30,100)
        if p0 and r>-45:
            hz,conf=p0;m=midi(hz); cents=1200*np.log2(hz/f0(m)); pitch=note(m) if abs(cents)<35 else ''
        else:hz=conf=m=cents='';pitch=''
        rows.append({'eighth':i,'bar':i//8+1,'beat':1+(i%8)/2,'time_s':round(i*step,4),'sub_rms_dbfs':round(r,2),'hz':round(hz,2) if hz!='' else '', 'midi_candidate':m,'FL_note_candidate':pitch,'cents':round(cents,1) if cents!='' else '', 'spectral_peak_ratio':round(conf,4) if conf!='' else ''})
    with (out/'bass_candidates.csv').open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    bar=240/bpm; bars=[]
    for j in range(int(np.ceil(n/sr/bar))):
        s=x[int(j*bar*sr):int((j+1)*bar*sr)]; z=bass[int(j*bar*sr):int((j+1)*bar*sr)]; b=[r['FL_note_candidate'] for r in rows if r['bar']==j+1 and r['FL_note_candidate']];
        bars.append({'bar':j+1,'start_s':round(j*bar,3),'rms_dbfs':round(db(np.sqrt(np.mean(s*s))),2),'peak_dbfs':round(db(np.max(abs(s))),2),'sub_rms_dbfs':round(db(np.sqrt(np.mean(z*z))),2),'bass_candidates':' '.join(dict.fromkeys(b))})
    with (out/'bars.csv').open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=bars[0].keys());w.writeheader();w.writerows(bars)
    # Aggregate candidate peaks in initial passage. Harmonics are not independent MIDI notes.
    first=y[:min(n,int(4.8*sr))];fs,ps=signal.welch(first,sr,nperseg=min(len(first),16384),scaling='spectrum');pk=signal.find_peaks(ps)[0];pk=pk[(fs[pk]>160)&(fs[pk]<3000)];pk=sorted(pk,key=lambda k:ps[k],reverse=True)[:18]
    info['initial_upper_peaks']=[{'hz':round(float(fs[k]),2),'FL_note_candidate':note(midi(fs[k]))} for k in pk]
    info['dominant_bass_notes']=dict(sorted(((k,sum(r['FL_note_candidate']==k for r in rows)) for k in set(r['FL_note_candidate'] for r in rows) if k),key=lambda x:-x[1]))
    (out/'summary.json').write_text(json.dumps(info,indent=2)); print(json.dumps(info,indent=2))
    try:
        import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
        fig,ax=plt.subplots(3,1,figsize=(11,8),constrained_layout=True); tt=np.arange(n)/sr;ax[0].plot(tt[::32],y[::32],lw=.35);ax[0].set(title='Mix waveform',ylabel='Amplitude');ax[1].semilogx(f[1:],10*np.log10(p[1:]+1e-15));ax[1].set(xlim=(20,20000),title='Mono Welch spectrum',ylabel='dB relative');ax[2].scatter([r['time_s'] for r in rows if r['FL_note_candidate']],[r['midi_candidate'] for r in rows if r['FL_note_candidate']],s=8);ax[2].set(title='Low-register pitch candidates (eighth-note windows)',xlabel='Seconds',ylabel='MIDI');fig.savefig(out/'analysis.png',dpi=130);plt.close(fig)
    except ImportError:pass
    return info
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('wav');p.add_argument('--bpm',type=float,required=True);p.add_argument('--out',default='results');a=p.parse_args();assert 20<=a.bpm<=300;analyze(a.wav,a.bpm,a.out)
