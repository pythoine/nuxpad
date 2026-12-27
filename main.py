#!/usr/bin/env python3
import sys

from nuxpad2 import __version__


def main():
    if "--version" in sys.argv[1:]:
        print(f"Nuxpad {__version__}")
        return 0

    from nuxpad2.source.nuxpad import main as run_editor

    return run_editor()


if __name__ == "__main__":
    sys.exit(main())
