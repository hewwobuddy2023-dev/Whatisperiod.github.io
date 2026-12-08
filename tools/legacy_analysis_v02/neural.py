"""Optional neural workflow. Requires separate Demucs and Basic Pitch Python environments."""
import argparse,hashlib,json,subprocess,sys,uuid
from pathlib import Path

def run(cmd):
 print('RUN',*map(str,cmd),flush=True);subprocess.run(list(map(str,cmd)),check=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('audio',type=Path);p.add_argument('--demucs-python',required=True);p.add_argument('--pitch-python',required=True);p.add_argument('--device',choices=['cpu','cuda'],default='cpu');p.add_argument('--out',type=Path,default=Path('neural_results'));a=p.parse_args();audio=a.audio.resolve();h=hashlib.sha256(audio.read_bytes()).hexdigest();root=a.out/(audio.stem[:65]+'_'+h[:8])/('attempt_'+uuid.uuid4().hex[:12]);root.mkdir(parents=True,exist_ok=True);receipt=root/'status.json';state={'source':audio.name,'sha256':h,'status':'running','stems':[],'midi':[]};
 def checkpoint():receipt.write_text(json.dumps(state,indent=2),encoding='utf-8')
 checkpoint()
 try:
  # Stable filename avoids problematic Unicode and punctuation in upstream commands.
  src=root/'source.wav';run(['ffmpeg','-v','error','-y','-i',audio,'-vn','-ar','44100','-ac','2','-c:a','pcm_f32le',src]);run([a.demucs_python,'-m','demucs','-n','htdemucs','-d',a.device,'--float32','--clip-mode','none','-o',root/'separated',src]);stemdir=root/'separated'/'htdemucs'/'source';stems=[stemdir/(n+'.wav') for n in ['bass','drums','other','vocals']];
  for s in stems:
   if not s.is_file() or s.stat().st_size<44:raise RuntimeError('Missing stem '+str(s))
   run(['ffmpeg','-v','error','-i',s,'-f','null','-']);state['stems'].append(str(s));checkpoint()
  for s in stems:
   if s.stem=='drums':continue
   dest=root/'midi'/s.stem;dest.mkdir(parents=True,exist_ok=True)
   run([a.pitch_python,'-m','basic_pitch.predict',dest,s,'--save-note-events']);files=list(dest.glob('*.mid'))+list(dest.glob('*.midi'))
   if not files:raise RuntimeError('No MIDI produced for '+s.stem)
   state['midi'].extend(map(str,files));checkpoint()
  run([sys.executable,Path(__file__).with_name('analyze.py'),stemdir,'--out',root/'stem_analysis']);state['status']='completed; musical validation pending';checkpoint()
 except Exception as e:
  state['status']='failed';state['error']=str(e);checkpoint();raise
if __name__=='__main__':main()
