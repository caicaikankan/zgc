from datetime import date

import natural_language_tasks as nlt


def test_parse_natural_task_line_examples():
    base = date(2026, 4, 18)

    movie = nlt.parse_natural_task_line("4月22日13点，看电影，重要不紧急", base_date=base)
    assert movie.title == "看电影"
    assert movie.category == "生活"
    assert movie.quadrant == 2
    assert movie.priority == "中"
    assert movie.due_at.year == 2026
    assert movie.due_at.month == 4
    assert movie.due_at.day == 22
    assert movie.due_at.hour == 13
    assert movie.due_at.minute == 0

    meeting = nlt.parse_natural_task_line("4月28日9点，开会，重要紧急", base_date=base)
    assert meeting.category == "工作"
    assert meeting.quadrant == 1
    assert meeting.priority == "高"

    expo = nlt.parse_natural_task_line("5月1日全天，去漫展，不重要不紧急", base_date=base)
    assert expo.category == "生活"
    assert expo.quadrant == 4
    assert expo.priority == "低"
    assert expo.is_all_day is True
    assert expo.due_at.hour == 23
    assert expo.due_at.minute == 59


def test_parse_natural_task_lines_collects_errors():
    parsed, errors = nlt.parse_natural_task_lines(
        "4月22日13点，看电影，重要不紧急\n格式不对\n5月1日全天，去漫展，不重要不紧急",
        base_date=date(2026, 4, 18),
    )
    assert len(parsed) == 2
    assert len(errors) == 1
    assert "第 2 行" in errors[0]


def test_parse_natural_task_line_rolls_to_next_year_when_date_passed():
    parsed = nlt.parse_natural_task_line("1月2日9点，开会，重要紧急", base_date=date(2026, 4, 18))
    assert parsed.due_at.year == 2027


def test_examples_text_contains_requested_samples():
    assert "4月22日13点，看电影，重要不紧急" in nlt.NATURAL_TASK_EXAMPLES_TEXT
    assert "4月28日9点，开会，重要紧急" in nlt.NATURAL_TASK_EXAMPLES_TEXT
    assert "5月1日全天，去漫展，不重要不紧急" in nlt.NATURAL_TASK_EXAMPLES_TEXT
