import streamlit as st
import logging
from loguru_config import init_loguru
from task_manager import TaskManager
from prompt_manager import PromptManager, PromptConfig
from datetime import datetime, date, time, timedelta
import calendar
import re
import html
from prompt_templates import get_prompt_templates
from pomodoro_manager import PomodoroManager
import time as _ptime
from weekly_report_manager import WeeklyReportManager

st.set_page_config(page_title="个人能效管理", page_icon="📋", layout="wide")
init_loguru(app_name="streamlit_app")
_log = logging.getLogger("zgc.ui")

def _inject_theme():
    st.markdown(
        """
<style>
:root{
  --primary:#6d6ae8;
  --primary-600:#5b57e6;
  --success:#22c55e;
  --warning:#f59e0b;
  --info:#60a5fa;
  --accent-pink:#ec63d6;
  --muted:#6b7280;
  --text:#111827;
  --card:#ffffff;
  --line:#e5e7eb;
  --shadow:0 12px 28px rgba(17,24,39,.06);
}
.stApp, body, html{color:var(--text) !important;}
.stApp a{color:#4f46e5 !important;}
[data-testid="stAppViewContainer"]{color-scheme:light}
[data-testid="stMarkdownContainer"] *{color:var(--text) !important;}
h1,h2,h3,h4,h5,h6,p,span:not(.timer-value),label,li,small,em,strong,div:not(.timer-value){color:var(--text) !important;}
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li{color:#374151 !important;}
[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h1 span{
  font-weight:900 !important;
  background:linear-gradient(180deg,#7c5cff 0%, #6d6ae8 45%, #60a5fa 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent !important;
}
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h2 span{color:var(--primary-600) !important;font-weight:900 !important;}
[data-testid="stMarkdownContainer"] h3,
[data-testid="stMarkdownContainer"] h3 span{color:var(--primary) !important;font-weight:800 !important;}
[data-testid="stMarkdownContainer"] h4,
[data-testid="stMarkdownContainer"] h4 span{color:#0f172a !important;font-weight:800 !important;}
[data-testid="stMarkdownContainer"] a{color:#4f46e5 !important;}
input,textarea,select{color:var(--text) !important;}
.stApp{
  background: radial-gradient(1200px 800px at 20% 0%, #f7f7ff 0%, #f4f6fb 35%, #f8fafc 100%);
}
.block-container{padding-top:4.5rem}
[data-testid="stHeader"]{
  position: sticky; top:0; z-index:1000;
  background: rgba(255,255,255,.78) !important;
  backdrop-filter: saturate(1.2) blur(10px);
  border-bottom:1px solid var(--line);
  box-shadow: 0 6px 20px rgba(17,24,39,.06);
}
[data-testid="stExpander"] div[role="button"]{
  background:#ffffff !important;
  background-color:#ffffff !important;
  border:1px solid var(--line) !important;
  border-radius:12px !important;
  box-shadow:var(--shadow) !important;
  color:var(--text) !important;
}
[data-testid="stExpander"] div[role=\"button\"]::before,
[data-testid="stExpander"] div[role=\"button\"]::after{
  background:transparent !important;
}
[data-testid="stExpander"] summary,
.st-expanderHeader{
  background:#ffffff !important;
  background-color:#ffffff !important;
  border:1px solid var(--line) !important;
  border-radius:12px !important;
  color:var(--text) !important;
}
[data-testid="stExpander"]{
  background:transparent !important;
}
[data-testid="stExpander"] .st-expanderContent,
[data-testid="stExpander"] > div:nth-child(2){
  background:#ffffff !important;
  background-color:#ffffff !important;
  border:1px solid var(--line) !important;
  border-radius:12px !important;
  box-shadow:var(--shadow) !important;
}
[data-testid="stSidebar"]{backdrop-filter:saturate(1.2) blur(8px)}
.stButton>button{
  border-radius:12px;border:1px solid var(--line);
  background:linear-gradient(180deg,#ffffff,#f9fafb);
  box-shadow:var(--shadow);color:var(--text);font-weight:700
}
.stButton>button:hover{background:#f3f4f6;border-color:#e6e8eb}
[data-testid="stSelectbox"] div[role="combobox"]{
  border-radius:12px;border:1px solid var(--line);box-shadow:var(--shadow);background:#fff
}
[data-testid="stSelectbox"] input{color:var(--text) !important;}
div[role="listbox"]{
  background:#ffffff !important;
  color:var(--text) !important;
  border:1px solid var(--line) !important;
  box-shadow:var(--shadow) !important;
}
div[role="option"]{color:var(--text) !important;}
[data-testid="stSelectbox"] *::placeholder{color:#9ca3af !important;}
[data-testid="stMetricValue"]{color:var(--primary);font-weight:800}
[data-testid="stMetricLabel"]{color:var(--muted)}
.wk-sec{
  display:inline-flex;align-items:center;justify-content:center;
  width:26px;height:26px;border-radius:999px;margin-right:8px;
  font-weight:900;font-size:14px;color:#ffffff;
  box-shadow:0 10px 22px rgba(17,24,39,.12);
}
.wk-sec-1{background:linear-gradient(135deg,#5b7cff,#7c5cff)}
.wk-sec-2{background:linear-gradient(135deg,#22c55e,#60a5fa)}
.wk-sec-3{background:linear-gradient(135deg,#f59e0b,#ff6a3d)}
.wk-sec-4{background:linear-gradient(135deg,#a78bfa,#ec63d6)}
.wk-badge{
  display:inline-flex;align-items:center;justify-content:center;
  padding:2px 10px;border-radius:999px;font-weight:800;font-size:12px;
  border:1px solid var(--line);margin-left:8px;letter-spacing:.3px;
}
.wk-badge-top{
  color:#4f46e5;background:linear-gradient(180deg,#eef2ff,#e9e5ff);border-color:#dcdff9;
}
.wk-item{
  display:inline-flex;align-items:center;gap:8px;
  padding:4px 10px;border-radius:999px;border:1px solid var(--line);
  background:linear-gradient(180deg,#ffffff,#f9fafb);
  box-shadow:0 10px 20px rgba(17,24,39,.06);
}
.wk-item-done{border-color:#bbf7d0}
.wk-item-new{border-color:#dbeafe}
.wk-item-focus{border-color:#e9d5ff}
.wk-tag{
  display:inline-flex;align-items:center;justify-content:center;
  padding:1px 8px;border-radius:999px;font-weight:900;font-size:12px;
  border:1px solid rgba(255,255,255,.35);color:#ffffff;
}
.wk-tag-focus{background:linear-gradient(135deg,#ff6a3d,#f59e0b)}
.wk-tag-learn{background:linear-gradient(135deg,#60a5fa,#5b7cff)}
.wk-tag-done{background:linear-gradient(135deg,#22c55e,#34d399)}
.wk-tag-idea{background:linear-gradient(135deg,#a78bfa,#ec63d6)}
.pomo-chip .stButton>button{
  background:linear-gradient(180deg,#eef2ff,#e9e5ff);border-color:#dcdff9;color:#4f46e5
}
.chip-work .stButton>button{
  background:linear-gradient(135deg,#5b7cff 0%, #7c5cff 100%);
  border-color:transparent;color:#ffffff;text-shadow:0 1px 0 rgba(0,0,0,.15)
}
.chip-short .stButton>button{
  background:linear-gradient(135deg,#fbbf24 0%, #f59e0b 100%);
  border-color:transparent;color:#ffffff;text-shadow:0 1px 0 rgba(0,0,0,.15)
}
.chip-long .stButton>button{
  background:linear-gradient(135deg,#a78bfa 0%, #ec63d6 100%);
  border-color:transparent;color:#ffffff;text-shadow:0 1px 0 rgba(0,0,0,.15)
}
.pomo-card{
  background:#ffffff;border:1px solid var(--line);border-radius:18px;box-shadow:0 18px 40px rgba(17,24,39,.08);
  padding:22px 22px 18px;position:relative;margin:8px 0 12px 0
}
.pomo-card-topbar{
  position:absolute;left:12px;right:12px;top:10px;height:6px;border-radius:8px;
  background:linear-gradient(90deg,#ff6a3d 0%, #f59e0b 25%, #6d6ae8 60%, #60a5fa 100%);
}
.timer-title{
  margin-top:14px;text-align:center;font-size:16px;color:var(--muted)
}
.timer-value{
  text-align:center;font-weight:900;font-size:88px;letter-spacing:2px;line-height:1.05;
  background:linear-gradient(180deg,#7c5cff 0%, #6d6ae8 45%, #60a5fa 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent !important;
}
.pomo-start .stButton>button{
  background:linear-gradient(180deg,#d1fae5,#a7f3d0);border-color:#bbf7d0;color:#065f46
}
.pomo-pause .stButton>button{
  background:linear-gradient(180deg,#fff1c2,#ffe8a1);border-color:#fde68a;color:#92400e
}
.pomo-reset .stButton>button{
  background:linear-gradient(180deg,#f5f5f5,#ededed);border-color:#e7e7e7;color:#374151
}
.weekly-gen .stButton>button{
  background:linear-gradient(135deg,#5b7cff 0%, #7c5cff 100%);
  border-color:transparent;color:#ffffff;text-shadow:0 1px 0 rgba(0,0,0,.15)
}
.weekly-save .stButton>button{
  background:linear-gradient(180deg,#d1fae5,#a7f3d0);border-color:#bbf7d0;color:#065f46
}
.weekly-del .stButton>button{
  background:linear-gradient(135deg,#ff6a3d 0%, #f59e0b 100%);
  border-color:transparent;color:#ffffff;text-shadow:0 1px 0 rgba(0,0,0,.15)
}
.weekly-hero-title{
  margin-top:14px;text-align:center;font-weight:900;font-size:34px;letter-spacing:.3px;
  background:linear-gradient(180deg,#7c5cff 0%, #6d6ae8 45%, #60a5fa 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent !important;
}
.weekly-hero-sub{margin-top:6px;text-align:center;color:var(--muted);font-size:14px}
.card-soft{
  background:var(--card);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow);padding:16px
}
</style>
        """,
        unsafe_allow_html=True,
    )

def is_overdue(due_dt, now=None):
    if due_dt is None:
        return False
    if now is None:
        now = datetime.now()
    return due_dt < now
def compute_task_stats(tasks, now=None):
    if now is None:
        now = datetime.now()
    total = len(tasks)
    completed = sum(1 for t in tasks if t.completed)
    overdue = sum(1 for t in tasks if (not t.completed) and (getattr(t, "due_at", None) is not None) and (t.due_at < now))
    upcoming = sum(1 for t in tasks if (not t.completed) and (getattr(t, "due_at", None) is not None) and (t.due_at >= now))
    no_due = sum(1 for t in tasks if (not t.completed) and (getattr(t, "due_at", None) is None))
    return {"total": total, "completed": completed, "overdue": overdue, "upcoming": upcoming, "no_due": no_due}
def fmt_due(dt, completed=False, now=None):
    if dt is None:
        return ""
    if now is None:
        now = datetime.now()
    if completed:
        return dt.strftime("%m月%d日 %H:%M")
    delta = dt - now
    secs = int(delta.total_seconds())
    sign = "还有" if secs > 0 else "逾期"
    d = abs(secs)
    hours = d // 3600
    mins = (d % 3600) // 60
    return f"{dt.strftime('%m月%d日 %H:%M')}（{sign}{hours}小时{mins}分钟）"
def remaining_time_str(dt, now=None):
    if dt is None:
        return ""
    if now is None:
        now = datetime.now()
    delta = dt - now
    secs = int(delta.total_seconds())
    sign = "还剩" if secs > 0 else "逾期"
    d = abs(secs)
    hours = d // 3600
    mins = (d % 3600) // 60
    return f"{sign}{hours}小时{mins}分钟"
def is_urgent(due_dt, now=None, thresholds_minutes=(15, 30, 1440)):
    if due_dt is None:
        return False
    if now is None:
        now = datetime.now()
    mins_left = (due_dt - now).total_seconds() / 60.0
    if mins_left <= 0:
        return False
    return any(mins_left <= t for t in thresholds_minutes)
def day_range(dt):
    start = datetime(dt.year, dt.month, dt.day, 0, 0, 0)
    end = datetime(dt.year, dt.month, dt.day, 23, 59, 59)
    return start, end
def week_range(dt, sunday_first=True):
    wd = dt.weekday()  # Monday=0..Sunday=6
    if sunday_first:
        # convert to Sunday-first offset
        # weekday() Monday=0; we want Sunday index=0
        # days since last Sunday:
        days_since_sun = (wd + 1) % 7
        start = dt - timedelta(days=days_since_sun)
    else:
        # Monday-first
        start = dt - timedelta(days=wd)
    start = datetime(start.year, start.month, start.day, 0, 0, 0)
    end = start + timedelta(days=6, hours=23, minutes=59, seconds=59)
    return start, end

if 'task_manager' not in st.session_state:
    st.session_state.task_manager = TaskManager()

if 'pomodoro_manager' not in st.session_state:
    st.session_state.pomodoro_manager = PomodoroManager()

if 'weekly_report_manager' not in st.session_state:
    st.session_state.weekly_report_manager = WeeklyReportManager()

if 'editing_task_id' not in st.session_state:
    st.session_state.editing_task_id = None

if 'user' not in st.session_state:
    st.session_state.user = None
if 'user_id' not in st.session_state:
    st.session_state.user_id = None
if 'show_add_topform' not in st.session_state:
    st.session_state.show_add_topform = False
if 'view_mode_list' not in st.session_state:
    st.session_state.view_mode_list = "列表视图"
if 'status_filter_list' not in st.session_state:
    st.session_state.status_filter_list = "全部"
if 'dev_mode' not in st.session_state:
    st.session_state.dev_mode = False
if 'pomo_phase' not in st.session_state:
    st.session_state.pomo_phase = "work"
if 'pomo_work_min' not in st.session_state:
    st.session_state.pomo_work_min = 25
if 'pomo_short_min' not in st.session_state:
    st.session_state.pomo_short_min = 5
if 'pomo_long_min' not in st.session_state:
    st.session_state.pomo_long_min = 15
if 'pomo_running' not in st.session_state:
    st.session_state.pomo_running = False
if 'pomo_target_end' not in st.session_state:
    st.session_state.pomo_target_end = None
if 'pomo_remaining' not in st.session_state:
    st.session_state.pomo_remaining = st.session_state.pomo_work_min * 60
if 'pomo_last_start' not in st.session_state:
    st.session_state.pomo_last_start = None
if 'pomo_task_id' not in st.session_state:
    st.session_state.pomo_task_id = None
try:
    qp = st.query_params
    if "edit_id" in qp:
        try:
            _eid = qp.get("edit_id")
            if isinstance(_eid, (list, tuple)):
                _eid = _eid[0] if _eid else None
            if _eid is not None:
                st.session_state.editing_task_id = int(_eid)
                st.session_state.show_add_topform = True
        except Exception:
            pass
        try:
            qp.clear()
        except Exception:
            st.experimental_set_query_params()
    if "confirm_delete" in qp:
        try:
            st.session_state.confirm_delete_id = int(qp.get("confirm_delete"))
        except Exception:
            pass
        # 不清除以便用户确认后再清
    if "view" in qp:
        v = qp.get("view")
        if isinstance(v, (list, tuple)):
            v = v[0] if v else None
        if v in ("列表视图", "四象限视图", "日历视图"):
            st.session_state.view_mode_list = v
    if "status" in qp:
        s = qp.get("status")
        if isinstance(s, (list, tuple)):
            s = s[0] if s else None
        if s in ("全部", "仅未完成", "仅已完成"):
            st.session_state.status_filter_list = s
    if "focus_date" in qp:
        fd = qp.get("focus_date")
        if isinstance(fd, (list, tuple)):
            fd = fd[0] if fd else None
        st.session_state.focus_date = fd
    if "dev" in qp:
        dv = qp.get("dev")
        if isinstance(dv, (list, tuple)):
            dv = dv[0] if dv else None
        st.session_state.dev_mode = (dv == "1")
except Exception:
    pass
if st.session_state.get("user") is None:
    try:
        uid = st.session_state.task_manager.ensure_demo_user_and_tasks()
        st.session_state.user = "demo"
        st.session_state.user_id = uid
        st.session_state.task_manager.set_user(uid)
        try:
            st.session_state.task_manager.generate_recurring_instances()
        except Exception:
            pass
    except Exception:
        pass

def _inject_eye(label_text: str, key_suffix: str):
    st.markdown(
        f"""
<style>
.eye-btn-{key_suffix} {{
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  border: none;
  background: transparent;
  padding: 0;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
}}
</style>
<script>
(function() {{
  const labels = Array.from(document.querySelectorAll('label'));
  const lab = labels.find(el => el.innerText.trim() === '{label_text}');
  if (!lab) return;
  const root = lab.closest('div[data-testid="stTextInput"]') || lab.parentElement;
  if (!root || root.classList.contains('has-eye')) return;
  const input = root.querySelector('input');
  if (!input) return;
  root.style.position = 'relative';
  root.classList.add('has-eye');
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.className = 'eye-btn-{key_suffix}';
  btn.textContent = '👁';
  btn.addEventListener('click', function() {{
    input.type = input.type === 'password' ? 'text' : 'password';
  }});
  root.appendChild(btn);
}})();
</script>
        """,
        unsafe_allow_html=True,
    )

def quadrant_icon(quadrant: int) -> str:
    icons = {1: "🟥", 2: "🟧", 3: "🟨", 4: "🟩"}
    return icons.get(quadrant, "⬜")

def quadrant_label(quadrant: int) -> str:
    labels = {
        1: "第一象限（重要且紧急）",
        2: "第二象限（重要不紧急）",
        3: "第三象限（不重要但紧急）",
        4: "第四象限（不重要不紧急）",
    }
    return labels.get(quadrant, f"象限 {quadrant}")

def calculate_statistics(task_manager):
    tasks = task_manager.get_all_tasks()
    total_count = len(tasks)
    category_stats = {}
    for task in tasks:
        category_stats[task.category] = category_stats.get(task.category, 0) + 1
    quadrant_stats = {1: 0, 2: 0, 3: 0, 4: 0}
    for task in tasks:
        if task.quadrant in quadrant_stats:
            quadrant_stats[task.quadrant] += 1
    return total_count, category_stats, quadrant_stats

def validate_title(title):
    if not title or title.strip() == "":
        return "error", "任务标题不能为空"
    elif len(title.strip()) < 2:
        return "warning", "任务标题太短"
    elif len(title.strip()) > 50:
        return "warning", "任务标题过长，建议简化"
    else:
        return "success", ""

def pomodoro_view():
    st.markdown("## 番茄钟")
    left, right = st.columns([0.6, 0.4])
    with left:
        phase_map = {
            "work": ("工作", st.session_state.pomo_work_min),
            "short_break": ("短休息", st.session_state.pomo_short_min),
            "long_break": ("长休息", st.session_state.pomo_long_min),
        }
        st.markdown("""
<style>
[data-testid="stRadio"] > div{display:flex;gap:10px}
[data-testid="stRadio"] label{margin-right:0}
[data-testid="stRadio"] label div[role="radio"]{
  border-radius:999px;border:1px solid var(--line);
  padding:8px 14px;font-weight:700;box-shadow:var(--shadow);background:#fff;color:#4f46e5
}
[data-testid="stRadio"] label:nth-child(1) div[role="radio"].st-af{background:linear-gradient(135deg,#5b7cff,#7c5cff);color:#fff}
[data-testid="stRadio"] label:nth-child(2) div[role="radio"].st-af{background:linear-gradient(135deg,#fbbf24,#f59e0b);color:#fff}
[data-testid="stRadio"] label:nth-child(3) div[role="radio"].st-af{background:linear-gradient(135deg,#a78bfa,#ec63d6);color:#fff}
</style>
        """, unsafe_allow_html=True)
        phase_map_ui = {"工作":"work","短休息":"short_break","长休息":"long_break"}
        ui_default = {"work":"工作","short_break":"短休息","long_break":"长休息"}[st.session_state.pomo_phase]
        sel_phase = st.radio("阶段", ["工作","短休息","长休息"], horizontal=True, index=["工作","短休息","长休息"].index(ui_default), key="pomo_phase_radio")
        if not st.session_state.pomo_running:
            new_phase = phase_map_ui[sel_phase]
            if new_phase != st.session_state.pomo_phase:
                st.session_state.pomo_phase = new_phase
                st.session_state.pomo_remaining = (st.session_state.pomo_work_min if new_phase=="work" else (st.session_state.pomo_short_min if new_phase=="short_break" else st.session_state.pomo_long_min))*60
        now = datetime.now()
        if st.session_state.pomo_running and st.session_state.pomo_target_end:
            remain = int((st.session_state.pomo_target_end - now).total_seconds())
            if remain <= 0:
                start_t = st.session_state.pomo_last_start or now
                end_t = now
                try:
                    st.session_state.pomodoro_manager.record_session(
                        st.session_state.user_id,
                        st.session_state.pomo_task_id,
                        st.session_state.pomo_phase,
                        start_t,
                        end_t,
                        completed=True,
                    )
                except Exception as e:
                    _log.error("record_pomodoro_failed error=%s", e)
                st.session_state.pomo_running = False
                st.session_state.pomo_target_end = None
                _, minutes_cfg = phase_map.get(st.session_state.pomo_phase, ("工作", 25))
                st.session_state.pomo_remaining = minutes_cfg * 60
                st.success("已完成一个番茄！")
            else:
                st.session_state.pomo_remaining = remain
        mins = max(0, st.session_state.pomo_remaining) // 60
        secs = max(0, st.session_state.pomo_remaining) % 60
        st.markdown(f"<div class='pomo-card'><div class='pomo-card-topbar'></div><div class='timer-title'>{'计时中' if st.session_state.pomo_running else '已准备'}</div><div class='timer-value'>{mins:02d}:{secs:02d}</div></div>", unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3, gap="small")
        with c1:
            st.markdown('<div class="pomo-start">', unsafe_allow_html=True)
            btn_start = st.button("开始", key="pomo_start", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="pomo-pause">', unsafe_allow_html=True)
            btn_pause = st.button("暂停", key="pomo_pause", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        with c3:
            st.markdown('<div class="pomo-reset">', unsafe_allow_html=True)
            btn_reset = st.button("重置", key="pomo_reset", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)
        if btn_start:
            if not st.session_state.pomo_running:
                st.session_state.pomo_running = True
                st.session_state.pomo_last_start = now
                st.session_state.pomo_target_end = now + timedelta(seconds=st.session_state.pomo_remaining)
                st.rerun()
        if btn_pause:
            if st.session_state.pomo_running:
                if st.session_state.pomo_target_end:
                    st.session_state.pomo_remaining = max(0, int((st.session_state.pomo_target_end - now).total_seconds()))
                st.session_state.pomo_running = False
                st.session_state.pomo_target_end = None
                st.rerun()
        if btn_reset:
            _, minutes_cfg = phase_map.get(st.session_state.pomo_phase, ("工作", 25))
            st.session_state.pomo_running = False
            st.session_state.pomo_target_end = None
            st.session_state.pomo_remaining = minutes_cfg * 60
            st.rerun()
        all_tasks = st.session_state.task_manager.get_all_tasks(order_by="updated_at", ascending=False)
        options = ["不关联任务"] + [f"#{t.id} {t.title}" for t in all_tasks]
        sel = st.selectbox("当前专注任务", options, index=0, key="pomo_task_sel")
        st.session_state.pomo_task_id = None if sel == "不关联任务" else int(sel.split()[0][1:])
        if sel != "不关联任务":
            st.info(f"正在专注：{sel}")
        if st.session_state.pomo_running:
            _ptime.sleep(1)
            st.rerun()
    with right:
        if st.session_state.dev_mode:
            if st.button("一键演示（三阶段 + 关联任务）", key="pomo_demo", use_container_width=True):
                tm = st.session_state.task_manager
                uid = st.session_state.user_id
                t_work = tm.add_task(title="演示-工作", description="演示用工作番茄", category="工作", quadrant=1)
                t_short = tm.add_task(title="演示-短休息", description="演示用短休息", category="健康", quadrant=4)
                t_long = tm.add_task(title="演示-长休息", description="演示用长休息", category="生活", quadrant=4)
                now_demo = datetime.now()
                st.session_state.pomodoro_manager.record_session(uid, t_work.id, "work", now_demo - timedelta(minutes=st.session_state.pomo_work_min), now_demo, True)
                st.session_state.pomodoro_manager.record_session(uid, t_short.id, "short_break", now_demo - timedelta(minutes=st.session_state.pomo_short_min + 1), now_demo - timedelta(minutes=1), True)
                st.session_state.pomodoro_manager.record_session(uid, t_long.id, "long_break", now_demo - timedelta(minutes=st.session_state.pomo_long_min + 2), now_demo - timedelta(minutes=2), True)
                st.success("已生成三条演示数据并关联任务")
                st.rerun()
        today_cnt, today_secs = st.session_state.pomodoro_manager.get_today_stats(st.session_state.user_id)
        total_cnt, total_secs = st.session_state.pomodoro_manager.get_total_stats(st.session_state.user_id)
        st.markdown("### 今日统计")
        st.metric("完成番茄数", today_cnt)
        st.metric("专注分钟", today_secs // 60)
        st.markdown("### 总体统计")
        st.metric("累计番茄数", total_cnt)
        st.metric("累计分钟", total_secs // 60)
        st.markdown("### 历史记录")
        rows = st.session_state.pomodoro_manager.list_history(st.session_state.user_id, limit=10)
        if not rows:
            st.info("暂无历史记录")
        else:
            for r in rows:
                lab = {"work":"工作","short_break":"短休息","long_break":"长休息"}.get(r.phase, r.phase)
                st.write(f"- {r.start_time.strftime('%Y-%m-%d %H:%M:%S')} {lab} {r.duration_sec//60} 分钟{f' | 任务#{r.task_id}' if r.task_id else ''}")

def weekly_report_view():
    st.markdown("<div class='pomo-card'><div class='pomo-card-topbar'></div><div class='weekly-hero-title'>个人周报</div><div class='weekly-hero-sub'>选择一周自动生成草稿，可编辑后保存；右侧可查看并载入历史周报</div></div>", unsafe_allow_html=True)
    mgr = st.session_state.weekly_report_manager
    uid = st.session_state.user_id

    def _weekly_clean_legacy_markup(s: str) -> str:
        txt = s or ""
        txt = re.sub(r"</?(span|div|h\d)\b[^>]*>", "", txt, flags=re.IGNORECASE)
        return txt

    def _weekly_md_to_html(md_text: str) -> str:
        md = _weekly_clean_legacy_markup(md_text or "")
        lines = md.splitlines()
        parts: List[str] = ["<div class='weekly-md'>"]
        in_list = False
        current_sec: Optional[int] = None

        def close_list():
            nonlocal in_list
            if in_list:
                parts.append("</div>")
                in_list = False

        def section_badge(n: int) -> str:
            cls = f"wk-sec wk-sec-{n if 1 <= n <= 4 else 4}"
            return f"<span class='{cls}'>{n}</span>"

        def top_badge() -> str:
            return "<span class='wk-badge wk-badge-top'>TOP</span>"

        def render_item_text(t: str) -> str:
            esc = html.escape(t or "")
            esc = esc.replace("重点推进", "<span class='wk-tag wk-tag-focus'>重点推进</span>")
            esc = esc.replace("本周学习", "<span class='wk-tag wk-tag-learn'>本周学习</span>")
            esc = esc.replace("已完成", "<span class='wk-tag wk-tag-done'>已完成</span>")
            esc = esc.replace("新想法", "<span class='wk-tag wk-tag-idea'>新想法</span>")
            return esc

        def item_class(sec: Optional[int], text: str) -> str:
            base = "wk-item"
            if sec == 2:
                base += " wk-item-done"
            elif sec == 3:
                base += " wk-item-new"
            elif sec == 4:
                base += " wk-item-focus"
            if "重点推进" in (text or ""):
                base += " wk-item-focus"
            return base

        for raw in lines:
            line = raw.rstrip("\n")
            if line.strip() == "":
                close_list()
                parts.append("<div style='height:10px'></div>")
                continue
            if line.startswith("# "):
                close_list()
                title = html.escape(line[2:].strip())
                parts.append(f"<h1 class='wk-h1'>{title}</h1>")
                continue
            if line.startswith("## "):
                close_list()
                txt = line[3:].strip()
                m = re.match(r"^(\d+)[\.\、]?\s*(.*)$", txt)
                sec_n: Optional[int] = None
                rest = txt
                if m:
                    try:
                        sec_n = int(m.group(1))
                    except Exception:
                        sec_n = None
                    rest = (m.group(2) or "").strip() if sec_n is not None else txt
                current_sec = sec_n
                rest_plain = rest.replace("（Top）", "").replace("(Top)", "").replace("Top", "").replace("TOP", "").strip()
                htxt = html.escape(rest_plain)
                tb = top_badge() if ("Top" in rest or "TOP" in rest or "（Top）" in rest or "(Top)" in rest) else ""
                if sec_n is not None:
                    parts.append(f"<div class='wk-h2'>{section_badge(sec_n)}<span class='wk-h2-text'>{htxt}</span>{tb}</div>")
                else:
                    parts.append(f"<div class='wk-h2'><span class='wk-h2-text'>{htxt}</span>{tb}</div>")
                continue
            if line.startswith("- "):
                if not in_list:
                    parts.append("<div class='wk-list'>")
                    in_list = True
                text = line[2:].strip()
                cls = item_class(current_sec, text)
                parts.append(f"<div class='{cls}'>{render_item_text(text)}</div>")
                continue
            close_list()
            parts.append(f"<p class='wk-p'>{html.escape(line.strip())}</p>")

        close_list()
        parts.append("</div>")
        return "\n".join(parts)

    def _weekly_load_to_editor(ws: date, title: str, content: str) -> None:
        st.session_state.weekly_sel_date = ws
        st.session_state.weekly_current_week = ws.isoformat()
        st.session_state.weekly_report_title = title
        st.session_state.weekly_report_text = content

    def _weekly_regen_draft(ws: date) -> None:
        stats_now = mgr.compute_week_stats(uid, ws)
        st.session_state.weekly_report_text = mgr.render_markdown(stats_now)

    def _weekly_delete_current(ws: date) -> None:
        rep = mgr.get_report(uid, ws)
        if rep:
            mgr.delete_report(uid, rep.id)
        st.session_state.weekly_report_text = ""
        st.session_state.weekly_flash = "deleted"

    left, right = st.columns([0.62, 0.38])
    with left:
        if "weekly_sel_date" not in st.session_state:
            st.session_state.weekly_sel_date = date.today()
        sel_date = st.date_input("选择周（任意日期）", key="weekly_sel_date")
        ws_dt, we_dt = week_range(datetime(sel_date.year, sel_date.month, sel_date.day), sunday_first=True)
        ws = ws_dt.date()
        current_week = ws.isoformat()
        st.caption(f"周区间：{ws_dt.date().isoformat()} ~ {we_dt.date().isoformat()}")
        stats = mgr.compute_week_stats(uid, ws)
        mc1, mc2, mc3, mc4 = st.columns(4)
        with mc1:
            st.metric("新增任务", int(stats.get("tasks_created", 0) or 0))
        with mc2:
            st.metric("完成任务", int(stats.get("tasks_completed", 0) or 0))
        with mc3:
            st.metric("专注番茄", int(stats.get("pomodoro_work_count", 0) or 0))
        with mc4:
            st.metric("专注分钟", int(stats.get("pomodoro_work_minutes", 0) or 0))

        if st.session_state.get("weekly_current_week") != current_week:
            st.session_state.weekly_current_week = current_week
            existing = mgr.get_report(uid, ws)
            if existing:
                st.session_state.weekly_report_title = existing.title
                st.session_state.weekly_report_text = existing.content
            else:
                st.session_state.weekly_report_title = f"个人周报（{ws_dt.date().isoformat()} ~ {we_dt.date().isoformat()}）"
                st.session_state.weekly_report_text = mgr.render_markdown(stats)

        if "weekly_report_title" not in st.session_state:
            st.session_state.weekly_report_title = ""
        if "weekly_report_text" not in st.session_state:
            st.session_state.weekly_report_text = ""
        title = st.text_input("周报标题", key="weekly_report_title")
        content = st.text_area("周报内容（Markdown）", height=420, key="weekly_report_text")
        b1, b2, b3 = st.columns(3, gap="small")
        with b1:
            st.markdown('<div class="weekly-gen">', unsafe_allow_html=True)
            st.button(
                "重新生成草稿",
                key="weekly_btn_gen",
                use_container_width=True,
                on_click=_weekly_regen_draft,
                args=(ws,),
            )
            st.markdown("</div>", unsafe_allow_html=True)
        with b2:
            st.markdown('<div class="weekly-save">', unsafe_allow_html=True)
            btn_save = st.button("保存周报", key="weekly_btn_save", use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
        with b3:
            st.markdown('<div class="weekly-del">', unsafe_allow_html=True)
            st.button(
                "删除本周周报",
                key="weekly_btn_delete",
                use_container_width=True,
                on_click=_weekly_delete_current,
                args=(ws,),
            )
            st.markdown("</div>", unsafe_allow_html=True)
        if btn_save:
            saved = mgr.upsert_report(uid, ws, title=title or f"个人周报（{current_week}）", content=content or "", stats=stats)
            st.success(f"已保存：{saved.week_start.isoformat()} 周报")
        if st.session_state.get("weekly_flash") == "deleted":
            st.session_state.weekly_flash = None
            st.success("已删除本周周报")
        st.markdown("### 预览")
        st.markdown(_weekly_md_to_html(content or ""), unsafe_allow_html=True)
    with right:
        if st.session_state.dev_mode:
            if st.button("一键生成周报示例（近3周）", key="weekly_demo", use_container_width=True):
                tm = st.session_state.task_manager
                pm = st.session_state.pomodoro_manager
                tm.set_user(uid)
                base_ws_dt, base_we_dt = week_range(datetime.combine(date.today(), time(0, 0, 0)), sunday_first=True)
                base_ws = base_ws_dt.date()
                for i in range(3):
                    ws_i = base_ws - timedelta(days=7 * i)
                    if mgr.get_report(uid, ws_i):
                        continue
                    ws_dt_i = datetime(ws_i.year, ws_i.month, ws_i.day, 0, 0, 0)
                    we_dt_i = ws_dt_i + timedelta(days=6)
                    d1 = ws_dt_i + timedelta(days=1, hours=10)
                    d2 = ws_dt_i + timedelta(days=3, hours=15)
                    t1 = tm.add_task(
                        title=f"周报示例-{ws_i.isoformat()}-重点推进",
                        description="用于演示周报统计与内容生成",
                        category="工作",
                        quadrant=2,
                    )
                    t2 = tm.add_task(
                        title=f"周报示例-{ws_i.isoformat()}-本周学习",
                        description="用于演示周报统计与内容生成",
                        category="学习",
                        quadrant=2,
                    )
                    with tm._get_conn() as conn:
                        conn.execute(
                            "UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?",
                            (d1.isoformat(timespec="seconds"), d1.isoformat(timespec="seconds"), t1.id),
                        )
                        conn.execute(
                            "UPDATE tasks SET created_at = ?, updated_at = ? WHERE id = ?",
                            (d2.isoformat(timespec="seconds"), d2.isoformat(timespec="seconds"), t2.id),
                        )
                        conn.commit()
                    tm.update_task(t1.id, completed=True)
                    with tm._get_conn() as conn:
                        conn.execute(
                            "UPDATE completion_history SET timestamp = ? WHERE task_id = ? AND action = 'complete'",
                            ((ws_dt_i + timedelta(days=4, hours=18)).isoformat(timespec="seconds"), t1.id),
                        )
                        conn.commit()
                    pm.record_session(uid, t1.id, "work", d1, d1 + timedelta(minutes=25), True)
                    stats_i = mgr.compute_week_stats(uid, ws_i)
                    mgr.upsert_report(
                        uid,
                        ws_i,
                        title=f"个人周报（{ws_dt_i.date().isoformat()} ~ {we_dt_i.date().isoformat()}）",
                        content=mgr.render_markdown(stats_i),
                        stats=stats_i,
                    )
                st.success("已生成近3周的周报示例（含任务与番茄钟数据）")
                st.rerun()
        st.markdown("### 历史周报")
        items = mgr.list_reports(uid, limit=30)
        if not items:
            st.info("暂无历史周报")
        else:
            opt_map = {f"{r.week_start.isoformat()}｜{r.title}": r for r in items}
            sel = st.selectbox("选择一条周报", list(opt_map.keys()), key="weekly_hist_sel")
            r = opt_map.get(sel)
            if r:
                st.write(f"周区间：{r.week_start.isoformat()} ~ {r.week_end.isoformat()}")
                st.write(f"更新时间：{r.updated_at.strftime('%Y-%m-%d %H:%M:%S')}")
                st.button(
                    "载入到编辑区",
                    key="weekly_load",
                    use_container_width=True,
                    on_click=_weekly_load_to_editor,
                    args=(r.week_start, r.title, r.content),
                )

def auth_view():
    st.title("🔐 诸葛菜 - 个人能效系统")
    tabs = st.tabs(["登录", "注册"])
    with tabs[0]:
        with st.form("login_form"):
            username = st.text_input("用户名", placeholder="请输入用户名")
            password = st.text_input("密码", type="password", placeholder="请输入密码")
            submitted = st.form_submit_button("登录", use_container_width=True)
            if submitted:
                user = st.session_state.task_manager.verify_user(username, password)
                if user:
                    st.session_state.user = user.username
                    st.session_state.user_id = user.id
                    st.session_state.task_manager.set_user(user.id)
                    _log.info("ui_login_success username=%s", user.username)
                    st.success("登录成功")
                    st.rerun()
                else:
                    _log.warning("ui_login_failed username=%s", username)
                    st.error("用户名或密码错误")
    with tabs[1]:
        st.subheader("用户注册")
        with st.form("register_form"):
            username = st.text_input("用户名", placeholder="请输入用户名（3-20个字符）", key="reg_username")
            password = st.text_input("密码", placeholder="请输入密码（至少6个字符）", type="password", key="reg_password")
            _inject_eye("密码", "pwd")
            password2 = st.text_input("确认密码", placeholder="请再次输入密码", type="password", key="reg_password2")
            _inject_eye("确认密码", "pwd2")
            email = st.text_input("邮箱（可选）", placeholder="请输入邮箱", key="reg_email")
            submitted = st.form_submit_button("注册", use_container_width=True)
            if submitted:
                if len(username.strip()) < 3 or len(username.strip()) > 20:
                    st.error("用户名长度应为 3-20 个字符")
                elif len(password) < 6:
                    st.error("密码长度至少 6 个字符")
                elif password != password2:
                    st.error("两次输入的密码不一致")
                else:
                    try:
                        user = st.session_state.task_manager.create_user(username, password, email=email or None)
                        _log.info("ui_register_success username=%s", username)
                        st.success("注册成功，请在登录页登录")
                    except Exception as e:
                        _log.error("ui_register_failed username=%s error=%s", username, e)
                        st.error(f"注册失败：{e}")

def main():
    st.title("📋 个人能效管理")
    _inject_theme()
    nav = st.radio("导航", ["首页", "番茄钟", "个人周报"], horizontal=True, key="nav_top")
    if nav == "番茄钟":
        pomodoro_view()
        st.markdown("---")
        return
    if nav == "个人周报":
        weekly_report_view()
        st.markdown("---")
        return
    with st.sidebar:
        if st.session_state.dev_mode:
            if st.session_state.user:
                st.markdown(f"**当前用户：{st.session_state.user}**")
                if st.button("退出登录"):
                    st.session_state.user = None
                    st.session_state.user_id = None
                    st.session_state.task_manager.set_user(None)
                    _log.info("ui_logout")
                    st.rerun()
            else:
                st.info("未登录")
    if not st.session_state.user:
        try:
            uid = st.session_state.task_manager.ensure_demo_user_and_tasks()
            st.session_state.user = "demo"
            st.session_state.user_id = uid
            st.session_state.task_manager.set_user(uid)
        except Exception:
            pass
    if not st.session_state.user and st.session_state.dev_mode:
        auth_view()
        return
    total_count, category_stats, quadrant_stats = calculate_statistics(st.session_state.task_manager)
    st.markdown("---")
    stat_col1, stat_col2, stat_col3 = st.columns(3)
    with stat_col1:
        st.metric(label="📊 总任务数", value=total_count)
    with stat_col2:
        st.markdown("### 📁 按分类统计")
        if category_stats:
            for category, count in category_stats.items():
                st.write(f"**{category}**: {count} 个任务")
            try:
                import matplotlib.pyplot as plt
                cats = st.session_state.task_manager.get_all_categories()
                sizes = [category_stats.get(c, 0) for c in cats]
                if sum(sizes) > 0:
                    fig, ax = plt.subplots()
                    ax.pie(sizes, labels=cats, autopct="%1.0f%%", startangle=90)
                    ax.axis("equal")
                    st.pyplot(fig)
            except Exception:
                pass
        else:
            st.info("暂无分类数据")
    with stat_col3:
        st.markdown("### 🎯 按四象限统计")
        if total_count > 0:
            st.write(f"🟥 **第一象限**: {quadrant_stats[1]} 个任务")
            st.write(f"🟧 **第二象限**: {quadrant_stats[2]} 个任务")
            st.write(f"🟨 **第三象限**: {quadrant_stats[3]} 个任务")
            st.write(f"🟩 **第四象限**: {quadrant_stats[4]} 个任务")
        else:
            st.info("暂无象限数据")
    st.markdown("---")
    col1, col2 = st.columns([0.0001, 0.9999])
    with col1:
        pass
    with col2:
        tabs = [st.container()]
        with tabs[0]:
            st.markdown("## 任务管理")
            hdr_left, hdr_right = st.columns([3, 1])
            with hdr_left:
                view_mode = st.radio("视图", ["列表视图", "四象限视图", "日历视图"], horizontal=True, key="view_mode_list")
            with hdr_right:
                if st.button("＋ 新增任务", use_container_width=True, key="btn_new_task_top"):
                    st.session_state.show_add_topform = True
            status_filter = st.radio("状态筛选", ["全部", "仅未完成", "仅已完成"], horizontal=True, key="status_filter_list")
            try:
                st.experimental_set_query_params(view=view_mode, status=status_filter)
            except Exception:
                pass
            if st.button("🧹 清除已完成任务", key="purge_done_list"):
                removed = st.session_state.task_manager.delete_completed()
                st.success(f"已清除 {removed} 条已完成任务")
                st.rerun()
            # 删除确认对话框
            if st.session_state.get("confirm_delete_id"):
                cid = st.session_state.get("confirm_delete_id")
                with st.container():
                    _del_task = st.session_state.task_manager.get_task(cid)
                    title_txt = _del_task.title if _del_task else f"#{cid}"
                    st.warning(f"确定删除任务 {title_txt} 吗？该操作不可撤销。")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("确认删除", key="confirm_del_yes"):
                            try:
                                st.session_state.task_manager.delete_task(cid)
                                st.success("任务已删除")
                            finally:
                                st.session_state.confirm_delete_id = None
                            st.rerun()
                    with c2:
                        if st.button("取消", key="confirm_del_no"):
                            st.session_state.confirm_delete_id = None
                            st.info("已取消删除")
                            st.rerun()
            if st.session_state.show_add_topform or st.session_state.editing_task_id:
                def _render_task_dialog():
                    if st.session_state.editing_task_id:
                        _task = st.session_state.task_manager.get_task(st.session_state.editing_task_id)
                        _submit_text = "更新任务"
                    else:
                        _task = None
                        _submit_text = "添加任务"
                    tpl_list_top = get_prompt_templates()
                    tpl_titles_top = [t["title"] for t in tpl_list_top]
                    sel_top = st.selectbox("提示词模板", ["不使用模板"] + tpl_titles_top, index=0, key="tpl_top_sel")
                    apply_tpl = st.button("应用模板", key="tpl_top_apply")
                    if apply_tpl and sel_top != "不使用模板":
                        tx = next(x for x in tpl_list_top if x["title"] == sel_top)
                        st.session_state["prefill_title"] = tx["title"]
                        st.session_state["prefill_desc"] = tx["description"]
                        st.session_state["prefill_cat"] = tx["category"]
                        st.session_state["prefill_quad"] = tx["quadrant"]
                        st.rerun()
                    with st.form("task_form_modal"):
                        t_title = st.text_input("任务标题", value=(_task.title if _task else st.session_state.get("prefill_title", "")), key="modal_title")
                        t_desc = st.text_area("任务描述", value=(_task.description if _task else st.session_state.get("prefill_desc", "")), key="modal_desc")
                        cats = st.session_state.task_manager.get_all_categories()
                        def _idx(cats_, val):
                            try:
                                return cats_.index(val)
                            except Exception:
                                return 0
                        t_cat = st.selectbox("分类", cats, index=_idx(cats, _task.category if _task else st.session_state.get("prefill_cat", cats[0])), key="modal_cat")
                        q_opts = [1, 2, 3, 4]
                        q_labels = [quadrant_label(q) for q in q_opts]
                        sel_lab = st.selectbox("象限", q_labels, index=(q_opts.index(_task.quadrant) if _task else _idx(q_opts, st.session_state.get("prefill_quad", 1))), key="modal_quad")
                        t_quad = q_opts[q_labels.index(sel_lab)]
                        pr_opts = ["高", "中", "低"]
                        t_priority = st.selectbox("优先级", pr_opts, index=(pr_opts.index(getattr(_task, "priority", "中")) if _task else pr_opts.index("中")), key="modal_priority")
                        t_recurring = st.checkbox("标记为重复任务", value=bool(_task and getattr(_task, "is_recurring", False)), key="modal_recurring")
                        recur_rule_map = {"不重复": "none", "每天": "daily", "每周": "weekly", "每月": "monthly"}
                        recur_rule_ui = st.selectbox("重复规则", list(recur_rule_map.keys()), index=(list(recur_rule_map.values()).index(getattr(_task, "recurrence_rule", "none")) if _task else 0), key="modal_recur_rule")
                        t_recur_rule = recur_rule_map[recur_rule_ui]
                        t_recur_until = None
                        if t_recur_rule != "none":
                            default_until = (getattr(_task, "recurrence_until", None) or (datetime.now() + timedelta(days=365))).date()
                            until_date = st.date_input("重复结束日期", value=default_until, key="modal_recur_until")
                            t_recur_until = datetime.combine(until_date, time(23, 59))
                        enable_due = st.checkbox("设置截止时间（可选）", value=bool(_task and getattr(_task, "due_at", None)), key="modal_enable_due")
                        t_due = None
                        if enable_due:
                            default_date = (_task.due_at.date() if _task and _task.due_at else date.today())
                            default_time = (_task.due_at.time() if _task and _task.due_at else time(18, 0))
                            d = st.date_input("截止日期", value=default_date, key="modal_due_date")
                            ti = st.time_input("截止时间", value=default_time, key="modal_due_time")
                            try:
                                t_due = datetime.combine(d, ti)
                            except Exception:
                                t_due = None
                            quick = st.radio("快速设置截止", ["不使用", "现在+15分钟", "现在+30分钟", "现在+2小时", "今天18:00", "明天9:00"], horizontal=True, key="modal_quick_due")
                            if quick != "不使用":
                                now_q = datetime.now()
                                if quick == "现在+15分钟":
                                    t_due = now_q + timedelta(minutes=15)
                                elif quick == "现在+30分钟":
                                    t_due = now_q + timedelta(minutes=30)
                                elif quick == "现在+2小时":
                                    t_due = now_q + timedelta(hours=2)
                                elif quick == "今天18:00":
                                    t_due = datetime(now_q.year, now_q.month, now_q.day, 18, 0, 0)
                                elif quick == "明天9:00":
                                    t_due = datetime(now_q.year, now_q.month, now_q.day, 9, 0, 0) + timedelta(days=1)
                        cols = st.columns([1,1,1])
                        ok = cols[0].form_submit_button(_submit_text, use_container_width=True)
                        cancel = cols[2].form_submit_button("取消", use_container_width=True)
                        if ok:
                            vt, vm = validate_title(t_title)
                            if vt == "error":
                                st.error(vm)
                            else:
                                if st.session_state.editing_task_id:
                                    st.session_state.task_manager.update_task(
                                        st.session_state.editing_task_id,
                                        title=t_title, description=t_desc, category=t_cat, quadrant=t_quad,
                                        due_at=t_due if enable_due else None,
                                        priority=t_priority, is_recurring=t_recurring,
                                        recurrence_rule=t_recur_rule, recurrence_until=t_recur_until
                                    )
                                    st.session_state.editing_task_id = None
                                    st.success("任务已更新！")
                                else:
                                    st.session_state.task_manager.add_task(
                                        title=t_title, description=t_desc, category=t_cat, quadrant=t_quad,
                                        due_at=t_due if enable_due else None,
                                        priority=t_priority, is_recurring=t_recurring,
                                        recurrence_rule=t_recur_rule, recurrence_until=t_recur_until
                                    )
                                    st.success("任务已添加！")
                                st.session_state.show_add_topform = False
                                try:
                                    st.experimental_set_query_params()
                                except Exception:
                                    pass
                                st.rerun()
                        if cancel:
                            st.session_state.editing_task_id = None
                            st.session_state.show_add_topform = False
                            try:
                                st.experimental_set_query_params()
                            except Exception:
                                pass
                            st.rerun()
                _show_dialog = st.dialog("添加/编辑任务", width="large")(_render_task_dialog)
                _show_dialog()
            def _apply_status_filter(tasks):
                if status_filter == "仅未完成":
                    return [t for t in tasks if not t.completed]
                if status_filter == "仅已完成":
                    return [t for t in tasks if t.completed]
                return tasks
            def _dedupe_title_keep_latest(tasks):
                m = {}
                for t in tasks:
                    k = (t.title or "").strip().lower()
                    p = m.get(k)
                    if (p is None) or (t.updated_at > p.updated_at):
                        m[k] = t
                return list(m.values())
            # 列表视图
            if view_mode == "列表视图":
                list_tab = st.radio("列表选项", ["全部", "今日", "本周"], horizontal=True, key="list_tab_switch")
                all_tasks = st.session_state.task_manager.get_all_tasks(order_by="updated_at", ascending=False)
                all_tasks = _apply_status_filter(all_tasks)
                all_tasks = _dedupe_title_keep_latest(all_tasks)
                if list_tab == "全部":
                    tasks = all_tasks
                    if not tasks:
                        st.info("暂无任务，请添加新任务")
                    else:
                        for task in tasks:
                            with st.expander(
                                f"{quadrant_icon(task.quadrant)} {task.title} - {task.category} - {quadrant_label(task.quadrant)}",
                                expanded=not task.completed,
                            ):
                                st.write(f"**描述**: {task.description}")
                                st.write(f"**分类**: {task.category}")
                                st.write(f"**象限**: {quadrant_label(task.quadrant)}")
                                st.write(f"**创建时间**: {task.created_at.strftime('%Y-%m-%d %H:%M')}")
                                if getattr(task, "due_at", None):
                                    st.write(f"**截止时间**: {task.due_at.strftime('%Y-%m-%d %H:%M')}")
                                hist = st.session_state.task_manager.get_completion_history(task.id)
                                if hist:
                                    st.write("**完成历史**:")
                                    for ev in hist:
                                        st.write(f"- {('完成' if ev.action == 'complete' else '重新打开')} 于 {ev.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                                col_btn1, col_btn2, col_btn3 = st.columns(3)
                                with col_btn1:
                                    if st.button(f"编辑", key=f"edit_{task.id}"):
                                        st.session_state.editing_task_id = task.id
                                        st.rerun()
                                with col_btn2:
                                    if st.button(f"完成" if not task.completed else "取消完成", key=f"complete_{task.id}"):
                                        st.session_state.task_manager.update_task(task.id, completed=not task.completed)
                                        st.rerun()
                                with col_btn3:
                                    if st.button(f"删除", key=f"delete_{task.id}"):
                                        st.session_state.confirm_delete_id = task.id
                                        st.rerun()
                elif list_tab == "今日":
                    start, end = day_range(datetime.now())
                    tasks = st.session_state.task_manager.get_tasks_by_due_date_range(start, end, order_by="due_at", ascending=True)
                    tasks = _apply_status_filter(tasks)
                    if not tasks:
                        st.info("今日无截止任务")
                    else:
                        for t in tasks:
                            rt = remaining_time_str(t.due_at)
                            urgent = is_urgent(t.due_at)
                            label = f"{'✅ 已完成' if t.completed else ('⚠️ 紧急' if urgent else '进行中')}"
                            st.write(f"{quadrant_icon(t.quadrant)} {t.title} - {t.category} - 截止 {t.due_at.strftime('%H:%M')} - {label} - {rt}")
                else:
                    start, end = week_range(datetime.now(), sunday_first=True)
                    tasks = st.session_state.task_manager.get_tasks_by_due_date_range(start, end, order_by="due_at", ascending=True)
                    tasks = _apply_status_filter(tasks)
                    if not tasks:
                        st.info("本周无截止任务")
                    else:
                        from collections import defaultdict
                        groups = defaultdict(list)
                        for t in tasks:
                            groups[t.due_at.date()].append(t)
                        for dkey in sorted(groups.keys()):
                            st.markdown(f"### {dkey.strftime('%Y-%m-%d')}")
                            for t in groups[dkey]:
                                urgent = is_urgent(t.due_at)
                                rt = remaining_time_str(t.due_at)
                                label = f"{'✅ 已完成' if t.completed else ('⚠️ 紧急' if urgent else '进行中')}"
                                st.write(f"{quadrant_icon(t.quadrant)} {t.title} - {t.category} - 截止 {t.due_at.strftime('%H:%M')} - {label} - {rt}")
                # 逾期提醒板块
                overdue_list = [t for t in all_tasks if (getattr(t, 'due_at', None) and not t.completed and t.due_at < datetime.now())]
                if overdue_list:
                    st.markdown("### 逾期任务提醒")
                    for t in overdue_list:
                        st.write(f"🛑 {t.title} - {t.category} - 截止 {t.due_at.strftime('%Y-%m-%d %H:%M')} - 逾期")
            # 四象限视图
            elif view_mode == "四象限视图":
                def _fmt_due(dt):
                    if not dt:
                        return ""
                    now = datetime.now()
                    delta = dt - now
                    secs = int(delta.total_seconds())
                    sign = "还有" if secs > 0 else "逾期"
                    d = abs(secs)
                    hours = d // 3600
                    mins = (d % 3600) // 60
                    return f"{dt.strftime('%m月%d日 %H:%M')}（{sign}{hours}小时{mins}分钟）"
                tasks_all = st.session_state.task_manager.get_all_tasks(order_by="created_at", ascending=False)
                tasks_all = _apply_status_filter(tasks_all)
                tasks_all = _dedupe_title_keep_latest(tasks_all)
                quad_map = {1: [], 2: [], 3: [], 4: []}
                for t in tasks_all:
                    quad_map[t.quadrant].append(t)
                # 样式：等高等宽网格 + 轴向标注（位置参考截图）
                st.markdown(
                    """
<style>
.matrix-wrap{position:relative;margin-top:8px}
.matrix{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;grid-gap:16px;}
.cell{min-height:560px;display:flex;flex-direction:column;}
.axis-x{position:absolute;top:50%;left:0;right:0;height:3px;background:#e6e2dc;border-radius:2px;z-index:0}
.axis-y{position:absolute;left:50%;top:0;bottom:0;width:3px;background:#e6e2dc;border-radius:2px;z-index:0}
.label-top{position:absolute;top:-18px;left:50%;transform:translateX(-50%);font-size:13px;color:#6b7280}
.label-left{position:absolute;left:-28px;top:50%;transform:translateY(-50%) rotate(-90deg);font-size:13px;color:#6b7280}
.label-right{position:absolute;right:-32px;top:50%;transform:translateY(-50%) rotate(90deg);font-size:13px;color:#6b7280}
.quad-panel{flex:1;border-radius:14px;padding:16px 16px 8px;border:1px solid #e7e7e7}
.panel-a{background:#f7d7d2;border-color:#efc1bb}
.panel-b{background:#fff3cf;border-color:#f3e2a4}
.panel-c{background:#e6dcff;border-color:#d2c5ff}
.panel-d{background:#d7e6f3;border-color:#c1d6ec}
.panel-title{font-weight:800;font-size:20px;text-align:center;margin:2px 0}
.panel-sub{font-size:12px;color:#6b7280;text-align:center;margin-bottom:10px}
.card{background:#fff;border:1px solid #ececec;border-radius:12px;padding:12px 14px;margin:12px 0;box-shadow:0 1px 2px rgba(0,0,0,.05)}
.card-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:6px}
.card-title{font-weight:700;color:#111827}
.card-desc{color:#6b7280;font-size:13px;margin-top:4px}
.due{color:#6b7280;font-size:12px;background:#f8fafc;border:1px solid #e5e7eb;border-radius:10px;padding:2px 8px}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;color:#fff;margin-right:6px}
.badge-work{background:#2563eb}
.badge-study{background:#7c3aed}
.badge-life{background:#059669}
.badge-health{background:#374151}
.accent{height:4px;border-radius:4px;margin-top:8px;width:72px}
.accent-work{background:#2563eb}
.accent-study{background:#7c3aed}
.accent-life{background:#059669}
.accent-health{background:#374151}
.actions{display:flex;justify-content:flex-end;gap:8px;margin-top:8px}
.btn{display:inline-block;font-size:12px;border-radius:8px;padding:6px 12px;border:1px solid #e5e7eb;background:#fff;color:#111827;text-decoration:none}
.btn:hover{background:#f3f4f6}
.btn-red{background:#ef4444;border-color:#ef4444;color:#fff}
.btn-red:hover{background:#dc2626}
</style>
                    """,
                    unsafe_allow_html=True,
                )
                title_map = {1: ("A象限", "重要且紧急"), 2: ("B象限", "重要但不紧急"), 3: ("C象限", "紧急但不重要"), 4: ("D象限", "不重要且不紧急")}
                def _badge_class(cat: str) -> str:
                    return {"工作": "badge-work", "学习": "badge-study", "生活": "badge-life", "健康": "badge-health"}.get(cat, "badge-work")
                # 使用两行两列布局，保证每块等宽；通过最小高度统一高度
                row1 = st.columns(2)
                with row1[0]:
                    cards_html = ['<div class="cell"><div class="quad-panel panel-a"><div class="panel-title">A象限</div><div class="panel-sub">重要且紧急</div>']
                    for t in quad_map[1]:
                        due = fmt_due(t.due_at, completed=t.completed)
                        cls = _badge_class(t.category)
                        accent_cls = {"工作":"accent-work","学习":"accent-study","生活":"accent-life","健康":"accent-health"}.get(t.category,"accent-work")
                        cards_html.append(
                            f"<div class='card'>"
                            f"  <div class='card-head'><span class='badge {cls}'>{t.category}</span><span class='due'>{'✅ 已完成 | ' if t.completed else '📌 ' + getattr(t,'priority','中') + ' | '}🗓️ {due}{' | 🔁' if getattr(t,'is_recurring', False) else ''}</span></div>"
                            f"  <div class='card-title'>{t.title}</div>"
                            f"  <div class='card-desc'>{t.description}</div>"
                            f"  <div class='accent {accent_cls}'></div>"
                            f"  <div class='actions'><a class='btn' href='?edit_id={t.id}'>编辑</a><a class='btn btn-red' href='?confirm_delete={t.id}'>删除</a></div>"
                            f"</div>"
                        )
                    cards_html.append("</div></div>")
                    st.markdown("".join(cards_html), unsafe_allow_html=True)
                with row1[1]:
                    cards_html = ['<div class="cell"><div class="quad-panel panel-b"><div class="panel-title">B象限</div><div class="panel-sub">重要但不紧急</div>']
                    for t in quad_map[2]:
                        due = fmt_due(t.due_at, completed=t.completed)
                        cls = _badge_class(t.category)
                        accent_cls = {"工作":"accent-work","学习":"accent-study","生活":"accent-life","健康":"accent-health"}.get(t.category,"accent-work")
                        cards_html.append(
                            f"<div class='card'>"
                            f"  <div class='card-head'><span class='badge {cls}'>{t.category}</span><span class='due'>{'✅ 已完成 | ' if t.completed else '📌 ' + getattr(t,'priority','中') + ' | '}🗓️ {due}{' | 🔁' if getattr(t,'is_recurring', False) else ''}</span></div>"
                            f"  <div class='card-title'>{t.title}</div>"
                            f"  <div class='card-desc'>{t.description}</div>"
                            f"  <div class='accent {accent_cls}'></div>"
                            f"  <div class='actions'><a class='btn' href='?edit_id={t.id}'>编辑</a><a class='btn btn-red' href='?confirm_delete={t.id}'>删除</a></div>"
                            f"</div>"
                        )
                    cards_html.append("</div></div>")
                    st.markdown("".join(cards_html), unsafe_allow_html=True)
                row2 = st.columns(2)
                with row2[0]:
                    cards_html = ['<div class="cell"><div class="quad-panel panel-c"><div class="panel-title">C象限</div><div class="panel-sub">紧急但不重要</div>']
                    for t in quad_map[3]:
                        due = fmt_due(t.due_at, completed=t.completed)
                        cls = _badge_class(t.category)
                        accent_cls = {"工作":"accent-work","学习":"accent-study","生活":"accent-life","健康":"accent-health"}.get(t.category,"accent-work")
                        cards_html.append(
                            f"<div class='card'>"
                            f"  <div class='card-head'><span class='badge {cls}'>{t.category}</span><span class='due'>{'✅ 已完成 | ' if t.completed else '📌 ' + getattr(t,'priority','中') + ' | '}🗓️ {due}{' | 🔁' if getattr(t,'is_recurring', False) else ''}</span></div>"
                            f"  <div class='card-title'>{t.title}</div>"
                            f"  <div class='card-desc'>{t.description}</div>"
                            f"  <div class='accent {accent_cls}'></div>"
                            f"  <div class='actions'><a class='btn' href='?edit_id={t.id}'>编辑</a><a class='btn btn-red' href='?confirm_delete={t.id}'>删除</a></div>"
                            f"</div>"
                        )
                    cards_html.append("</div></div>")
                    st.markdown("".join(cards_html), unsafe_allow_html=True)
                with row2[1]:
                    cards_html = ['<div class="cell"><div class="quad-panel panel-d"><div class="panel-title">D象限</div><div class="panel-sub">不重要且不紧急</div>']
                    for t in quad_map[4]:
                        due = fmt_due(t.due_at, completed=t.completed)
                        cls = _badge_class(t.category)
                        accent_cls = {"工作":"accent-work","学习":"accent-study","生活":"accent-life","健康":"accent-health"}.get(t.category,"accent-work")
                        cards_html.append(
                            f"<div class='card'>"
                            f"  <div class='card-head'><span class='badge {cls}'>{t.category}</span><span class='due'>{'✅ 已完成 | ' if t.completed else '📌 ' + getattr(t,'priority','中') + ' | '}🗓️ {due}{' | 🔁' if getattr(t,'is_recurring', False) else ''}</span></div>"
                            f"  <div class='card-title'>{t.title}</div>"
                            f"  <div class='card-desc'>{t.description}</div>"
                            f"  <div class='accent {accent_cls}'></div>"
                            f"  <div class='actions'><a class='btn' href='?edit_id={t.id}'>编辑</a><a class='btn btn-red' href='?confirm_delete={t.id}'>删除</a></div>"
                            f"</div>"
                        )
                    cards_html.append("</div></div>")
                    st.markdown("".join(cards_html), unsafe_allow_html=True)
            # 分类与象限分组（保留原功能，当前视图切换不暴露入口）
            elif view_mode == "按分类分组":
                categories = st.session_state.task_manager.get_all_categories()
                if not categories:
                    st.info("暂无任务，请添加新任务")
                else:
                    for category in categories:
                        tasks = st.session_state.task_manager.get_tasks_by_category(category, order_by=order_by, ascending=ascending)
                        tasks = _apply_status_filter(tasks)
                        if tasks:
                            st.markdown(f"### 📁 {category} ({len(tasks)})")
                            for task in tasks:
                                with st.expander(
                                    f"{quadrant_icon(task.quadrant)} {task.title} - {quadrant_label(task.quadrant)}",
                                    expanded=not task.completed,
                                ):
                                    st.write(f"**描述**: {task.description}")
                                    st.write(f"**象限**: {quadrant_label(task.quadrant)}")
                                    st.write(f"**创建时间**: {task.created_at.strftime('%Y-%m-%d %H:%M')}")
                                    if getattr(task, "due_at", None):
                                        st.write(f"**截止时间**: {task.due_at.strftime('%Y-%m-%d %H:%M')}")
                                    hist = st.session_state.task_manager.get_completion_history(task.id)
                                    if hist:
                                        st.write("**完成历史**:")
                                        for ev in hist:
                                            st.write(f"- {('完成' if ev.action == 'complete' else '重新打开')} 于 {ev.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                                    col_btn1, col_btn2, col_btn3 = st.columns(3)
                                    with col_btn1:
                                        if st.button(f"编辑", key=f"edit_{task.id}"):
                                            st.session_state.editing_task_id = task.id
                                            st.rerun()
                                    with col_btn2:
                                        if st.button(f"完成" if not task.completed else "取消完成", key=f"complete_{task.id}"):
                                            st.session_state.task_manager.update_task(task.id, completed=not task.completed)
                                            st.rerun()
                                    with col_btn3:
                                        if st.button(f"删除", key=f"delete_{task.id}"):
                                            st.session_state.task_manager.delete_task(task.id)
                                            st.rerun()
            elif view_mode == "按象限分组":
                quadrants = [1, 2, 3, 4]
                for quadrant in quadrants:
                    tasks = st.session_state.task_manager.get_tasks_by_quadrant(quadrant, order_by=order_by, ascending=ascending)
                    tasks = _apply_status_filter(tasks)
                    if tasks:
                        st.markdown(f"### {quadrant_icon(quadrant)} {quadrant_label(quadrant)} ({len(tasks)})")
                        for task in tasks:
                            with st.expander(f"{task.title} - {task.category}", expanded=not task.completed):
                                st.write(f"**描述**: {task.description}")
                                st.write(f"**分类**: {task.category}")
                                st.write(f"**象限**: {quadrant_label(task.quadrant)}")
                                st.write(f"**创建时间**: {task.created_at.strftime('%Y-%m-%d %H:%M')}")
                                if getattr(task, "due_at", None):
                                    st.write(f"**截止时间**: {task.due_at.strftime('%Y-%m-%d %H:%M')}")
                                hist = st.session_state.task_manager.get_completion_history(task.id)
                                if hist:
                                    st.write("**完成历史**:")
                                    for ev in hist:
                                        st.write(f"- {('完成' if ev.action == 'complete' else '重新打开')} 于 {ev.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                                col_btn1, col_btn2, col_btn3 = st.columns(3)
                                with col_btn1:
                                    if st.button(f"编辑", key=f"edit_{task.id}"):
                                        st.session_state.editing_task_id = task.id
                                        st.rerun()
                                with col_btn2:
                                    if st.button(f"完成" if not task.completed else "取消完成", key=f"complete_{task.id}"):
                                        st.session_state.task_manager.update_task(task.id, completed=not task.completed)
                                        st.rerun()
                                with col_btn3:
                                    if st.button(f"删除", key=f"delete_{task.id}"):
                                        st.session_state.task_manager.delete_task(task.id)
                                        st.rerun()
        if view_mode == "日历视图":
            st.subheader("日历视图")
            today = datetime.now()
            cal_mode = st.radio("模式", ["月视图", "周视图", "日视图"], horizontal=True, key="cal_mode")
            if "cal_year" not in st.session_state:
                st.session_state.cal_year = today.year
            if "cal_month" not in st.session_state:
                st.session_state.cal_month = today.month
            st.markdown(
                """
<style>
.cal-day{display:inline-block;font-weight:700;padding:2px 8px;border-radius:8px;color:#e5e7eb}
.cal-today{background:#fde68a;color:#111827;border:1px solid #f59e0b}
.cal-event{font-size:13px}
.cal-past{color:#9ca3af}
</style>
                """,
                unsafe_allow_html=True,
            )
            col_nav = st.columns([1, 1, 2, 1, 1])
            with col_nav[0]:
                if st.button("◀", key="cal_prev"):
                    if st.session_state.cal_month == 1:
                        st.session_state.cal_month = 12
                        st.session_state.cal_year -= 1
                    else:
                        st.session_state.cal_month -= 1
                    st.rerun()
            with col_nav[1]:
                if st.button("今天", key="cal_today"):
                    st.session_state.cal_year = today.year
                    st.session_state.cal_month = today.month
                    st.rerun()
            with col_nav[3]:
                if st.button("▶", key="cal_next"):
                    if st.session_state.cal_month == 12:
                        st.session_state.cal_month = 1
                        st.session_state.cal_year += 1
                    else:
                        st.session_state.cal_month += 1
                    st.rerun()
            if cal_mode == "月视图":
                st.markdown(f"#### {st.session_state.cal_year}年{st.session_state.cal_month}月")
                year = st.session_state.cal_year
                month = st.session_state.cal_month
                first_day = datetime(year, month, 1)
                last_day = datetime(year + (1 if month == 12 else 0), 1 if month == 12 else month + 1, 1) - timedelta(seconds=1)
                cal = calendar.Calendar(firstweekday=6)  # 周日为首
                tasks_in_month = st.session_state.task_manager.get_tasks_by_due_date_range(first_day, last_day, order_by="due_at", ascending=True)
                tasks_in_month = _apply_status_filter(tasks_in_month)
                by_date = {}
                for t in tasks_in_month:
                    dkey = t.due_at.date()
                    by_date.setdefault(dkey, []).append(t)
                header_cols = st.columns(7)
                for idx, wd in enumerate(["周日", "周一", "周二", "周三", "周四", "周五", "周六"]):
                    header_cols[idx].markdown(f"**{wd}**")
                for week in cal.monthdayscalendar(year, month):
                    cols = st.columns(7)
                    for i, day in enumerate(week):
                        with cols[i]:
                            if day == 0:
                                st.write(" ")
                                continue
                            is_today = (year == today.year and month == today.month and day == today.day)
                            focus_link = f"?view=列表视图&focus_date={datetime(year, month, day).date().isoformat()}"
                            st.markdown(f"<a href='{focus_link}' class='cal-day{' cal-today' if is_today else ''}'>{day}日</a>", unsafe_allow_html=True)
                            dt_key = datetime(year, month, day).date()
                            ws = by_date.get(dt_key, [])
                            if not ws:
                                st.write(" ")
                            else:
                                ws_sorted = sorted(ws, key=lambda x: x.due_at)
                                show = ws_sorted[:3]
                                more = len(ws_sorted) - len(show)
                                for t in show:
                                    icon = "🔴" if t.quadrant == 1 else ("🟠" if t.quadrant == 2 else ("🟡" if t.quadrant == 3 else "🟢"))
                                    overdue = (not t.completed) and is_overdue(t.due_at, now=today)
                                    icon = "✅" if t.completed else icon
                                    label = f"{t.title}{'（已完成）' if t.completed else ''}"
                                    st.markdown(f"{icon} <span class='cal-event{' cal-past' if overdue else ''}'>{label}</span>", unsafe_allow_html=True)
                                if more > 0:
                                    st.markdown(f"[更多 {more} 条]({focus_link})", unsafe_allow_html=True)
                no_due = [t for t in st.session_state.task_manager.get_all_tasks() if getattr(t, 'due_at', None) is None]
                no_due = _apply_status_filter(no_due)
                if no_due:
                    st.markdown("#### 无日期任务")
                    for t in no_due[:10]:
                        st.write(f"{quadrant_icon(t.quadrant)} {t.title} - {t.category}")
            elif cal_mode == "周视图":
                ws, we = week_range(today, sunday_first=True)
                st.markdown(f"#### 本周 {ws.strftime('%Y-%m-%d')} 至 {we.strftime('%Y-%m-%d')}")
                tasks = st.session_state.task_manager.get_tasks_by_due_date_range(ws, we, order_by="due_at", ascending=True)
                tasks = _apply_status_filter(tasks)
                by_date = {}
                for t in tasks:
                    by_date.setdefault(t.due_at.date(), []).append(t)
                for d in sorted(by_date.keys()):
                    st.markdown(f"**{d.strftime('%Y-%m-%d')}**")
                    for t in sorted(by_date[d], key=lambda x: x.due_at):
                        urgent = is_urgent(t.due_at, now=today)
                        rt = remaining_time_str(t.due_at, now=today)
                        label = f"{'✅ 已完成' if t.completed else ('⚠️ 紧急' if urgent else '进行中')}"
                        st.write(f"{quadrant_icon(t.quadrant)} {t.title} - {t.category} - 截止 {t.due_at.strftime('%H:%M')} - {label} - {rt}")
            else:
                focus_date = st.session_state.get("focus_date")
                the_day = datetime.strptime(focus_date, "%Y-%m-%d") if focus_date else today
                ds, de = day_range(the_day)
                st.markdown(f"#### {the_day.strftime('%Y-%m-%d')}")
                tasks = st.session_state.task_manager.get_tasks_by_due_date_range(ds, de, order_by="due_at", ascending=True)
                tasks = _apply_status_filter(tasks)
                if not tasks:
                    st.info("该日无任务")
                else:
                    for t in tasks:
                        urgent = is_urgent(t.due_at, now=today)
                        rt = remaining_time_str(t.due_at, now=today)
                        label = f"{'✅ 已完成' if t.completed else ('⚠️ 紧急' if urgent else '进行中')}"
                        st.write(f"{quadrant_icon(t.quadrant)} {t.title} - {t.category} - 截止 {t.due_at.strftime('%H:%M')} - {label} - {rt}")
        if False:
            st.subheader("分类管理")
            cats = st.session_state.task_manager.get_all_categories()
            counts = {c: 0 for c in cats}
            for t in st.session_state.task_manager.get_all_tasks():
                counts[t.category] = counts.get(t.category, 0) + 1
            for c in cats:
                st.write(f"- {c}: {counts.get(c, 0)}")
        if False:
            st.subheader("添加/编辑任务")
            if st.session_state.editing_task_id:
                task = st.session_state.task_manager.get_task(st.session_state.editing_task_id)
                submit_text = "更新任务"
            else:
                task = None
                submit_text = "添加任务"
            tpl_list2 = get_prompt_templates()
            tpl_titles2 = [t["title"] for t in tpl_list2]
            sel2 = st.selectbox("提示词模板", ["不使用模板"] + tpl_titles2, index=0, key="tpl_tab_sel")
            if st.button("应用模板", key="tpl_tab_apply") and sel2 != "不使用模板":
                t2 = next(x for x in tpl_list2 if x["title"] == sel2)
                st.session_state["prefill_title_tab"] = t2["title"]
                st.session_state["prefill_desc_tab"] = t2["description"]
                st.session_state["prefill_cat_tab"] = t2["category"]
                st.session_state["prefill_quad_tab"] = t2["quadrant"]
                st.rerun()
            with st.form("task_form_tab"):
                title = st.text_input("任务标题", value=(task.title if task else st.session_state.get("prefill_title_tab", "")), key="tab_title")
                description = st.text_area("任务描述", value=(task.description if task else st.session_state.get("prefill_desc_tab", "")), key="tab_desc")
                categories = st.session_state.task_manager.get_all_categories()
                def _cat_idx2(cats, val):
                    try:
                        return cats.index(val)
                    except Exception:
                        return 0
                category = st.selectbox("分类", categories, index=_cat_idx2(categories, task.category if task else st.session_state.get("prefill_cat_tab", categories[0])), key="tab_cat")
                quadrant_options = [1, 2, 3, 4]
                quadrant_labels = [quadrant_label(q) for q in quadrant_options]
                selected_quadrant_label = st.selectbox("象限", quadrant_labels, index=(quadrant_options.index(task.quadrant) if task else _cat_idx2(quadrant_options, st.session_state.get("prefill_quad_tab", 1))), key="tab_quad")
                quadrant = quadrant_options[quadrant_labels.index(selected_quadrant_label)]
                enable_due = st.checkbox("设置截止时间（可选）", value=bool(task and getattr(task, "due_at", None)), key="tab_enable_due")
                due_dt = None
                if enable_due:
                    default_date = (task.due_at.date() if task and task.due_at else date.today())
                    default_time = (task.due_at.time() if task and task.due_at else time(18, 0))
                    d = st.date_input("截止日期", value=default_date, key="tab_due_date")
                    t_in = st.time_input("截止时间", value=default_time, key="tab_due_time")
                    try:
                        due_dt = datetime.combine(d, t_in)
                    except Exception:
                        due_dt = None
                submitted = st.form_submit_button(submit_text, use_container_width=True)
                if submitted:
                    vt, vm = validate_title(title)
                    if vt == "error":
                        st.error(vm)
                    else:
                        if st.session_state.editing_task_id:
                            st.session_state.task_manager.update_task(
                                st.session_state.editing_task_id,
                                title=title,
                                description=description,
                                category=category,
                                quadrant=quadrant,
                                due_at=due_dt if enable_due else None
                            )
                            st.session_state.editing_task_id = None
                            st.success("任务已更新！")
                        else:
                            st.session_state.task_manager.add_task(
                                title=title,
                                description=description,
                                category=category,
                                quadrant=quadrant,
                                due_at=due_dt if enable_due else None
                            )
                            st.success("任务已添加！")
                        st.rerun()
    st.markdown("---")
    _all = st.session_state.task_manager.get_all_tasks()
    try:
        _all = _dedupe_title_keep_latest(_all)
    except Exception:
        pass
    stats = compute_task_stats(_all)
    st.info(f"📊 任务统计: 总计 {stats['total']} 个任务，过期 {stats['overdue']} 个，待完成 {stats['upcoming']} 个，无截止 {stats['no_due']} 个（已完成 {stats['completed']} 个）")
    st.markdown("---")
    st.subheader("🧩 提示词 & 上下文工程")
    with st.form("prompt_form"):
        purpose = st.text_area("目标任务/意图", placeholder="例如：审查鉴权与任务隔离代码，给出修复建议与测试补充")
        include_user = st.checkbox("包含用户信息", value=True)
        include_tasks = st.checkbox("包含任务列表", value=True)
        include_stats = st.checkbox("包含统计信息", value=True)
        include_skills = st.checkbox("包含可用技能提示", value=True)
        max_tasks = st.slider("任务列表数量", min_value=1, max_value=20, value=6)
        extra = st.text_area("补充说明（可选）", placeholder="例如：输出格式为摘要/发现/建议/测试清单")
        gen = st.form_submit_button("生成提示词", use_container_width=True)
        if gen:
            pm = PromptManager(st.session_state.task_manager, st.session_state.user)
            cfg = PromptConfig(
                purpose=purpose or "General",
                include_user=include_user,
                include_tasks=include_tasks,
                include_stats=include_stats,
                include_skills=include_skills,
                max_tasks=max_tasks,
                extra=extra or None,
            )
            prompt_text = pm.build(cfg)
            st.code(prompt_text)
            st.download_button("下载提示词", data=prompt_text, file_name="prompt.txt")

if __name__ == "__main__":
    main()
