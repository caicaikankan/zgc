from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import re
from typing import List, Optional, Sequence, Tuple


NATURAL_TASK_EXAMPLES: Sequence[str] = (
    "4月22日13点，看电影，重要不紧急",
    "4月28日9点，开会，重要紧急",
    "5月1日全天，去漫展，不重要不紧急",
)

NATURAL_TASK_EXAMPLES_TEXT = "\n".join(NATURAL_TASK_EXAMPLES)

_LINE_RE = re.compile(
    r"^\s*"
    r"(?:(?P<year>\d{4})年)?\s*"
    r"(?P<month>\d{1,2})月"
    r"(?P<day>\d{1,2})日"
    r"\s*(?P<time>[^，,]+)?"
    r"\s*[，,]\s*"
    r"(?P<title>[^，,]+?)"
    r"\s*[，,]\s*"
    r"(?P<quadrant>[^，,]+?)"
    r"\s*$"
)


@dataclass(frozen=True)
class ParsedNaturalTask:
    raw_text: str
    title: str
    category: str
    quadrant: int
    due_at: datetime
    priority: str
    is_all_day: bool = False
    description: str = ""


def _normalize_quadrant_text(text: str) -> int:
    normalized = re.sub(r"\s+", "", text or "")
    mapping = {
        "重要紧急": 1,
        "重要且紧急": 1,
        "紧急重要": 1,
        "紧急且重要": 1,
        "重要不紧急": 2,
        "重要但不紧急": 2,
        "重要且不紧急": 2,
        "不重要紧急": 3,
        "不重要但紧急": 3,
        "不重要且紧急": 3,
        "紧急不重要": 3,
        "紧急但不重要": 3,
        "不重要不紧急": 4,
        "不重要但不紧急": 4,
        "不重要且不紧急": 4,
    }
    if normalized not in mapping:
        raise ValueError(f"无法识别象限：{text}")
    return mapping[normalized]


def _priority_from_quadrant(quadrant: int) -> str:
    return {1: "高", 2: "中", 3: "中", 4: "低"}[quadrant]


def infer_task_category(title: str) -> str:
    text = (title or "").strip()
    keyword_map = {
        "工作": ("开会", "会议", "汇报", "客户", "合同", "项目", "复盘", "排期", "面试", "需求"),
        "学习": ("学习", "复习", "刷题", "考试", "读书", "课程", "论文", "作业", "训练营"),
        "健康": ("跑步", "健身", "体检", "锻炼", "看牙", "看病", "复查", "散步", "游泳"),
        "生活": ("看电影", "电影", "漫展", "逛街", "约会", "旅行", "收纳", "做饭", "聚餐", "买菜"),
    }
    for category, keywords in keyword_map.items():
        if any(k in text for k in keywords):
            return category
    return "工作"


def _parse_time_fragment(time_text: Optional[str]) -> Tuple[int, int, bool]:
    raw = (time_text or "").strip()
    if not raw or raw == "全天":
        return 23, 59, raw == "全天"
    prefix = ""
    body = raw
    for marker in ("上午", "下午", "晚上", "中午"):
        if raw.startswith(marker):
            prefix = marker
            body = raw[len(marker):]
            break
    body = body.replace("时", ":").replace("点", ":").replace("分", "")
    if ":" in body:
        hour_text, minute_text = body.split(":", 1)
        hour = int(hour_text or 0)
        minute = int(minute_text or 0)
    else:
        hour = int(body)
        minute = 0
    if prefix in ("下午", "晚上") and hour < 12:
        hour += 12
    if prefix == "中午" and hour < 11:
        hour += 12
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"无法识别时间：{time_text}")
    return hour, minute, False


def _resolve_year(month: int, day: int, year_text: Optional[str], base_date: date) -> int:
    if year_text:
        return int(year_text)
    candidate = date(base_date.year, month, day)
    if candidate < base_date:
        return base_date.year + 1
    return base_date.year


def parse_natural_task_line(line: str, *, base_date: Optional[date] = None) -> ParsedNaturalTask:
    base = base_date or date.today()
    raw = (line or "").strip()
    if not raw:
        raise ValueError("任务内容不能为空")
    match = _LINE_RE.match(raw)
    if not match:
        raise ValueError("格式示例：4月22日13点，看电影，重要不紧急")
    month = int(match.group("month"))
    day = int(match.group("day"))
    year = _resolve_year(month, day, match.group("year"), base)
    hour, minute, is_all_day = _parse_time_fragment(match.group("time"))
    due_at = datetime(year, month, day, hour, minute)
    title = match.group("title").strip()
    quadrant = _normalize_quadrant_text(match.group("quadrant"))
    category = infer_task_category(title)
    priority = _priority_from_quadrant(quadrant)
    desc = f"自然语言录入：{raw}"
    return ParsedNaturalTask(
        raw_text=raw,
        title=title,
        category=category,
        quadrant=quadrant,
        due_at=due_at,
        priority=priority,
        is_all_day=is_all_day,
        description=desc,
    )


def parse_natural_task_lines(text: str, *, base_date: Optional[date] = None) -> Tuple[List[ParsedNaturalTask], List[str]]:
    parsed: List[ParsedNaturalTask] = []
    errors: List[str] = []
    for idx, raw_line in enumerate((text or "").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            parsed.append(parse_natural_task_line(line, base_date=base_date))
        except ValueError as exc:
            errors.append(f"第 {idx} 行：{exc}")
    return parsed, errors
