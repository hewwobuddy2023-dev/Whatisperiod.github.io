"""Deterministic ORIGINAL synth/FX expansion. No drums, no third-party recordings.
Run: python build_expansion.py --out Perreo_Expansion_02
Each row defines one instrument topology/role, not a Core/Hard/Motion variant.
WAV 44.1k/24 bit; root metadata MIDI 36/60; FL octave C5=60.
"""
import argparse,csv,hashlib,json,math,struct
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy import signal
FS=44100
# category, name, algorithm, duration, attack, decay, sustain, release, cutoff, p1, p2, role
SPECS=[
('Bass','Rubber diode','phase_dist',1.65,.008,.19,.78,.16,1500,1.6,2,'springy mono bass with upper harmonics'),
('Bass','Hollow resonator','comb',1.5,.007,.28,.67,.16,2100,.78,.18,'hollow resonant pulse, small speaker translation'),
('Bass','Voltage growl','fm',1.6,.012,.3,.66,.2,2300,2.6,1.5,'FM edge, gritty upper bass'),
('Bass','Deep sine floor','sub',1.8,.015,.1,.95,.25,380,.14,1,'clean fundamental with controlled second harmonic'),
('Bass','Sync bite','sync',1.35,.006,.12,.7,.12,3100,2.4,1.4,'short oscillator-sync lead-bass hybrid'),
('Bass','Acid tube','acid',1.5,.008,.27,.72,.14,2400,4.8,1.2,'moving resonant sweep'),
('Bass','Broken reed','reed',1.4,.008,.22,.75,.12,1800,1.4,1,'odd harmonics, nasal low midrange'),
('Bass','Friction bass','friction',1.6,.02,.3,.82,.18,2700,.35,1.7,'granular motor-like pressure'),
('Bass','Octave anchor','octave',1.35,.005,.16,.32,.13,2300,.95,2,'decaying octave-forward bass accent, mono compatible'),
('Bass','Throbbing wavetable','morph',1.85,.025,.3,.75,.25,1900,1.8,2.7,'slow morph without stereo sub'),
('Leads','Wire antenna','ring',1.1,.018,.28,.63,.18,4200,.65,1.5,'metallic ring-modulated hook'),
('Leads','Blue phosphor','fm',1.45,.025,.24,.76,.25,5500,2.1,3.01,'glassy FM sustained lead'),
('Leads','Pressure valve','sync',1.2,.012,.25,.65,.17,3600,3.1,1.4,'industrial sync contour'),
('Leads','Narrow beam','pwm',1.4,.018,.23,.75,.2,3100,.15,4.6,'moving narrow pulse'),
('Leads','Bent porcelain','modal',1.6,.015,.4,.5,.22,6200,2.3,1.5,'inharmonic ceramic lead'),
('Leads','Feral reed','reed',1.6,.035,.27,.77,.22,2900,2.8,2,'buzzy woodwind-like lead'),
('Leads','Laser portamento','glide',1.25,.008,.16,.78,.16,4600,5,.09,'downward pitch bend into note'),
('Leads','Vector radio','phase_dist',1.3,.025,.21,.78,.2,3600,2.5,1.5,'phase distortion, compressed mids'),
('Leads','Ghost flute','breath',1.8,.09,.3,.72,.3,5200,.12,1,'air and stable sine-based tone'),
('Leads','Harmonic staircase','additive',1.5,.015,.35,.68,.22,5900,.65,3,'stepped harmonic emphasis'),
('Leads','Shifting mouth','formant',1.7,.045,.25,.7,.3,4800,0,2,'animated synthetic vowel lead'),
('Leads','Slow voltage','morph',1.7,.06,.3,.78,.25,4200,2.3,1.4,'wavetable-style cyclic tone'),
('Stabs','Warehouse blade','sync',.68,.003,.10,.12,.22,5300,4.0,1.8,'rave stab, short note single pitch'),
('Stabs','Ceramic crash','modal',.85,.002,.18,.02,.3,7200,3.4,1.3,'metal resonance accent'),
('Stabs','Pulse shutter','pwm',.62,.004,.1,.18,.16,3900,.07,8,'sharp narrow duty pulse'),
('Stabs','Distorted organ','organ',.72,.006,.14,.23,.18,3800,1.8,1,'organ drawbar stab'),
('Stabs','Tension string','string',.85,.008,.16,.2,.25,4700,.98,.58,'struck string and noisy transient'),
('Stabs','Folded alloy','fold',.65,.003,.16,.14,.2,5000,3.5,2,'wavefolder midrange aggression'),
('Stabs','Rubber shock','phase_dist',.7,.004,.11,.17,.15,3100,2.2,2,'rounded distorted stab'),
('Stabs','Vowel punch','formant',.73,.005,.15,.16,.18,4500,1,2,'vocal-like stab, not human'),
('Stabs','Brittle FM hit','fm',.74,.004,.12,.12,.23,6600,4.3,2.76,'inharmonic FM attack'),
('Stabs','Tuned plate','ring',.9,.003,.19,.07,.3,5600,.8,2.2,'bright resonant metallic accent'),
('Plucks','Glass thread','fm',1.15,.004,.19,.025,.26,6500,2.4,2.01,'decaying glass pluck'),
('Plucks','Muted nylon','string',1.2,.003,.19,.035,.28,2800,.94,.7,'Karplus-Strong string'),
('Plucks','Marimba shadow','modal',1.15,.004,.26,.015,.27,3500,.8,.7,'wood-like tuned resonators'),
('Plucks','Resonant droplet','comb',1.15,.005,.17,.04,.23,4400,.84,.25,'damped resonator'),
('Plucks','Quartz click','additive',.95,.002,.12,.01,.25,7100,.2,5,'short bright harmonic pluck'),
('Plucks','Clockwork spring','ring',1.2,.003,.18,.04,.24,5000,.5,1.25,'mechanical tuned sidebands'),
('Plucks','Hollow plastic','pwm',.98,.006,.16,.055,.22,2400,.14,2.2,'dark hollow pluck'),
('Plucks','FM water bead','phase_dist',1.3,.003,.21,.04,.32,4800,1.1,3,'rounded phase-distorted pluck'),
('Plucks','Resonant zip','acid',.92,.004,.17,.02,.21,4200,5.8,.65,'descending resonant filter'),
('Plucks','Bowed pin','friction',1.25,.023,.18,.06,.35,3900,.14,2.4,'grain/tonal pluck hybrid'),
('Keys','Velvet tine','ep',2.1,.005,.5,.35,.35,4700,1.2,1,'tine electric piano model'),
('Keys','Vacuum organ','organ',1.9,.03,.4,.8,.35,3300,.65,2,'sustained organ, different drawbars'),
('Keys','Bent bell','modal',2.5,.004,.6,.015,.55,7200,1.7,2.2,'inharmonic bell modes'),
('Keys','Tape toy','tape',2.0,.012,.32,.5,.4,2800,.34,2,'drifting vintage keyboard'),
('Keys','Crystal resonator','comb',2.0,.004,.42,.12,.44,6200,.965,.12,'excited resonator with decay'),
('Keys','Hollow celeste','fm',1.9,.006,.47,.1,.4,5600,.9,3.03,'gentler inharmonic digital key'),
('Keys','Chorus harmonium','reed',2.15,.06,.4,.82,.4,2600,.9,1,'sustained reedy keyboard'),
('Keys','Prepared wire','string',2.15,.003,.37,.12,.4,4100,.975,.22,'metallic struck string'),
('Pads','Submerged halo','ensemble',4.2,.68,.9,.8,.85,2200,.24,8,'detuned moving ensemble'),
('Pads','Frozen glass','modal',4.0,.72,.7,.65,1.0,4900,2.4,1.6,'slow inharmonic modal cloud'),
('Pads','Breath chamber','breath',4.1,.6,1.0,.75,.85,4400,.38,2,'soft air and harmonics'),
('Pads','Transmission fog','grain',4.0,.54,.75,.8,.85,3800,.22,2,'overlapping randomized harmonic grains'),
('Pads','Corroded choir','formant',4.2,.55,.8,.75,.85,3500,2,3,'synthetic vowel atmosphere'),
('Pads','Night organ','organ',4.0,.8,.8,.83,.8,2300,.75,3,'drawbar swell'),
('Pads','Cold lens','fm',4.2,.68,.8,.75,.9,4000,1.5,2.01,'soft moving FM sidebands'),
('Pads','Slow orbit','morph',4.4,.75,1,.8,.95,3800,.35,1.7,'evolving waveform crossfade'),
('Pads','Magnetic field','ring',3.9,.7,.7,.68,.9,3300,.25,1.01,'slow beating ring sidebands'),
('Pads','Ghost string cloud','ensemble',4.2,.85,1,.76,1.0,5100,.65,19,'wide animated upper texture'),
('Vocal_Chops','Ah shard','vocal',.68,.012,.13,.42,.19,5700,0,1,'synthetic ah one-shot'),
('Vocal_Chops','Ee breath','vocal',.75,.025,.18,.5,.24,5500,1,1,'synthetic ee and air'),
('Vocal_Chops','Oh cut','vocal',.62,.012,.14,.48,.2,4500,2,1,'rounded oh vowel'),
('Vocal_Chops','Uh shadow','vocal',.92,.04,.25,.44,.26,3700,3,1,'dark synthetic uh'),
('Vocal_Chops','Ah to ee','vocal',1.1,.025,.25,.6,.24,5400,0,2,'vowel morph'),
('Vocal_Chops','Robot syllables','vocal_gate',1.2,.015,.1,.8,.18,5300,1,8,'rhythmic robotic formant gates'),
('Vocal_Chops','Reverse mouth','vocal_reverse',1.15,.02,.3,.58,.2,4900,2,2,'reversed vowel pickup'),
('Vocal_Chops','Ghost whisper','whisper',1.05,.06,.3,.58,.28,7000,1,2,'unpitched shaped breath'),
('Vocal_Chops','Stutter vowel','vocal_gate',.95,.008,.15,.82,.1,4400,0,13,'short repeated syllables'),
('Vocal_Chops','Chopped transmission','vocal_gate',1.35,.015,.25,.65,.16,3400,3,5,'low-pass robotic chopped texture'),
('Vocal_Chops','Vocoder chord ghost','vocal_chord',1.8,.1,.35,.7,.4,4500,2,1,'synthetic harmonized vowel; fixed minor color'),
('Vocal_Chops','Grain voice dust','vocal_grain',1.8,.1,.35,.6,.35,4900,0,2,'fragmented synthetic voice'),
('FX','Tape slowdown','fx_tape',2.4,.01,.1,.8,.2,5800,1,1,'100 BPM four beat transition'),
('FX','Reverse pressure','fx_reverse',2.4,.02,.3,.8,.06,7400,1,1,'swelling filtered noise'),
('FX','Tunnel descent','fx_chirp',1.2,.02,.4,.4,.2,5200,1,1,'descending resonant electronic sweep'),
('FX','Electrical arc','fx_arc',.85,.004,.15,.15,.25,8500,1,1,'irregular resonant electrical crackle'),
('FX','Metal stretch','fx_metal',2.4,.08,.3,.7,.3,6500,1,1,'inharmonic stretched modal swell'),
('FX','Signal failure','fx_gate',1.2,.015,.2,.8,.15,6500,1,1,'accelerating interrupted signal'),
('FX','Airlock','fx_airlock',1.5,.04,.4,.4,.35,5500,1,1,'mechanical hiss and falling pressure'),
('FX','Granular fall','fx_grain',2.4,.12,.4,.65,.4,7000,1,1,'scattered grains descend'),
('FX','Reversed shimmer','fx_shimmer',2.4,.02,.2,.8,.03,7200,1,1,'tuned partials swell, no sample'),
('FX','Digital dropout','fx_drop',.7,.003,.11,.35,.18,4500,1,1,'short digital malfunction'),
('FX','Low gravity','fx_sub',2.4,.03,.3,.75,.28,1200,1,1,'sub sweep for transition; use quietly'),
('FX','Breathing machine','fx_breath',3.0,.15,.4,.8,.4,4100,1,1,'rhythmic mechanical ambience')]

def lp(x,c):return signal.sosfilt(signal.butter(2,min(c,19000),fs=FS,output='sos'),x,axis=0)
def bp(x,lo,hi):return signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=FS,output='sos'),x,axis=0)
def hp(x,c):return signal.sosfilt(signal.butter(2,c,btype='highpass',fs=FS,output='sos'),x,axis=0)
def saw(p,f):
    k=np.arange(1,min(40,int(12500/max(f,1)))+1);return sum(np.sin(i*p)/i for i in k)*.65
def pulse(p,f,d):
    return sum(np.sin(i*p)*np.sin(np.pi*i*d)/i for i in range(1,min(36,int(12000/max(f,1)))+1))*1.1

def envelope(t,a,d,s,r):
    end=t[-1]; h=max(a,end-r);return np.minimum(t/max(a,1e-6),1)*(s+(1-s)*np.exp(-np.maximum(t-a,0)/d))*np.clip((end-t)/max(r,1e-6),0,1)**1.35

def synth(spec,i):
    cat,name,kind,dur,a,d,s,r,cut,u,v,role=spec; root=36 if cat=='Bass' else 60; f=440*2**((root-69)/12);t=np.arange(round(dur*FS))/FS; p=2*np.pi*f*t; rng=np.random.default_rng(4000+i); n=rng.normal(0,1,len(t)); z=t/dur
    def modal(p):return sum(g*np.sin(p*q)*np.exp(-t*(k/max(d,.1))) for q,g,k in [(1,1,.6),(2.01,.18,1.2),(u+1.76,.28,1.7),(v+4.23,.14,3.0),(7.4,.09,4)])
    def vowel(i0=0, pp=p):
        form=[(730,1090,2440),(270,2290,3010),(440,900,2600),(520,1190,2390)]; a0=np.array(form[int(i0)%4]);a1=np.array(form[(int(i0)+1)%4]); mix=(np.sin(np.pi*np.clip(z,0,1)/2)**2) if v>=2 else np.zeros_like(z); fs=a0[:,None]*(1-mix)+a1[:,None]*mix
        y=np.zeros_like(t)
        # Harmonic source with time-varying three formants, original synthetic vowels.
        for h in range(1,min(52,int(14000/f))+1):
            hz=h*f; w=(.07+sum(g*np.exp(-.5*((hz-fs[k])/(150+75*k))**2) for k,g in enumerate([1,.8,.35])))/np.sqrt(h)
            y+=w*np.sin(h*pp+.025*h*np.sin(2*np.pi*4.7*t))
        return y+.035*bp(n,1200,6500)
    def grains(source,down=False):
        y=np.zeros_like(t);L=int(.10*FS)
        for st in range(0,len(t),int(.034*FS)):
            size=min(L,len(t)-st);idx=rng.integers(0,max(1,len(source)-size));g=source[idx:idx+size].copy();w=np.hanning(size+2)[1:-1];y[st:st+size]+=g*w*(.4+.6*rng.random())
        return y
    if kind=='sub': y=np.sin(p)+u*np.sin(2*p)
    elif kind=='octave': y=.52*np.sin(p)+u*np.sin(2*p)+.32*np.sin(3*p)*np.exp(-t/.22)
    elif kind=='phase_dist': y=np.sin(p+u*np.sin(p)*(.25+.75*np.exp(-t/d)))+.17*np.sin(v*p)
    elif kind=='fm': y=np.sin(p+(u*(.25+.75*np.exp(-t/d))+.2*np.sin(2*np.pi*.7*t))*np.sin(v*p))+.15*np.sin(p)
    elif kind=='sync':
        cyc=(p/(2*np.pi))%1; ratio=1+u*np.exp(-t/max(d,.05))+.25*np.sin(2*np.pi*v*t);y=np.sin(2*np.pi*cyc*ratio)+.34*np.sin(p); y=lp(y,11000)
    elif kind=='acid':
        raw=saw(p,f); y=np.zeros_like(t); # dynamic parallel resonant bank with moving cutoff
        for k,fc in enumerate([350,600,1000,1600,2600,4200]):
            q=u; b,a0=signal.iirpeak(fc,q,fs=FS); center=np.log2(fc); sweep=np.log2(350+min(cut,5000)*np.exp(-t/max(.055,d*v))); w=np.exp(-.5*((sweep-center)/.48)**2);y+=signal.lfilter(b,a0,raw)*w*2
        y+=.45*lp(raw,600)
    elif kind=='comb':
        L=round(FS/f); b=np.r_[1.,np.zeros(L-1),-v];den=np.r_[1.,np.zeros(L-1),-u];exc=np.sin(p)*np.exp(-t/.035)+.1*n*np.exp(-t/.025);y=signal.lfilter(b,den,exc)
    elif kind=='reed': y=np.tanh(u*(np.sin(p)+.3*np.sin(3*p)+.12*np.sin(5*p)))+.09*bp(n,800,3200)
    elif kind=='friction': y=np.sin(p)+.32*np.sin(3*p)+u*bp(n,650,3500)*(.5+.5*np.sin(2*np.pi*v*t))
    elif kind=='morph':
        w=.5+.5*np.sin(2*np.pi*u*t); y=w*saw(p,f)+(1-w)*pulse(p,f,.26)+.12*np.sin(v*p)
    elif kind=='ring': y=(1-u)*np.sin(p)+u*(np.sin(p)*np.cos(v*p)+.4*np.sin(p))
    elif kind=='pwm':
        duty=np.clip(u+.08*np.sin(2*np.pi*v*t),.04,.48); y=pulse(p,f,duty)
    elif kind=='modal': y=modal(p)
    elif kind=='glide':
        ph=2*np.pi*np.cumsum(f*2**((u*np.exp(-t/v))/12))/FS;y=.7*saw(ph,f*2**(u/12))+.3*np.sin(ph)
    elif kind=='breath': y=np.sin(p+.023*np.sin(2*np.pi*4.1*t))+.24*np.sin(2*p)+u*bp(n,1400,5800)
    elif kind=='additive':y=sum((1/h**max(.4,u))*(.25+.75*np.exp(-t*h*d))*np.sin(h*p+.12*h*np.sin(2*np.pi*.45*t)) for h in range(1,min(18,int(13000/f))))
    elif kind=='formant': y=vowel(u)
    elif kind=='organ':y=sum(g*np.sin(h*p) for h,g in [(1,1),(2,.35),(3,.42 if v>1 else .2),(4,.22),(6,.11),(8,.08)])* (.9+.1*np.sin(2*np.pi*v*t));y=np.tanh(u*y)
    elif kind=='string':
        L=round(FS/f); buf=rng.normal(size=L);buf=lp(buf,cut);exc=np.r_[buf,np.zeros(max(0,len(t)-L))][:len(t)];den=np.r_[1.,np.zeros(L-1),-u*.5,-u*.5];y=signal.lfilter([1.],den,exc); y=(1-v)*y+v*lp(y,2000)
    elif kind=='fold': y=2/np.pi*np.arcsin(np.sin(u*np.sin(p)+.25*np.sin(v*p)))
    elif kind=='ep': y=np.sin(p+u*np.exp(-t/.24)*np.sin(2*p))+.22*np.sin(7*p)*np.exp(-t/.08)
    elif kind=='tape':
        ph=2*np.pi*np.cumsum(f*2**((u*np.sin(2*np.pi*1.3*t)+.12*np.sin(2*np.pi*6.1*t))/12))/FS;y=np.sin(ph)+.25*np.sin(2*ph)+.1*lp(n,3000)
    elif kind=='ensemble':y=sum(saw(p*2**(c/1200),f*2**(c/1200)) for c in [-v,-v*.4,0,v*.6,v])/5+u*np.sin(p)
    elif kind=='grain':y=grains(np.sin(p)+.35*np.sin(2.01*p)+.2*np.sin(4.02*p))
    elif kind in ('vocal','vocal_gate','vocal_reverse','vocal_chord','vocal_grain','whisper'):
        y=vowel(u)
        if kind=='vocal_gate':y*=np.maximum(0,np.sin(2*np.pi*v*t))**.6
        elif kind=='vocal_reverse':y=(y*envelope(t,.025,.18,.4,.25))[::-1]
        elif kind=='vocal_chord':y=(vowel(u)+.55*vowel(u,p*2**(3/12))+.48*vowel(u,p*2**(7/12)))/2
        elif kind=='vocal_grain':y=grains(y)
        elif kind=='whisper':y=.55*bp(n,800,1800)+.3*bp(n,2200,6500)
    elif kind=='fx_tape':y=np.sin(2*np.pi*np.cumsum(480*(1-z)**2+55)/FS)+.32*np.sin(2*np.pi*np.cumsum(1150*(1-z)**3+65)/FS);y*=1-z
    elif kind=='fx_reverse':y=(.7*bp(n,900,6500)+.3*bp(n,250,1300))*z**2
    elif kind=='fx_chirp':y=signal.chirp(t,2000,dur,100,'logarithmic')+.28*signal.chirp(t,3000,dur,400,'logarithmic')
    elif kind=='fx_arc':y=bp(n,1700,8200)*(np.abs(np.sin(2*np.pi*37*t))**12)*(1-z)+.25*signal.chirp(t,3800,dur,450,'logarithmic')
    elif kind=='fx_metal':y=sum(np.sin(2*np.pi*h*t+.2*np.sin(2*np.pi*.8*t)) for h in [190,301,509,804,1311,2213])*.18*np.sin(np.pi*z)
    elif kind=='fx_gate':y=(np.sin(2*np.pi*670*t)+.3*np.sin(2*np.pi*1003*t))*np.maximum(0,np.sin(2*np.pi*(3*t+7*t*t)))**2
    elif kind=='fx_airlock':y=bp(n,800,4700)*np.exp(-t*2)+.4*signal.chirp(t,380,dur,120,'logarithmic')*(1-z)
    elif kind=='fx_grain':y=grains(signal.chirp(t,2800,dur,180,'logarithmic')+.15*n)
    elif kind=='fx_shimmer':y=sum(np.sin(p*h)*np.exp(-t*h/5) for h in [2,3,4.02,6.01])[::-1]*z
    elif kind=='fx_drop':y=signal.chirp(t,960,dur,92,'logarithmic')*np.maximum(0,np.sin(2*np.pi*27*t))+.15*bp(n,500,3500)
    elif kind=='fx_sub':y=signal.chirp(t,110,dur,34,'logarithmic')*(1-z)
    elif kind=='fx_breath':y=bp(n,240,3900)*(.5+.5*np.sin(2*np.pi*1.6*t))+.2*np.sin(2*np.pi*97*t)
    else:raise ValueError(kind)
    if cat!='FX' and kind!='vocal_reverse':y*=envelope(t,a,d,s,r)
    else:y*=np.minimum(t/max(a,.002),1)*np.clip((t[-1]-t)/max(r,.002),0,1)
    y=lp(y,cut); y=hp(y,18 if cat=='Bass' or kind=='fx_sub' else 90 if cat!='FX' else 35)
    if cat=='Bass': y=np.tanh(y/max(np.max(abs(y)),1e-9)*1.25)
    elif cat in ('Stabs','Leads') and kind in ('sync','fold','acid','phase_dist'): y=np.tanh(y/max(np.max(abs(y)),1e-9)*1.5)
    # Wide pads and selected FX only; keep low-end center. Delayed side is high-passed.
    if cat=='Pads' or kind in ('fx_metal','fx_grain','fx_shimmer','vocal_grain'):
        delay=int((.011+.001*(i%7))*FS); side=np.r_[np.zeros(delay),hp(y,230)[:-delay]]*.26;y=np.column_stack([y+side,y-side])
    else:y=y[:,None]
    fade=min(round(.008*FS),len(y)//4); y[:fade]*=np.linspace(0,1,fade)[:,None]; y[-fade:]*=np.linspace(1,0,fade)[:,None];y-=np.mean(y,axis=0)*np.sin(np.pi*z)[:,None]**2;y[-1]=0;y[0]=0
    y*=.76/max(np.max(abs(y)),1e-9)
    return y,root if cat!='FX' and kind!='whisper' else None

def save(path,y,root):
    sf.write(path,y,FS,subtype='PCM_24')
    if root is not None:
        with path.open('r+b') as f:f.seek(0,2);f.write(b'smpl'+struct.pack('<I9I',36,0,0,round(1e9/FS),root,0,0,0,0,0));size=f.tell();f.seek(4);f.write(struct.pack('<I',size-8))

def features(y):
    x=y.mean(axis=1);f,p=signal.welch(x,FS,nperseg=4096); p=p+1e-20
    # normalized octave-like spectral power + amplitude envelope + spectral flux
    edges=np.geomspace(25,20000,37); bands=np.array([p[(f>=a)&(f<b)].sum() for a,b in zip(edges[:-1],edges[1:])]); bands/=bands.sum(); v=np.log1p(200*bands)
    env=np.array([np.sqrt(np.mean(q*q)) for q in np.array_split(x,16)]);env/=max(env.max(),1e-9)
    feat=np.r_[v/max(np.linalg.norm(v),1e-9),env/max(np.linalg.norm(env),1e-9)]/np.sqrt(2)
    return feat,float((p*f).sum()/p.sum()),float(np.sum(p[f<120])/p.sum()),float(np.sqrt(np.mean(x*x)))

def build(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True); rows=[];feats=[];fail=[];hashes=set()
    for i,sp in enumerate(SPECS,1):
        cat,name,kind,dur,a,d,s,r,cut,u,v,role=sp;y,root=synth(sp,i);p=out/cat/f'X{i:03d}_{name.replace(" ","_")}_{"C3" if root==36 else "C5" if root==60 else "FX"}.wav';p.parent.mkdir(exist_ok=True);save(p,y,root)
        yy,sr=sf.read(p,always_2d=True);h=hashlib.sha256(p.read_bytes()).hexdigest();feature,cent,sub,rms=features(yy);peak=np.max(abs(yy));dc=np.max(abs(yy.mean(axis=0)));edge=max(np.max(abs(yy[:1])),np.max(abs(yy[-1:])))
        if not(np.isfinite(yy).all() and sr==FS and len(yy)==len(y) and .001<rms and peak<.98 and dc<.02 and edge<.0001 and h not in hashes):fail.append(name)
        hashes.add(h);feats.append(feature);rows.append(dict(id=f'X{i:03d}',category=cat,name=name,engine=kind,role=role,file=p.relative_to(out).as_posix(),root_midi=root,FL_root='C3' if root==36 else 'C5' if root==60 else '',seconds=round(len(y)/FS,3),channels=yy.shape[1],peak_dbfs=round(20*np.log10(peak),2),rms_dbfs=round(20*np.log10(rms),2),centroid_hz=round(cent,1),sub_power_fraction=round(sub,4),sha256=h,status='DSP screened; subjective audition pending',recipe=dict(attack=a,decay=d,sustain=s,release=r,cutoff_hz=cut,p1=u,p2=v)))
    A=np.array(feats);sim=A@A.T;np.fill_diagonal(sim,-1)
    pairs=[]
    for i,row in enumerate(rows):
        same=[j for j,x in enumerate(rows) if j!=i and x['category']==row['category']];j=max(same,key=lambda j:sim[i,j]);row['nearest_category_id']=rows[j]['id'];row['spectral_envelope_similarity']=round(float(sim[i,j]),4)
        if sim[i,j]>.995 and i<j:pairs.append([row['id'],rows[j]['id'],float(sim[i,j])])
    (out/'manifest.json').write_text(json.dumps(rows,indent=2));(out/'qa.json').write_text(json.dumps(dict(files=len(rows),unique_hashes=len(hashes),failed=fail,near_duplicate_pairs=pairs,method='36 log-spaced spectral bands + 16 normalized temporal RMS values; heuristic, not a perceptual test'),indent=2));
    with (out/'manifest.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print('files',len(rows),'engines',len(set(s[2] for s in SPECS)),'failed',fail,'near duplicates',pairs);assert not fail
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',default='Perreo_Expansion_02');a=p.parse_args();build(a.out)
