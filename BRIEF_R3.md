# P146 Final Review Brief r3 (Gemini Neon High, parent serializes)

Round 3 after r2 REVISE (same conversation). 10 flat files, no zip:
BRIEF_R3.md, paper.pdf, paper.tex.txt, RESULTS.md, AUDIT_R2.md,
RECORDS.md, PROTOCOLS.md, VERIFY_AND_SUMMARIES.md, SCRIPTS.md,
aur_optdepends_check.py.

All r2 findings addressed, no outcome/gate/headline changed
(pilot F 3/36; main F 22/240, 9.2%, Wilson 6.13%-13.49%
model-based reordering uncertainty, frozen frame only; N 218,
U 0, conclusive 240/240; 608 optdepends, 25 unresolved):
- C1 paper.pdf rebuilt (3 pp): build_pdf.py now strips math/LaTeX
  markup (verified via pdftotext: no $, \texttt, ##), summary
  table and References added. Still plain rendering, not
  pdflatex (no TeX engine, tectonic bundle HTTP 403) — flag if
  that alone blocks PASS. paper.tex.txt attached verbatim.
- C2 distinct unresolved names 27 -> 26 (python-pymic in both
  pilot and main); audit_r2.py uses set union, AUDIT_R2.json/.md
  regenerated, RESULTS.md/paper.tex corrected.
- C3 audit independence disclosed honestly in RESULTS.md,
  AUDIT_R2.md, paper: main recount rebuilds arm sets with a
  separate regex but reuses run.parse_entry for optdepends heads;
  audit_r2.py negative recount uses its own parser.
- H1 VERIFY_AND_SUMMARIES.md merges verbatim test_cli.py (now
  8 tests), verify.py (11/11 rerun), pilot/main summary.json,
  AUDIT_R2.json. SCRIPTS.md merges run.py, main_run.py,
  audit_r2.py, build_pdf.py verbatim.
- H2 PackageBase: main 240 units/239 bases (only beats-oss
  repeats, both N), 22 F/22 bases, base-level 22/239 (9.2%);
  pilot+main 25/275.
- H3 strict parser drops 603 provides (506 AUR + 97 official),
  disclosed in CLI docstring and paper; CLI gained
  --loose-provides; exit 0 for F/N, 2 input errors only;
  %REPLACES% not a provider.
- H4 prior_names: 384 excluded names frozen verbatim in run.py
  with SHA-256 91f5e184... (sorted newline-joined), so reruns
  reproduce the 1,885 frame on any machine.
- M2 terminology: hash-order positions 37-276, not ranks
  (frozen PROTOCOLS.md wording unchanged, noted as such).

Review independently, verify external facts with live browsing
(URL + read date) or mark unverified, findings by severity, end
with exactly one line:
FINAL_VERDICT: PASS / REVISE / FAIL

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。
