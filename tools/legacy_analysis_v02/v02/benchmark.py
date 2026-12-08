"""Deterministic synthetic ground truth. Tests are development fixtures, not a held-out corpus."""
import unittest, tempfile,json,sys
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.optimize import linear_sum_assignment
from engine import *
import analyze as v1

def synth(segments=((0,100,16),),seed=7,phase=.23,drums=True,poly=True):
 rng=np.random.default_rng(seed); duration=segments[-1][0]+segments[-1][2];y=np.zeros(round(duration*SR),dtype='f');truth=[];beats=[];down=[];chords_gt=[]
 def add(a,v):
  i=round(a*SR); z=min(len(y),i+len(v));
  if z>i:y[i:z]+=v[:z-i]
 def note(a,d,n,amp):
  d=min(d,duration-a);t=np.arange(max(0,round(d*SR)))/SR;f=440*2**((n-69)/12);env=np.minimum(t/.012,1)*np.minimum((d-t)/.025,1);add(a,amp*env*(np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t)+.17*np.sin(6*np.pi*f*t)));truth.append((a,a+d,n))
 for start,bpm,length in segments:
  per=60/bpm; grid=np.arange(start+phase,start+length-.1,per)
  for i,a in enumerate(grid):
   beats.append(float(a));
   if i%4==0:down.append(float(a))
   if drums:
    t=np.arange(round(.11*SR))/SR;add(a,(.62 if i%4==0 else .28)*np.sin(2*np.pi*(58*t+18*(1-np.exp(-t*40))/40))*np.exp(-t*45));
    if i%2: add(a,.13*rng.standard_normal(len(t))*np.exp(-t*65))
    add(a+per*.5,.08*rng.standard_normal(len(t))*np.exp(-t*95))
   if poly and i%4==0:
    ns=[48,60,64,67] if (i//4)%2==0 else [45,57,60,64]; dur=min(per*3.8,start+length-a);chords_gt.append((float(a),float(a+dur),'C:maj' if (i//4)%2==0 else 'A:min'))
    for j,n in enumerate(ns):note(a+.03,dur-.03,n,.16 if j==0 else .11)
   if poly:
    # two distinct transposition-compatible phrases, with same-register simultaneous voices
    note(a+per*.15,min(.24,per*.5),[76,74,72,74][i%4],.095)
 return y,truth,np.array(beats),np.array(down),chords_gt

def f1(p,r):return 2*p*r/(p+r) if p+r else 0.
def event_metrics(pred,gt):
 # one-to-one matching by pitch, onset <=100 ms; duration not scored in onset F1.
 p=np.asarray(pred).reshape(-1,3);g=np.asarray(gt).reshape(-1,3);matches=0;errors=[];offset=[]
 for n in set(g[:,2])|set(p[:,2]):
  a=p[p[:,2]==n];b=g[g[:,2]==n];
  if not len(a) or not len(b):continue
  cost=abs(a[:,None,0]-b[None,:,0]);i,j=linear_sum_assignment(np.where(cost<=.1,cost,1000));ok=cost[i,j]<=.1;matches+=int(ok.sum());errors.extend(cost[i[ok],j[ok]]);offset.extend(abs(a[i[ok],1]-b[j[ok],1]))
 prec=matches/max(len(p),1);rec=matches/max(len(g),1);return dict(precision=prec,recall=rec,f1=f1(prec,rec),matched=matches,predicted=len(p),truth=len(g),median_onset_error_s=float(np.median(errors)) if errors else None,median_offset_error_s=float(np.median(offset)) if offset else None)
def time_metrics(pred,gt,tol=.07):
 p=np.asarray(pred);g=np.asarray(gt);cost=abs(p[:,None]-g[None,:]);i,j=linear_sum_assignment(np.where(cost<=tol,cost,1000));err=cost[i,j];m=int((err<=tol).sum());pr=m/max(len(p),1);re=m/max(len(g),1);return dict(precision=pr,recall=re,f1=f1(pr,re),matched=m,predicted=len(p),truth=len(g),median_error_s=float(np.median(err[err<=tol])) if m else None)
def evaluate():
 results={}
 for bpm,phase,seed in [(90,.23,7),(107,.37,13),(80,.11,19)]:
  y,gt,bt,db,ct=synth(((0,bpm,18),),phase=phase,seed=seed);b,q,r,e=rhythm_features(y);_,seg,beats,_=rhythm(e,q,len(y)/SR,band=b);p=pitches(y);ev=events(p);t,b0,f0,p0,r0=v1.features(y);old=v1.notes(t,p0,r0);legacy=v1.tempos(t,f0);cr,_=chords(p,np.r_[0,bt,len(y)/SR]); lab=[x['chord'] for x in cr if any(a+.15<=(x['start_s']+x['end_s'])/2<=z-.15 for a,z,c in ct)]; good=sum(x['chord']==next(c for a,z,c in ct if a+.15<=(x['start_s']+x['end_s'])/2<=z-.15) for x in cr if any(a+.15<=(x['start_s']+x['end_s'])/2<=z-.15 for a,z,c in ct)); results[str(bpm)]={'v01_note_onset':event_metrics([(x['start_s'],x['end_s'],x['midi']) for x in old],gt),'v02_note_onset':event_metrics([(x['start_s'],x['end_s'],x['midi']) for x in ev],gt),'v01_rank1_bpm':[x['bpm'] for x in legacy if x['rank']==1],'v02_segments':seg,'beat':time_metrics([x['time_s'] for x in beats],bt),'downbeat':time_metrics([x['time_s'] for x in beats if x['downbeat']],db),'chord_accuracy_using_truth_beats':good/max(1,len(lab)),'chord_scored_windows':len(lab)}
 y,gt,bt,db,ct=synth(((0,100,16),(16,80,16)),poly=False);b,q,r,e=rhythm_features(y);_,seg,beats,_=rhythm(e,q,len(y)/SR,band=b);results['switch']={'segments':seg,'beat':time_metrics([x['time_s'] for x in beats],bt),'downbeat':time_metrics([x['time_s'] for x in beats if x['downbeat']],db)}
 return results
class Tests(unittest.TestCase):
 def test_stem_activity(self):
  from stem_activity import activity
  y=np.r_[np.ones(SR)*.1,np.zeros(SR)];z=np.r_[np.zeros(SR),np.ones(SR)*.1];rows=activity({'bass':y,'lead':z},window=1)
  self.assertEqual([r['active'] for r in rows],[True,False,False,True]);self.assertRaises(ValueError,activity,{'a':y,'b':z[:-SR]})
 def test_full_output(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);y=np.zeros(SR*2,dtype='f');summary=analyze_audio(y,p);self.assertEqual(summary['note_count'],0);self.assertEqual(summary['beat_count'],0);self.assertTrue((p/'chord_progression.csv').exists());self.assertTrue((p/'analysis_v02.png').exists());self.assertTrue((p/'polyphonic_candidates.mid').exists())
 def test_low_register(self):
  t=np.arange(SR*3)/SR;ns=[28,35,48,55,62];y=sum(.1*np.sin(2*np.pi*440*2**((n-69)/12)*t) for n in ns);self.assertEqual({e['midi'] for e in events(pitches(y.astype('f')))},set(ns))

 def test_polyphony(self):
  t=np.arange(SR*3)/SR;y=sum(.16*np.sin(2*np.pi*440*2**((n-69)/12)*t) for n in [60,64,67,71]);ev=events(pitches(y.astype('f')));self.assertEqual({x['midi'] for x in ev},{60,64,67,71})
 def test_silence(self):
  y=np.zeros(SR*5,dtype='f');b,q,r,e=rhythm_features(y);self.assertEqual(rhythm(e,q,5)[2],[]);p=pitches(y);self.assertEqual(events(p),[]);self.assertEqual(chords(p,[0,2,5])[0][0]['chord'],'N')
 def test_midi(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'a.mid';write_midi([dict(start_s=0,end_s=1,midi=60),dict(start_s=.2,end_s=1.2,midi=64)],p);tr=mido.MidiFile(p).tracks[0];self.assertEqual([m.note for m in tr if m.type=='note_on'],[60,64]);self.assertEqual(sum(m.time for m in tr),1152)
 def test_tempo_phase(self):
  y,_,bt,db,_=synth(((0,100,16),),poly=False);b,q,r,e=rhythm_features(y);_,ss,beats,_=rhythm(e,q,16,band=b);self.assertLess(abs(ss[0]['bpm']-100),1);self.assertGreater(time_metrics([x['time_s'] for x in beats],bt)['f1'],.85);self.assertGreater(time_metrics([x['time_s'] for x in beats if x['downbeat']],db)['f1'],.75)
 def test_switch(self):
  y,_,_,_,_=synth(((0,100,16),(16,80,16)),poly=False);b,q,r,e=rhythm_features(y);_,ss,_,_=rhythm(e,q,32,band=b);self.assertTrue(any(abs(s['bpm']-100)<1 for s in ss));self.assertTrue(any(abs(s['bpm']-80)<1 and abs(s['start_s']-16)<=4 for s in ss))
 def test_chord(self):
  p=np.zeros((len(MIDI),100));p[[60-MIDI[0],64-MIDI[0],67-MIDI[0]],:]=1;self.assertEqual(chords(p,[0,2])[0][0]['chord'],'C:maj')
 def test_repetition_and_motif(self):
  dur=8;p=np.zeros((len(MIDI),round(dur/PD)));b=np.ones((5,round(dur/DT)));q=b.copy();r=np.ones(b.shape[1]);
  for k in range(64):p[60+(k%4)-MIDI[0],round(k*.125/PD):round((k+1)*.125/PD)]=1
  ch=np.stack([p[MIDI%12==i].sum(0) for i in range(12)]);rows,sim,rep,mot,changes,dr=structure(p,b,q,r,[],dur,ch);self.assertGreater(sim[0,2],.99);self.assertTrue(mot);self.assertEqual(len(dr),64)
if __name__=='__main__':
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests);res=unittest.TextTestRunner(verbosity=2).run(suite);out=Path(__file__).parent/'evidence';out.mkdir(exist_ok=True);data=evaluate();jsonout(out/'benchmark.json',{'tests_run':res.testsRun,'failures':len(res.failures),'errors':len(res.errors),'metrics':data});print(json.dumps(data,indent=2));raise SystemExit(not res.wasSuccessful())
