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
