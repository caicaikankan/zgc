from pathlib import Path

import run_app


def test_ensure_streamlit_runtime_creates_prompt_free_files(tmp_path):
    streamlit_dir = run_app.ensure_streamlit_runtime(tmp_path)

    credentials = streamlit_dir / "credentials.toml"
    config = streamlit_dir / "config.toml"

    assert credentials.exists()
    assert config.exists()
    assert 'email = ""' in credentials.read_text(encoding="ascii")
    assert "gatherUsageStats = false" in config.read_text(encoding="ascii")


def test_build_streamlit_argv_includes_port_and_extra_args():
    argv = run_app.build_streamlit_argv(
        Path("app.py"),
        port=8600,
        extra_args=["--server.headless", "true"],
    )

    assert argv == [
        "streamlit",
        "run",
        "app.py",
        "--server.port",
        "8600",
        "--server.headless",
        "true",
    ]


def test_normalize_extra_args_strips_separator():
    assert run_app.normalize_extra_args(["--", "--server.headless", "true"]) == [
        "--server.headless",
        "true",
    ]
    assert run_app.normalize_extra_args(["--theme.base", "dark"]) == [
        "--theme.base",
        "dark",
    ]


def test_windows_double_click_launcher_targets_run_app():
    launcher = Path("launch_app.bat")
    content = launcher.read_text(encoding="utf-8")

    assert "run_app.py" in content
    assert ".venv\\Scripts\\python.exe" in content
    assert "py run_app.py" in content
    assert 'set "ZGC_DEV_MODE=0"' in content


def test_set_runtime_mode_sets_formal_mode_by_default(monkeypatch):
    monkeypatch.delenv("ZGC_DEV_MODE", raising=False)

    run_app.set_runtime_mode()

    assert run_app.os.environ["ZGC_DEV_MODE"] == "0"


def test_set_runtime_mode_can_enable_dev_mode(monkeypatch):
    monkeypatch.delenv("ZGC_DEV_MODE", raising=False)

    run_app.set_runtime_mode(dev_mode=True)

    assert run_app.os.environ["ZGC_DEV_MODE"] == "1"


def test_parse_args_supports_dev_flag():
    args = run_app.parse_args(["--port", "8601", "--dev", "--", "--server.headless", "true"])

    assert args.port == 8601
    assert args.dev is True
    assert args.streamlit_args == ["--", "--server.headless", "true"]
