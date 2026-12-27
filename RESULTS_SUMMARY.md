# P146 Results Summary

Orphaned AUR packages whose declared `optdepends` name resolves
nowhere (AUR names/provides + official core/extra/multilib
names/provides), frozen 2026-12-27 snapshot, prior AUR study
names excluded (384).

- Pilot: F 3/36, N 33, U 0, conclusive 36/36, controls 12/12,
  replay 6/6, additional pool 1,849 → GO (F exactly at gate).
- Main (hash-order positions 37–276, no pooling): **F 22/240 (9.2%)**, N 218,
  U 0, conclusive 240/240, bounds [22/240, 22/240], Wilson 95%
  6.13%–13.49% (model-based reordering uncertainty, frozen frame
  only). 608 supported optdepends, 25 unresolved. Independent
  audit recount 22/22 F units agree. All main gates pass.
- CLI aggregate census over the same snapshot including excluded
  names: 182/1,936 orphan declarants (9.4%), descriptive only.

Limitations: presence only, version constraints unassessed;
unofficial-repo-only names count unresolved; single-day snapshot;
script-assisted non-blind audit; mechanism known anecdotally,
contribution is frozen-frame prevalence + checker. Full detail:
study/RESULTS.md.

r2 audit: 1,885+51=1,936 reconciled; groups/loose-provides/
PackageBase expansion flips 0/276; all 251 N units recounted
(604 entries, 0 failures). See AUDIT_R2.md, RECORDS.md,
paper/paper.pdf. Final-review r2 pack: handoff/final-review-r2/
(10 flat files, no zip).
