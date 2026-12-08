"""Score local neural outputs against the bundled original synthetic ground truth."""
import argparse,json
from pathlib import Path
import mido,numpy as np
from benchmark import event_metrics,time_metrics
from engine import jsonout

def read_midi(path):
 m=mido.MidiFile(path);tempo=500000;now=0.;active={};rows=[]
 for msg in mido.merge_tracks(m.tracks):
  now+=mido.tick2second(msg.time,m.ticks_per_beat,tempo)
  if msg.type=='set_tempo':tempo=msg.tempo
  if msg.type not in ('note_on','note_off') or msg.channel==9:continue
  key=(msg.channel,msg.note)
  if msg.type=='note_on' and msg.velocity>0:
   if key in active:rows.append((active[key],now,msg.note))
   active[key]=now
  elif key in active:rows.append((active.pop(key),now,msg.note))
 return rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--truth',type=Path,default=Path(__file__).parent/'evidence'/'synthetic_pilot_truth.json');p.add_argument('--midi',type=Path);p.add_argument('--beats',type=Path,help='two whitespace-separated columns: seconds, beat number (1 = downbeat)');p.add_argument('--out',type=Path,required=True);a=p.parse_args();t=json.loads(a.truth.read_text());out={}
 if a.midi:out['notes']=event_metrics(read_midi(a.midi),[(n['start_s'],n['end_s'],n['midi']) for n in t['notes']])
 if a.beats:
  v=np.loadtxt(a.beats,ndmin=2);assert v.shape[1]==2 and np.isfinite(v).all(),'Expected seconds + beat number TSV';out['beats']=time_metrics(v[:,0],t['beats_s']);out['downbeats']=time_metrics(v[v[:,1]==1,0],t['downbeats_s'])
 if not out:raise ValueError('Supply MIDI or beat TSV')
 a.out.parent.mkdir(parents=True,exist_ok=True);jsonout(a.out,out);print(json.dumps(out,indent=2))
if __name__=='__main__':main()
