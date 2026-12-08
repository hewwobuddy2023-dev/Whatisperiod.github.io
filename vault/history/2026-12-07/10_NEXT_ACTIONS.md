> HISTORICAL — superseded where inconsistent with current decisions.

# Prioritized continuation plan
**Immediate on migration**: load archive, acknowledge scope and wait if no new request. Do not initiate composition, install software or rerun analysis merely because archive loaded.

| Priority | Task | Dependency / acceptance |
|---|---|---|
| Immediate | Inspect regenerated Reference_Final_Evidence.zip when user uploads | Compare to preserved failed 118-entry ZIP; CRC, validation.json, installed versions, both benchmarks, model-specific MIDI/CSV counts and hashes. No inference success claim solely from “going one by one”. |
| High | If one model fails, repair only precise failure | Actual latest logs, preserve checkpoint and existing output; single-line command or one consolidated tested script. If remaining model sufficient, continue evidence work and document limitation. |
| High | Evaluate independent model accuracy | Compare pitch/onset precision/recall/F1, offset error, instrument/drum accuracy, held-out fixtures; .40 F1 floor only gate. Reject low quality rather than automatically trust. |
| High | Cross-check all 22 references | Merge raw, spectral, alternate models, actual stems/excerpts; prioritize high-impact disagreement, exact timestamp, pitch, duration, rhythm, confidence, harmony, phrase recurrence. Do not overwrite raw data. |
| High | Manual musical verification | Local Review_Local.html can play stems vs 8s piano roll; export annotations where needed, source hash/timestamp. Use available excerpts here first. Distinguish evidence and inference. |
| High | Produce reference-by-reference musical knowledge base | Each track: keys/sections, note candidates, voicings/inversions, rhythm and microtiming, instrument roles, repetition/variation, bass-kick, effects hypotheses, confidence + unresolved alternatives. No impossible guarantees. |
| High | Agree research completion gate | User must approve transition to production. Meaningful understanding and high-confidence representative passages, remaining unknowns explicitly logged; don't endlessly overengineer. |
| Requires user approval | Resume original song development | Use current V2 MIDI/WAV/stems, preserve original FLP; clean first-section sub, dark hypnotic second section, changed key, hard switch, standalone instrumental; specific key/tempo selected by audition and approval. |
| Requires user approval | Finish full arrangement/mix/master | User executes FL manually, compare references without copying, exact instructions, test mix headroom, translation and final export. No publishing/spending. |
| Optional | Branding, additional software or sample acquisition | Only if requested, verify license/current docs. |

Do not restart completed first-pass processing or ask user to re-upload accessible data. No background promises. If file link fails, use Library with explicit request or file references. One-line PowerShell only. New outputs should distinguish execution verification and musical verification. Keep current scope hold in all subsequent handoffs.
