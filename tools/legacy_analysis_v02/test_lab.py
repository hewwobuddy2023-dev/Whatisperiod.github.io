import unittest,tempfile
from pathlib import Path
import numpy as np
import mido
from analyze import SR,features,notes,tempos,windows,midi,name
class LabTests(unittest.TestCase):
 def test_notes_and_fl_octave(self):
  t=np.arange(SR*3)/SR;y=(.4*np.sin(2*np.pi*55*t)+.2*np.sin(2*np.pi*440*t)).astype('f');a,b,c,d,e=features(y);ev=notes(a,d,e);self.assertIn(33,[x['midi'] for x in ev if x['register']=='low']);self.assertIn(69,[x['midi'] for x in ev if x['register']=='upper']);self.assertEqual(name(60),'C5')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'test.mid';midi(ev,p);self.assertEqual(len(mido.MidiFile(p).tracks),3)
 def test_tempo(self):
  y=np.zeros(SR*16,dtype='f');t=np.arange(int(.08*SR))/SR;click=(np.sin(2*np.pi*120*t)*np.exp(-t*65)).astype('f');
  for i in np.arange(0,15.8,60/100):j=round(i*SR);y[j:j+len(click)]+=click
  a,b,c,d,e=features(y);tp=tempos(a,c);self.assertTrue(any(abs(x['bpm']-100)<2 for x in tp if x['rank']==1))
 def test_silence(self):
  a,b,c,d,e=features(np.zeros(SR*3,dtype='f'));self.assertEqual(notes(a,d,e),[]);self.assertEqual(tempos(a,c),[]);rows,sim,ch=windows(a,b,c,d,e,None);self.assertTrue(np.isfinite(sim).all())
 def test_structure(self):
  t=np.arange(SR*8)/SR;y=np.sin(2*np.pi*110*t)*.3;y[SR*4:]=np.sin(2*np.pi*660*t[SR*4:])*.3;a,b,c,d,e=features(y.astype('f'));r,sim,ch=windows(a,b,c,d,e,None);self.assertGreater(sim[0,1],sim[0,2])
if __name__=='__main__':unittest.main(verbosity=2)
