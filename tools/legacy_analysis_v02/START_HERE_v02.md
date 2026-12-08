# Producer Analysis Lab v0.2.0 — upgrade and installation

**Read this first.** The original v0.1 package is preserved byte-for-byte: all 197 original files (including the 23 reference analyses) were verified against the supplied ZIP. Original `README.md`, scripts, results, and code are unchanged. New work is in `v02/`, `results_v02/`, and the new PowerShell launchers. The package includes private derived analysis results; do not publish reference MIDI or distribute them as your own music. No original uploaded recordings or separated commercial audio are included. The bundled synthetic pilot is newly generated.

## Windows installation (free, CPU-first)
Extract the full ZIP, open the `ProducerAnalysisLab` directory, and open PowerShell there. Use 64-bit Python 3.10 with the `py` launcher and FFmpeg on PATH. If FFmpeg is missing, install with `winget install --id Gyan.FFmpeg -e` or use https://ffmpeg.org/download.html, then reopen PowerShell. If Python is missing, use https://www.python.org/downloads/ and enable the launcher. No global execution-policy change or admin access is required for the venv itself.

```powershell
py -3.10 --version
ffmpeg -version
powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup-v02.ps1
```

Open `results_v02\index.html` immediately for the included v0.2 reference analyses. The prior v0.1 report is `results\index.html`. To analyze a folder, place your WAV/MP3 files in `input`, then:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Analyze-v02.ps1
```

For a particular WAV, use the actual path:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Analyze-v02.ps1 -InputPath 'C:\path\my-beat.wav' -OutputPath 'my_run_01'
```

Specify a fresh output path to preserve any earlier v0.2 run. Same-name outputs in the same run root can be overwritten. Existing v0.1 remains untouched. Setup reruns benchmark and stress fixtures under `v02/evidence`; preserve the original ZIP if you want immutable shipped evidence. Windows execution has not been verified; dependency setup requires Internet, but the offline engine runs without it after installation. Tested Linux package versions are in `v02/evidence/audit_and_validation.json`; Windows uses the original Python 3.10 dependency ranges, not the exact Linux Python 3.13 stack.

## Optional: neural models
Only after core setup passes:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\Setup-v02.ps1 -Neural
powershell -NoProfile -ExecutionPolicy Bypass -File .\Neural-Pilot-v02.ps1 -BeatOnly
powershell -NoProfile -ExecutionPolicy Bypass -File .\Neural-Pilot-v02.ps1 -PitchOnly
powershell -NoProfile -ExecutionPolicy Bypass -File .\Neural-Pilot-v02.ps1 -DemucsOnly
```

The model pilot defaults to `v02/evidence/synthetic_pilot.wav`, a 32-second generated file with known notes, beats/downbeats and a 100→80 BPM transition. These commands install free packages and may download checkpoints on first run. They do not upload audio. No actual neural inference was possible in the sandbox: Demucs checkpoint absent; Basic Pitch, Beat This and ONNX runtime absent. The Windows package commands are proposed, untested procedures. Start CPU-only. If one installation fails, inspect its traceback; do not mix dependencies across venvs. `Neural-Pilot-v02.ps1` with no switches runs all three, with the pitch model also run on bass/other/vocal stems. Each attempt writes logs and a status receipt under `neural_results_v02`. A successful process and parseable file do not guarantee musical accuracy. Use `v02/score_neural.py` with `--midi` and/or `--beats` (two-column seconds, beat number; verify format first), `--out score.json` to score synthetic results. Example:

```powershell
.\.venv\Scripts\python.exe v02\score_neural.py --midi 'C:\path\synthetic_pilot_basic_pitch.mid' --out neural_score.json
```

Use real FL Studio stems where possible. Export all mixer tracks from identical time zero, same tail and length; export MIDI and actual tempo automation as ground truth. Copy `v02/stem_manifest_example.json` beside your WAV stems, edit labels and relative paths, then:

```powershell
.\.venv\Scripts\python.exe v02\stem_activity.py 'C:\path\stems.json' --out stem_activity_run01
.\.venv\Scripts\python.exe v02\hpss.py 'C:\path\beat.wav' --out hpss_run01
```

HPSS produces two approximate harmonic/percussive components and a timeline. It is not a stem separator: vocal consonants and synth attacks can appear in the percussive component, and tonal drums can appear in harmonic. Analyze harmonic.wav separately for a comparator. Native or Demucs stem activity uses labels provided by the source/manifest. Relative RMS threshold can be adjusted; equal duration does not guarantee alignment.

## v0.2 files
| File | Interpretation |
|---|---|
| `tempo_windows.csv`, `tempo_segments.csv` | ranked local periodicities and smoothed tempo regimes; alternate metrical interpretations retained; switch timestamps approximate (10-second centered evidence). |
| `beats.csv` | estimated beat times, assumed 4/4 beat position and downbeat margin. Margin/coherence are heuristic, not probabilities; real recordings show low margins. |
| `polyphonic_notes.csv`, `polyphonic_candidates.mid` | concurrent mixed note candidates, MIDI 28–96, FL C5=MIDI 60. MIDI absolute-time coordinate base 120 BPM; do not import as correctly quantized project tempo. |
| `chords.csv`, `chord_progression.csv` | beat-window triads/sus/sevenths, alternative and margin, N for insufficient evidence, merge consecutive labels. Not reliable isolated voicings. |
| `activity.csv`, `drum_proxies.csv` | spectral and register activity, 16-step broad-band transient summaries. Not actual kick/snare/hat labels or instrument identity. |
| `motifs.csv` | repeated 16-step dominant upper-register interval pattern, transposition-normalized with rests; not exhaustive melody transcription. |
| `repetition.csv`, `changes.csv` | nearest nonadjacent window recurrence, abrupt rhythmic and arrangement contrasts, tempo regime hypotheses. Not genre/section/quality labels. |
| `features_v02.npz`, `analysis_v02.png`, `summary.json` | numeric features, overview, provenance and limitations. |

Optional manually specified tempo anchors can be passed via `-TempoPriors v02\tempo_priors_example.json`. Keys are SHA-256 of the actual audio, not filenames. These values come from archived v0.1 hypotheses; they are NOT ground truth and should not replace the blind estimate without listening. The phase is still estimated.

## Practical production use
Start with your export (90 BPM hypothesis; C# minor top candidate). Compare repeated 4- and 8-bar passages by ear and in FL, then inspect motif/recurrence candidates. Match tempo grid to audible kick and snare before drawing MIDI. Inspect your original stems and MIDI to distinguish bass, chord/sample, lead, percussion and effects. Use professional reference excerpts for arrangement contrast and density experiments, not copying melodies or recreating exact protected material. Try a short call/response motif, intentional space, selective rhythmic fills, and meaningful changes in instrumentation/energy. Level-match and A/B with your own original revisions. No automated quality or commercial-success score is justified by these features.

See `v02/EVIDENCE.md` for actual results, failures, model blockers and next gates; `v02/RESEARCH.md` for source-qualified model choices; `v02/evidence/` for raw logs and synthetic truth.
