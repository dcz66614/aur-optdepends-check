# P146 Results — orphaned AUR optdepends resolving nowhere

Pilot GO, main PASS. No Codex used (deterministic scripts), no
Gemini sent by this agent (handoff pack prepared for parent to
serialize), no GitHub push.

## Mechanism
An orphaned AUR package (Maintainer null) declares an `optdepends`
entry whose name resolves nowhere: not an AUR name, not in AUR
provides, not an official core/extra/multilib name, not in
official provides. Optional dependencies are never validated on
build/install, so renamed/deleted optional dependencies rot
silently and the advertised optional feature is uninstallable.

## Frozen frame
One snapshot 2026-12-27: AUR extended metadata (131,842 records,
SHA-256 424a3050…) + official core/extra/multilib DBs (hashes in
summary.json). Inventory: AUR names 131,842; AUR provides 49,804;
official names 15,846; official provides 7,440. Prior AUR study
names excluded (384 names from P129–P132 pilot + P132 main units).
Orphan optdepends declarants after exclusion: 1,885; additional
pool after pilot: 1,849. Estimand is this frozen snapshot only,
not AUR-wide prevalence over time. A name available only in an
unofficial repository counts as unresolved (disclosed).
Version constraints on optdepends are not assessed (presence only).

## Pilot (protocol SHA-256 0e2e7aa7…, frozen before outcomes)
- **F 3/36, N 33, U 0, conclusive 36/36, bounds [3/36, 3/36]**
- 96 supported optdepends, 3 unresolved.
- F units: python-pyfr (`python-pymic`), neovim-noice-git
  (`tree-sitter-markdown-inline`), android-x86-64-prrte
  (`android-x86-64-openssh`).
- Controls 12/12, replay 6/6 exact, additional pool 1,849.
- Gates F>=3, conclusive>=33, additional>=240 all pass (F exactly
  at threshold) → GO.

## Main (protocol SHA-256 cd8bd68c…, hash-order positions 37–276, no pooling)
- **F 22/240 (9.2%), N 218, U 0, conclusive 240/240,
  bounds [22/240, 22/240]**
- Wilson 95% interval 6.13%–13.49%, labelled model-based
  reordering uncertainty over the frozen frame, not sampling
  error of a census and not AUR-wide prevalence.
- 608 supported optdepends, 25 unresolved across 22 F units.
- Gates: eligible 240/240, conclusive>=228, F>=12, controls
  12/12, replay 6/6 exact, audit recount 22/22 F units agree arm-by-arm (arm sets rebuilt
  with a separate name regex, but OptDepends head parsing reuses
  run.parse_entry — not a fully independent parser; disclosed r3.
  audit_r2.py's negative recount uses its own entry parser), HTTP 429 = 0 (no live requests).
- Examples: ocrfeeder-git (`gocr`), dublin-traceroute
  (`python2-pygraphviz`, legacy python2 naming),
  windows10-gtk-theme-git and gtk3-demos-git
  (`gnome-themes-standard`, renamed upstream),
  lib32-clang-minimal-git (`clang-miminal-git`, apparent typo),
  pantheon-qq-common (3 unresolved). Full list in
  main/raw/main_units.json and main/raw/audit.json.
- Disclosure: the pilot script computed classes in memory for
  all declarants during selection; only pilot outcomes were
  printed/persisted and no main outcome was inspected before
  the main protocol freeze (recorded in MAIN_PROTOCOL.md).

## Consistency check (descriptive, not headline)
The establishment CLI run in aggregate mode over the same
snapshot, including prior-study names the study excluded, counts
all 1,936 orphan declarants: F 182/1,936 (9.4%), consistent with
the frozen main sample. This census is a smoke test of the CLI,
not the study estimand.

## Limitations
Presence only (version constraints unassessed); unofficial-repo
availability counts as unresolved; snapshot is a single day;
audit recount is script-assisted and non-blind; mechanism is
known anecdotally (AUR renders unresolved optdepends in red) —
the contribution is the frozen-frame prevalence measurement and
the checker, not mechanism discovery. Contrast P129: required
AUR dependencies 0/36 confirmed missing, consistent with
install-time validation that optdepends never receive.

## r2 audit (post final-review r1 REVISE)
See establishment AUDIT_R2.md: 1,885 + 51 excluded orphaned
declarants = 1,936 census exactly; no unresolved name is a
group/loose-provides/PackageBase name and expanded universes
flip 0/276 sampled units; all 251 N units recounted
(604 entries, 0 failures); no sampled unit has an unsupported
entry; freeze hashes recomputed and match. paper.pdf built
(plain rendering of paper.tex; no TeX engine in environment,
tectonic bundle download returned HTTP 403).

## r3 audit (post final-review r2 REVISE)
- Distinct unresolved pilot/main names corrected 27 -> **26**
  (python-pymic occurs in both pilot and main; audit_r2.py now
  takes the set union and AUDIT_R2.json/.md were regenerated).
  No class, gate or headline changed.
- PackageBase clustering: main 240 units / 239 distinct
  PackageBases (only beats-oss repeats, both N), 22 F units /
  22 distinct F PackageBases, PackageBase-level rate 22/239
  (9.2%); pilot 3/36 bases; pilot+main 25/275.
- Strict ENTRY_RE drops 603 provides names on this snapshot
  (506 AUR + 97 official); loose-provides expansion flips 0/276
  sampled units. CLI now has --loose-provides and discloses this
  plus exit codes (0 for F and N, 2 input errors only) in its
  docstring; %REPLACES% is not a provider.
- prior_names(): the 384 excluded names are frozen verbatim in
  run.py (SHA-256 91f5e184... of the sorted newline-joined list;
  establishment prior_excluded_names.txt), so reruns reproduce
  the 1,885 frame anywhere instead of silently globbing to an
  empty exclusion set (1,936).
- Terminology: hash-order positions 37-276, not ranks (frozen
  protocol wording unchanged).
- paper.pdf rebuilt with fixed build_pdf.py (no raw LaTeX/math
  markup), summary table and References added; still a plain
  rendering, not pdflatex (no TeX engine; tectonic bundle 403).
