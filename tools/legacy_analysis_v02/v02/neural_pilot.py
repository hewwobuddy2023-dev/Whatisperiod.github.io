"""Opt-in local neural runner, separate envs, receipts and no false completion. No cloud upload."""
import argparse,hashlib,json,subprocess,sys,time,uuid
from pathlib import Path
from engine import jsonout

def main():
 ap=argparse.ArgumentParser();ap.add_argument('audio',type=Path);ap.add_argument('--beat-exe',type=Path);ap.add_argument('--pitch-exe',type=Path);ap.add_argument('--demucs-python',type=Path);ap.add_argument('--out',type=Path,default=Path('neural_results_v02'));ap.add_argument('--device',choices=['cpu','cuda'],default='cpu');ap.add_argument('--timeout',type=int,default=1800);a=ap.parse_args();audio=a.audio.resolve();h=hashlib.sha256(audio.read_bytes()).hexdigest();root=(a.out/(audio.stem[:45]+'_'+h[:8])/('attempt_'+uuid.uuid4().hex[:12])).resolve();root.mkdir(parents=True);state={'source':audio.name,'sha256':h,'status':'running','stages':{}};receipt=root/'status.json'
 def ck():
  temp=receipt.with_suffix('.tmp');jsonout(temp,state);temp.replace(receipt)
 def stage(name,cmd,verify):
  t=time.monotonic();state['stages'][name]={'status':'running','command':[str(x) for x in cmd]};ck();log=root/(name+'.log')
  try:
   with log.open('wb') as f:subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,check=True,timeout=a.timeout)
   files=verify();state['stages'][name].update(status='output_validated_not_music_validated',files=[str(x.relative_to(root)) for x in files]);return files
  except Exception as e:state['stages'][name].update(status='failed',error=repr(e));return []
  finally:state['stages'][name]['seconds']=round(time.monotonic()-t,2);ck()
 def exists(files):
  if not files or any(not f.is_file() or f.stat().st_size==0 for f in files):raise ValueError('Expected output missing or empty')
  return files
 def midi_outputs(d):
  import mido
  files=exists(list(d.glob('*.mid'))+list(d.glob('*.midi')))
  for f in files:mido.MidiFile(f)
  return files
 ck();src=root/'source.wav';decoded=stage('decode',['ffmpeg','-v','error','-i',audio,'-vn','-ar','44100','-ac','2','-c:a','pcm_f32le',src],lambda:exists([src]));stems=[]
 if decoded:
  if a.beat_exe:
   beat=root/'beats.tsv';stage('beat_this',[a.beat_exe.resolve(),src,'-o',beat,'--gpu=-1' if a.device=='cpu' else '--gpu=0'],lambda:exists([beat]))
  if a.pitch_exe:
   dest=root/'mix_midi';dest.mkdir();stage('basic_pitch_mix',[a.pitch_exe.resolve(),dest,src,'--save-note-events'],lambda:midi_outputs(dest))
  if a.demucs_python:
   sd=root/'separated'/'htdemucs'/'source';stems=stage('demucs',[a.demucs_python.resolve(),'-m','demucs','-n','htdemucs','-d',a.device,'--float32','--clip-mode','none','-o',root/'separated',src],lambda:exists([sd/(x+'.wav') for x in ['bass','drums','other','vocals']]))
   if stems:
    manifest=root/'stems.json';jsonout(manifest,{'provenance':'Demucs htdemucs estimates','stems':{s.stem:str(s.relative_to(root)) for s in stems}});stage('stem_activity',[sys.executable,Path(__file__).with_name('stem_activity.py'),manifest,'--out',root/'activity'],lambda:exists([root/'activity'/'activity.csv']))
    if a.pitch_exe:
     for stem in stems:
      if stem.stem=='drums':continue
      d=root/'stem_midi'/stem.stem;d.mkdir(parents=True);stage('pitch_'+stem.stem,[a.pitch_exe.resolve(),d,stem,'--save-note-events'],lambda:midi_outputs(d))
 requested=any([a.beat_exe,a.pitch_exe,a.demucs_python]);state['status']='partial_or_failed' if not requested or any(x['status']=='failed' for x in state['stages'].values()) else 'outputs_created_musical_validation_pending';ck();print(receipt);return int(state['status']=='partial_or_failed')
if __name__=='__main__':raise SystemExit(main())
