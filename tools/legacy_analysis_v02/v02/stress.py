"""Additional stress fixtures: created after the tuned development benchmark, no parameter tuning against these scores."""
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from engine import *
from benchmark import event_metrics,time_metrics,synth
from hpss import separate

def db_ratio(ref,est):return float(10*np.log10((np.sum(ref**2)+1e-12)/(np.sum((ref-est)**2)+1e-12)))
def main():
 root=Path(__file__).parent/'evidence';rng=np.random.default_rng(842);dur=12; t=np.arange(dur*SR)/SR;h=np.zeros_like(t);perc=np.zeros_like(t);gt=[];notes=[(0.4,1.7,40),(0.4,1.7,52),(0.4,1.7,64),(2.1,3.4,55),(2.1,3.4,59),(2.1,3.4,62),(4,4.17,72),(4.3,4.47,74),(4.6,4.77,76),(5.2,7,33),(5.2,7,45),(5.2,7,57),(8.2,10.5,60),(8.2,10.5,63),(8.2,10.5,67)];
 for a,z,n in notes:
  ix=(t>=a)&(t<z);u=t[ix]-a;f=440*2**((n-69)/12)*2**(rng.uniform(-.19,.19)/12);env=np.minimum(u/.025,1)*np.minimum((z-a-u)/.04,1);phase=rng.uniform(0,2*np.pi);v=np.sin(2*np.pi*f*u+phase)+.55*np.sin(4*np.pi*f*u+phase)+.32*np.sin(6*np.pi*f*u+phase)+.18*np.sin(8*np.pi*f*u+phase);h[ix]+=.11*env*v;gt.append((a,z,n))
 for a in np.arange(.31,dur-.1,60/118):
  ix=(t>=a)&(t<a+.09);u=t[ix]-a;perc[ix]+=.21*rng.normal(size=len(u))*np.exp(-u*45)+.18*np.sin(2*np.pi*63*u)*np.exp(-u*50)
 mix=(h+perc).astype('f');hh,pp=separate(mix);ev=events(pitches(mix));hp=events(pitches(hh));out={'mixed_detuned_harmonics_short_notes':event_metrics([(r['start_s'],r['end_s'],r['midi']) for r in ev],gt),'hpss_harmonic_note_onsets':event_metrics([(r['start_s'],r['end_s'],r['midi']) for r in hp],gt),'hpss':{'reconstruction_max_abs':float(np.max(np.abs(mix-hh-pp))),'harmonic_mix_sdr_db':db_ratio(h,mix),'harmonic_estimate_sdr_db':db_ratio(h,hh),'percussive_mix_sdr_db':db_ratio(perc,mix),'percussive_estimate_sdr_db':db_ratio(perc,pp)}}
 # A meter mismatch fixture (3/4) intentionally exposes the 4/4 assumption.
 y=np.zeros(18*SR,dtype='f');beats=np.arange(.27,17.9,.5);db=beats[::3];u=np.arange(round(.08*SR))/SR
 for i,a in enumerate(beats):j=round(a*SR);y[j:j+len(u)]+=(.7 if i%3==0 else .25)*np.sin(2*np.pi*65*u)*np.exp(-u*50)
 b,q,r,e=rhythm_features(y);_,ss,bts,_=rhythm(e,q,18,band=b);out['three_four_meter_stress']={'segments':ss,'beat':time_metrics([x['time_s'] for x in bts],beats),'downbeat':time_metrics([x['time_s'] for x in bts if x['downbeat']],db),'expected_limitation':'4/4 assumption, 3/4 not supported'}
 # Export original synthetic ground-truth music for local pretrained tests.
 y,gt,bt,db,ct=synth(((0,100,16),(16,80,16)),phase=.23,seed=23);wavfile.write(root/'synthetic_pilot.wav',SR,y.astype('f'));jsonout(root/'synthetic_pilot_truth.json',{'sample_rate':SR,'notes':[{'start_s':a,'end_s':z,'midi':n} for a,z,n in gt],'beats_s':bt.tolist(),'downbeats_s':db.tolist(),'chords':[{'start_s':a,'end_s':z,'chord':c} for a,z,c in ct],'tempo_regions':[[0,100],[16,80]]});jsonout(root/'stress.json',out);print(out)
if __name__=='__main__':main()
