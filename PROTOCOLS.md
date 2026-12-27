# P146 frozen protocols + novelty (verbatim, hashes in AUDIT_R2.md)


---

## PILOT_PROTOCOL.md

# P146 Pilot Protocol (frozen 2026-12-27, before any outcome)

Mechanism: an orphaned AUR package (Maintainer null in the AUR
metadata snapshot) declares an `optdepends` entry whose package
name resolves nowhere: not an AUR package name, not in any AUR
`provides`, not an official core/extra/multilib package name, and
not in any official `provides`. Optional dependencies are never
validated when the declaring package is built or installed, so a
renamed/deleted optional dependency rots silently; the advertised
optional feature becomes uninstallable and no maintainer remains
to notice. Static metadata only; no package code executed, no
PKGBUILD fetched.

Frame: one snapshot of https://aur.archlinux.org/packages-meta-ext-v1.json.gz
plus official core.db / extra.db / multilib.db from
https://geo.mirror.pkgbuild.com/<repo>/os/x86_64/<repo>.db, all
downloaded once, SHA-256 recorded, and reused for classification
and replay. Estimand is this frozen snapshot only.

Declarant: Maintainer is null, and OptDepends contains >=1
supported entry. Supported entry: after stripping, the head
(text before the first ": " description separator, or the whole
string) matches ^[a-z0-9][a-z0-9@._+-]*((>=|<=|=|>|<)[^:\s]+)?$
(name plus optional version constraint; presence of the name is
the estimand, constraint satisfiability is not assessed).
Unsupported entries are ignored and counted.

Exclusions: every package name in the P129/P130/P131/P132 pilot
unit files and the P132 main unit files (prior AUR pilots), so no
unit is reused across studies.

Selection: declarants in SHA-256 hash order of
"p146-aur-orphan-optdepends-v1:<name>@<version>"; pilot = first
36; additional pool = remaining declarants (must be >=240 for GO).

Classification per pilot unit:
- F (confirmed): >=1 supported optdepend name absent from the
  full inventory (AUR names + AUR provides names + official
  names + official provides names; provides entries reduced to
  their name part the same way).
- N: every supported optdepend name resolves in the inventory.
- U: unit record cannot be parsed/classified from the snapshot.

Gates (all required for GO): F >= 3/36; conclusive (F+N) >= 33/36;
additional pool >= 240; synthetic controls all pass; replay of
the first 6 pilot units from the saved snapshot files reproduces
class and unresolved-name list exactly. No pooling of pilot into
any main study; no rescue, no rule changes after outcomes.
Amendments only if outcome-blind and recorded in AMENDMENTS.md.

Disclosure: a name available only in an unofficial repository
counts as unresolved; self-references resolve (own name is in
AUR names). Version constraints on optdepends are not assessed.

---

## MAIN_PROTOCOL.md

# P146 Main Protocol (frozen 2026-12-27, after pilot GO, before main outcomes are inspected)

Pilot result (separate, not pooled): F 3/36, N 33, U 0,
conclusive 36/36, additional pool 1,849, controls 12/12,
replay 6/6. GO gates all passed exactly at the F threshold.

Main sample: ranks 37-276 (next 240) of the same frozen
declarant hash order from the same snapshot files as the pilot
(AUR metadata + core/extra/multilib DBs, SHA-256 in
../summary.json). No overlap with pilot, no pooling. The pilot
script computed classes in memory for all declarants while
selecting; only pilot outcomes were printed or persisted, and no
main outcome was inspected before this freeze. That is disclosed
here rather than hidden.

Definitions, supported-entry parsing, inventory, exclusions, and
disclosures are identical to ../PILOT_PROTOCOL.md.

Gates (all required): eligible 240/240 classified from snapshot;
conclusive (F+N) >= 228/240; confirmed F >= 12/240; controls
12/12; replay of first 6 main units from saved snapshot files
exact (class + unresolved list); audit of every F unit by an
independent recount path (separate parsing code re-deriving
inventory membership per unresolved name, arm by arm) with
100% agreement; HTTP 429 count = 0 (no live requests in main).

Reporting: F/240 with Wilson 95% interval labelled as
model-based reordering uncertainty over the frozen frame, not
AUR-wide prevalence and not sampling error of a census.
Finite-pool context: 240 of 1,849 additional declarants.
Bounds [F/240, (F+U)/240]. Pilot reported separately.

---

## NOVELTY.md

# P146 Novelty check (2026-12-27, before outcomes)

Web search: "AUR optdepends nonexistent package audit orphaned
packages broken optional dependencies prevalence" (read 2026-12-27).

Found: mechanism known anecdotally — AUR pages display unresolved
optdepends in red and users ask why (Arch forum thread, 2017,
https://bbs.archlinux.org/viewtopic.php?pid=1723687); orphaned AUR
packages (no maintainer) are a documented, large population
(~14k orphans reported Dec 2026). Required-dependency presence in
AUR was measured by our own P129 (0/36 confirmed, general frame;
optional declarations were a subcount only, 37/37 resolved, not
orphan-restricted, not the estimand).

Not found (non-exhaustive): any frozen-frame prevalence measurement
of orphaned AUR packages whose declared `optdepends` name resolves
nowhere (AUR names + AUR provides + official core/extra/multilib
names + provides). Optional dependencies are never validated by
pacman/makepkg installation of the declaring package, unlike
required dependencies (P129's null result is consistent with that
validation asymmetry); a rotted optdepend name silently makes the
advertised optional feature uninstallable, with no signal to a
maintainer who no longer exists.

Scoped claim: prevalence among orphaned optdepends declarants in
the frozen AUR metadata snapshot only. Not AUR-wide prevalence,
not a claim the mechanism is new, not a claim about unofficial
repositories (a name available only in an unofficial repo counts
as unresolved under this estimand and is disclosed as such).
