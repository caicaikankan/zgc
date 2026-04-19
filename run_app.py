from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Iterable, List, Sequence


PROJECT_ROOT = Path(__file__).resolve().parent
APP_PATH = PROJECT_ROOT / "app.py"


def ensure_streamlit_runtime(project_root: Path) -> Path:
    streamlit_dir = project_root / ".streamlit"
    streamlit_dir.mkdir(parents=True, exist_ok=True)

    credentials_path = streamlit_dir / "credentials.toml"
    if not credentials_path.exists():
        credentials_path.write_text('[general]\nemail = ""\n', encoding="ascii")

    config_path = streamlit_dir / "config.toml"
    if not config_path.exists():
        config_path.write_text("[browser]\ngatherUsageStats = false\n", encoding="ascii")

    return streamlit_dir


def configure_streamlit_environment(project_root: Path) -> Path:
    streamlit_dir = ensure_streamlit_runtime(project_root)
    project_root_str = str(project_root)
    os.environ["HOME"] = project_root_str
    os.environ["USERPROFILE"] = project_root_str
    os.environ["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"
    return streamlit_dir


def set_runtime_mode(*, dev_mode: bool = False) -> None:
    os.environ["ZGC_DEV_MODE"] = "1" if dev_mode else "0"


def build_streamlit_argv(
    app_path: Path,
    *,
    port: int = 8501,
    extra_args: Iterable[str] | None = None,
) -> List[str]:
    argv = ["streamlit", "run", str(app_path), "--server.port", str(port)]
    if extra_args:
        argv.extend(list(extra_args))
    return argv


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Launch the ZGC App without the first-run Streamlit email prompt."
    )
    parser.add_argument("--port", type=int, default=8501, help="Streamlit server port.")
    parser.add_argument(
        "--dev",
        action="store_true",
        help="Launch in developer demo mode with internal demo data enabled.",
    )
    parser.add_argument(
        "streamlit_args",
        nargs=argparse.REMAINDER,
        help="Additional arguments forwarded to Streamlit.",
    )
    return parser.parse_args(argv)


def normalize_extra_args(args: Sequence[str]) -> List[str]:
    if args and args[0] == "--":
        return list(args[1:])
    return list(args)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    configure_streamlit_environment(PROJECT_ROOT)
    set_runtime_mode(dev_mode=bool(args.dev))
    extra_args = normalize_extra_args(args.streamlit_args)
    sys.argv = build_streamlit_argv(APP_PATH, port=args.port, extra_args=extra_args)

    from streamlit.web import cli as stcli

    return stcli.main()


if __name__ == "__main__":
    raise SystemExit(main())
