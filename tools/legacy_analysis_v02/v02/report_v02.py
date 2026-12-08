"""Static local report; no network assets."""
import html,json,argparse
from pathlib import Path
from urllib.parse import quote

def main():
 p=argparse.ArgumentParser();p.add_argument('root',type=Path,nargs='?',default=Path('results_v02'));a=p.parse_args();r=a.root;cards=[];esc=html.escape
 for f in sorted(r.glob('*/summary.json')):
  d=json.loads(f.read_text());prefix=quote(f.parent.name);links=' '.join(f'<a href="{prefix}/{quote(x.name)}">{esc(x.stem)}</a>' for x in sorted(f.parent.glob('*')) if x.suffix in ('.csv','.mid','.json','.npz'));segments='; '.join(f"{s['start_s']:.1f}s–{s['end_s']:.1f}s: {s['bpm']:.2f} BPM (phase {s['phase_coherence']:.2f})" for s in d['tempo_segments']) or 'No stable grid';cards.append(f'<article><h2>{esc(d["source"])}</h2><p>{d["duration_s"]:.2f} seconds | {d["note_count"]} note candidates | {d["beat_count"]} beat candidates | {d["motif_matches"]} motif matches</p><p>{esc(segments)}</p><p>Key candidates: {esc(", ".join(x["key"] for x in d["key_candidates"][:3]))}</p><img loading="lazy" src="{prefix}/analysis_v02.png" alt="analysis plot"><div class="links">{links}</div></article>')
 (r/'index.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Producer Analysis Lab 0.2</title><style>body{font:16px system-ui;background:#111827;color:#e5e7eb;max-width:1100px;padding:24px;margin:auto}article{border:1px solid #374151;background:#1f2937;padding:18px;border-radius:12px;margin:20px 0}h1,h2{line-height:1.2}img{width:100%;border-radius:5px}a{color:#93c5fd} .links{display:flex;flex-wrap:wrap;gap:12px;margin-top:12px}p{line-height:1.5}</style><h1>Producer Analysis Lab 0.2</h1><p>Estimates only. 4/4 assumption; note, chord, rhythm and instrument proxies need verification. No neural results unless separately produced. Open individual CSVs for timestamps.</p>'+''.join(cards)+'</html>',encoding='utf-8')
if __name__=='__main__':main()
