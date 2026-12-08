"""Harmonic/percussive soft masking; two components, NOT instrument separation."""
import argparse,hashlib
from pathlib import Path
import numpy as np
from scipy import signal,ndimage
from scipy.io import wavfile
from engine import SR,decode,csvout,jsonout

def separate(y,nfft=2048,hop=256):
 # Block median filtering; overlap in frames preserves median context at block edges.
 _,_,z=signal.stft(y,fs=SR,nperseg=nfft,noverlap=nfft-hop,boundary='zeros',padded=True);mag=np.abs(z);mask=np.empty_like(mag);k=15;block=512
 for a in range(0,mag.shape[1],block):
  b=min(a+block,mag.shape[1]);l=max(0,a-k);r=min(mag.shape[1],b+k);v=mag[:,l:r];h=ndimage.median_filter(v,size=(1,31),mode='nearest');p=ndimage.median_filter(v,size=(17,1),mode='nearest');m=h*h/(h*h+p*p+1e-18);mask[:,a:b]=m[:,a-l:b-l]
 def inverse(v):return signal.istft(v,fs=SR,nperseg=nfft,noverlap=nfft-hop,boundary=True)[1][:len(y)].astype('f')
 h=inverse(z*mask);p=inverse(z*(1-mask));return h,p

def main():
 p=argparse.ArgumentParser();p.add_argument('audio',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);y=decode(a.audio);h,per=separate(y);wavfile.write(a.out/'harmonic.wav',SR,h);wavfile.write(a.out/'percussive.wav',SR,per);rows=[]
 for start in range(0,len(y),SR):
  end=min(start+SR,len(y));power=[float(np.mean(x[start:end]**2)) for x in (h,per)];rows.append(dict(start_s=start/SR,end_s=end/SR,harmonic_rms_dbfs=round(10*np.log10(power[0]+1e-12),3),percussive_rms_dbfs=round(10*np.log10(power[1]+1e-12),3)))
 csvout(a.out/'component_activity.csv',rows,list(rows[0]));jsonout(a.out/'summary.json',dict(source=a.audio.name,sha256=hashlib.sha256(a.audio.read_bytes()).hexdigest(),reconstruction_max_abs=float(np.max(np.abs(y-h-per))),limitation='HPSS components overlap in musical meaning. Harmonic includes vocals/synths/bass; percussive includes attacks/noise, not only drums. Not neural.'))
if __name__=='__main__':main()
