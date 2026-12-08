# Implementation and validation evidence

## Baseline audit
- Verified 197 original archive files unchanged (SHA-256 per file), 23 saved result summaries, all 24,489 legacy candidate note CSV rows agree with MIDI note-on counts and summary counts. Every original similarity matrix was finite and symmetric. Re-ran original 4 tests, all passed. The 23 original raw recordings are not included; only the three matching SHA-256 uploads were reanalyzed, so legacy results for the other 20 are not independently musically verified.
- Actual v0.1 defects/limitations: two monophonic pitch registers; harmonic/drum contamination; tempo candidates only, no automatic beat phase or meter; fixed 2-second windows or manual unverified grids; chord coverage with no meaningful abstention; no isolated instrument or drum identity; four basic unit tests, no rigorous mixed-note onset precision/recall. Existing neural pipeline was unverified.
- v0.2 implements multi-pitch spectral peak interpolation with harmonic suppression and temporal persistence, beat periodicity ranking and continuity path, phase refinement and 4/4 accent grouping, expanded chord vocabulary/abstention, pattern comparison, stem activity and optional offline HPSS. New CLI, HTML, CSV, MIDI and feature exports. All original functionality retained.

## Development fixtures (deterministic, tuned, not held-out)
Final v0.2 benchmark: 10/10 test methods passed. First iteration: 5/7, failed phase and tempo switch; low-band weighted phase and accent refinement fixed failures. Pitch initially F1 0.51–0.57, shorter FFT window and adjusted harmonic suppression/thresholds improved onset timing and repeated notes. Initial and intermediate metrics preserved. The actual fixture has four simultaneous chord/bass notes plus melody and percussion.

| Ground truth | v0.1 onset F1 | v0.2 onset F1 | v0.2 precision | v0.2 recall | Beat F1 | Downbeat F1 | Chord accuracy on truth beat windows |
|---|---:|---:|---:|---:|---:|---:|---:|
| 90 BPM | .406 | .962 | 1.000 | .927 | 1.000 | 1.000 | 1.000 |
| 107 BPM | .400 | .985 | .970 | 1.000 | 1.000 | 1.000 | 1.000 |
| 80 BPM | .400 | .903 | .933 | .875 | 1.000 | 1.000 | 1.000 |
| 100→80 BPM at 16s (drums only) | not measured | not applicable | — | — | .958 | .960 | — |

Switch detected at 17.0s, 1.0s late; regions 100.1 and 80 BPM. Beat/downbeat F1 matches events within 70ms; note-onset F1 matches identical MIDI pitch and onset within 100ms, using one-to-one assignment. Offsets separately measured (median ~35–59 ms in final development fixtures). Chord accuracy uses known beat boundaries, not end-to-end grid. No commercial music accuracy extrapolation. Same synthetic fixtures used in tuning, so high scores are development results only. See benchmark.json for raw counts and precise metrics.

## Post-tuning stress fixtures (no tuning against these results)
- Detuned notes with rich harmonics, octave overlaps, short events and percussion: full mix onset F1 0.538 (precision .378, recall .933), harmonic HPSS component F1 .882 (precision .789, recall 1.0). HPSS harmonic SDR 22.25 dB versus 10.77 dB mixture baseline; percussive SDR 11.48 dB versus -10.77 dB mixture baseline. These are direct reference/error power ratios, not standardized BSS Eval. Reconstruction max absolute error 1.49e-7. This validates complementary masks on one synthetic case, NOT production-grade separation.
- 3/4 meter stress: 120 BPM and beat F1 1.0, downbeat F1 .286. The 4/4 assumption fails as expected; meter recognition remains unfinished.
- Stem activity test: labels from known synthetic stems, correct activation for staggered windows; mismatched duration rejected. Report and silent-track output, polyphonic MIDI timing, low register and exact interval motif recurrence also tested.
- Neural runner negative test: missing executable correctly reported as failure with successful decode retained and nonzero exit. Truth MIDI and TSV scoring harness returned perfect F1 on round-tripped known truth, not model inference.

## Real recordings (blind, no manual tempo priors)
| Recording | Duration | v0.2 tempo | Top key candidate | Notes candidates | Downbeat margin |
|---|---:|---|---|---:|---|
| User export | 77.340s | 90 | C# minor | 757 | .0531 |
| MACACOA 2000 | 174.002s | 106.9→100 at 53s | A# major | 3036 | .0493/.0529 |
| FANTASMA | 285.179s | 99→80 at 179s | G# minor | 2879 | .0715/.0005 |

All three input hashes match archived v0.1 analyses, all three completed with zero errors and generated parseable CSV/MIDI, finite symmetric similarity matrices, valid note intervals and monotonically increasing beat times. Core runtime ~1.23/3.90/4.66 seconds, not including plots, decode, or all file I/O. No actual project stems/MIDI or verified labels are provided for these tracks. The 53s/179s tempo regime estimates disagree with archived candidate anchors 62.63s/188.36s (9.63/9.36s earlier). Neither set is verified; tempo windows include transition regions, and the actual musical drop may follow tempo change. Phase/downbeat margins are low, so do not claim true bars. FANTASMA key ranking changed from D# minor to G# minor; both candidates remain plausible hypotheses. MACACOA and user export top-ranked keys stayed consistent with legacy.

Examples for listening: user export windows at 47.98/53.31s have estimated similarity .9946, suggesting repetition; MACACOA at 85.44/111.84s .9863; FANTASMA at 230.35/266.35s .9974. These are cosine feature similarity, not proof of identical melodies. Dominant-register motif matches: 4 user export, 0 MACACOA, 18 FANTASMA. Zero matches means detector did not identify patterns at threshold, not absence of motifs. Chord candidates fluctuate beat-to-beat in mixed audio; not a definitive progression. No claimed instrument identity or drum hit label. Listen at timestamps and compare native stems/MIDI.

HPSS was also run on each 10–40s recording excerpt in memory, with reconstruction max absolute error below 4e-7; full mix→harmonic note counts 563→322 (MACACOA), 250→217 (FANTASMA), 297→238 (user export). Fewer candidates may remove percussion errors or lose true notes; real precision/recall unknown. No commercial stems written into ZIP. Raw excerpt receipts are in evidence/hpss_recording_excerpts.json.

## Remaining blockers and engineering limitations
- Zero actual pretrained inference runs: Demucs missing weights (offline download disabled), Basic Pitch/Beat This unavailable, no CUDA. Local installation instructions and runner prepared, but Windows scripts are untested and package/weight licenses must be rechecked before commercial distribution. Research is not runtime qualification.
- No instrument classifier for a full mix, no real kick/snare/hat onset classification, no arbitrary synth isolation, no verified pitch bends/tuning, no variable meter or expressive tempo, no reliable polyphonic chord voicing, no objective creativity/quality assessment. Broad-band transient grid is not drum MIDI. Motif comparison is narrow dominant-upper-register approach, not full multi-instrument melody identification. Repetition and switch candidates can produce false positives or miss changes. 4/4 phase low-margin results require manual alignment. Note estimates span MIDI 28–96 and omit weak/short pitches, and overtone overlap creates errors. HPSS mono downmix loses stereo cues. No real holdout stems/MIDI yet.
- Next acceptance gate: obtain actual FL export MIDI, stems and tempo automation, run neural synthetic pilots, score and compare same input, annotate real excerpts. Prioritize Beat This + Basic Pitch + native stems, then Demucs and alternative RoFormer/YourMT3+ pilots. Add meter-aware/downbeat inference, drum labels and longer variable-length motifs after ground truth is available. Do not replace tested DSP simply because a neural model exists.
