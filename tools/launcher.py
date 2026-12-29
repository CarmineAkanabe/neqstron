"""Entry point used by PyInstaller to build the standalone executable."""
import sys

from neqstron.cli import main

if __name__ == "__main__":
    sys.exit(main())