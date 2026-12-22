"""Start TriageFlow.

    python main.py         desktop app
    python main.py --cli   console app
"""

import os
import sys

import storage
from sample_data import build_sample_hospital


def open_hospital():
    if os.path.exists(storage.DATA_FILE):
        return storage.load()
    return build_sample_hospital()


def main():
    try:
        hospital = open_hospital()
    except (OSError, ValueError, KeyError, TypeError) as error:
        sys.exit(f"Could not read {storage.DATA_FILE}\nReason: {error!r}\n"
                 "Fix, rename or delete that file, then start the app again.")

    if "--cli" in sys.argv:
        import cli
        cli.run(hospital)
        return
    try:
        import gui
    except ImportError:
        sys.exit("The desktop app needs Tkinter, which this Python does not have.\n"
                 "Use the console app instead: python main.py --cli")
    gui.run(hospital)


if __name__ == "__main__":
    main()
