# Nuxpad 2 cross-platform architecture

Nuxpad 2.4.0 uses a shared PyQt6 application and appearance implementation:

```text
nuxpad2/source/nuxpad.py
nuxpad2/source/appearance.py
```

The project-root `main.py` is the canonical Portable entrypoint on every platform.

Linux preferences:

```text
~/.config/brunonlinespace/nuxpad2/nuxpad.json
```

Windows preferences:

```text
%APPDATA%\brunonlinespace\Nuxpad2\nuxpad.json
```

The same four window-scoped shell appearances are used on Linux and Windows, including bundled runtimes. The historical Breeze-only AppImage theme engine is retired; AppImage resource lookup and host-process environment handling remain supported. Native choosers remain host-native.
