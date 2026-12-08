"""Activity on user-labelled, aligned stems. Labels are supplied, never inferred."""
import argparse,json
from pathlib import Path
import numpy as np
from engine import decode, SR, csvout, jsonout

def activity(stems,window=.5,threshold_db=-45):
 if not stems or window<=0:raise ValueError('Need stems and positive window length')
 lengths=[len(y) for y in stems.values()]
 if max(lengths)-min(lengths)>.02*SR:raise ValueError('Stems must have equal duration to within 20 ms; export from identical timeline')
 n=min(lengths);step=max(1,round(window*SR));rows=[]
 for label,y in stems.items():
  for a in range(0,n,step):
   z=min(n,a+step);db=float(20*np.log10(np.sqrt(np.mean(y[a:z]**2))+1e-9));rows.append(dict(label=label,start_s=round(a/SR,5),end_s=round(z/SR,5),rms_dbfs=round(db,3),active=db>=threshold_db))
 return rows

def main():
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('--out',type=Path,default=Path('stem_activity'));p.add_argument('--window',type=float,default=.5);p.add_argument('--threshold-db',type=float,default=-45);a=p.parse_args();m=json.loads(a.manifest.read_text());stems={k:decode(a.manifest.parent/v) for k,v in m['stems'].items()};a.out.mkdir(parents=True,exist_ok=True);rows=activity(stems,a.window,a.threshold_db);csvout(a.out/'activity.csv',rows,['label','start_s','end_s','rms_dbfs','active']);jsonout(a.out/'summary.json',{'labels':list(stems),'provenance':m.get('provenance','user supplied labels'),'threshold_dbfs':a.threshold_db,'window_s':a.window,'limitation':'Equal duration does not prove time alignment. Activity depends on gain and leakage; labels are user provided.'})
if __name__=='__main__':main()
