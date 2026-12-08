> HISTORICAL — superseded where inconsistent with current decisions.

# Research findings, evidence and uncertainty
## Source priority
Actual supplied original audio and source MIDI > isolated stems (imperfect separation) > candidate model outputs > prior prose/Gemini. Every 22-reference source SHA reportedly matched neural data; check actual roster and hashes in packaged status records and forensic corpus. Professional instrumental variants and CJ excerpt, not verified official masters. No complete exact DAW score available. FL note MIDI n maps to pitch class n%12 and octave floor(n/12); C5=MIDI60; frequency 440*2^((n−69)/12). Relative beat positions from detected beat intervals; nearest sixteenth offset measured in ms; not original programmed timing. Beat/downbeat model imperfect, meter spans irregular. Key candidates not certainties, enharmonic/relative keys possible.

## Tempo and harmonic candidates (forensic report)
| Track | BPM regime | Whole-recording key candidates |
|---|---|---|
| FANTASMA / AVC | 99→80 | G# minor / B major |
| COLMILLO |124→87.85| E major |
| MACACOA 2000 |107→100| F major / Bb major |
| CJ excerpt |101.15| C minor |
| KLKHAY |104| Bb minor |
| PPCP |105| F# minor |
| GATITAS SANDUNGUERAS |97| Bb minor |
| MOJABI GHOST |122| A major / F# minor |
| PASIEMPRE |81.5| A minor / C major |
| ALAKRAN |98| G minor |
| CASTIGO |90| G# minor |
| CHORRITO PA LAS ANIMAS |96| G# minor |
| FUMETEO |94| E minor |
| SE PUSO FEO |90| A minor |
| PARADIXE |90→97 candidate| G# minor / C# minor |
| RITMO DE MEDALLO |90| A minor / D minor |
| 1XXX RAXONES |103| Bb major / G minor |
| MONI |86| B minor / E minor |
| OLD NAVY |96| D# minor |
| ESTOY PUTIAO |~90→98 candidate| B minor |
| HYPNOTIXX |90| Eb major / C minor |
| XQ TE PONES ASI |92| F major / Bb major |
FANTASMA fitted regimes0.06–178.64s99,178.64–282.14s80; earlier onset of low-frequency entry3:08.36 distinct from tempo shift. COLMILLO0.08–110.44s124,110.44–259.86s87.85. MACACOA drop~62.63s with breakdown/fake-outs; 55–60s detector subdivisions not 230BPM DAW change. Prior CJ G minor estimate conflicts with newer C minor candidate; don't silently collapse. Whole-key disagreement audio/neural and local harmony separately. Source report has per-track dossiers, actual events, alternate chords, pitch timing, attacks, recurrence and echo candidates.

## Specific recurring phrase evidence
Four-bar absolute-pitch and onset comparisons: PPCP44.62→81.20s 9/9 and9 matches100%; COLMILLO180.54→202.62s13/14,14 F1 92.9%; FANTASMA224.38→260.38s26/30,29 F1 88.1%; MACACOA111.86→151.46s6/7,7 F1 85.7%; GATITAS24.80→69.34s14/16,17 F1 84.8%; KLKHAY25.50→53.20s6/8,8 F1 75%. Candidate similarity NOT accuracy. Some repeated bass patterns stable while other parts change. Actual verified-in-source examples are spectral-supported candidate pitches, not certified original note identity: FANTASMA F#2@14.939s302ms, D#3@193.895s139ms, C#3@268.095s141ms; COLMILLO A#2@8.898s314ms, D3@146.566s348ms; KLKHAY F#2@9.282s4718ms,F2@36.559s186ms; PPCP B2@111.539s477ms; MACACOA A#2@66.393s152ms. Exact CSVs in dossiers. Do not equate these with original instrument allocation.

## Effects, percussion, validation
Delay candidate probes sixteenth, eighth-triplet, eighth, dotted eighth, quarter and off-grid controls. PPCP144.875ms stereo side repeats at26.33,35.48,99.48s vs142.857ms ideal sixteenth105BPM; could be programmed retriggers. Formula delay ms=60000/BPM*beat fraction; quarter1, dotted eighth.75, eighth.5, eighth triplet1/3, sixteenth.25. No original feedback/wet dry/reverb/plugin identity established. Mixed HPSS attacks are proxy, spectral clusters not specific kicks/snares. 512ms FFT smears short notes. No claims exact drum sample or original velocity. Distinguish 23,852 early attack candidates vs19,578 final proxy vs16,997 isolated drum attacks; algorithms differ.
Synthetic benchmark: raw truth100,pred215,match98, precision45.58%, recall98%, F1 .62222, mean onset error5.9346ms; spectral gate pred193,match98,precision50.78%,recall98%,F1 .66894; strict velocity45/duration100ms pred169,match94,precision55.62%,recall94%,F1 .69888. Beat truth48,pred50,match47 F1 .95918 timing8.7234ms; downbeat truth13,pred14,match12 F1 .88889 timing10ms. Note tolerance100ms equal pitch, beat70ms. No offset or actual real-track score. Triad restricted48/48 vs unrestricted6/48 (same synthetic fixture, not independent generalization); false extensions caused by harmonic partials. Controlled echo450ms amplitude ratio.55,.3025 second; manual repeats confound. Isolated attacks24 truth/36 pred/24match F1 .8, 11.25ms; tonal bed24/39/24 F1 .7619,10.42ms. Bass fixture255 interior frames two ridge methods agree; not dense mix validation. Stem review55Hz/3 attacks passed; support75% bass3123/5133, other18674/19430, vocals9559/10600; not accuracy. Integrated total35163 candidates;16997 attacks;220 echo candidates incl24 off-grid; 0 alt notes initial. Exact JSON included. Compare next MT3 benchmarks to existing baseline and check per-instrument/offset quality with held-out fixtures and ears. No overclaim “exact exact” if unresolved.

## Tools and source links carried from discussion (not freshly web-verified during archive)
https://github.com/openmirlab/mt3-infer (actual installed upstream commit in final evidence); https://github.com/mimbres/YourMT3 (upstream documentation earlier cited for Transformers4.43.4); https://www.sonicvisualiser.org/; https://sonicvisualiser.org/tony/ (pYIN); https://github.com/nomadkaraoke/python-audio-separator (RoFormer alternative); https://www.vamp-plugins.org/download.html (Chordino/Vamp); https://download.pytorch.org/whl/cu124 ; https://download.pytorch.org/whl/cu126 ; https://pypi.org/simple ; https://setuptools.pypa.io/en/latest/pkg_resources.html (warning in actual log). Earlier web citation handles not durable URLs, do not reconstruct unknown source pages. Professional samples/license research in drum package and library Drum_and_Foley_Sources.md; verify current license and availability before use. No new web research needed for archive.
