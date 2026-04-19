from types import SimpleNamespace

import app as app_module


def test_is_dev_runtime_enabled_accepts_common_truthy_values():
    assert app_module.is_dev_runtime_enabled("1") is True
    assert app_module.is_dev_runtime_enabled("true") is True
    assert app_module.is_dev_runtime_enabled("ON") is True


def test_is_dev_runtime_enabled_rejects_empty_and_zero():
    assert app_module.is_dev_runtime_enabled(None) is False
    assert app_module.is_dev_runtime_enabled("") is False
    assert app_module.is_dev_runtime_enabled("0") is False


def test_should_auto_boot_demo_only_in_dev_mode_without_user():
    assert app_module.should_auto_boot_demo(None, dev_mode=True) is True
    assert app_module.should_auto_boot_demo("demo", dev_mode=True) is False
    assert app_module.should_auto_boot_demo(None, dev_mode=False) is False


def test_should_show_auth_page_for_formal_users_only():
    assert app_module.should_show_auth_page(None, dev_mode=False) is True
    assert app_module.should_show_auth_page("alice", dev_mode=False) is False
    assert app_module.should_show_auth_page(None, dev_mode=True) is False


def test_main_renders_auth_before_main_shell_for_formal_users(monkeypatch):
    calls = []
    fake_st = SimpleNamespace(
        session_state={"user": None, "dev_mode": False},
        title=lambda *args, **kwargs: calls.append("title"),
    )

    monkeypatch.setattr(app_module, "st", fake_st)
    monkeypatch.setattr(app_module, "_inject_theme", lambda: calls.append("theme"))
    monkeypatch.setattr(app_module, "should_auto_boot_demo", lambda user, dev_mode: False)
    monkeypatch.setattr(app_module, "should_show_auth_page", lambda user, dev_mode: True)
    monkeypatch.setattr(app_module, "auth_view", lambda: calls.append("auth"))

    app_module.main()

    assert calls == ["theme", "auth"]
