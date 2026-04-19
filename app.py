import streamlit as st
import logging
from loguru_config import init_loguru
from task_manager import TaskManager
from prompt_manager import PromptManager, PromptConfig
from datetime import datetime, date, time, timedelta
import calendar
import re
import html
import os
from typing import List, Optional
from natural_language_tasks import NATURAL_TASK_EXAMPLES_TEXT, parse_natural_task_lines
from prompt_templates import get_prompt_templates
from pomodoro_manager import PomodoroManager
import time as _ptime
from weekly_report_manager import WeeklyReportManager

st.set_page_config(page_title="个人能效管理", page_icon="📋", layout="wide")
init_loguru(app_name="streamlit_app")
_log = logging.getLogger("zgc.ui")


def get_prompt_tool_mode(dev_mode: bool, opened: bool) -> str:
    if not dev_mode:
        return "hidden"
    return "panel" if opened else "launcher"


def is_dev_runtime_enabled(flag_value: Optional[str]) -> bool:
    value = str(flag_value or "").strip().lower()
    return value in {"1", "true", "yes", "on"}


def should_auto_boot_demo(user: Optional[str], dev_mode: bool) -> bool:
    return bool(dev_mode and not user)


def should_show_auth_page(user: Optional[str], dev_mode: bool) -> bool:
    return bool((not user) and (not dev_mode))


def _open_prompt_tool() -> None:
    st.session_state.show_prompt_tool = True


def _close_prompt_tool() -> None:
    st.session_state.show_prompt_tool = False


def _open_nl_quick_input() -> None:
    st.session_state.show_nl_quick_input = True


def _close_nl_quick_input() -> None:
    st.session_state.show_nl_quick_input = False


def _render_prompt_tool_form() -> None:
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


def _render_prompt_tool_launcher() -> None:
    mode = get_prompt_tool_mode(bool(st.session_state.get("dev_mode")), bool(st.session_state.get("show_prompt_tool")))
    if mode == "hidden":
        st.session_state.show_prompt_tool = False
        return

    st.markdown("---")
    c1, c2 = st.columns([1, 5])
    with c1:
        st.button("打开提示词工具", key="open_prompt_tool", use_container_width=True, on_click=_open_prompt_tool)
    with c2:
        st.caption("仅开发模式可见，用于把用户、任务、统计等上下文整理成 AI 可复用提示词。")

    if mode != "panel":
        return

    if hasattr(st, "dialog"):
        @st.dialog("🧩 提示词 & 上下文工程")
        def _prompt_tool_dialog():
            _render_prompt_tool_form()
            st.button("关闭", key="close_prompt_tool_dialog", use_container_width=True, on_click=_close_prompt_tool)

        _prompt_tool_dialog()
    else:
        with st.expander("🧩 提示词 & 上下文工程", expanded=True):
            _render_prompt_tool_form()
            st.button("关闭", key="close_prompt_tool_fallback", use_container_width=True, on_click=_close_prompt_tool)

def _inject_theme():
    st.markdown(
        """
<style>
:root{
  --primary:#ff5733;
  --primary-light:#ff7a59;
  --primary-dark:#e64a29;
  --quad-a:#ff3333;
  --quad-b:#ffcc00;
  --quad-c:#9966ff;
  --quad-d:#33cc99;
  --pomodoro-work:#ff3333;
  --pomodoro-short:#33cc99;
  --pomodoro-long:#3399ff;
  --report-bg:#fff9e6;
  --report-sticker:#ffe08a;
  --bg-light:#ffffff;
  --bg-medium:#f5f7fa;
  --bg-dark:#1a1a1a;
  --text:#1a1a1a;
  --text-medium:#4d4d4d;
  --text-light:#808080;
  --line:#eadfd6;
  --shadow-1:2px 4px 12px rgba(0,0,0,0.1), 0 1px 2px rgba(0,0,0,0.08);
  --shadow-2:4px 8px 24px rgba(0,0,0,0.12), 0 2px 4px rgba(0,0,0,0.08);
  --transition-time:.3s;
}
.stApp, body, html{color:var(--text) !important;}
[data-testid="stAppViewContainer"]{
  background:
    radial-gradient(circle at 8% 8%, rgba(255,122,89,.18), transparent 22%),
    radial-gradient(circle at 92% 14%, rgba(255,204,0,.18), transparent 20%),
    linear-gradient(180deg, #fffaf4 0%, #fff4ea 100%);
}
[data-testid="stSidebar"]{
  background:rgba(255,249,238,.92) !important;
  border-right:1px solid #f1d9cb;
}
[data-testid="stAppViewContainer"]{color-scheme:light}
[data-testid="stMarkdownContainer"] *{color:var(--text) !important;}
h1,h2,h3,h4,h5,h6,
p:not(.pomodoro-note):not(.pomodoro-progress-label),
span:not(.timer-value):not(.pomodoro-progress-fill),
label,li,small,em,strong,
div:not(.timer-value):not(.pomodoro-time):not(.pomodoro-task):not(.pomodoro-stage):not(.pomodoro-note):not(.pomodoro-progress-label){
  color:var(--text) !important;
}
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li{color:var(--text-medium) !important;}
[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h1 span{
  font-weight:900 !important;color:var(--primary) !important;
}
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h2 span{color:var(--primary-dark) !important;font-weight:900 !important;}
[data-testid="stMarkdownContainer"] h3,
[data-testid="stMarkdownContainer"] h3 span{color:var(--primary) !important;font-weight:800 !important;}
[data-testid="stMarkdownContainer"] h4,
[data-testid="stMarkdownContainer"] h4 span{color:var(--text) !important;font-weight:800 !important;}
[data-testid="stMarkdownContainer"] a{color:var(--primary-dark) !important;}
input,textarea,select{color:var(--text) !important;}
.block-container{padding-top:4.5rem}
[data-testid="stHeader"]{
  position: sticky; top:0; z-index:1000;
  background: rgba(255,250,244,.95) !important;
  border-bottom:2px solid #ffd5c8;
  box-shadow: var(--shadow-1);
}
[data-testid="stExpander"] div[role="button"]{
  background:#fffdf8 !important;
  background-color:#fffdf8 !important;
  border:1px solid var(--line) !important;
  border-radius:14px 14px 4px 14px !important;
  box-shadow:var(--shadow-1) !important;
  color:var(--text) !important;
}
[data-testid="stExpander"] div[role=\"button\"]::before,
[data-testid="stExpander"] div[role=\"button\"]::after{
  background:transparent !important;
}
[data-testid="stExpander"] summary,
.st-expanderHeader{
  background:#fffdf8 !important;
  background-color:#fffdf8 !important;
  border:1px solid var(--line) !important;
  border-radius:14px 14px 4px 14px !important;
  color:var(--text) !important;
}
[data-testid="stExpander"]{
  background:transparent !important;
}
[data-testid="stExpander"] .st-expanderContent,
[data-testid="stExpander"] > div:nth-child(2){
  background:#fffdf8 !important;
  background-color:#fffdf8 !important;
  border:1px solid var(--line) !important;
  border-radius:4px 14px 14px 14px !important;
  box-shadow:var(--shadow-1) !important;
}
.stButton>button{
  height:48px;
  border-radius:999px;
  border:2px solid transparent;
  background:var(--primary);
  box-shadow:var(--shadow-1);
  color:#ffffff;
  font-weight:800;
  transition:transform var(--transition-time) ease, box-shadow var(--transition-time) ease, filter var(--transition-time) ease
}
.stButton>button:hover{
  transform:scale(1.03);
  box-shadow:var(--shadow-2);
  filter:brightness(1.03);
}
.stButton>button:active{transform:scale(.98)}
[data-testid="stSelectbox"] div[role="combobox"]{
  border-radius:16px;
  border:1px solid var(--line);
  box-shadow:var(--shadow-1);
  background:#fffdf8
}
[data-testid="stSelectbox"] input{color:var(--text) !important;}
div[role="listbox"]{
  background:#ffffff !important;
  color:var(--text) !important;
  border:1px solid var(--line) !important;
  box-shadow:var(--shadow-1) !important;
}
div[role="option"]{color:var(--text) !important;}
[data-testid="stSelectbox"] *::placeholder{color:#9ca3af !important;}
[data-testid="stMetric"]{
  background:#fffdf8;
  border:1px solid #ffd6cb;
  border-radius:20px 6px 20px 20px;
  box-shadow:var(--shadow-1);
  padding:10px 14px;
}
[data-testid="stMetricValue"]{color:var(--primary);font-weight:900}
[data-testid="stMetricLabel"]{color:var(--text-light)}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input{
  background:#fffdf8 !important;
  border:1px solid var(--line) !important;
  border-radius:16px !important;
}
[data-testid="stRadio"] > div{
  display:flex;
  gap:8px;
  flex-wrap:wrap;
}
[data-testid="stRadio"] label{
  margin-right:0;
}
[data-testid="stRadio"] label div[role="radio"]{
  border-radius:999px;
  border:1px solid #ffd8ce;
  padding:8px 14px;
  font-weight:800;
  box-shadow:none;
  background:#fff1ec;
  color:var(--primary-dark);
}
[data-testid="stRadio"] label div[role="radio"].st-af{
  background:var(--primary);
  color:#ffffff;
  border-color:var(--primary);
}
.wk-sec{
  display:inline-flex;align-items:center;justify-content:center;
  width:28px;height:28px;border-radius:999px;margin-right:8px;
  font-weight:900;font-size:14px;color:#ffffff;
  box-shadow:var(--shadow-1);
}
.wk-sec-1{background:var(--quad-a)}
.wk-sec-2{background:var(--quad-b);color:#7a5200}
.wk-sec-3{background:var(--quad-c)}
.wk-sec-4{background:var(--quad-d)}
.wk-badge{
  display:inline-flex;align-items:center;justify-content:center;
  padding:2px 10px;border-radius:999px;font-weight:800;font-size:12px;
  border:1px dashed #ffc8ba;margin-left:8px;letter-spacing:.3px;
  background:#fff4ef;color:var(--primary-dark);
}
.wk-item{
  display:inline-flex;align-items:center;gap:8px;
  padding:6px 12px;border-radius:999px;border:1px solid #efdccf;
  background:#fffdf8;
  box-shadow:var(--shadow-1);
}
.wk-item-done{border-color:#bfe6d7}
.wk-item-new{border-color:#decdfb}
.wk-item-focus{border-color:#ffd2c2}
.wk-tag{
  display:inline-flex;align-items:center;justify-content:center;
  padding:1px 8px;border-radius:999px;font-weight:900;font-size:12px;
  color:#ffffff;
}
.wk-tag-focus{background:var(--primary)}
.wk-tag-learn{background:var(--quad-c)}
.wk-tag-done{background:var(--quad-d)}
.wk-tag-idea{background:#7e5bef}
.wk-sec{
  box-shadow:var(--shadow-1);
}
.wk-badge-top{background:#fff4ef;color:var(--primary-dark)}
.pomo-chip .stButton>button{
  background:#fff1ec;border-color:#ffcfbf;color:var(--primary-dark)
}
.chip-work .stButton>button{
  background:var(--pomodoro-work);
  border-color:transparent;color:#ffffff
}
.chip-short .stButton>button{
  background:var(--pomodoro-short);
  border-color:transparent;color:#ffffff
}
.chip-long .stButton>button{
  background:var(--pomodoro-long);
  border-color:transparent;color:#ffffff
}
.pomo-card{
  background:#fffdf8;border:1px solid var(--line);border-radius:20px 6px 20px 20px;box-shadow:var(--shadow-1);
  padding:22px 22px 18px;position:relative;margin:8px 0 12px 0
}
.pomo-card-topbar{
  position:absolute;left:12px;right:12px;top:10px;height:6px;border-radius:8px;background:var(--primary);
}
.timer-title{
  margin-top:14px;text-align:center;font-size:16px;color:var(--text-light)
}
.timer-value{
  text-align:center;font-weight:900;font-size:88px;letter-spacing:2px;line-height:1.05;color:var(--primary) !important;
}
.pomo-start .stButton>button{
  background:var(--primary);border-color:transparent;color:#ffffff
}
.pomo-pause .stButton>button{
  background:#fff6df;border-color:#f7d37a;color:#8b6300
}
.pomo-reset .stButton>button{
  background:transparent;border-color:#c7bdb5;color:var(--text-medium)
}
.weekly-gen .stButton>button{
  background:var(--primary);
  border-color:transparent;color:#ffffff
}
.weekly-save .stButton>button{
  background:var(--quad-d);border-color:transparent;color:#ffffff
}
.weekly-del .stButton>button{
  background:#fff1ec;
  border-color:#ffcab9;color:var(--primary-dark)
}
.weekly-hero-title{
  margin-top:14px;text-align:center;font-weight:900;font-size:34px;letter-spacing:.3px;
  color:var(--primary) !important;
}
.weekly-hero-sub{margin-top:6px;text-align:center;color:var(--text-light);font-size:14px}
.card-soft{
  background:var(--bg-light);border:1px solid var(--line);border-radius:16px;box-shadow:var(--shadow-1);padding:16px
}
.home-burst{
  display:grid;
  grid-template-columns:1.5fr .9fr;
  gap:18px;
  background:#fff7f2;
  border:1px solid #ffd5c8;
  box-shadow:var(--shadow-1);
  border-radius:24px 10px 24px 24px;
  padding:22px;
  margin:10px 0 20px;
}
.home-kicker{
  display:inline-flex;
  align-items:center;
  padding:4px 10px;
  border-radius:999px;
  background:#ffe6de;
  color:var(--primary-dark);
  font-weight:900;
  margin-bottom:10px;
}
.home-summary{font-size:22px;font-weight:800;line-height:1.5}
.home-meta{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px;color:var(--text-medium);font-weight:700}
.home-meta span{
  display:inline-flex;align-items:center;padding:4px 10px;border-radius:999px;background:#fffdf8;border:1px solid #f2dfd4;
}
.home-meters,.home-cat-stack{display:flex;flex-direction:column;gap:10px;margin-top:16px}
.meter-row{display:grid;grid-template-columns:130px 1fr 28px;gap:10px;align-items:center}
.meter-row.compact{grid-template-columns:44px 1fr 24px}
.meter-label{font-size:12px;color:var(--text-medium);font-weight:700}
.meter-value{font-size:12px;font-weight:800;color:var(--text-medium);text-align:right}
.meter-track{height:10px;border-radius:999px;background:#ffe5dc;overflow:hidden;border:1px solid #ffd6ca}
.meter-fill{display:block;height:100%;border-radius:999px}
.meter-fill.quad-a{background:var(--quad-a)}
.meter-fill.quad-b{background:var(--quad-b)}
.meter-fill.quad-c{background:var(--quad-c)}
.meter-fill.quad-d{background:var(--quad-d)}
.meter-fill.accent-work{background:#1e40af}
.meter-fill.accent-study{background:#9333ea}
.meter-fill.accent-life{background:#10b981}
.meter-fill.accent-health{background:#f97316}
.home-burst-side{display:flex;flex-direction:column;justify-content:center;align-items:center;gap:14px}
.mini-ring{
  width:110px;height:110px;border-radius:50%;display:flex;align-items:center;justify-content:center;
  box-shadow:var(--shadow-1);padding:10px;
}
.mini-ring-inner{
  width:82px;height:82px;border-radius:50%;background:#fffdf8;display:flex;flex-direction:column;align-items:center;justify-content:center;
}
.mini-ring-inner strong{font-size:28px;line-height:1}
.mini-ring-inner span{font-size:12px;color:var(--text-light)}
.matrix-wrap{position:relative;margin-top:8px}
.matrix{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:1fr 1fr;grid-gap:16px;}
.cell{min-height:560px;display:flex;flex-direction:column;}
.quad-panel{
  position:relative;
  flex:1;
  padding:18px 16px 8px;
  box-shadow:var(--shadow-1);
  background-clip:padding-box;
  border:1px solid;
}
.panel-a{
  background:rgba(255,51,51,.14);
  border-color:var(--quad-a);
  clip-path:polygon(0 0, 100% 0, 100% 85%, 85% 100%, 0 100%);
  background-image:linear-gradient(45deg, rgba(255,51,51,.12) 25%, transparent 25%, transparent 75%, rgba(255,51,51,.12) 75%);
  background-size:12px 12px;
}
.panel-b{
  background:rgba(255,204,0,.16);
  border-color:var(--quad-b);
  border-style:dashed;
  border-radius:8px;
  background-image:radial-gradient(rgba(255,204,0,.26) 1px, transparent 1px);
  background-size:12px 12px;
}
.panel-c{
  background:rgba(153,102,255,.14);
  border-color:var(--quad-c);
  border-radius:18px 6px 18px 18px;
  overflow:hidden;
}
.panel-c::before,.panel-c::after{
  content:'';
  position:absolute;
  left:0;right:0;height:4px;
  background:linear-gradient(90deg, transparent, var(--quad-c), transparent);
}
.panel-c::before{top:0}
.panel-c::after{bottom:0}
.panel-d{
  background:rgba(51,204,153,.14);
  border-color:var(--quad-d);
  clip-path:polygon(0 3%, 4% 0, 10% 2%, 16% 0, 22% 2%, 28% 0, 34% 2%, 40% 0, 46% 2%, 52% 0, 58% 2%, 64% 0, 70% 2%, 76% 0, 82% 2%, 88% 0, 94% 2%, 100% 0, 98% 8%, 100% 16%, 98% 24%, 100% 32%, 98% 40%, 100% 48%, 98% 56%, 100% 64%, 98% 72%, 100% 80%, 98% 88%, 100% 96%, 96% 100%, 88% 98%, 80% 100%, 72% 98%, 64% 100%, 56% 98%, 48% 100%, 40% 98%, 32% 100%, 24% 98%, 16% 100%, 8% 98%, 0 100%, 2% 92%, 0 84%, 2% 76%, 0 68%, 2% 60%, 0 52%, 2% 44%, 0 36%, 2% 28%, 0 20%, 2% 12%, 0 4%);
}
.panel-title{font-weight:900;font-size:22px;text-align:center;margin:2px 0}
.panel-sub{font-size:12px;color:var(--text-medium);text-align:center;margin-bottom:12px;font-weight:700}
.card.task-card{
  position:relative;
  background:#fffdf8;
  border:1px solid #efded5;
  padding:12px 14px;
  margin:12px 0;
  box-shadow:var(--shadow-1);
  transition:transform var(--transition-time) ease, box-shadow var(--transition-time) ease, opacity var(--transition-time) ease;
}
.card.task-card:hover{transform:translateY(-3px) scale(1.01);box-shadow:var(--shadow-2)}
.card.task-card:active{transform:scale(.98);opacity:.85}
.task-work{border-color:#1e40af;background:rgba(30,64,175,.05);border-radius:0}
.task-study{border-color:#9333ea;background:rgba(147,51,234,.05);clip-path:polygon(0 0, 100% 0, 100% 100%, 5% 100%)}
.task-life{
  border-color:#10b981;background:rgba(16,185,129,.05);border-radius:18px 18px 10px 10px;
}
.task-life::before,.task-life::after{
  content:'';position:absolute;left:10px;right:10px;height:3px;
  background:linear-gradient(90deg, transparent, #10b981, transparent);
}
.task-life::before{top:4px}
.task-life::after{bottom:4px}
.task-health{border-color:#f97316;background:rgba(249,115,22,.05);border-radius:24px}
.task-overdue{animation:breathing 4s ease-in-out infinite;border-width:2px}
.task-completed{opacity:.72}
.task-completed .card-title,.task-completed .card-desc,.task-completed .due{text-decoration:line-through}
.card-head,.card-bottom,.actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.card-head{margin-bottom:8px}
.card-title-row{display:flex;align-items:center;justify-content:space-between;gap:10px}
.card-title{font-weight:800;color:var(--text)}
.card-desc{color:var(--text-medium);font-size:13px;margin-top:6px}
.card-bottom{justify-content:space-between;margin-top:10px}
.badge{display:inline-flex;padding:3px 10px;border-radius:999px;font-size:12px;color:#fff;font-weight:800}
.badge-work{background:#1e40af}
.badge-study{background:#9333ea}
.badge-life{background:#10b981}
.badge-health{background:#f97316}
.task-priority{
  display:inline-flex;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:800;border:1px solid transparent;
}
.priority-high{background:#ffe1df;color:#b42318;border-color:#ffc2bd}
.priority-medium{background:#fff3d0;color:#8b6300;border-color:#f3d27b}
.priority-low{background:#ddf7ec;color:#0b7f5d;border-color:#b3ead4}
.status-sticker{
  margin-left:auto;
  display:inline-flex;align-items:center;padding:2px 8px;border-radius:4px;
  background:var(--quad-a);color:#fff;font-size:12px;font-weight:800;
}
.done-mark{font-size:16px;color:var(--quad-d);font-weight:900}
.due{font-size:12px;color:var(--text-medium)}
.accent{display:inline-flex;width:64px;height:6px;border-radius:999px}
.accent-work{background:#1e40af}
.accent-study{background:#9333ea}
.accent-life{background:#10b981}
.accent-health{background:#f97316}
.actions{justify-content:flex-end;margin-top:10px}
.btn{
  display:inline-flex;font-size:12px;align-items:center;justify-content:center;
  border-radius:999px;padding:6px 12px;border:1px solid #e5cfc4;background:#fff;color:var(--text);text-decoration:none;
}
.btn-icon{width:30px;height:30px;padding:0;font-size:15px}
.btn-red{background:#fff0ec;border-color:#ffcabd;color:var(--primary-dark)}
.more-card{
  margin:10px 0 12px;border:1px dashed #f0c8b8;border-radius:16px;
  background:rgba(255,255,255,.55);overflow:hidden
}
.more-card summary{
  list-style:none;cursor:pointer;padding:12px 14px;font-weight:800;color:var(--primary-dark);
  background:rgba(255,247,242,.9)
}
.more-card summary::-webkit-details-marker{display:none}
.more-card summary::after{content:'展开';float:right;color:var(--text-light);font-weight:600}
.more-card[open] summary::after{content:'收起'}
.more-card-body{padding:0 12px 8px}
.pomodoro-toolbar{
  margin:10px 0 14px;
}
.pomodoro-card-shell{
  background:transparent;
  color:#ffffff;
  border-radius:24px;
  padding:8px 0 10px;
  margin:8px 0 14px;
}
.pomodoro-card-shell .pomodoro-task,
.pomodoro-card-shell .pomodoro-stage,
.pomodoro-card-shell .pomodoro-note,
.pomodoro-card-shell .pomodoro-progress-label{
  color:#ffffff !important;
}
.pomodoro-card-shell .pomodoro-time{
  color:#e98f8f !important;
}
.pomodoro-shell{
  display:flex;
  flex-direction:column;
  align-items:center;
  justify-content:center;
  gap:14px;
  min-height:220px;
}
.pomodoro-task{
  font-size:16px;
  font-weight:700;
  opacity:.82;
}
.pomodoro-stage{
  color:#d6d6d6 !important;
  font-size:14px;
  letter-spacing:2px;
  text-transform:uppercase;
}
.pomodoro-digital{
  width:min(100%, 420px);
  border-radius:22px;
  padding:22px 18px;
  border:1px solid rgba(255,255,255,.12);
  background:
    linear-gradient(180deg, rgba(255,255,255,.04), rgba(255,255,255,.02)),
    #101010;
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.04);
}
.pomodoro-digital.work{border-color:rgba(255,51,51,.35)}
.pomodoro-digital.short{border-color:rgba(51,204,153,.35)}
.pomodoro-digital.long{border-color:rgba(51,153,255,.35)}
.pomodoro-inner{display:flex;flex-direction:column;align-items:center;gap:8px}
.pomodoro-time{
  font-size:84px;
  font-weight:900;
  line-height:1;
  color:#e98f8f !important;
  letter-spacing:4px;
  font-variant-numeric:tabular-nums;
  text-shadow:0 0 8px rgba(255,255,255,.18);
}
.pomodoro-note{
  font-size:14px;
  color:#d6d6d6 !important;
  opacity:.92;
}
.pomodoro-progress{
  width:min(100%, 420px);
  height:12px;
  border-radius:999px;
  background:rgba(255,255,255,.12);
  overflow:hidden;
  border:1px solid rgba(255,255,255,.08);
}
.pomodoro-progress-fill{
  display:block;
  height:100%;
  width:var(--progress, 0%);
  border-radius:999px;
  transition:width .3s ease;
  background:var(--primary);
}
.pomodoro-progress-fill.work{background:var(--pomodoro-work)}
.pomodoro-progress-fill.short{background:var(--pomodoro-short)}
.pomodoro-progress-fill.long{background:var(--pomodoro-long)}
.pomodoro-progress-label{
  font-size:13px;
  color:#bdbdbd !important;
}
.focus-banner{
  display:inline-flex;
  align-items:center;
  gap:8px;
  padding:6px 12px;
  border-radius:999px;
  background:rgba(255,255,255,.08);
  border:1px solid rgba(255,255,255,.18);
}
.pomo-sidecard{
  background:#fffdf8;
  border:1px solid #eadfd6;
  border-radius:24px 8px 24px 24px;
  padding:18px;
  box-shadow:var(--shadow-1);
}
.pomo-sidecard h3,.pomo-sidecard h4{color:var(--text) !important}
.timeline{
  position:relative;
  padding-left:18px;
  border-left:2px dashed #d7c9bf;
  display:flex;
  flex-direction:column;
  gap:12px;
}
.timeline-item{
  position:relative;
  padding:10px 12px;
  border-radius:14px;
  background:#fff7f2;
  color:var(--text) !important;
  transition:background var(--transition-time) ease;
  border:1px solid #f1ddd3;
}
.timeline-item:hover{background:#fff1ea}
.timeline-item::before{
  content:'';
  position:absolute;
  left:-26px;top:15px;
  width:10px;height:10px;border-radius:50%;
  background:var(--timeline-color, var(--primary));
  box-shadow:0 0 0 3px rgba(255,255,255,.6);
}
.timeline-item.work{--timeline-color:var(--pomodoro-work)}
.timeline-item.short{--timeline-color:var(--pomodoro-short)}
.timeline-item.long{--timeline-color:var(--pomodoro-long)}
.pomodoro-overlay{
  position:fixed;
  inset:0;
  background:rgba(0,0,0,.72);
  display:flex;
  align-items:center;
  justify-content:center;
  z-index:9999;
}
.pomodoro-overlay-card{
  background:rgba(26,26,26,.96);
  color:#fff;
  padding:28px 32px;
  border-radius:24px;
  text-align:center;
  box-shadow:var(--shadow-2);
}
.pomodoro-overlay-card h3,.pomodoro-overlay-card p{color:#fff !important}
.report-wrap{
  background:
    linear-gradient(#e0e0e0 1px, transparent 1px),
    linear-gradient(90deg, #e0e0e0 1px, transparent 1px);
  background-size:20px 20px;
  background-color:var(--report-bg);
  border-radius:30px 10px 30px 30px;
  padding:22px;
  box-shadow:var(--shadow-1);
}
.report-topline{
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap:12px;
  margin-bottom:14px;
}
.report-progress{
  flex:1;
  height:4px;
  border-radius:999px;
  background:linear-gradient(90deg, var(--primary-light), var(--primary));
}
.report-week{
  color:var(--text-light) !important;
  font-size:14px;
  font-weight:700;
}
.report-mood{
  display:inline-flex;
  align-items:center;
  gap:6px;
  padding:4px 10px;
  border-radius:999px;
  color:#fff !important;
  font-size:12px;
  font-weight:800;
}
.mood-high{background:var(--primary)}
.mood-chill{background:#8a6fe8}
.mood-busy{background:#d9480f}
.mood-balance{background:#1f9d72}
.sticker-board{
  display:grid;
  grid-template-columns:repeat(4, minmax(0, 1fr));
  gap:12px;
  margin:14px 0 20px;
}
.sticker{
  position:relative;
  min-height:92px;
  border-radius:16px;
  box-shadow:var(--shadow-1);
  padding:14px;
  display:flex;
  flex-direction:column;
  justify-content:center;
  align-items:center;
  text-align:center;
  border:1px solid rgba(0,0,0,.08);
}
.sticker::before{
  content:'';
  position:absolute;
  top:0;
  right:0;
  background:linear-gradient(to left bottom, transparent 50%, rgba(0,0,0,0.1) 0) no-repeat 100% 0;
  width:1.73em;
  height:1.73em;
  transform:rotate(45deg) translateY(-70%);
  transform-origin:bottom right;
  border-bottom-left-radius:inherit;
  box-shadow:-2px 2px 3px rgba(0,0,0,0.1);
}
.sticker-green{background:#d4edda;border-color:#28a745}
.sticker-yellow{background:var(--report-sticker);border-color:#ffc107}
.sticker-red{background:#f8d7da;border-color:#dc3545}
.sticker-purple{background:#eadcff;border-color:#9966ff}
.sticker-title{font-size:13px;color:var(--text-medium) !important;font-weight:700}
.sticker-value{font-size:24px;font-weight:900;color:var(--text) !important}
.report-editor textarea{
  background:#fffdf5 !important;
  border-color:#e0e0e0 !important;
  border-radius:8px !important;
  min-height:420px;
}
.report-preview-shell{
  background:#fffdf5;
  border:1px solid #e0e0e0;
  border-radius:8px;
  padding:20px;
  min-height:470px;
}
.report-preview-shell code{
  background:#f5f5f5;
  color:var(--primary-dark);
}
.report-toolbar{
  display:grid;
  grid-template-columns:1.2fr .9fr .7fr;
  gap:14px;
  align-items:end;
  margin:8px 0 10px;
}
.report-main-grid{
  display:grid;
  grid-template-columns:1.05fr .95fr;
  gap:18px;
  align-items:start;
}
.report-section-title{
  margin:4px 0 10px;
  font-size:16px;
  font-weight:900;
  color:var(--primary-dark) !important;
}
.report-actions,
.report-exports{
  display:grid;
  gap:12px;
  margin-top:16px;
}
.report-actions{grid-template-columns:repeat(3,minmax(0,1fr))}
.report-exports{grid-template-columns:repeat(2,minmax(0,1fr))}
.report-history-shell{
  margin-top:24px;
  padding-top:18px;
  border-top:1px solid #eadfd6;
}
.report-history-head{
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap:12px;
  margin-bottom:10px;
}
.report-history-copy{
  color:var(--text-medium) !important;
  font-size:13px;
}
.report-history-tools{
  display:grid;
  grid-template-columns:1.1fr .9fr;
  gap:14px;
  margin-bottom:14px;
}
.history-detail-card{
  background:#fffdf5;
  border:1px solid #e8ddd2;
  border-radius:12px;
  box-shadow:var(--shadow-1);
  padding:14px 16px;
}
.history-detail-card p{
  margin:6px 0;
  color:var(--text-medium) !important;
}
.history-grid{
  display:grid;
  grid-template-columns:repeat(3, minmax(0, 1fr));
  gap:12px;
  margin-top:14px;
}
.history-card{
  width:100%;
  background:var(--bg-light);
  border-radius:8px;
  box-shadow:var(--shadow-1);
  padding:14px;
  border:1px solid #ebdfd3;
}
.history-tag{
  display:inline-flex;
  align-items:center;
  padding:3px 8px;
  border-radius:999px;
  font-size:12px;
  font-weight:800;
  color:#fff !important;
}
.history-tag.done{background:var(--quad-d)}
.history-tag.partial{background:var(--quad-b);color:#7a5200 !important}
.history-tag.empty{background:var(--quad-a)}
@keyframes breathing{
  0%,100%{border-color:var(--quad-a);opacity:.8}
  50%{border-color:#ff0000;opacity:1}
}
@keyframes ring-pulse{
  0%{transform:scale(.97)}
  100%{transform:scale(1)}
}
/* Visual rewrite: vintage paper, bold black strokes, and handmade offsets. */
:root{
  --primary:#ff6b6b;
  --primary-light:#ffd93d;
  --primary-dark:#1a1a1a;
  --quad-a:#ff6b6b;
  --quad-b:#4d96ff;
  --quad-c:#ffd93d;
  --quad-d:#6bcb77;
  --pomodoro-work:#ff6b6b;
  --pomodoro-short:#6bcb77;
  --pomodoro-long:#4d96ff;
  --report-bg:#fffdf0;
  --report-sticker:#ffd93d;
  --bg-light:#fffdf0;
  --bg-medium:#f4f1ea;
  --bg-dark:#1a1a1a;
  --text:#1a1a1a;
  --text-medium:#3c352d;
  --text-light:#655e57;
  --line:#1a1a1a;
  --shadow-1:4px 4px 0 #1a1a1a;
  --shadow-2:6px 6px 0 #1a1a1a;
  --odd-radius:255px 18px 225px 22px / 18px 225px 16px 255px;
}
[data-testid="stAppViewContainer"]{
  background-color:var(--bg-light) !important;
  background-image:
    radial-gradient(circle at 12px 12px, rgba(26,26,26,.06) 0 1.2px, transparent 1.2px),
    linear-gradient(0deg, rgba(26,26,26,.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(26,26,26,.03) 1px, transparent 1px),
    radial-gradient(circle at 10% 10%, rgba(255,217,61,.28), transparent 16%),
    radial-gradient(circle at 88% 14%, rgba(77,150,255,.18), transparent 18%);
  background-size:26px 26px, 26px 26px, 26px 26px, auto, auto !important;
}
[data-testid="stSidebar"],
[data-testid="stHeader"]{
  background:rgba(255,253,240,.96) !important;
  border-color:var(--line) !important;
  box-shadow:var(--shadow-1) !important;
}
.block-container{
  padding-top:4.2rem;
}
[data-testid="stMarkdownContainer"] h1,
[data-testid="stMarkdownContainer"] h2,
[data-testid="stMarkdownContainer"] h3,
.panel-title,
.weekly-hero-title,
.home-summary,
.pomodoro-time,
.wk-h1{
  font-family:"Rockwell", "Courier New", serif !important;
  letter-spacing:.02em;
}
.stButton>button,
.stDownloadButton>button,
.btn,
.quick-link,
.ghost-link,
.mini-btn{
  border:3px solid var(--line) !important;
  border-radius:0 !important;
  box-shadow:var(--shadow-1) !important;
  text-transform:uppercase;
  letter-spacing:.04em;
}
.stButton>button:hover,
.stDownloadButton>button:hover,
.btn:hover,
.quick-link:hover,
.ghost-link:hover,
.mini-btn:hover{
  transform:translate(2px, 2px) rotate(-1deg) !important;
  box-shadow:2px 2px 0 var(--line) !important;
  filter:none !important;
}
.stButton>button:active,
.stDownloadButton>button:active{
  transform:translate(4px, 4px) !important;
  box-shadow:none !important;
}
[data-testid="stSelectbox"] div[role="combobox"],
[data-testid="stMetric"],
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stExpander"] summary,
[data-testid="stExpander"] .st-expanderContent{
  border:3px solid var(--line) !important;
  border-radius:0 !important;
  box-shadow:var(--shadow-1) !important;
  background:rgba(255,253,240,.98) !important;
}
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input{
  border:none !important;
  border-radius:0 !important;
  box-shadow:none !important;
  background:transparent !important;
}
[data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stTimeInput"] [data-baseweb="input"]{
  border:3px solid var(--line) !important;
  border-radius:0 !important;
  box-shadow:var(--shadow-1) !important;
  background:rgba(255,253,240,.98) !important;
}
[data-testid="stDateInput"] > div,
[data-testid="stTimeInput"] > div{
  gap:0 !important;
}
[data-testid="stRadio"] label div[role="radio"]{
  border:3px solid var(--line) !important;
  border-radius:999px !important;
  box-shadow:var(--shadow-1) !important;
  background:#fff4be !important;
  color:var(--line) !important;
}
[data-testid="stRadio"] label div[role="radio"].st-af{
  background:var(--primary) !important;
  color:#fff !important;
}
.home-burst{
  background:
    linear-gradient(0deg, rgba(26,26,26,.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(26,26,26,.06) 1px, transparent 1px),
    var(--bg-light);
  background-size:24px 24px, 24px 24px, auto;
  border:3px solid var(--line);
  box-shadow:var(--shadow-2);
  border-radius:var(--odd-radius);
  transform:rotate(-1deg);
  padding:24px 24px 20px;
}
.home-kicker{
  background:var(--primary-light);
  color:var(--line);
  border:2px solid var(--line);
  box-shadow:3px 3px 0 var(--line);
}
.home-summary{
  font-size:30px;
  line-height:1.35;
  max-width:17ch;
}
.home-meta{
  gap:8px;
}
.meta-pill{
  display:inline-flex;
  align-items:center;
  padding:6px 12px;
  border:2px solid var(--line);
  background:#fff;
  box-shadow:3px 3px 0 var(--line);
  font-weight:900;
}
.overdue-scratch{
  color:var(--primary);
  text-decoration:line-through 2px var(--line);
}
.overdue-scratch::after{
  content:" :(";
}
.meter-track{
  border:2px solid var(--line);
  background:#fff8cf;
}
.meter-fill.quad-a{background:repeating-linear-gradient(90deg, #ff6b6b 0 10px, #ff8787 10px 20px)}
.meter-fill.quad-b{background:repeating-linear-gradient(-45deg, #4d96ff 0 12px, #8ab9ff 12px 24px)}
.meter-fill.quad-c{background:
  linear-gradient(0deg, rgba(26,26,26,.18) 2px, transparent 2px),
  linear-gradient(90deg, rgba(26,26,26,.18) 2px, transparent 2px),
  #ffd93d;
  background-size:16px 16px;
}
.meter-fill.quad-d{background:repeating-linear-gradient(135deg, #6bcb77 0 10px, #8ad894 10px 20px)}
.home-burst-side{
  align-items:stretch;
}
.mini-ring{
  width:132px;
  height:132px;
  border:3px solid var(--line);
  box-shadow:var(--shadow-2);
  padding:12px;
  margin:0 auto;
}
.mini-ring-inner{
  width:92px;
  height:92px;
  border:3px solid var(--line);
  background:#fffdf7;
}
.cat-pill-row{
  display:flex;
  gap:8px;
  flex-wrap:wrap;
  margin-top:12px;
}
.cat-pill{
  display:inline-flex;
  align-items:center;
  padding:5px 10px;
  border:2px solid var(--line);
  box-shadow:3px 3px 0 var(--line);
  color:#fff !important;
  font-weight:900;
  border-radius:999px;
}
.cat-pill-work{background:#4d96ff}
.cat-pill-study{background:#7f5af0}
.cat-pill-life{background:#6bcb77;color:var(--line) !important}
.cat-pill-health{background:#ff9f45}
.matrix{
  gap:22px;
}
.quad-panel{
  border:3px solid var(--line);
  box-shadow:var(--shadow-2);
  border-radius:var(--odd-radius);
  overflow:hidden;
  padding:22px 16px 10px;
}
.panel-pin{
  position:absolute;
  top:12px;
  right:16px;
  width:18px;
  height:18px;
  border-radius:50%;
  border:3px solid var(--line);
  background:#fff;
  box-shadow:2px 2px 0 var(--line);
}
.panel-a{
  background:
    radial-gradient(circle, rgba(255,107,107,.42) 0 2px, transparent 2px),
    #ffe3e3;
  background-size:15px 15px;
  transform:rotate(-1deg);
}
.panel-b{
  background:
    repeating-linear-gradient(-35deg, rgba(77,150,255,.2) 0 10px, transparent 10px 22px),
    #e7f0ff;
  border-style:solid;
  transform:rotate(1deg);
}
.panel-c{
  background:
    linear-gradient(0deg, rgba(26,26,26,.1) 1px, transparent 1px),
    linear-gradient(90deg, rgba(26,26,26,.1) 1px, transparent 1px),
    #fff4b8;
  background-size:18px 18px;
  border-radius:18px 38px 16px 30px;
}
.panel-d{
  background:
    radial-gradient(circle at 18% 22%, rgba(255,255,255,.45), transparent 16%),
    radial-gradient(circle at 78% 70%, rgba(26,26,26,.08), transparent 18%),
    repeating-linear-gradient(135deg, rgba(26,26,26,.08) 0 8px, transparent 8px 18px),
    #d6d0ca;
  filter:saturate(.78);
  transform:rotate(-.6deg);
}
.panel-title{
  font-size:24px;
}
.card.task-card{
  border:3px solid var(--line);
  border-radius:26px 8px 30px 10px;
  box-shadow:var(--shadow-1);
  background:#fffdf7;
  padding-top:18px;
}
.card-tape{
  position:absolute;
  top:-12px;
  left:16px;
  width:54px;
  height:18px;
  border:2px solid var(--line);
  background:rgba(255,217,61,.72);
  transform:rotate(-8deg);
}
.status-sticker{
  border:2px solid var(--line);
  box-shadow:2px 2px 0 var(--line);
  color:var(--line) !important;
  background:var(--primary-light);
}
.task-priority,
.badge{
  border:2px solid var(--line);
  box-shadow:2px 2px 0 var(--line);
}
.more-card{
  border:3px dashed var(--line);
  border-radius:22px 10px 28px 12px;
  box-shadow:var(--shadow-1);
  background:rgba(255,255,255,.72);
}
.more-card summary{
  background:rgba(255,217,61,.35);
}
.pomodoro-card-shell{
  padding:16px 0 12px;
}
.pomodoro-shell{
  gap:16px;
  min-height:0;
}
.pomodoro-doodles{
  display:flex;
  gap:18px;
  font-size:24px;
  color:var(--line);
  font-weight:900;
}
.pomodoro-task{
  padding:6px 14px;
  border:2px solid var(--line);
  background:#fff;
  box-shadow:3px 3px 0 var(--line);
  border-radius:999px;
  color:var(--line) !important;
}
.pomodoro-stage{
  color:var(--line) !important;
  letter-spacing:.18em;
}
.pomodoro-battery{
  position:relative;
  width:min(100%, 390px);
  padding-top:18px;
}
.pomodoro-battery-cap{
  position:absolute;
  top:0;
  left:50%;
  transform:translateX(-50%);
  width:88px;
  height:18px;
  border:3px solid var(--line);
  background:#fff;
  box-shadow:var(--shadow-1);
}
.pomodoro-battery-body{
  position:relative;
  min-height:260px;
  overflow:hidden;
  border:3px solid var(--line);
  background:#fffdf4;
  box-shadow:var(--shadow-2);
  border-radius:36px 36px 22px 22px;
  display:flex;
  align-items:center;
  justify-content:center;
}
.pomodoro-battery-fill{
  position:absolute;
  left:0;
  right:0;
  bottom:0;
  height:var(--fill, 0%);
  transition:height .3s ease;
}
.pomodoro-battery-fill.work{
  background:repeating-linear-gradient(0deg, #ff6b6b 0 14px, #ff9b9b 14px 28px);
}
.pomodoro-battery-fill.short{
  background:repeating-linear-gradient(0deg, #6bcb77 0 14px, #98dca0 14px 28px);
}
.pomodoro-battery-fill.long{
  background:repeating-linear-gradient(0deg, #4d96ff 0 14px, #88b8ff 14px 28px);
}
.pomodoro-battery-readout{
  position:relative;
  z-index:1;
  display:flex;
  flex-direction:column;
  align-items:center;
  gap:10px;
}
.pomodoro-time{
  font-size:74px;
  color:#e98f8f !important;
  background:rgba(255,255,255,.86);
  border:3px solid var(--line);
  box-shadow:var(--shadow-1);
  padding:10px 16px;
  border-radius:24px 8px 26px 10px;
  text-shadow:none;
}
.pomodoro-progress-label{
  color:var(--line) !important;
  font-weight:900;
  padding:4px 10px;
  border:2px solid var(--line);
  background:#fff;
  box-shadow:2px 2px 0 var(--line);
}
.pomodoro-bubble{
  position:relative;
  max-width:360px;
  background:#fff;
  border:3px solid var(--line);
  box-shadow:var(--shadow-1);
  padding:12px 16px;
  font-weight:800;
  color:var(--line) !important;
  border-radius:20px;
  text-align:center;
}
.pomodoro-bubble::after{
  content:"";
  position:absolute;
  left:34px;
  bottom:-16px;
  width:18px;
  height:18px;
  background:#fff;
  border-right:3px solid var(--line);
  border-bottom:3px solid var(--line);
  transform:rotate(35deg);
}
.focus-banner,
.pomo-sidecard,
.timeline-item,
.pomodoro-overlay-card{
  border:3px solid var(--line);
  box-shadow:var(--shadow-2);
}
.focus-banner{
  background:var(--primary-light);
  color:var(--line) !important;
}
.pomo-sidecard{
  background:#fffdf0;
  border-radius:22px 10px 30px 12px;
}
.timeline{
  border-left:3px solid var(--line);
}
.timeline-item{
  background:#fff8eb;
  border-radius:20px 8px 26px 10px;
}
.pomodoro-overlay-card{
  background:#fffdf0;
  color:var(--line);
  border-radius:26px 10px 32px 12px;
}
.pomodoro-overlay-card h3,
.pomodoro-overlay-card p{
  color:var(--line) !important;
}
.report-wrap{
  background:
    linear-gradient(0deg, rgba(26,26,26,.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(26,26,26,.06) 1px, transparent 1px),
    var(--report-bg);
  background-size:22px 22px, 22px 22px, auto;
  border:3px solid var(--line);
  border-radius:26px 10px 34px 14px;
  box-shadow:var(--shadow-2);
}
.report-topline{
  align-items:flex-start;
}
.report-progress{
  border:2px solid var(--line);
  background:repeating-linear-gradient(90deg, var(--primary-light) 0 14px, #fff 14px 28px);
}
.report-headline-shell{
  margin-top:8px;
  padding:20px 18px 18px;
  background:#fff;
  border:3px solid var(--line);
  box-shadow:var(--shadow-1);
  border-radius:12px 28px 12px 26px;
  text-align:left;
}
.report-stamp{
  display:inline-flex;
  margin-bottom:12px;
  padding:6px 10px;
  border:2px solid var(--line);
  background:var(--primary-light);
  box-shadow:2px 2px 0 var(--line);
  font-weight:900;
  transform:rotate(-2deg);
}
.weekly-hero-title{
  margin-top:0;
  text-align:left;
  font-size:46px;
  line-height:1.05;
  color:var(--line) !important;
}
.weekly-hero-sub{
  margin-top:8px;
  text-align:left;
  color:var(--text-medium) !important;
  font-weight:700;
}
.sticker{
  border:3px solid var(--line);
  border-radius:0;
  box-shadow:var(--shadow-1);
  transform:rotate(var(--tilt, -1.5deg));
}
.sticker:nth-child(2){--tilt:1.5deg}
.sticker:nth-child(3){--tilt:-2deg}
.sticker:nth-child(4){--tilt:1deg}
.report-editor textarea{
  background:
    linear-gradient(transparent 31px, rgba(26,26,26,.12) 31px),
    #fff9d7 !important;
  background-size:100% 32px !important;
  border:3px solid var(--line) !important;
  border-radius:0 !important;
}
.report-preview-shell,
.history-detail-card,
.history-card{
  border:3px solid var(--line);
  border-radius:0;
  box-shadow:var(--shadow-1);
  background:#fffdf6;
}
.weekly-md{
  column-count:2;
  column-gap:22px;
}
.weekly-md .wk-h1,
.weekly-md .wk-h2{
  column-span:all;
}
.wk-h1{
  margin:0 0 14px;
  font-size:34px;
  line-height:1.05;
}
.wk-h2{
  display:flex;
  align-items:center;
  gap:10px;
  margin:18px 0 12px;
  padding-bottom:8px;
  border-bottom:3px solid var(--line);
  font-weight:900;
}
.wk-h2-text{
  font-size:20px;
}
.wk-list{
  display:flex;
  flex-direction:column;
  gap:10px;
  break-inside:avoid;
}
.wk-item{
  padding:10px 12px;
  border:2px solid var(--line);
  background:#fff;
  box-shadow:3px 3px 0 var(--line);
  border-radius:24px 8px 28px 10px;
}
.wk-p{
  line-height:1.8;
  break-inside:avoid;
}
.weekly-gen .stButton>button,
.weekly-save .stButton>button,
.weekly-del .stButton>button,
.report-exports .stDownloadButton>button{
  min-height:52px;
  font-weight:900;
}
.weekly-save .stButton>button{
  background:var(--quad-d);
  color:var(--line);
}
.weekly-del .stButton>button{
  background:#fff;
  color:var(--primary);
}
.report-history-shell{
  border-top:3px dashed var(--line);
}
@media (max-width: 980px){
  .weekly-md{column-count:1}
}
@media (max-width: 640px){
  .pomodoro-battery-body{min-height:220px}
  .pomodoro-time{font-size:52px}
  .weekly-hero-title{font-size:34px}
  .home-summary{font-size:24px}
}
@media (max-width: 980px){
  .home-burst,.sticker-board,.report-main-grid,.report-actions,.report-exports,.history-grid,.report-history-tools{grid-template-columns:1fr}
  .meter-row{grid-template-columns:98px 1fr 24px}
  .report-toolbar{grid-template-columns:1fr}
  .pomodoro-time{font-size:72px}
  .pomodoro-shell{min-height:220px}
}
@media (max-width: 640px){
  .pomodoro-card-shell{padding:4px 0 8px;border-radius:20px}
  .pomodoro-shell{min-height:200px;gap:10px}
  .pomodoro-digital{width:min(100%, 320px);padding:18px 10px}
  .pomodoro-progress{width:min(100%, 320px)}
  .pomodoro-time{font-size:48px;letter-spacing:2px}
  .pomodoro-note,.pomodoro-progress-label,.pomodoro-task{font-size:12px}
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
if 'show_nl_quick_input' not in st.session_state:
    st.session_state.show_nl_quick_input = False
if 'nl_task_input' not in st.session_state:
    st.session_state.nl_task_input = NATURAL_TASK_EXAMPLES_TEXT
if 'nl_task_input_widget' not in st.session_state:
    st.session_state.nl_task_input_widget = st.session_state.nl_task_input
if 'nl_task_input_reset_pending' not in st.session_state:
    st.session_state.nl_task_input_reset_pending = False
if 'view_mode_list' not in st.session_state:
    st.session_state.view_mode_list = "列表视图"
if 'status_filter_list' not in st.session_state:
    st.session_state.status_filter_list = "全部"
if 'dev_mode' not in st.session_state:
    st.session_state.dev_mode = is_dev_runtime_enabled(os.getenv("ZGC_DEV_MODE"))
if 'show_prompt_tool' not in st.session_state:
    st.session_state.show_prompt_tool = False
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
if 'pomo_focus_mode' not in st.session_state:
    st.session_state.pomo_focus_mode = False
if 'pomo_flash_payload' not in st.session_state:
    st.session_state.pomo_flash_payload = None
if 'weekly_mood' not in st.session_state:
    st.session_state.weekly_mood = "高效周"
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


WEEKLY_DEMO_DESC = "用于演示周报统计与内容生成"
_WEEKLY_DEMO_TITLE_RE = re.compile(r"^周报示例-\d{4}-\d{2}-\d{2}-(重点推进|本周学习)$")
POMODORO_DEMO_TITLES = {"演示-工作", "演示-短休息", "演示-长休息"}
POMODORO_DEMO_DESC_PREFIX = "演示用"


def is_weekly_demo_task(task=None, title: str = "", description: str = "") -> bool:
    if task is not None:
        title = getattr(task, "title", "") or ""
        description = getattr(task, "description", "") or ""
    return bool(_WEEKLY_DEMO_TITLE_RE.match(str(title))) and str(description) == WEEKLY_DEMO_DESC


def is_pomodoro_demo_task(task=None, title: str = "", description: str = "") -> bool:
    if task is not None:
        title = getattr(task, "title", "") or ""
        description = getattr(task, "description", "") or ""
    return str(title) in POMODORO_DEMO_TITLES and str(description).startswith(POMODORO_DEMO_DESC_PREFIX)


def build_demo_weekly_stats(week_start: date):
    ws = week_start.isoformat()
    focus_title = f"周报示例-{ws}-重点推进"
    learn_title = f"周报示例-{ws}-本周学习"
    return {
        "week_start": ws,
        "week_end": (week_start + timedelta(days=6)).isoformat(),
        "tasks_created": 2,
        "tasks_completed": 1,
        "created_by_category": {"学习": 1, "工作": 1},
        "completed_by_category": {"工作": 1},
        "created_titles": [learn_title, focus_title],
        "completed_titles": [focus_title],
        "pomodoro_work_count": 1,
        "pomodoro_work_minutes": 25,
        "top_focus_tasks": [{"title": focus_title, "minutes": 25}],
    }


def cleanup_legacy_weekly_demo_tasks(task_manager, pomodoro_manager, user_id: int) -> int:
    if user_id is None:
        return 0
    task_manager.set_user(user_id)
    demo_ids = [t.id for t in task_manager.get_all_tasks(order_by="created_at", ascending=False) if is_weekly_demo_task(t)]
    if not demo_ids:
        return 0
    placeholders = ",".join(["?"] * len(demo_ids))
    with pomodoro_manager._get_conn() as conn:
        conn.execute(f"DELETE FROM pomodoro_sessions WHERE user_id IS ? AND task_id IN ({placeholders})", (user_id, *demo_ids))
        conn.commit()
    with task_manager._get_conn() as conn:
        conn.execute(f"DELETE FROM tasks WHERE user_id IS ? AND id IN ({placeholders})", (user_id, *demo_ids))
        conn.commit()
    return len(demo_ids)


def cleanup_legacy_pomodoro_demo_tasks(task_manager, pomodoro_manager, user_id: int) -> int:
    if user_id is None:
        return 0
    task_manager.set_user(user_id)
    demo_ids = [t.id for t in task_manager.get_all_tasks(order_by="created_at", ascending=False) if is_pomodoro_demo_task(t)]
    if not demo_ids:
        return 0
    placeholders = ",".join(["?"] * len(demo_ids))
    with pomodoro_manager._get_conn() as conn:
        conn.execute(f"DELETE FROM pomodoro_sessions WHERE user_id IS ? AND task_id IN ({placeholders})", (user_id, *demo_ids))
        conn.commit()
    with task_manager._get_conn() as conn:
        conn.execute(f"DELETE FROM tasks WHERE user_id IS ? AND id IN ({placeholders})", (user_id, *demo_ids))
        conn.commit()
    return len(demo_ids)


def split_visible_overflow(items, visible_limit: int = 5):
    seq = list(items)
    limit = max(0, int(visible_limit))
    return seq[:limit], seq[limit:]


def task_category_style(category: str):
    styles = {
        "工作": {
            "badge": "badge-work",
            "accent": "accent-work",
            "shape": "task-work",
            "category": "工作",
        },
        "学习": {
            "badge": "badge-study",
            "accent": "accent-study",
            "shape": "task-study",
            "category": "学习",
        },
        "生活": {
            "badge": "badge-life",
            "accent": "accent-life",
            "shape": "task-life",
            "category": "生活",
        },
        "健康": {
            "badge": "badge-health",
            "accent": "accent-health",
            "shape": "task-health",
            "category": "健康",
        },
    }
    return styles.get(category, styles["工作"])


def priority_css_class(priority: str) -> str:
    return {"高": "priority-high", "中": "priority-medium", "低": "priority-low"}.get(priority or "中", "priority-medium")


def build_task_summary_message(total_count: int, quadrant_stats, task_stats) -> str:
    if total_count <= 0:
        return "今天还没有待办，先写下一个最重要的小目标。"
    urgent = int(quadrant_stats.get(1, 0) or 0) + int(quadrant_stats.get(3, 0) or 0)
    overdue = int(task_stats.get("overdue", 0) or 0)
    completed = int(task_stats.get("completed", 0) or 0)
    if overdue:
        return f"当前共 {total_count} 个任务，其中 {urgent} 个偏紧急，已有 {overdue} 个逾期，建议先清红区。"
    if completed:
        return f"当前共 {total_count} 个任务，已完成 {completed} 个，另有 {urgent} 个任务需要优先推进。"
    return f"当前共 {total_count} 个任务，{urgent} 个属于紧急区，适合先聚焦最关键的一项。"


def build_stats_strip_html(total_count: int, category_stats, quadrant_stats, task_stats) -> str:
    summary = html.escape(build_task_summary_message(total_count, quadrant_stats, task_stats))
    completed = int(task_stats.get("completed", 0) or 0)
    overdue = int(task_stats.get("overdue", 0) or 0)
    completion_pct = 0 if total_count <= 0 else round((completed / total_count) * 100, 1)
    ring_style = f"background: conic-gradient(var(--primary) 0 {completion_pct}%, #ffd7cc {completion_pct}% 100%);"
    quad_defs = [
        ("A", "重要紧急", "quad-a", int(quadrant_stats.get(1, 0) or 0)),
        ("B", "重要不紧急", "quad-b", int(quadrant_stats.get(2, 0) or 0)),
        ("C", "紧急不重要", "quad-c", int(quadrant_stats.get(3, 0) or 0)),
        ("D", "不重要不紧急", "quad-d", int(quadrant_stats.get(4, 0) or 0)),
    ]
    cat_defs = [
        ("工作", "accent-work", int(category_stats.get("工作", 0) or 0)),
        ("学习", "accent-study", int(category_stats.get("学习", 0) or 0)),
        ("生活", "accent-life", int(category_stats.get("生活", 0) or 0)),
        ("健康", "accent-health", int(category_stats.get("健康", 0) or 0)),
    ]
    pill_key_map = {"工作": "work", "学习": "study", "生活": "life", "健康": "health"}
    quad_rows = []
    cat_rows = []
    cat_pills = []
    for label, desc, cls, count in quad_defs:
        width = 0 if total_count <= 0 else max(8, round((count / total_count) * 100))
        quad_rows.append(
            f"<div class='meter-row'><span class='meter-label'>{label} · {desc}</span>"
            f"<div class='meter-track'><span class='meter-fill {cls}' style='width:{width}%'></span></div>"
            f"<span class='meter-value'>{count}</span></div>"
        )
    for label, cls, count in cat_defs:
        width = 0 if total_count <= 0 else max(8, round((count / total_count) * 100))
        cat_rows.append(
            f"<div class='meter-row compact'><span class='meter-label'>{label}</span>"
            f"<div class='meter-track'><span class='meter-fill {cls}' style='width:{width}%'></span></div>"
            f"<span class='meter-value'>{count}</span></div>"
        )
        cat_pills.append(f"<span class='cat-pill cat-pill-{pill_key_map.get(label, 'work')}'>{label} {count}</span>")
    return (
        "<div class='home-burst'>"
        "  <div class='home-burst-copy'>"
        "    <div class='home-kicker'>今日任务气压表</div>"
        f"    <div class='home-summary'>{summary}</div>"
        "    <div class='home-meta'>"
        f"      <span class='meta-pill'>总任务 {total_count}</span>"
        f"      <span class='meta-pill'>完成率 {completion_pct:.0f}%</span>"
        f"      <span class='meta-pill overdue-scratch'>逾期 {overdue}</span>"
        "    </div>"
        "    <div class='home-meters'>"
        f"      {''.join(quad_rows)}"
        "    </div>"
        "  </div>"
        "  <div class='home-burst-side'>"
        f"    <div class='mini-ring' style=\"{ring_style}\"><div class='mini-ring-inner'><strong>{completed}</strong><span>已完成</span></div></div>"
        "    <div class='home-cat-stack'>"
        f"      {''.join(cat_rows)}"
        f"      <div class='cat-pill-row'>{''.join(cat_pills)}</div>"
        "    </div>"
        "  </div>"
        "</div>"
    )


def pomodoro_phase_meta(phase: str):
    meta = {
        "work": {
            "label": "工作",
            "ring_class": "work",
            "icon": "⏱️",
            "message": "保持专注，把注意力留给当前目标。",
        },
        "short_break": {
            "label": "短休息",
            "ring_class": "short",
            "icon": "☕",
            "message": "短暂离开屏幕，给大脑一个缓冲。",
        },
        "long_break": {
            "label": "长休息",
            "ring_class": "long",
            "icon": "😴",
            "message": "长休息阶段，适合做一次完整恢复。",
        },
    }
    return meta.get(phase, meta["work"])


def weekly_mood_meta(mood: str):
    moods = {
        "高效周": {"emoji": "✅", "class": "mood-high", "label": "高效周"},
        "摸鱼周": {"emoji": "😴", "class": "mood-chill", "label": "摸鱼周"},
        "忙碌周": {"emoji": "💪", "class": "mood-busy", "label": "忙碌周"},
        "平衡周": {"emoji": "🌿", "class": "mood-balance", "label": "平衡周"},
    }
    return moods.get(mood, moods["高效周"])


def build_pomodoro_timer_html(task_label: str, phase_meta: dict, mins: int, secs: int, remaining_pct: float) -> str:
    return f"""
<div class="pomodoro-card-shell">
  <div class="pomodoro-shell">
    <div class="pomodoro-doodles" aria-hidden="true"><span>✦</span><span>〰</span><span>✷</span></div>
    <div class="pomodoro-task">{html.escape(task_label)}</div>
    <div class="pomodoro-stage">{html.escape(phase_meta.get('icon', '⏱️'))} {html.escape(phase_meta.get('label', '工作'))}</div>
    <div class="pomodoro-battery {phase_meta.get('ring_class', 'work')}">
      <div class="pomodoro-battery-cap"></div>
      <div class="pomodoro-battery-body">
        <div class="pomodoro-battery-fill {phase_meta.get('ring_class', 'work')}" style="--fill:{max(0.0, min(100.0, float(remaining_pct))):.1f}%"></div>
        <div class="pomodoro-battery-readout">
          <div class="pomodoro-time">{mins:02d}:{secs:02d}</div>
          <div class="pomodoro-progress-label">剩余电量 {max(0.0, min(100.0, float(remaining_pct))):.0f}%</div>
        </div>
      </div>
    </div>
    <div class="pomodoro-bubble">{html.escape(phase_meta.get('message', '保持专注，把注意力留给当前目标。'))}</div>
  </div>
</div>
    """


def build_weekly_export_html(title: str, mood_label: str, preview_html: str) -> str:
    mood = weekly_mood_meta(mood_label)
    safe_title = html.escape(title or "个人周报")
    safe_label = html.escape(mood["label"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>{safe_title}</title>
  <style>
    body {{
      margin: 0;
      padding: 32px;
      font-family: Arial, sans-serif;
      background:
        radial-gradient(circle at 12px 12px, rgba(26,26,26,.06) 0 1.2px, transparent 1.2px),
        linear-gradient(0deg, rgba(26,26,26,.04) 1px, transparent 1px),
        linear-gradient(90deg, rgba(26,26,26,.04) 1px, transparent 1px);
      background-size: 24px 24px;
      background-color: #fffdf0;
      color: #1a1a1a;
    }}
    .sheet {{
      max-width: 960px;
      margin: 0 auto;
      background: rgba(255, 253, 245, 0.96);
      border: 3px solid #1a1a1a;
      box-shadow: 6px 6px 0 #1a1a1a;
      border-radius: 12px 30px 12px 30px;
      padding: 28px;
    }}
    .head {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
      margin-bottom: 18px;
      border-bottom: 3px solid #1a1a1a;
      padding-bottom: 14px;
    }}
    .title {{
      font-size: 38px;
      font-family: Rockwell, "Courier New", serif;
      font-weight: 900;
      margin: 0;
    }}
    .mood {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 2px solid #1a1a1a;
      padding: 6px 14px;
      background: #ffd93d;
      color: #1a1a1a;
      box-shadow: 3px 3px 0 #1a1a1a;
      font-weight: 900;
      transform: rotate(-2deg);
    }}
    .weekly-md {{
      column-count: 2;
      column-gap: 22px;
    }}
    .weekly-md h1, .weekly-md h2, .weekly-md h3 {{
      break-after: avoid;
      column-span: all;
      color: #1a1a1a;
      font-family: Rockwell, "Courier New", serif;
    }}
    .weekly-md p, .weekly-md div {{
      line-height: 1.75;
    }}
    @media print, (max-width: 720px) {{
      .weekly-md {{ column-count: 1; }}
    }}
  </style>
</head>
<body>
  <div class="sheet">
    <div class="head">
      <h1 class="title">{safe_title}</h1>
      <div class="mood">{mood["emoji"]} {safe_label}</div>
    </div>
    {preview_html}
  </div>
</body>
</html>"""


def build_quadrant_panel_html(tasks, panel_class: str, panel_title: str, panel_subtitle: str, visible_limit: int = 5) -> str:
    def _task_card_html(task) -> str:
        style = task_category_style(str(getattr(task, "category", "") or "工作"))
        due_at = getattr(task, "due_at", None)
        completed = bool(getattr(task, "completed", False))
        overdue = is_overdue(due_at) and not completed
        due = html.escape(fmt_due(due_at, completed=completed)) or "未设置截止时间"
        title = html.escape(str(task.title or ""))
        desc = html.escape(str(task.description or ""))
        category = html.escape(style["category"])
        priority = html.escape(str(getattr(task, "priority", "中") or "中"))
        priority_cls = priority_css_class(str(getattr(task, "priority", "中") or "中"))
        recur_flag = " | 🔁" if getattr(task, "is_recurring", False) else ""
        state_cls = ["task-card", style["shape"]]
        if completed:
            state_cls.append("task-completed")
        if overdue:
            state_cls.append("task-overdue")
        status_sticker = "<span class='status-sticker'>⚠ 逾期</span>" if overdue else ""
        done_mark = "<span class='done-mark'>✔</span>" if completed else ""
        return (
            f"<div class='card {' '.join(state_cls)}'>"
            f"  <span class='card-tape'></span>"
            f"  <div class='card-head'><span class='badge {style['badge']}'>{category}</span><span class='task-priority {priority_cls}'>{priority}</span>{status_sticker}</div>"
            f"  <div class='card-title-row'><div class='card-title'>{title}</div>{done_mark}</div>"
            f"  <div class='card-desc'>{desc}</div>"
            f"  <div class='card-bottom'><span class='due'>{'✅ 已完成' if completed else '🗓️ 截止'} · {due}{recur_flag}</span><span class='accent {style['accent']}'></span></div>"
            f"  <div class='actions'><a class='btn btn-icon' title='编辑任务' href='?edit_id={task.id}'>✎</a><a class='btn btn-icon btn-red' title='删除任务' href='?confirm_delete={task.id}'>✕</a></div>"
            f"</div>"
        )

    visible, overflow = split_visible_overflow(tasks, visible_limit=visible_limit)
    parts = [
        f"<div class='cell'><div class='quad-panel {panel_class}'>"
        f"<div class='panel-pin'></div>"
        f"<div class='panel-title'>{html.escape(panel_title)}</div>"
        f"<div class='panel-sub'>{html.escape(panel_subtitle)}</div>"
    ]
    for task in visible:
        parts.append(_task_card_html(task))
    if overflow:
        parts.append(
            f"<details class='more-card'><summary>展开剩余 {len(overflow)} 个任务</summary>"
            f"<div class='more-card-body'>"
        )
        for task in overflow:
            parts.append(_task_card_html(task))
        parts.append("</div></details>")
    parts.append("</div></div>")
    return "".join(parts)


def apply_status_filter(tasks, status_filter: str):
    tasks = [t for t in tasks if not is_weekly_demo_task(t) and not is_pomodoro_demo_task(t)]
    if status_filter == "仅未完成":
        return [t for t in tasks if not t.completed]
    if status_filter == "仅已完成":
        return [t for t in tasks if t.completed]
    return list(tasks)


def dedupe_title_keep_latest(tasks):
    latest_by_title = {}
    for t in tasks:
        key = (t.title or "").strip().lower()
        prev = latest_by_title.get(key)
        if (prev is None) or (t.updated_at > prev.updated_at):
            latest_by_title[key] = t
    return list(latest_by_title.values())


def dedupe_due_tasks_keep_latest(tasks):
    latest_by_due = {}
    for t in tasks:
        due_key = getattr(t, "due_at", None)
        due_key = due_key.isoformat(timespec="seconds") if due_key else None
        key = ((t.title or "").strip().lower(), due_key)
        prev = latest_by_due.get(key)
        if (prev is None) or (t.updated_at > prev.updated_at) or (
            t.updated_at == prev.updated_at and getattr(t, "id", 0) > getattr(prev, "id", 0)
        ):
            latest_by_due[key] = t
    return list(latest_by_due.values())


def get_display_tasks(task_manager, status_filter: str = "全部", order_by: str = "updated_at", ascending: bool = False):
    tasks = task_manager.get_all_tasks(order_by=order_by, ascending=ascending)
    tasks = [t for t in tasks if not is_weekly_demo_task(t) and not is_pomodoro_demo_task(t)]
    tasks = apply_status_filter(tasks, status_filter)
    tasks = dedupe_title_keep_latest(tasks)
    return tasks


def calculate_statistics(tasks):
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
    removed_demo = cleanup_legacy_pomodoro_demo_tasks(
        st.session_state.task_manager,
        st.session_state.pomodoro_manager,
        st.session_state.user_id,
    )
    if removed_demo:
        st.info(f"已自动清理 {removed_demo} 条旧版番茄钟演示任务，任务管理仅展示用户自己创建的任务。")
    phase_map = {
        "work": ("工作", st.session_state.pomo_work_min),
        "short_break": ("短休息", st.session_state.pomo_short_min),
        "long_break": ("长休息", st.session_state.pomo_long_min),
    }
    phase_map_ui = {"工作": "work", "短休息": "short_break", "长休息": "long_break"}
    ui_default = {"work": "工作", "short_break": "短休息", "long_break": "长休息"}[st.session_state.pomo_phase]
    now = datetime.now()

    if st.session_state.pomo_running and st.session_state.pomo_target_end:
        remain = int((st.session_state.pomo_target_end - now).total_seconds())
        if remain <= 0:
            start_t = st.session_state.pomo_last_start or now
            end_t = now
            phase_now = st.session_state.pomo_phase
            try:
                st.session_state.pomodoro_manager.record_session(
                    st.session_state.user_id,
                    st.session_state.pomo_task_id,
                    phase_now,
                    start_t,
                    end_t,
                    completed=True,
                )
            except Exception as e:
                _log.error("record_pomodoro_failed error=%s", e)
            st.session_state.pomo_running = False
            st.session_state.pomo_focus_mode = False
            st.session_state.pomo_target_end = None
            _, minutes_cfg = phase_map.get(phase_now, ("工作", 25))
            st.session_state.pomo_remaining = minutes_cfg * 60
            st.session_state.pomo_flash_payload = {
                "title": "专注结束，休息一下吧！" if phase_now == "work" else "休息结束，准备回到节奏。",
                "icon": "✅" if phase_now == "work" else "⏱️",
            }
        else:
            st.session_state.pomo_remaining = remain

    all_tasks = st.session_state.task_manager.get_all_tasks(order_by="updated_at", ascending=False)
    options = ["不关联任务"] + [f"#{t.id} {t.title}" for t in all_tasks]
    selected_index = 0
    for idx, label in enumerate(options):
        if st.session_state.pomo_task_id is not None and label.startswith(f"#{st.session_state.pomo_task_id} "):
            selected_index = idx
            break

    focus_mode = bool(st.session_state.pomo_focus_mode and st.session_state.pomo_running)
    cols = st.columns([1.0, 0.001]) if focus_mode else st.columns([0.64, 0.36])
    left, right = cols[0], cols[1]

    with left:
        st.markdown("<div class='pomodoro-toolbar'>", unsafe_allow_html=True)
        sel_phase = st.radio("阶段", ["工作", "短休息", "长休息"], horizontal=True, index=["工作", "短休息", "长休息"].index(ui_default), key="pomo_phase_radio")
        st.markdown("</div>", unsafe_allow_html=True)
        if not st.session_state.pomo_running:
            new_phase = phase_map_ui[sel_phase]
            if new_phase != st.session_state.pomo_phase:
                st.session_state.pomo_phase = new_phase
                st.session_state.pomo_remaining = (
                    st.session_state.pomo_work_min
                    if new_phase == "work"
                    else (st.session_state.pomo_short_min if new_phase == "short_break" else st.session_state.pomo_long_min)
                ) * 60

        sel = st.selectbox("当前专注任务", options, index=selected_index, key="pomo_task_sel")
        st.session_state.pomo_task_id = None if sel == "不关联任务" else int(sel.split()[0][1:])
        task_label = "未关联任务" if sel == "不关联任务" else sel.split(" ", 1)[1]

        mins_total = phase_map.get(st.session_state.pomo_phase, ("工作", 25))[1] * 60
        mins = max(0, st.session_state.pomo_remaining) // 60
        secs = max(0, st.session_state.pomo_remaining) % 60
        progress_pct = 0 if mins_total <= 0 else round((1 - (max(0, st.session_state.pomo_remaining) / mins_total)) * 100, 1)
        remaining_pct = max(0.0, 100.0 - progress_pct)
        phase_meta = pomodoro_phase_meta(st.session_state.pomo_phase)

        if focus_mode:
            st.markdown("<div class='focus-banner'>已开启专注模式，仅保留计时器和控制按钮</div>", unsafe_allow_html=True)

        st.markdown(build_pomodoro_timer_html(task_label, phase_meta, mins, secs, remaining_pct), unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3, gap="small")
        with c1:
            st.markdown('<div class="pomo-start">', unsafe_allow_html=True)
            btn_start = st.button("开始", key="pomo_start", use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
        with c2:
            st.markdown('<div class="pomo-pause">', unsafe_allow_html=True)
            btn_pause = st.button("暂停", key="pomo_pause", use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)
        with c3:
            st.markdown('<div class="pomo-reset">', unsafe_allow_html=True)
            btn_reset = st.button("重置", key="pomo_reset", use_container_width=True)
            st.markdown("</div>", unsafe_allow_html=True)

        if btn_start and not st.session_state.pomo_running:
            st.session_state.pomo_running = True
            st.session_state.pomo_focus_mode = True
            st.session_state.pomo_last_start = now
            st.session_state.pomo_target_end = now + timedelta(seconds=st.session_state.pomo_remaining)
            st.rerun()
        if btn_pause and st.session_state.pomo_running:
            if st.session_state.pomo_target_end:
                st.session_state.pomo_remaining = max(0, int((st.session_state.pomo_target_end - now).total_seconds()))
            st.session_state.pomo_running = False
            st.session_state.pomo_focus_mode = False
            st.session_state.pomo_target_end = None
            st.rerun()
        if btn_reset:
            _, minutes_cfg = phase_map.get(st.session_state.pomo_phase, ("工作", 25))
            st.session_state.pomo_running = False
            st.session_state.pomo_focus_mode = False
            st.session_state.pomo_target_end = None
            st.session_state.pomo_remaining = minutes_cfg * 60
            st.rerun()
        if st.session_state.pomo_running:
            _ptime.sleep(1)
            st.rerun()

    if not focus_mode:
        with right:
            st.markdown("<div class='pomo-sidecard'>", unsafe_allow_html=True)
            if st.session_state.get("dev_mode"):
                if st.button("一键演示（三阶段）", key="pomo_demo", use_container_width=True):
                    uid = st.session_state.user_id
                    now_demo = datetime.now()
                    st.session_state.pomodoro_manager.record_session(uid, None, "work", now_demo - timedelta(minutes=st.session_state.pomo_work_min), now_demo, True)
                    st.session_state.pomodoro_manager.record_session(uid, None, "short_break", now_demo - timedelta(minutes=st.session_state.pomo_short_min + 1), now_demo - timedelta(minutes=1), True)
                    st.session_state.pomodoro_manager.record_session(uid, None, "long_break", now_demo - timedelta(minutes=st.session_state.pomo_long_min + 2), now_demo - timedelta(minutes=2), True)
                    st.success("已生成三条番茄钟演示记录，不会写入任务管理。")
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
                items = []
                for r in rows:
                    lab = {"work": "工作", "short_break": "短休息", "long_break": "长休息"}.get(r.phase, r.phase)
                    row_cls = {"work": "work", "short_break": "short", "long_break": "long"}.get(r.phase, "work")
                    icon = {"work": "⏱️", "short_break": "☕", "long_break": "😴"}.get(r.phase, "⏱️")
                    task_txt = f" | 任务#{r.task_id}" if r.task_id else ""
                    items.append(
                        f"<div class='timeline-item {row_cls}'><strong>{icon} {lab}</strong><br>{r.start_time.strftime('%Y-%m-%d %H:%M')} · {r.duration_sec // 60} 分钟{task_txt}</div>"
                    )
                st.markdown(f"<div class='timeline'>{''.join(items)}</div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

    payload = st.session_state.get("pomo_flash_payload")
    if payload:
        st.session_state.pomo_flash_payload = None
        st.markdown(
            f"""
<div class="pomodoro-overlay" id="pomo-overlay">
  <div class="pomodoro-overlay-card">
    <div style="font-size:34px;margin-bottom:8px">{payload.get('icon', '✅')}</div>
    <h3>{html.escape(payload.get('title', '阶段结束'))}</h3>
    <p>点击任意位置关闭提示</p>
  </div>
</div>
<script>
(() => {{
  const overlay = document.getElementById('pomo-overlay');
  if (!overlay) return;
  const close = () => overlay.remove();
  overlay.addEventListener('click', close);
  setTimeout(close, 3000);
}})();
</script>
            """,
            unsafe_allow_html=True,
        )

def weekly_report_view():
    mgr = st.session_state.weekly_report_manager
    uid = st.session_state.user_id
    removed_demo = cleanup_legacy_weekly_demo_tasks(st.session_state.task_manager, st.session_state.pomodoro_manager, uid)
    if removed_demo:
        st.info(f"已自动清理 {removed_demo} 条旧版周报示例任务，任务管理仅保留用户单独创建的任务。")

    def _weekly_md_to_html(md_text: str) -> str:
        md = mgr.normalize_content(md_text or "")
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
        st.session_state.weekly_report_text = mgr.normalize_content(content)

    def _weekly_regen_draft(ws: date) -> None:
        stats_now = mgr.compute_week_stats(uid, ws)
        st.session_state.weekly_report_text = mgr.render_markdown(stats_now)

    def _weekly_delete_current(ws: date) -> None:
        rep = mgr.get_report(uid, ws)
        if rep:
            mgr.delete_report(uid, rep.id)
        st.session_state.weekly_report_text = ""
        st.session_state.weekly_flash = "deleted"

    if "weekly_sel_date" not in st.session_state:
        st.session_state.weekly_sel_date = date.today()
    sel_date = st.date_input("选择周（任意日期）", key="weekly_sel_date")
    ws_dt, we_dt = week_range(datetime(sel_date.year, sel_date.month, sel_date.day), sunday_first=True)
    ws = ws_dt.date()
    current_week = ws.isoformat()
    stats = mgr.compute_week_stats(uid, ws)
    completion_base = max(1, int(stats.get("tasks_created", 0) or 0) + int(stats.get("tasks_completed", 0) or 0))
    report_progress = min(100, int(round((int(stats.get("tasks_completed", 0) or 0) / completion_base) * 100)))

    if st.session_state.get("weekly_current_week") != current_week:
        st.session_state.weekly_current_week = current_week
        existing = mgr.get_report(uid, ws)
        if existing:
            st.session_state.weekly_report_title = existing.title
            st.session_state.weekly_report_text = mgr.normalize_content(existing.content)
        else:
            st.session_state.weekly_report_title = f"个人周报（{ws_dt.date().isoformat()} ~ {we_dt.date().isoformat()}）"
            st.session_state.weekly_report_text = mgr.render_markdown(stats)

    if "weekly_report_title" not in st.session_state:
        st.session_state.weekly_report_title = ""
    if "weekly_report_text" not in st.session_state:
        st.session_state.weekly_report_text = ""
    normalized_current = mgr.normalize_content(st.session_state.weekly_report_text)
    if normalized_current != st.session_state.weekly_report_text:
        st.session_state.weekly_report_text = normalized_current

    mood_meta = weekly_mood_meta(st.session_state.get("weekly_mood", "高效周"))
    st.markdown(
        f"""
<div class="report-topline">
  <span class="report-week">{ws_dt.date().isoformat()} - {we_dt.date().isoformat()} 周报</span>
  <div class="report-progress" style="max-width:{max(120, report_progress * 4)}px"></div>
  <span class="report-mood {mood_meta['class']}">{mood_meta['emoji']} {mood_meta['label']}</span>
</div>
<div class="report-headline-shell">
  <div class="report-stamp">WEEKLY PRESS</div>
  <div class="weekly-hero-title">个人周报</div>
  <div class="weekly-hero-sub">像一张个人小报一样记录本周推进、专注节奏与遗留事项</div>
</div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
<div class="sticker-board">
  <div class="sticker sticker-green"><div class="sticker-title">完成任务</div><div class="sticker-value">{int(stats.get('tasks_completed', 0) or 0)}</div></div>
  <div class="sticker sticker-yellow"><div class="sticker-title">专注分钟</div><div class="sticker-value">{int(stats.get('pomodoro_work_minutes', 0) or 0)}</div></div>
  <div class="sticker sticker-red"><div class="sticker-title">新增任务</div><div class="sticker-value">{int(stats.get('tasks_created', 0) or 0)}</div></div>
  <div class="sticker sticker-purple"><div class="sticker-title">专注番茄</div><div class="sticker-value">{int(stats.get('pomodoro_work_count', 0) or 0)}</div></div>
</div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div class='report-toolbar'>", unsafe_allow_html=True)
    tool1, tool2, tool3 = st.columns([1.2, 1.6, 1.0])
    with tool1:
        st.caption("周报周期")
        st.write(f"`{ws_dt.date().isoformat()} ~ {we_dt.date().isoformat()}`")
    with tool2:
        title = st.text_input("周报标题", key="weekly_report_title")
    with tool3:
        st.selectbox("本周心情", ["高效周", "摸鱼周", "忙碌周", "平衡周"], key="weekly_mood")
    st.markdown("</div>", unsafe_allow_html=True)

    preview_html = _weekly_md_to_html(st.session_state.weekly_report_text or "")
    st.markdown("<div class='report-main-grid'>", unsafe_allow_html=True)
    editor_col, preview_col = st.columns(2, gap="medium")
    with editor_col:
        st.markdown("<div class='report-section-title'>周报内容（Markdown）</div>", unsafe_allow_html=True)
        st.markdown("<div class='report-editor'>", unsafe_allow_html=True)
        content = st.text_area("周报内容（Markdown）", height=420, key="weekly_report_text", label_visibility="collapsed")
        st.markdown("</div>", unsafe_allow_html=True)
    with preview_col:
        st.markdown("<div class='report-section-title'>实时预览</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='report-preview-shell'>{preview_html}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='report-actions'>", unsafe_allow_html=True)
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
    st.markdown("</div>", unsafe_allow_html=True)

    if btn_save:
        saved = mgr.upsert_report(uid, ws, title=title or f"个人周报（{current_week}）", content=content or "", stats=stats)
        st.success(f"已保存：{saved.week_start.isoformat()} 周报")
    if st.session_state.get("weekly_flash") == "deleted":
        st.session_state.weekly_flash = None
        st.success("已删除本周周报")

    export_name = f"weekly-report-{current_week}"
    export_html = build_weekly_export_html(title or f"个人周报（{current_week}）", st.session_state.get("weekly_mood", "高效周"), preview_html)
    st.markdown("<div class='report-exports'>", unsafe_allow_html=True)
    d1, d2 = st.columns(2, gap="small")
    with d1:
        st.download_button("导出 Markdown", data=content or "", file_name=f"{export_name}.md", use_container_width=True)
    with d2:
        st.download_button("导出 HTML", data=export_html, file_name=f"{export_name}.html", mime="text/html", use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='report-history-shell'>", unsafe_allow_html=True)
    st.markdown(
        "<div class='report-history-head'><div><div class='report-section-title'>历史周报</div><div class='report-history-copy'>把历史记录移到底部，避免打断当前周编辑和预览。</div></div></div>",
        unsafe_allow_html=True,
    )
    if st.session_state.get("dev_mode"):
        if st.button("一键生成周报示例（近3周）", key="weekly_demo", use_container_width=True):
            base_ws_dt, base_we_dt = week_range(datetime.combine(date.today(), time(0, 0, 0)), sunday_first=True)
            base_ws = base_ws_dt.date()
            for i in range(3):
                ws_i = base_ws - timedelta(days=7 * i)
                if mgr.get_report(uid, ws_i):
                    continue
                ws_dt_i = datetime(ws_i.year, ws_i.month, ws_i.day, 0, 0, 0)
                we_dt_i = ws_dt_i + timedelta(days=6)
                stats_i = build_demo_weekly_stats(ws_i)
                mgr.upsert_report(
                    uid,
                    ws_i,
                    title=f"个人周报（{ws_dt_i.date().isoformat()} ~ {we_dt_i.date().isoformat()}）",
                    content=mgr.render_markdown(stats_i),
                    stats=stats_i,
                )
            st.success("已生成近3周的周报示例（仅生成示例周报，不写入任务管理）")
            st.rerun()

    items = mgr.list_reports(uid, limit=30)
    if not items:
        st.info("暂无历史周报")
    else:
        opt_map = {f"{r.week_start.isoformat()}｜{r.title}": r for r in items}
        hist_left, hist_right = st.columns([1.15, 0.85], gap="medium")
        with hist_left:
            sel = st.selectbox("选择一条周报", list(opt_map.keys()), key="weekly_hist_sel")
            r = opt_map.get(sel)
            cards = []
            for item in items[:6]:
                filled = bool((item.content or "").strip())
                tag_cls = "done" if filled and len((item.content or "").splitlines()) >= 6 else ("partial" if filled else "empty")
                tag_txt = "完成" if tag_cls == "done" else ("部分完成" if tag_cls == "partial" else "未完成")
                cards.append(
                    f"<div class='history-card'><strong>{html.escape(item.title)}</strong><br>"
                    f"<span>{item.week_start.isoformat()} ~ {item.week_end.isoformat()}</span><br>"
                    f"<span class='history-tag {tag_cls}'>{tag_txt}</span></div>"
                )
            st.markdown(f"<div class='history-grid'>{''.join(cards)}</div>", unsafe_allow_html=True)
        with hist_right:
            if r:
                st.markdown("<div class='history-detail-card'>", unsafe_allow_html=True)
                st.markdown(f"**当前选择**：{r.title}")
                st.markdown(f"<p>周区间：{r.week_start.isoformat()} ~ {r.week_end.isoformat()}</p>", unsafe_allow_html=True)
                st.markdown(f"<p>更新时间：{r.updated_at.strftime('%Y-%m-%d %H:%M:%S')}</p>", unsafe_allow_html=True)
                st.button(
                    "载入到编辑区",
                    key="weekly_load",
                    use_container_width=True,
                    on_click=_weekly_load_to_editor,
                    args=(r.week_start, r.title, r.content),
                )
                st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)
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
    _inject_theme()
    if should_auto_boot_demo(st.session_state.get("user"), bool(st.session_state.get("dev_mode"))):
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
    if should_show_auth_page(st.session_state.get("user"), bool(st.session_state.get("dev_mode"))):
        auth_view()
        return
    st.title("📋 个人能效管理")
    if st.session_state.get("user_id") is not None:
        cleanup_legacy_weekly_demo_tasks(
            st.session_state.task_manager,
            st.session_state.pomodoro_manager,
            st.session_state.user_id,
        )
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
        if st.session_state.get("dev_mode"):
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
    current_status_filter = st.session_state.get("status_filter_list", "全部")
    summary_tasks = get_display_tasks(st.session_state.task_manager, status_filter=current_status_filter)
    total_count, category_stats, quadrant_stats = calculate_statistics(summary_tasks)
    task_stats = compute_task_stats(summary_tasks)
    st.markdown("---")
    st.markdown(build_stats_strip_html(total_count, category_stats, quadrant_stats, task_stats), unsafe_allow_html=True)
    stat_col1, stat_col2, stat_col3 = st.columns(3)
    with stat_col1:
        st.metric(label="📊 总任务数", value=total_count)
        st.metric(label="已完成", value=int(task_stats.get("completed", 0) or 0))
        st.metric(label="已逾期", value=int(task_stats.get("overdue", 0) or 0))
    with stat_col2:
        st.markdown("### 📁 按分类统计")
        if category_stats:
            for category, count in category_stats.items():
                st.markdown(f"- `{category}`：{count} 个任务")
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
            st.markdown(f"- `A象限`：{quadrant_stats[1]} 个任务")
            st.markdown(f"- `B象限`：{quadrant_stats[2]} 个任务")
            st.markdown(f"- `C象限`：{quadrant_stats[3]} 个任务")
            st.markdown(f"- `D象限`：{quadrant_stats[4]} 个任务")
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
            hdr_left, hdr_right = st.columns([2.2, 1.8])
            with hdr_left:
                view_mode = st.radio("视图", ["列表视图", "四象限视图", "日历视图"], horizontal=True, key="view_mode_list")
            with hdr_right:
                action_btn_col1, action_btn_col2 = st.columns(2)
                with action_btn_col1:
                    if st.button("＋ 新增任务", use_container_width=True, key="btn_new_task_top"):
                        st.session_state.show_add_topform = True
                with action_btn_col2:
                    st.button("快速录入", use_container_width=True, key="btn_nl_quick_top", on_click=_open_nl_quick_input)
            status_filter = st.radio("状态筛选", ["全部", "仅未完成", "仅已完成"], horizontal=True, key="status_filter_list")
            try:
                st.experimental_set_query_params(view=view_mode, status=status_filter)
            except Exception:
                pass
            if st.button("🧹 清除已完成任务", key="purge_done_list"):
                removed = st.session_state.task_manager.delete_completed()
                st.success(f"已清除 {removed} 条已完成任务")
                st.rerun()
            if st.session_state.get("nl_task_input_reset_pending"):
                st.session_state.nl_task_input = ""
                st.session_state.nl_task_input_widget = ""
                st.session_state.nl_task_input_reset_pending = False
            if st.session_state.get("show_nl_quick_input"):
                def _render_nl_quick_dialog():
                    st.caption("每行一条任务，格式示例：`4月22日13点，看电影，重要不紧急`。支持批量识别并直接写入当前用户任务列表。")
                    action_col1, action_col2 = st.columns(2)
                    with action_col1:
                        if st.button("载入示例", key="nl_fill_examples", use_container_width=True):
                            st.session_state.nl_task_input = NATURAL_TASK_EXAMPLES_TEXT
                            st.session_state.nl_task_input_widget = NATURAL_TASK_EXAMPLES_TEXT
                            st.rerun()
                    with action_col2:
                        if st.button("清空输入", key="nl_clear_examples", use_container_width=True):
                            st.session_state.nl_task_input = ""
                            st.session_state.nl_task_input_widget = ""
                            st.rerun()
                    nl_text = st.text_area(
                        "快速录入内容",
                        key="nl_task_input_widget",
                        height=150,
                        placeholder="例如：4月28日9点，开会，重要紧急",
                    )
                    st.session_state.nl_task_input = nl_text
                    parsed_nl_tasks, nl_errors = parse_natural_task_lines(nl_text, base_date=date.today())
                    if parsed_nl_tasks:
                        preview_rows = []
                        for item in parsed_nl_tasks:
                            preview_rows.append(
                                {
                                    "标题": item.title,
                                    "分类": item.category,
                                    "象限": quadrant_label(item.quadrant),
                                    "优先级": item.priority,
                                    "截止时间": item.due_at.strftime("%Y-%m-%d %H:%M"),
                                    "说明": "全天事件" if item.is_all_day else "定时任务",
                                }
                            )
                        st.dataframe(preview_rows, use_container_width=True, hide_index=True)
                    if nl_errors:
                        for msg in nl_errors:
                            st.warning(msg)
                    action_row1, action_row2 = st.columns(2)
                    with action_row1:
                        if st.button("识别并添加这些任务", key="nl_add_tasks", use_container_width=True):
                            if not parsed_nl_tasks:
                                st.error("没有识别到可添加的任务，请检查输入内容。")
                            elif nl_errors:
                                st.error("存在格式错误，请先修正后再添加。")
                            else:
                                for item in parsed_nl_tasks:
                                    st.session_state.task_manager.add_task(
                                        title=item.title,
                                        description=item.description,
                                        category=item.category,
                                        quadrant=item.quadrant,
                                        due_at=item.due_at,
                                        priority=item.priority,
                                    )
                                st.session_state.nl_task_input_reset_pending = True
                                st.session_state.show_nl_quick_input = False
                                st.success(f"已通过自然语言添加 {len(parsed_nl_tasks)} 条任务。")
                                st.rerun()
                    with action_row2:
                        st.button("关闭", key="nl_quick_close_btn", use_container_width=True, on_click=_close_nl_quick_input)

                _show_nl_dialog = st.dialog("快速录入", width="large")(_render_nl_quick_dialog)
                _show_nl_dialog()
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
            # 列表视图
            if view_mode == "列表视图":
                list_tab = st.radio("列表选项", ["全部", "今日", "本周"], horizontal=True, key="list_tab_switch")
                all_tasks = get_display_tasks(st.session_state.task_manager, status_filter=status_filter, order_by="updated_at", ascending=False)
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
                    tasks = apply_status_filter(tasks, status_filter)
                    tasks = dedupe_due_tasks_keep_latest(tasks)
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
                    tasks = apply_status_filter(tasks, status_filter)
                    tasks = dedupe_due_tasks_keep_latest(tasks)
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
                tasks_all = get_display_tasks(st.session_state.task_manager, status_filter=status_filter, order_by="created_at", ascending=False)
                quad_map = {1: [], 2: [], 3: [], 4: []}
                for t in tasks_all:
                    quad_map[t.quadrant].append(t)
                title_map = {1: ("A象限", "重要且紧急"), 2: ("B象限", "重要但不紧急"), 3: ("C象限", "紧急但不重要"), 4: ("D象限", "不重要且不紧急")}
                # 使用两行两列布局，保证每块等宽；通过最小高度统一高度
                row1 = st.columns(2)
                with row1[0]:
                    st.markdown(build_quadrant_panel_html(quad_map[1], "panel-a", *title_map[1]), unsafe_allow_html=True)
                with row1[1]:
                    st.markdown(build_quadrant_panel_html(quad_map[2], "panel-b", *title_map[2]), unsafe_allow_html=True)
                row2 = st.columns(2)
                with row2[0]:
                    st.markdown(build_quadrant_panel_html(quad_map[3], "panel-c", *title_map[3]), unsafe_allow_html=True)
                with row2[1]:
                    st.markdown(build_quadrant_panel_html(quad_map[4], "panel-d", *title_map[4]), unsafe_allow_html=True)
            # 分类与象限分组（保留原功能，当前视图切换不暴露入口）
            elif view_mode == "按分类分组":
                categories = st.session_state.task_manager.get_all_categories()
                if not categories:
                    st.info("暂无任务，请添加新任务")
                else:
                    for category in categories:
                        tasks = st.session_state.task_manager.get_tasks_by_category(category, order_by=order_by, ascending=ascending)
                        tasks = apply_status_filter(tasks, status_filter)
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
                    tasks = apply_status_filter(tasks, status_filter)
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
                tasks_in_month = apply_status_filter(tasks_in_month, status_filter)
                tasks_in_month = dedupe_due_tasks_keep_latest(tasks_in_month)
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
                no_due = apply_status_filter(no_due, status_filter)
                no_due = dedupe_title_keep_latest(no_due)
                if no_due:
                    st.markdown("#### 无日期任务")
                    for t in no_due[:10]:
                        st.write(f"{quadrant_icon(t.quadrant)} {t.title} - {t.category}")
            elif cal_mode == "周视图":
                ws, we = week_range(today, sunday_first=True)
                st.markdown(f"#### 本周 {ws.strftime('%Y-%m-%d')} 至 {we.strftime('%Y-%m-%d')}")
                tasks = st.session_state.task_manager.get_tasks_by_due_date_range(ws, we, order_by="due_at", ascending=True)
                tasks = apply_status_filter(tasks, status_filter)
                tasks = dedupe_due_tasks_keep_latest(tasks)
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
                tasks = apply_status_filter(tasks, status_filter)
                tasks = dedupe_due_tasks_keep_latest(tasks)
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
    _all = get_display_tasks(st.session_state.task_manager, status_filter=st.session_state.get("status_filter_list", "全部"))
    stats = compute_task_stats(_all)
    st.info(f"📊 任务统计: 总计 {stats['total']} 个任务，过期 {stats['overdue']} 个，待完成 {stats['upcoming']} 个，无截止 {stats['no_due']} 个（已完成 {stats['completed']} 个）")
    _render_prompt_tool_launcher()

if __name__ == "__main__":
    main()
