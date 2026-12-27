# aur-optdepends-check

Check whether AUR `optdepends` names resolve anywhere, using
supplied snapshot files only (no network): the AUR extended
metadata gzip plus official core/extra/multilib `.db` files.
A name resolves if it is an AUR package name, an AUR provides
name, an official package name, or an official provides name.
Version constraints are parsed but not assessed (presence only).
Missing or corrupt inputs fail closed with exit code 2.

## Usage

Single package:

    python3 src/aur_optdepends_check.py \
      --aur-meta packages-meta-ext-v1.json.gz \
      --official-db core.db --official-db extra.db \
      --official-db multilib.db \
      --package python-pyfr

Aggregate over orphaned declarants (Maintainer null):

    python3 src/aur_optdepends_check.py \
      --aur-meta packages-meta-ext-v1.json.gz \
      --official-db core.db --official-db extra.db \
      --official-db multilib.db \
      --orphans

Output is JSON. Class F = at least one supported optdepend name
resolves nowhere; N = all resolve; NOT_DECLARANT = no supported
optdepends entries. Unsupported entries are counted, not guessed.

## Study

P146 measured orphaned AUR optdepends declarants in a frozen
2026-12-27 snapshot: pilot F 3/36, main F 22/240 (9.2%, Wilson
95% 6.13%–13.49% as model-based reordering uncertainty over the
frozen frame). See RESULTS_SUMMARY.md and paper/paper.tex.
A name available only in an unofficial repository counts as
unresolved. Tests: `python3 -m unittest discover -s tests`.
