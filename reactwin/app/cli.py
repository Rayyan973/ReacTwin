"""Start Streamlit with the installed dashboard."""

import sys
from pathlib import Path

from streamlit.web import cli


def main() -> None:
    app = Path(__file__).with_name("main.py")
    sys.argv[1:1] = ["run", str(app)]
    cli.main()
