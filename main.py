"""PayFlow entry point.

    python3 main.py          -> interactive menu (data saved in data/transactions.json)
    python3 main.py demo     -> automatic demo of all features (in memory)
    python3 main.py web      -> web dashboard: starts the server and opens the browser
    python3 main.py api      -> start the REST API on http://127.0.0.1:8000
"""
import sys

from payflow.bootstrap import build_service


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "cli"
    if mode == "demo":
        from payflow.presentation.demo import run_demo
        run_demo(build_service("memory"))
    elif mode in ("web", "api"):
        from payflow.presentation.api import run_api
        port = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
        run_api(build_service("json"), port=port, open_browser=(mode == "web"))
    elif mode == "cli":
        from payflow.presentation.cli import run_cli
        run_cli(build_service("json"))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
