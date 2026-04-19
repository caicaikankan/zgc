import app as app_module


def test_prompt_tool_hidden_in_normal_mode():
    assert app_module.get_prompt_tool_mode(dev_mode=False, opened=False) == "hidden"
    assert app_module.get_prompt_tool_mode(dev_mode=False, opened=True) == "hidden"


def test_prompt_tool_launcher_and_panel_in_dev_mode():
    assert app_module.get_prompt_tool_mode(dev_mode=True, opened=False) == "launcher"
    assert app_module.get_prompt_tool_mode(dev_mode=True, opened=True) == "panel"
