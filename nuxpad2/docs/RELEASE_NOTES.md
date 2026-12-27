# Nuxpad 2.4.2

AppStream release-date corrective, based directly on 2.4.1.

- Declare the actual source release date (2026-12-25) in the component manifest so Factory 10X-05 generates a dated AppStream release even without a separate date argument.
- No other metadata or application behaviour changes beyond version and release bookkeeping.

Native Linux AppImage and Windows EXE acceptance remains required.

---

# Nuxpad 2.4.1

Surgical universal factory compatibility and public branding correction, based directly on 2.4.0.

- Nuxpad is the public name; the component ID, internal package, executable, desktop/AppStream identities and preference locations remain unchanged.
- Canonical root launcher reports the version without GUI dependencies.
- Common metadata, existing smoke probe, root licence and source integrity follow the universal source contract.
- No editor, appearance, resource, or artwork modifications beyond the approved display-name correction.

Native Linux AppImage and Windows EXE acceptance remains required.

---

# Nuxpad 2.4.0

Architectural consolidation, based directly on 2.3.7.

- Dedicated `source/appearance.py` for shell palettes, Retro style, dialog and combo appearance, asset discovery and the shared live-window registry.
- LinSpectacles stylesheet names and separate Chicago95 and Raleigh stylesheet directories. Shared Chicago95 control decorations retain original provenance.
- Remove the unreachable Breeze-only AppImage theme branch and the permanently enabled experiment flag. Active AppImage resource lookup, host process environment cleanup and portable entrypoints remain.
- Preserve all ten Editor Colours, F8 cycling, application appearance declarations, original artwork, editor behaviour and configuration compatibility.

Native Linux and Windows runtime acceptance remains required.
