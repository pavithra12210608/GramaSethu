"""Shared visual styling for the GramaSethu Streamlit interface."""

import streamlit as st


def apply_styles() -> None:
    """Apply the app-wide civic-service theme and responsive layout rules."""
    st.markdown(
        """
        <style>
        :root, .stApp { color-scheme: light; }
        .stApp { background: #f3f7f4; color: #18352b; }
        [data-testid="stHeader"] { background: rgba(243,247,244,.96); }
        .block-container { max-width: 1120px; padding: 1.3rem 2rem 3rem; }
        h1, h2, h3 { color: #173d30; letter-spacing: -.02em; }
        h1 { font-size: clamp(1.8rem, 3vw, 2.45rem); margin-bottom: .25rem; }
        h2 { font-size: clamp(1.35rem, 2.2vw, 1.8rem); }
        p, li, label, [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: #334b40 !important; }
        [data-testid="stCaptionContainer"] { font-size: .92rem; }
        [data-testid="stWidgetLabel"] p { color: #203d31 !important; font-weight: 650; }
        [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea,
        [data-testid="stNumberInput"] input {
          color: #18352b; background: #fff; border-color: #9aafa3;
        }
        [data-testid="stSelectbox"] [data-baseweb="select"] {
          color: #18352b; background: #fff; border: 1px solid #9aafa3; border-radius: 8px;
        }
        [data-testid="stSelectbox"] [data-baseweb="select"] > div,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div > div,
        [data-testid="stSelectbox"] [data-baseweb="select"] svg { color: #18352b; background-color: #fff; }
        /* BaseWeb renders its menu in a body-level portal, outside stSelectbox. */
        div[data-baseweb="popover"] {
          color-scheme: light; color: #18352b !important; background: #fff !important;
          border: 1px solid #d3e0d8; border-radius: 10px;
          box-shadow: 0 8px 24px rgba(24, 53, 43, .14);
        }
        div[data-baseweb="popover"] [data-testid="stSelectboxVirtualDropdown"] {
          color: #18352b !important; background: #fff !important;
        }
        div[data-baseweb="popover"] [role="option"] {
          color: #18352b !important; background: #fff !important;
        }
        div[data-baseweb="popover"] [role="option"] * { color: inherit !important; }
        div[data-baseweb="popover"] [role="option"]:hover {
          color: #123e2d !important; background: #e8f0eb !important;
        }
        div[data-baseweb="popover"] [role="option"][aria-selected="true"] {
          color: #123e2d !important; background: #dcece2 !important; font-weight: 650;
        }
        div[data-baseweb="popover"] [role="option"][aria-selected="true"]:hover {
          background: #cfe3d7 !important;
        }
        input::placeholder, textarea::placeholder { color: #60766b !important; opacity: 1 !important; }
        [data-testid="stFileUploader"] section { background: #fff; border: 1px dashed #849b8e; }
        [data-testid="stMetric"] { background: #fff; padding: 1rem 1.1rem; border-radius: 14px; border: 1px solid #d3e0d8; }
        [data-testid="stMetricLabel"] { color: #385448 !important; }
        div.stButton > button { min-height: 46px; border-radius: 10px; font-weight: 650; border: 1px solid #789184; }
        div.stButton > button[kind="primary"] { background: #176b4b; color: #fff; border-color: #176b4b; }
        div.stButton > button[kind="primary"] *, div.stButton > button[kind="primary"] p { color: #fff !important; }
        div.stButton > button:hover { border-color: #155b40; color: #124c36; }
        div.stButton > button[kind="primary"]:hover { background: #10583d; color: #fff; }
        [data-testid="stAlert"] { border-radius: 10px; }
        [data-testid="stSidebar"] { background: #e8f0eb; border-right: 1px solid #d3e0d8; }
        [data-testid="stSidebar"] [data-testid="stRadio"] label { padding: .35rem .2rem; font-weight: 600; }
        [data-testid="stExpander"] { background: #fff; border: 1px solid #d3e0d8; border-radius: 12px; margin: .6rem 0; }
        [data-testid="stExpander"] summary { font-weight: 650; }
        code { white-space: normal; overflow-wrap: anywhere; word-break: break-all; background: #e8f0eb; color: #18352b; padding: .15rem .3rem; border-radius: 4px; }
        pre, [data-testid="stCode"], [data-testid="stMarkdown"] { overflow-wrap: anywhere; word-break: break-word; }
        @media (max-width: 800px) {
          .block-container { padding: .9rem 1.1rem 2rem; }
          [data-testid="stMetric"] { padding: .8rem; }
        }
        @media (max-width: 600px) {
          .block-container { padding: .7rem .8rem 1.5rem; }
          [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: .5rem !important; }
          [data-testid="stHorizontalBlock"] > [data-testid="column"] { min-width: min(100%, 280px) !important; flex: 1 1 100% !important; }
          div.stButton > button { width: 100%; min-height: 48px; }
          [data-testid="stSidebar"] { min-width: min(85vw, 320px); }
          h1 { line-height: 1.15; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


STATUS_LABELS = {
    "received": "Received",
    "acknowledged": "Received",
    "assigned": "Assigned to a technician",
    "accepted": "Accepted by technician",
    "in_progress": "Work in progress",
    "work_completed": "Work completed",
    "verified": "Verified by official",
    "resolved": "Resolved",
    "rejected": "Rejected",
    "escalated": "Escalated for attention",
    "reopened": "Reopened",
}


STATUS_MESSAGES = {
    "received": "Your complaint has been received.",
    "acknowledged": "Your complaint has been received.",
    "assigned": "Your complaint has been assigned to a technician.",
    "accepted": "A technician has accepted the work.",
    "in_progress": "The technician is working on the problem.",
    "work_completed": "The technician has completed the work. Your complaint is waiting for official verification.",
    "verified": "An official has verified the completed work.",
    "resolved": "Your complaint has been resolved.",
    "rejected": "The work assignment was declined and needs attention.",
    "escalated": "Your complaint has been sent for additional attention.",
    "reopened": "Your complaint has been reopened for further work.",
}
