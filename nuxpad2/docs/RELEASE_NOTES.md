# Nuxpad 2.4.0

Architectural consolidation, based directly on 2.3.7.

- Dedicated `source/appearance.py` for shell palettes, Retro style, dialog and combo appearance, asset discovery and the shared live-window registry.
- LinSpectacles stylesheet names and separate Chicago95 and Raleigh stylesheet directories. Shared Chicago95 control decorations retain original provenance.
- Remove the unreachable Breeze-only AppImage theme branch and the permanently enabled experiment flag. Active AppImage resource lookup, host process environment cleanup and portable entrypoints remain.
- Preserve all ten Editor Colours, F8 cycling, application appearance declarations, original artwork, editor behaviour and configuration compatibility.

Native Linux and Windows runtime acceptance remains required.
