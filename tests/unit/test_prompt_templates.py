from prompt_templates import get_prompt_templates
from task_manager import DEFAULT_CATEGORIES


def test_prompt_templates_structure_and_values():
    templates = get_prompt_templates()
    assert len(templates) >= 3
    for t in templates:
        assert {"title", "description", "category", "quadrant"} <= set(t.keys())
        assert isinstance(t["title"], str) and t["title"]
        assert isinstance(t["description"], str)
        assert t["category"] in DEFAULT_CATEGORIES
        assert t["quadrant"] in (1, 2, 3, 4)
