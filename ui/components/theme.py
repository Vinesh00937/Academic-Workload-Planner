"""Shared look & feel: CSS injection and small HTML building blocks (all user text is escaped)."""
from __future__ import annotations

from datetime import date
from html import escape
from pathlib import Path

import streamlit as st

CSS_PATH = Path(__file__).resolve().parents[1] / "styles" / "custom.css"
LABEL_COLORS = {"Critical": "#D64545", "High": "#E07B22", "Medium": "#C99700", "Low": "#2E9E6B", "Done": "#6B7A90"}
STATUS_COLORS = {"Todo": "#5B6B82", "In Progress": "#2F6FDE", "Done": "#2E9E6B"}
CHART_COLORS = {"Todo": "#9AA8BC", "In Progress": "#2F6FDE", "Done": "#14877A", "cap": "#1F3A5F", "over": "#D64545"}

DARK_VARS = """
:root{--bg:#0F1722;--surface:#18222F;--text:#E6ECF5;--muted:#9FB0C6;--line:#2A394C;--ink:#0B121B;}
.stApp, [data-testid="stHeader"]{background:var(--bg)!important;}
.stApp, .stApp p, .stApp label, .stApp span, .stApp li, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"] *{color:var(--text);}
.stTextInput input, .stNumberInput input, .stDateInput input, .stTextArea textarea,
[data-baseweb="select"]>div, [data-baseweb="input"], [data-baseweb="base-input"]{background:#202D3E!important;color:var(--text)!important;border-color:var(--line)!important;}
[data-baseweb="popover"] *{background:#202D3E!important;color:var(--text)!important;}
[data-testid="stExpander"], [data-testid="stForm"], [data-testid="stTabs"] button{border-color:var(--line)!important;}
"""


def inject(dark: bool = False) -> None:
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}{DARK_VARS if dark else ''}</style>", unsafe_allow_html=True)


def page_header(title: str, subtitle: str = "") -> None:
    sub = f"<p class='ph-sub'>{escape(subtitle)}</p>" if subtitle else ""
    st.markdown(f"<div class='ph'><h1>{escape(title)}</h1>{sub}</div>", unsafe_allow_html=True)


def badge(text: str, color: str) -> str:
    return f"<span class='badge' style='background:{color}'>{escape(str(text))}</span>"


def priority_badge(label: str, score: float | None = None) -> str:
    txt = label if score is None else f"{label} {score:.0f}"
    return badge(txt, LABEL_COLORS.get(label, "#6B7A90"))


def status_badge(status: str) -> str:
    return badge(status, STATUS_COLORS.get(status, "#5B6B82"))


def kpi(label: str, value: str, color: str = "#14877A", hint: str = "") -> str:
    h = f"<div class='kpi-h'>{escape(hint)}</div>" if hint else ""
    return (f"<div class='kpi' style='--c:{color}'><div class='kpi-v'>{escape(str(value))}</div>"
            f"<div class='kpi-l'>{escape(label)}</div>{h}</div>")


def empty_state(title: str, text: str) -> None:
    st.markdown(f"<div class='empty'><h3>{escape(title)}</h3><p>{escape(text)}</p></div>", unsafe_allow_html=True)


def fmt_due(iso: str, today: date | None = None) -> str:
    d = date.fromisoformat(iso)
    today = today or date.today()
    delta = (d - today).days
    rel = "today" if delta == 0 else f"in {delta}d" if delta > 0 else f"{-delta}d overdue"
    return f"{d.strftime('%d %b')} ({rel})"


def plotly_layout(fig, height: int = 320):
    fig.update_layout(height=height, margin=dict(l=8, r=8, t=36, b=8), font=dict(family="Manrope, sans-serif"),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      legend=dict(orientation="h", y=-0.15), title_font_size=15)
    return fig
