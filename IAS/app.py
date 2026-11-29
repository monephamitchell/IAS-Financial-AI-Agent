"""IAS Financial Automation Pilot — launch with: streamlit run IAS/app.py"""
from __future__ import annotations
import io
import sys
from pathlib import Path
from datetime import datetime,date,time,timedelta
import html
import os
import shutil
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
import plotly.express as px

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from core import CATEGORIES, SIMPLE_CATEGORIES, OPTIONAL, REQUIRED, process_dataframe, read_upload, export_files
from storage import LocalStore
from conversational_agent import converse
from guided_assistant import respond as guided_respond
from assistant_safety import screen_assistant_request
from local_financial_assistant import local_financial_reply
from branded_reports import branded_pdf
from xlsx_reports import export_analysis_xlsx, export_budget_xlsx
from budget_tools import BUDGET_CATEGORIES, category_spending_summary, monthly_spending_trend, suggested_targets, insights_for
from agent_workflow import execute_analysis
from agent_orchestrator import try_local_agent
from agent_custom_report import recognizes_custom_report, build_custom_report, format_custom_report_summary, export_custom_report_pdf
from agent_period_comparison import recognizes_period_comparison, compare_periods, format_comparison
from agent_combined_report import recognizes_combined_report, run_combined_report
from tax_center import TAGS, OFFICIAL_LINKS, tax_rows, export_tax_csv, export_sales_csv, tax_pdf
from profile_preferences import queue_profile_preferences, apply_queued_profile_preferences

st.set_page_config(page_title='IAS | Financial Automation Made Simple',page_icon='🌸',layout='wide',initial_sidebar_state='expanded')
st.markdown("""<style>
:root{--ias-navy:#173B67;--ias-muted:#537394;--ias-bg:#F6FAFF}
[data-testid="stAppViewContainer"]{background:linear-gradient(155deg,#ffffff 0%,#f3f8ff 72%,#edf5fc 100%)}
.block-container{max-width:none!important;width:100%!important;padding:1.6rem clamp(1.2rem,4vw,5rem) 4rem!important}
h1,h2,h3{color:#173B67;letter-spacing:-.02em}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#1b3b64,#264a76)}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stExpanderToggleIcon"],
[data-testid="stSidebar"] label[data-testid="stWidgetLabel"]{color:#FFFFFF!important}
[data-testid="stSidebar"] [data-baseweb="select"] *,
[data-testid="stSidebar"] [data-baseweb="input"] input,
[data-testid="stSidebar"] [role="combobox"]{color:#101820!important;-webkit-text-fill-color:#101820!important}
[data-testid="stSidebar"] [data-baseweb="select"]{background:#FFFFFF!important;border-radius:12px}
[data-testid="stSidebar"] [data-testid="stRadio"] label p{color:#F7FBFF!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:4px 7px}
[data-testid="stSidebar"] [data-testid="stExpander"]{border:0!important;background:transparent!important}
.stButton button[kind="primary"],.stFormSubmitButton button[kind="primary"]{background:#255386;color:white;border:0;border-radius:12px}
.stButton button,.stDownloadButton button{border-radius:12px!important}
[data-testid="stMetric"]{background:white;border:1px solid #DCEAF6;border-radius:17px;padding:15px 20px}
[data-testid="stVerticalBlockBorderWrapper"] > div{border-color:#DFEAF4!important;border-radius:18px!important}
.ias-hero{background:linear-gradient(120deg,#FFFFFF,#EAF4FF);border:1px solid #DFEAF6;border-radius:24px;padding:clamp(24px,3.4vw,54px);margin:16px 0 28px;box-shadow:0 10px 35px rgba(22,57,101,.06)}
.ias-hero h1{font-size:clamp(2.15rem,4vw,4.1rem);line-height:1.15;color:#153963;margin:12px 0}
.ias-hero p{font-size:1.08rem;color:#506A84;line-height:1.65;max-width:880px}
.ias-kicker{color:#4876A5;letter-spacing:.2em;font-weight:700;font-size:.8rem}
.ias-note{border-left:4px solid #75AFE4;background:#ECF5FF;border-radius:8px;padding:13px 17px;color:#254D77}
.ias-greeting{color:#153963;font-size:1.18rem;line-height:1.5}
[data-testid="stPopover"]{position:fixed!important;right:23px!important;bottom:22px!important;z-index:99999!important;width:auto!important}
[data-testid="stPopover"] button{background:#1F527F!important;color:white!important;border:2px solid #EAF6FF!important;border-radius:38px!important;box-shadow:0 9px 23px rgba(22,58,100,.24)!important;padding:13px 21px!important}
[data-testid="stPopover"] button p{color:white!important;font-weight:700!important}
@media(max-width:750px){.block-container{padding:1rem 1rem 4rem!important}[data-testid="stPopover"]{right:8px!important;bottom:12px!important}}
/* IAS 1.2: accessible contrast, consistent typography, sidebar polish */
:root{--ias-navy:#17365D;--ias-blue:#376CA5;--ias-muted:#405A78;--ias-canvas:#F4F8FC}
html,body,[data-testid="stAppViewContainer"]{color:#243447}
[data-testid="stAppViewContainer"]{background:linear-gradient(150deg,#ffffff 0%,#F4F8FC 68%,#EBF4FC 100%)}
[data-testid="stAppViewContainer"] .stMarkdown p,
[data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"]{line-height:1.65}
[data-testid="stAppViewContainer"] h1,[data-testid="stAppViewContainer"] h2,[data-testid="stAppViewContainer"] h3{color:#17365D}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#17365D 0%,#244875 100%)!important}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] *,
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] label *,
[data-testid="stSidebar"] [data-testid="stExpander"] summary *,
[data-testid="stSidebar"] small{color:#FFFFFF!important;-webkit-text-fill-color:#FFFFFF!important}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] *,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:#DAE9F8!important;-webkit-text-fill-color:#DAE9F8!important}
[data-testid="stSidebar"] [data-baseweb="select"] *,
[data-testid="stSidebar"] [role="combobox"],
[data-testid="stSidebar"] [role="combobox"] *,
[data-testid="stSidebar"] input{color:#17365D!important;-webkit-text-fill-color:#17365D!important}
[data-testid="stSidebar"] [data-testid="stExpander"]{border:1px solid rgba(255,255,255,.36)!important;border-radius:12px!important}
[data-testid="stSidebar"] [data-testid="stExpander"] summary,
[data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stExpanderToggleIcon"],
[data-testid="stSidebar"] [data-testid="stExpander"] summary p {background:#244875!important;color:#FFFFFF!important;-webkit-text-fill-color:#FFFFFF!important;font-weight:750!important}
[data-testid="stSidebar"] [data-testid="stExpander"] summary svg{fill:#FFFFFF!important;color:#FFFFFF!important} 
[data-testid="stSidebar"] [data-testid="stRadio"] label{border-radius:9px!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:rgba(255,255,255,.12)!important}
[data-testid="stSidebar"] hr{border-color:rgba(255,255,255,.26)!important}
[data-testid="stSidebar"] [data-testid="stAlert"] *{color:#17365D!important;-webkit-text-fill-color:#17365D!important}
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlockBorderWrapper"]{background:rgba(255,255,255,.84);border-radius:18px}
[data-testid="stMetric"]{box-shadow:0 4px 20px rgba(20,54,93,.05)}
[data-testid="stMetric"] [data-testid="stMetricLabel"] *{color:#405A78!important}
[data-testid="stMetric"] [data-testid="stMetricValue"] *{color:#17365D!important}
.stButton button,.stDownloadButton button,.stFormSubmitButton button{min-height:2.65rem;font-weight:600}
.stButton button[kind="secondary"],.stDownloadButton button{color:#17365D;background:white;border:1px solid #CFDFED}
.stButton button[kind="secondary"]:hover,.stDownloadButton button:hover{border-color:#376CA5;background:#F0F7FD}
.ias-hero{background:linear-gradient(112deg,#FFFFFF 0%,#E9F3FC 100%);box-shadow:0 12px 30px rgba(22,57,101,.05)}
.ias-hero h1{font-size:clamp(2rem,3.6vw,3.6rem)!important}
.ias-note{background:#E8F3FC;color:#17365D;border-left-color:#7DB3E1}
.ias-section-intro{color:#405A78;font-size:1.02rem;margin-top:-.2rem;margin-bottom:1.1rem}
.ias-empty-state{padding:20px 24px;background:#ECF5FD;border:1px solid #D8E9F8;border-radius:16px;color:#17365D;margin:12px 0}
/* Compact right-side conversation surface; keep cloud launcher recognizable */
[data-testid="stPopover"] button{min-width:118px}
[data-testid="stPopoverBody"]{width:min(440px,calc(100vw - 24px))!important;max-height:min(76vh,690px)!important;overflow-y:auto!important;border-radius:18px!important}
[data-baseweb="popover"] [data-testid="stPopoverBody"]{width:min(440px,calc(100vw - 24px))!important}
.ias-chat-heading{display:flex;align-items:center;gap:10px;color:#17365D;font-weight:750;font-size:1.15rem;padding:3px 0 2px}
.ias-chat-bubble{border-radius:12px}
.ias-chat-welcome{text-align:center;padding:25px 6px 16px;color:#17365D}
.ias-chat-welcome .cloud{font-size:2rem}
.ias-chat-welcome strong{display:block;font-size:1.1rem;margin:4px 0}
.ias-chat-welcome span{font-size:.92rem;color:#506A84}
[data-testid="stChatMessage"]{background:#F4F8FC;border:1px solid #E8EFF6;border-radius:14px}
@media(max-width:750px){[data-testid="stPopoverBody"]{max-height:65vh!important}.ias-hero h1{font-size:2rem!important}}


/* IAS V1.4: actual layout redesign, not just color adjustments */
[data-testid="stSidebar"]{min-width:275px!important;width:275px!important;background:#18395F!important}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding:1.0rem .85rem 1.5rem!important}
[data-testid="stSidebar"] [data-testid="stRadio"]{background:#234873!important;border:1px solid #49739B!important;border-radius:16px!important;padding:10px 8px!important;margin-top:8px!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label{padding:7px 12px!important;border-radius:10px!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:#DDEEFF!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p{color:#153963!important;-webkit-text-fill-color:#153963!important;font-weight:800!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) [data-testid="stMarkdownContainer"] *{color:#153963!important;-webkit-text-fill-color:#153963!important}
[data-testid="stSidebar"] .ias-sidebar-heading{color:#FFFFFF!important;font-size:.77rem!important;font-weight:800!important;letter-spacing:.12em!important;margin:8px 0 4px!important}
[data-testid="stSidebar"] .ias-sidebar-subline{color:#D9E8F7!important;font-size:.85rem!important;line-height:1.45!important}
.ias-topbar{background:#FFFFFF;border:1px solid #E0EBF7;border-radius:18px;display:flex;align-items:center;justify-content:space-between;gap:18px;padding:14px 22px;margin-bottom:20px;box-shadow:0 6px 18px rgba(20,59,103,.05)}
.ias-topbar-brand{font-family:Georgia,serif;font-size:1.65rem;font-weight:700;line-height:1;color:#173B67}
.ias-topbar-sub{font-size:.7rem;letter-spacing:.16em;color:#567696;margin-top:5px;font-weight:700}
.ias-topbar-right{text-align:right;color:#436587;font-size:.85rem}
.ias-home-hero{position:relative;background:linear-gradient(120deg,#FFFFFF 0%,#EDF6FE 100%);border-radius:25px;border:1px solid #DCEAF7;padding:clamp(24px,3vw,45px);box-shadow:0 10px 32px rgba(20,59,103,.07);margin-bottom:18px}
.ias-home-hero h1{font-size:clamp(2rem,3.1vw,3.5rem)!important;max-width:920px;color:#173B67!important;line-height:1.15;margin:15px 0 14px!important;font-weight:800}
.ias-home-hero p{font-size:1.06rem;color:#405F7E!important;max-width:870px;line-height:1.7;margin-bottom:22px}
.ias-home-hero .eyebrow{font-weight:800;font-size:.75rem;letter-spacing:.22em;color:#3675B1}
.ias-home-trust{background:#E3F1FD;color:#214E79;border-left:4px solid #79B2E1;padding:13px 17px;border-radius:9px;max-width:900px;font-size:.89rem;line-height:1.55}
.ias-section-head{font-size:1.35rem;color:#173B67;font-weight:800;margin:22px 0 4px}
.ias-section-caption{color:#536F8C;margin-bottom:12px;font-size:.96rem}
.ias-choice-card{border:1px solid #DAE8F4;background:#fff;border-radius:18px;padding:21px 22px 14px;min-height:167px;box-shadow:0 5px 19px rgba(24,59,100,.045)}
.ias-choice-icon{width:42px;height:42px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:1.25rem;background:#E6F2FC;margin-bottom:11px}
.ias-choice-title{color:#173B67;font-weight:800;font-size:1.17rem;margin-bottom:5px}
.ias-choice-desc{color:#56718B;line-height:1.52;font-size:.9rem;min-height:55px}
.ias-section-strip{padding:17px 21px;border:1px solid #DDEBF8;border-radius:15px;background:#EFF7FE;color:#254E76;margin-top:22px}
.ias-section-strip strong{color:#183F69}
.ias-dash-intro{background:linear-gradient(100deg,#EAF4FD,#FFFFFF);border:1px solid #DBEAF7;border-radius:20px;padding:20px 25px;margin:8px 0 18px;color:#405F7E}
.ias-dash-intro strong{display:block;color:#173B67;font-size:1.12rem;margin-bottom:5px}
[data-testid="stMetric"]{padding:19px 22px!important;min-height:110px;border:1px solid #D8E6F3!important;border-radius:18px!important}
[data-testid="stMetricValue"]{font-weight:800;letter-spacing:-.03em}
/* Keep controls clearly readable in the bright work area. */
[data-testid="stAppViewContainer"] .stTextInput input,[data-testid="stAppViewContainer"] .stTextArea textarea{background:#FFFFFF;color:#17365D!important}
[data-testid="stAppViewContainer"] [data-testid="stWidgetLabel"] p{color:#294D73!important}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{color:#FFFFFF!important;-webkit-text-fill-color:#FFFFFF!important}
[data-testid="stPopoverBody"]{background:#FFFFFF!important;color:#17365D!important}
@media(max-width:800px){.ias-topbar{padding:12px 15px}.ias-topbar-brand{font-size:1.35rem}.ias-topbar-right{font-size:.7rem}.ias-home-hero{padding:22px}}


/* IAS V1.5 approved welcome, profile, and dashboard visual language */
.ias-topbar{border-radius:22px;background:linear-gradient(110deg,#fff,#f3f8fe);padding:10px 22px}
.ias-topbar-brand img{max-width:360px;width:min(100%,360px);max-height:80px;object-fit:contain}
.ias-onboarding-title{color:#0C315A;font-size:clamp(2.5rem,5vw,5rem);font-family:Georgia,serif;font-weight:700;text-align:center;margin:8px 0 0}
.ias-welcome-sub{font-size:1.15rem;color:#234A71;text-align:center;margin:12px 0 24px}
.ias-welcome-question{font-weight:800;font-size:1.5rem;text-align:center;color:#183A62;margin-bottom:22px}
.ias-welcome-shell{background:linear-gradient(142deg,#FFFFFF 0%,#F0F8FF 58%,#E5F2FD 100%);border:1px solid #DBE9F7;border-radius:30px;padding:clamp(22px,4vw,55px);margin-bottom:20px;box-shadow:0 16px 50px rgba(23,58,100,.09)}
.ias-welcome-mark{display:block;width:min(580px,95%);height:auto;margin:0 auto 10px;border-radius:8px}
.ias-choice-tile{background:linear-gradient(150deg,#FFFFFF,#EBF6FF);border:1px solid #9EC5E9;border-radius:24px;padding:28px 25px 15px;text-align:center;min-height:210px;box-shadow:0 8px 25px rgba(20,55,95,.06)}
.ias-choice-tile strong{font-size:1.6rem;color:#143963;display:block;margin:12px 0 8px}
.ias-choice-tile p{font-size:1rem;color:#335478;line-height:1.6;min-height:62px}
.ias-choice-tile .ias-tile-icon{font-size:2.3rem;background:#DCEFFC;display:inline-flex;width:75px;height:75px;justify-content:center;align-items:center;border-radius:100%}
.ias-feature-row{background:#fff;border:1px solid #DCECF8;border-radius:20px;padding:18px;color:#21456C;text-align:center;margin-top:24px}
.ias-setup-shell{max-width:1040px;margin:auto;background:#fff;border:1px solid #E0ECF7;border-radius:26px;padding:clamp(18px,3vw,38px);box-shadow:0 10px 28px rgba(22,58,100,.07)}
.ias-onboarding-band{border-radius:18px;background:#17365D;color:white;padding:22px 26px;margin-bottom:20px}
.ias-onboarding-band h2{color:white!important;font-family:Georgia,serif;margin:0}
.ias-dashboard-banner{position:relative;background:linear-gradient(110deg,#FFFFFF 8%,#EAF5FF 100%);border:1px solid #D7EAF9;border-radius:23px;padding:22px 30px;margin:12px 0 22px;box-shadow:0 8px 25px rgba(24,60,103,.04)}
.ias-dashboard-banner h1{font-family:Georgia,serif;font-size:clamp(2rem,3vw,3.1rem);margin:5px 0 9px!important;color:#143963!important}
.ias-dashboard-banner p{color:#405F7C;font-size:1.05rem;margin:0}
.ias-section-link{background:#F0F7FE;border:1px solid #D7EAF8;border-radius:15px;padding:16px 20px;margin:15px 0}
[data-testid="stSidebar"] [data-testid="stImage"] img{background:white;border-radius:12px;padding:9px;object-fit:contain}
[data-testid="stMetric"]{background:linear-gradient(150deg,#FFFFFF,#F2F8FF)!important;box-shadow:0 8px 24px rgba(13,47,94,.055)!important}
@media(max-width:800px){.ias-welcome-shell{padding:20px}.ias-onboarding-title{font-size:2.6rem}.ias-choice-tile{min-height:180px}}
/* Hide the Streamlit deployment toolbar in the locally branded pilot. */
[data-testid="stToolbar"]{visibility:hidden!important}
#MainMenu{visibility:hidden!important}
/* IAS V1.5 verified dashboard layout, consistent with approved reference. */
.ias-welcome-shell{position:relative;overflow:hidden;min-height:430px}
.ias-lower-floral{position:absolute;bottom:-3px;right:-3px;width:144px;height:174px;background-size:220px 220px;background-position:right bottom;background-repeat:no-repeat;clip-path:inset(0 0 0 38%);pointer-events:none}
.ias-welcome-shell .ias-onboarding-title,.ias-welcome-shell .ias-welcome-sub,.ias-welcome-shell .ias-welcome-question{position:relative;z-index:1}
.ias-dashboard-banner{padding:30px 38px!important;border-radius:22px!important;min-height:198px;background:linear-gradient(115deg,#FFFFFF 0%,#E7F3FE 100%)!important}
.ias-dashboard-banner h1{font-family:Georgia,serif!important;line-height:1.13!important;font-size:clamp(2.3rem,3.5vw,3.75rem)!important}
.ias-kpi{padding:18px 20px;border:1px solid #D6E7F8;border-radius:17px;background:linear-gradient(140deg,#FFFFFF,#EBF5FF);min-height:127px;box-shadow:0 5px 18px rgba(23,59,100,.05)}
.ias-kpi .ias-kpi-label{font-size:.83rem;font-weight:750;color:#244873}
.ias-kpi .ias-kpi-number{font-size:clamp(1.55rem,2.3vw,2.2rem);font-weight:850;color:#153963;margin:9px 0 1px}
.ias-kpi .ias-kpi-hint{font-size:.78rem;color:#5B7794}
.ias-card-title{font-size:1.16rem;font-weight:800;color:#173B67;margin:7px 0 9px}
.ias-dashboard-small{border:1px solid #D7E7F6;background:#F1F8FE;border-radius:16px;padding:18px 20px;margin:12px 0}
.ias-progress-track{height:9px;background:#DCEAF7;border-radius:15px;overflow:hidden;margin:7px 0 10px}
.ias-progress-fill{height:9px;background:#265C97;border-radius:15px}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p{overflow-wrap:break-word}
@media(max-width:850px){.ias-dashboard-banner{padding:20px!important}.ias-welcome-shell{min-height:390px}.ias-lower-floral{opacity:.75}}

/* IAS V6 capstone visual accessibility: readable, compact, responsive UI. */
.ias-dash-top,.ias-dash-top * {overflow:visible!important;white-space:normal!important}
.ias-dash-top{min-height:75px!important;display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap;padding:12px 4px!important}
.ias-dash-top h2,.ias-dash-top strong,.ias-dash-top b{line-height:1.35!important;white-space:normal!important;overflow:visible!important}
[data-testid="stSidebar"] input,[data-testid="stSidebar"] textarea,[data-testid="stSidebar"] [data-baseweb="input"] *,[data-testid="stSidebar"] [data-baseweb="select"] [role="combobox"],
[data-testid="stSidebar"] [data-baseweb="select"] [role="combobox"] *,[data-testid="stSidebar"] [data-baseweb="select"] input{
  color:#111827!important;-webkit-text-fill-color:#111827!important;background-color:#fff!important;opacity:1!important}
[data-testid="stSidebar"] input::placeholder{color:#4B5563!important;-webkit-text-fill-color:#4B5563!important;opacity:1!important}
.ias-privacy-note{color:#405F7E;font-size:.8rem;line-height:1.5}
[data-testid="stSidebar"] .stButton button{color:#122D4E!important;-webkit-text-fill-color:#122D4E!important;background:#FFFFFF!important;font-weight:700!important}
[data-testid="stSidebar"] .stButton button p,[data-testid="stSidebar"] .stButton button span{color:#122D4E!important;-webkit-text-fill-color:#122D4E!important}

@media(max-width:1050px){.ias-dash-top{gap:8px!important}.ias-dashboard-banner h1{font-size:2.1rem!important}}

/* IAS V1.5.1 — approved visual dashboard structure; always visible even before upload. */
.ias-dash-top{padding:14px 4px 12px;display:flex;align-items:center;justify-content:space-between;gap:18px}
.ias-dash-greeting{font-weight:800;font-size:1.33rem;color:#102F59;letter-spacing:-.03em}
.ias-dash-sub{font-size:.86rem;color:#587391}
.ias-dash-badge{background:#E1F0FE;color:#164679;padding:8px 15px;border-radius:35px;font-size:.85rem;font-weight:700;white-space:nowrap}
.ias-dash-banner{border-radius:24px;background:linear-gradient(104deg,#FFF 10%,#EDF7FF 68%,#DCEEFF 100%);border:1px solid #DBEAF9;position:relative;overflow:hidden;padding:26px 32px;margin:6px 0 14px;min-height:160px;box-shadow:0 7px 25px rgba(20,55,99,.035)}
.ias-dash-banner .ias-dash-hero-title{font-family:Georgia,serif;font-size:clamp(2rem,3vw,3.25rem);font-weight:700;line-height:1.08;color:#11345C;position:relative;z-index:1;max-width:76%;margin:3px 0 8px}
.ias-dash-banner .ias-dash-hero-description{font-size:.98rem;color:#436382;max-width:68%;position:relative;z-index:1;margin-bottom:0}
.ias-dash-banner .ias-dash-flower{position:absolute;right:0;top:0;height:100%;width:290px;background-position:center right;background-size:cover;background-repeat:no-repeat}
.ias-dash-section{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:17px 0 9px}
.ias-dash-section h3{font-size:1.08rem;font-weight:800;color:#143963;margin:0!important}
.ias-dash-section span{font-size:.78rem;color:#6B839D}
.ias-metric-card{border:1px solid #D7E7F8;border-radius:17px;padding:15px 18px;background:#EFF7FF;min-height:116px;box-shadow:0 5px 18px rgba(17,54,99,.04)}
.ias-metric-card.m2{background:#FFF4F3}.ias-metric-card.m3{background:#EDF9F4}.ias-metric-card.m4{background:#F1F1FD}
.ias-metric-label{font-weight:750;font-size:.82rem;color:#244D7B;margin-bottom:6px}
.ias-metric-value{font-size:clamp(1.4rem,2vw,2rem);font-weight:850;line-height:1.2;letter-spacing:-.03em;color:#102F59}
.ias-metric-foot{color:#5E7790;font-size:.72rem;margin-top:8px}
.ias-insight-card{border:1px solid #D8E8F8;border-radius:14px;background:linear-gradient(120deg,#F0F7FD,#E4F3FF);padding:12px 14px;min-height:94px;color:#193F69}
.ias-insight-card b{display:block;font-size:.87rem;margin-bottom:5px}
.ias-insight-card span{font-size:.81rem;line-height:1.4;color:#476883}
.ias-budget-progress{border:1px solid #DCEAF8;border-radius:14px;background:linear-gradient(135deg,#FFF,#F4F9FE);padding:12px 13px;min-height:87px}
.ias-budget-name{font-size:.84rem;font-weight:750;color:#193C68}
.ias-budget-amount{font-size:.76rem;color:#516F8F;margin-top:6px}
.ias-budget-bar{background:#DCEAF6;height:8px;border-radius:8px;overflow:hidden;margin-top:9px}
.ias-budget-bar > div{height:100%;background:#275E9E;border-radius:8px}
.ias-empty-viz{height:238px;border:1px solid #DCE9F7;border-radius:16px;background:repeating-linear-gradient(to bottom,#FFFFFF 0px,#FFFFFF 47px,#ECF3FA 48px);display:flex;align-items:center;justify-content:center;text-align:center;color:#577796;padding:30px;line-height:1.6;font-size:.9rem}
.ias-ai-dock{border:1px solid #C9DEF0;border-radius:17px;background:linear-gradient(180deg,#FFFFFF,#F3F8FF);overflow:hidden;box-shadow:0 9px 24px rgba(26,67,114,.08)}
.ias-ai-dock-head{background:#143B70;padding:11px 15px;color:white;font-weight:800}
.ias-ai-dock-main{padding:26px 14px;text-align:center;color:#214C75}
.ias-ai-dock-main b{display:block;font-size:1.07rem;color:#15365D;margin:9px 0}
.ias-ai-dock-main p{font-size:.81rem;color:#64819A}
.ias-ai-dock-input{padding:11px 13px;border-top:1px solid #DCEAF7;color:#6A8196;font-size:.84rem}
.ias-dash-panel-title{font-size:1rem;color:#143963;font-weight:800;margin:5px 0 9px}
.ias-dash-footnote{font-size:.74rem;color:#657F9A;margin-top:9px}
[data-testid="stAppViewContainer"] .block-container{padding-top:1rem!important}
[data-testid="stSidebar"]{min-width:255px!important;width:255px!important}
[data-testid="stSidebar"] [data-testid="stImage"] img{padding:5px!important}
@media(max-width:1000px){.ias-dash-banner .ias-dash-hero-title{max-width:94%}.ias-dash-banner .ias-dash-hero-description{max-width:85%}.ias-dash-banner .ias-dash-flower{opacity:.23}}
@media(max-width:700px){.ias-dash-banner{padding:22px 18px}.ias-dash-banner .ias-dash-hero-title{font-size:2rem}.ias-dash-top{display:block}.ias-dash-badge{display:inline-block;margin-top:8px}}
</style>""",unsafe_allow_html=True)

# Keep local pilot state outside the versioned ZIP so future upgrades retain it.
# Migrate data from an older extracted pilot when available in this copy.
DATA_DIR=Path.home()/'.ias_pilot'/'demo_v66_final_recording'
DATA_DIR.mkdir(parents=True,exist_ok=True)
STATE_FILE=DATA_DIR/'IAS_local.sqlite3'
LEGACY_FILE=ROOT/'local_data'/'IAS_local.sqlite3'
# Fresh demo: deliberately never import a database from an older pilot folder.
# Other IAS installations and their saved data remain untouched.
store=LocalStore(STATE_FILE)
DEFAULTS={'persist_analysis':True,'results_by_profile':{},'page':'Dashboard','profile':'Personal','timezone':'America/Chicago','results':None,'upload_df':None,'upload_name':None,'chat':[], 'display_name':'','walkthrough':False,'assistant_actions':[], 'assistant_consent':False,'tour_step':0,'onboarding_mode':None}
for k,v in DEFAULTS.items():
    if k not in st.session_state:st.session_state[k]=v
if not st.session_state.get('_profile_loaded'):
    saved=store.get_profile()
    if saved:
        st.session_state.display_name=saved['preferred_name'] or ''
        if saved['workspace'] in ['Personal','Business']:st.session_state.profile=saved['workspace']
        if saved['timezone']:st.session_state.timezone=saved['timezone']
    st.session_state._profile_loaded=True
    # Previous pilot profiles are grandfathered into one completed workspace; no information is lost.
    if saved and saved.get('preferred_name') and not store.get_workspace_setup(saved.get('workspace') or 'Personal'):
        oldspace=saved.get('workspace') if saved.get('workspace') in ('Personal','Business') else 'Personal'
        details={'preferred_name':saved.get('preferred_name') or '', 'full_name':saved.get('full_name') or '', 'timezone':saved.get('timezone') or 'America/Chicago', 'currency':'USD'}
        if oldspace=='Business':details['business_name']=saved.get('business_name') or 'My Business'
        store.save_workspace_setup(oldspace,details)
    if not store.get_workspace_setup('Personal') and not store.get_workspace_setup('Business'):
        st.session_state.onboarding_mode='welcome'
for profile_name in ('Personal','Business'):
    for custom in store.categories(profile_name):
        if custom not in CATEGORIES[profile_name]:CATEGORIES[profile_name].append(custom)
# Restore saved local snapshots on application startup, but never send them to OpenAI without consent.
if not st.session_state.get('_analysis_restore_checked'):
    prior=store.get_analysis(st.session_state.profile)
    if prior and st.session_state.results is None:
        st.session_state.upload_name, st.session_state.results, _saved_at=prior
    if prior and st.session_state.results is not None:
        st.session_state.results_by_profile[st.session_state.profile]=(st.session_state.upload_name,st.session_state.results)
    st.session_state._analysis_restore_checked=True

if '_next_page' in st.session_state:
    st.session_state.page=st.session_state.pop('_next_page')
apply_queued_profile_preferences(st.session_state)

def go(page):
    st.session_state['_next_page']=page
    st.rerun()

def greeting():
    hr=datetime.now(ZoneInfo(st.session_state.timezone)).hour
    return 'Good morning' if hr<12 else ('Good afternoon' if hr<17 else 'Good evening')

def money(x):
    prefs=store.get_workspace_setup(st.session_state.profile) or {}
    symbol={'USD':'$','CAD':'C$','GBP':'£','EUR':'€','JMD':'J$'}.get(prefs.get('currency','USD'),'$')
    return symbol+'{:,.2f}'.format(float(x))

def logo(width=500,dark=False):
    st.image(str(ROOT/'assets'/'IAS_Approved_Floral_Wordmark.png'),width=width)

def csv_template(columns):
    import csv
    out=io.StringIO()
    writer=csv.writer(out)
    writer.writerow(columns)
    return ('\ufeff'+out.getvalue()).encode('utf-8')


def assistant_answer(question,results):
    q=question.casefold()
    if any(term in q for term in ('upload','csv','excel','template','file')):
        return 'Choose Start Analysis in the left menu. Download an Excel or CSV starter template, fill in date, description, and amount, then upload it. IAS shows a preview before analyzing.'
    if any(term in q for term in ('cash flow','cash movement','net cash','money in','money out')):
        if results:
            s=results['summary']
            return f"This file has {money(s['inflows'])} in cash inflows and {money(s['outflows'])} in cash outflows. Net cash movement is {money(s['net'])}. Transfers and loan payments can affect these totals, so they are not the same as business profit."
        return 'Net cash movement is money in minus money out for the accepted transactions. It is not the same as profit or income after accounting adjustments.'
    if 'total' in q or 'summary' in q or 'how much' in q:
        if results:
            s=results['summary']
            return f"I found {s['valid']} unique valid transactions, {s['invalid']} invalid row(s), and {s['duplicates']} potential duplicate(s). Money in: {money(s['inflows'])}. Money out: {money(s['outflows'])}. Net cash movement: {money(s['net'])}."
        return 'Start an analysis first. I can then explain the totals from the file you processed.'
    if any(term in q for term in ('flag','review','unknown','uncategorized')):
        if results:
            n=len(results['review'])
            return f'IAS flagged {n} accepted transaction(s) for review. Open Review & Corrections to see the specific reasons. Transfers and loans always need extra care.'
        return 'IAS flags transactions when it cannot match a category or detects a possible transfer, loan, unusual amount, or ambiguous description. Open Review & Corrections after an analysis.'
    if 'remind' in q or 'bill' in q or 'schedule' in q:
        return 'Open Reminders in the menu, choose a date and time, and save the task. The local pilot shows alerts when the app is open; it cannot notify you when it is closed.'
    if 'correct' in q or 'remember' in q or 'teach' in q:
        return 'Open Review & Corrections, choose the category, check the approval box, and save. IAS stores your correction for this profile on this computer. Re-run to apply it. You can undo saved corrections.'
    if 'private' in q or 'secure' in q or 'data' in q:
        return 'IAS runs locally for this pilot. Uploaded files are held in the current session; approved corrections and reminders are kept in a local SQLite database. Do not use confidential financial records in this pilot until a security review is completed.'
    return 'I can help with uploading files, understanding totals, transaction reviews, saved corrections, and reminders. Try asking “What are my totals?” or “Why was a transaction flagged?” This pilot assistant uses guided responses, not unrestricted AI chat.'


def run_data(df,name):
    try:
        outcome=execute_analysis(df,st.session_state.profile,store.get_category)
        # A new upload invalidates any previously drafted report or approval.
        st.session_state.pop('agent_pdf',None)
        st.session_state.pop('agent_report_draft',None)
        st.session_state.assistant_actions=[]
        st.session_state.results=outcome
        st.session_state.results_by_profile[st.session_state.profile]=(name,outcome)
        st.session_state.upload_name=name
        st.session_state.upload_df=df.copy()
        if st.session_state.get('persist_analysis',False):
            store.save_analysis(st.session_state.profile,name,outcome)
        st.success('IAS finished organizing your file. You can review the results now.')
        go('Dashboard')
    except Exception as e:
        st.error(f'IAS could not finish the analysis: {e}')

# Load the active workspace's own display name and time zone before sidebar widgets are created.
if st.session_state.get('_active_workspace_for_preferences') != st.session_state.profile:
    ws_preferences=store.get_workspace_setup(st.session_state.profile)
    if ws_preferences:
        st.session_state.display_name=ws_preferences.get('preferred_name','')
        st.session_state.timezone=ws_preferences.get('timezone','America/Chicago')
    st.session_state._active_workspace_for_preferences=st.session_state.profile
    st.session_state.chat=[]  # Avoid crossing financial contexts.

# First-time welcome and separate Personal/Business profiles render before the sidebar.
# Returning users bypass onboarding; changing to an unconfigured workspace opens its setup.
if st.session_state.onboarding_mode is None and not store.get_workspace_setup(st.session_state.profile):
    st.session_state.onboarding_mode='setup_'+st.session_state.profile.lower()

if st.session_state.onboarding_mode:
    mode=st.session_state.onboarding_mode
    if mode=='welcome':
        import base64
        _brand=base64.b64encode((ROOT/'assets'/'IAS_Approved_Floral_Wordmark.png').read_bytes()).decode('ascii')
        _flower=base64.b64encode((ROOT/'assets'/'IAS_Welcome_Flower.png').read_bytes()).decode('ascii')
        _flower_lower=None
        st.markdown(f'''<div class="ias-welcome-shell" style="background: url(data:image/png;base64,{_flower}) left top / 210px auto no-repeat, linear-gradient(140deg,#FFFFFF,#EAF5FF)"><img class="ias-welcome-mark" src="data:image/png;base64,{_brand}" alt="IAS - Immaculate Automation Solutions"><div style="text-align:center;font-family:Georgia,serif;font-size:1.35rem;color:#183B63;font-style:italic;margin:4px 0 20px">Financial clarity. Beautifully simplified.</div><div class="ias-onboarding-title">Welcome to IAS</div><div class="ias-welcome-sub">Your intelligent financial assistant for personal and business finance.</div><div class="ias-welcome-question">How would you like to manage your finances?</div></div>''',unsafe_allow_html=True)
        personal_col,business_col=st.columns(2,gap='large')
        with personal_col:
            st.markdown('<div class="ias-choice-tile"><div class="ias-tile-icon">⌂</div><strong>Personal Finance</strong><p>Manage household spending, bills, savings, and personal budgets.</p></div>',unsafe_allow_html=True)
            if st.button('Select Personal Finance →',type='primary',use_container_width=True,key='new_personal'):
                st.session_state.profile='Personal'
                if store.get_workspace_setup('Personal'):
                    st.session_state.onboarding_mode=None;go('Dashboard')
                st.session_state.onboarding_mode='setup_personal';st.rerun()
        with business_col:
            st.markdown('<div class="ias-choice-tile"><div class="ias-tile-icon">▣</div><strong>Business Finance</strong><p>Track revenue, operating expenses, business performance, and budgets.</p></div>',unsafe_allow_html=True)
            if st.button('Select Business Finance →',type='primary',use_container_width=True,key='new_business'):
                st.session_state.profile='Business'
                if store.get_workspace_setup('Business'):
                    st.session_state.onboarding_mode=None;go('Dashboard')
                st.session_state.onboarding_mode='setup_business';st.rerun()
        st.markdown('<div class="ias-feature-row">📊 Track & Analyze &nbsp;&nbsp; · &nbsp;&nbsp; 🗓 Plan & Budget &nbsp;&nbsp; · &nbsp;&nbsp; ✨ Get Insights &nbsp;&nbsp; · &nbsp;&nbsp; 🛡️ Your Data, Your Control</div>',unsafe_allow_html=True)
        if store.get_workspace_setup('Personal') or store.get_workspace_setup('Business'):
            st.markdown('##### Returning user?')
            st.caption('Choose your existing workspace above to resume where you left off.')
    elif mode in ('setup_personal','setup_business'):
        is_business=mode=='setup_business'
        workspace='Business' if is_business else 'Personal'
        previous=store.get_workspace_setup(workspace) or {}
        st.markdown('<div class="ias-setup-shell"><div class="ias-onboarding-band"><h2>✿ IAS '+workspace+' Finance</h2><div>Your financial journey starts here.</div></div>',unsafe_allow_html=True)
        st.markdown('### '+('Tell us about your business' if is_business else "Let’s make IAS yours."))
        st.caption('A short local setup. You can change these preferences later. No bank information is required.')
        with st.form('ias_first_time_'+workspace):
            if is_business:
                business_name=st.text_input('Business name *',value=previous.get('business_name',''))
                preferred=st.text_input('What should IAS call you? *',value=previous.get('preferred_name',''))
                structure=st.selectbox('Business structure (optional)', ['Not specified','Sole proprietorship','LLC','Corporation','Partnership','Other'])
                industry=st.selectbox('Business industry (optional)', ['Not specified','Professional services','Retail / E-commerce','Healthcare services','Construction / Trades','Food and hospitality','Technology','Other'])
                fiscal_month=st.selectbox('Financial year begins',list(range(1,13)),format_func=lambda m:datetime(2026,m,1).strftime('%B'))
                goal=st.radio('What would you like to do first?', ['All of the above','Track business income and expenses','Build an operating budget','Review business performance and reports'])
                full_name=''
            else:
                preferred=st.text_input('What should IAS call you? *',value=previous.get('preferred_name',''))
                full_name=st.text_input('Full name (optional)',value=previous.get('full_name',''))
                business_name=''
                goal=st.radio('What would you like help with first?', ['All of the above','Create and manage my budget','Understand my income and spending','Track savings and financial goals','Organize bills and debt payments'])
            ca,cb=st.columns(2)
            with ca: currency=st.selectbox('Currency', ['USD','CAD','GBP','EUR','JMD'],index=['USD','CAD','GBP','EUR','JMD'].index(previous.get('currency','USD')) if previous.get('currency','USD') in ['USD','CAD','GBP','EUR','JMD'] else 0)
            with cb:
                zones=['America/Chicago','America/New_York','America/Los_Angeles','America/Jamaica','UTC']
                tz=st.selectbox('Time zone',zones,index=zones.index(previous.get('timezone','America/Chicago')) if previous.get('timezone','America/Chicago') in zones else 0)
            st.info('IAS does not require bank credentials or financial records during setup. AI analysis sharing remains opt-in.')
            confirmed=st.form_submit_button('Create my '+workspace.lower()+' workspace →',type='primary',use_container_width=True)
        if confirmed:
            if not preferred.strip() or (is_business and not business_name.strip()):
                st.error('Please enter '+('your business name and preferred name.' if is_business else 'your preferred name.'))
            else:
                details={'preferred_name':preferred.strip()[:90],'full_name':full_name.strip()[:120],'business_name':business_name.strip()[:140],'currency':currency,'timezone':tz,'first_goal':goal}
                if is_business:details.update({'business_structure':structure,'industry':industry,'fiscal_start_month':fiscal_month})
                store.save_workspace_setup(workspace,details)
                store.save_profile(full_name.strip()[:120],preferred.strip()[:90],workspace,tz,business_name.strip()[:140])
                st.session_state.display_name=preferred.strip()[:90]
                st.session_state.timezone=tz
                st.session_state.onboarding_mode=None
                st.session_state.chat=[]
                go('Dashboard')
        if st.button('← Back to workspace selection',key='onboarding_back'):
            st.session_state.onboarding_mode='welcome';st.rerun()
        st.markdown('</div>',unsafe_allow_html=True)
    st.stop()

with st.sidebar:
    logo(235,dark=True)
    st.markdown('<div class="ias-sidebar-subline">A calmer way to manage your finances</div>',unsafe_allow_html=True)
    st.divider()
    st.markdown('<div class="ias-sidebar-heading">EXPLORE IAS</div>',unsafe_allow_html=True)
    st.radio('Go to', ['Dashboard','Start Analysis','Budget Planner','Tax Center','Review & Corrections','Reports','Reminders','How It Works','My Profile','Categories & Settings'],key='page',label_visibility='collapsed')
    st.divider()
    st.markdown('**YOUR WORKSPACE**')
    st.selectbox('Financial workspace', ['Personal','Business'],key='profile',label_visibility='collapsed')
    if st.button('＋ Add / switch workspace',key='change_workspace'):st.session_state.onboarding_mode='welcome';st.rerun()
    st.selectbox('Your time zone',['America/Chicago','America/New_York','America/Los_Angeles','America/Denver','America/Phoenix','Pacific/Honolulu','Europe/London','America/Jamaica','Asia/Kolkata','Asia/Tokyo','Australia/Sydney','UTC'],key='timezone')
    due_count=0
    for _rid,_title,_due,_tz,_rec,_completed in store.reminders():
        if not _completed and datetime.strptime(_due,'%Y-%m-%d %H:%M').replace(tzinfo=ZoneInfo(_tz)) <= datetime.now(ZoneInfo(_tz)):
            due_count += 1
    if due_count:
        st.warning(f'🔔 {due_count} reminder(s) need your attention. Open Reminders.')
    st.caption('IAS V6 · Capstone release candidate')
    st.caption('Local pilot · Your data remains on this computer. Profile, budgets and optional analysis snapshots are stored locally, not in hosted cloud storage.')

if not store.get_workspace_setup(st.session_state.profile):
    st.session_state.onboarding_mode='setup_'+st.session_state.profile.lower()
    st.rerun()
page=st.session_state.page
profile=st.session_state.profile
# Conversation history never carries over between Personal and Business workspaces.
if st.session_state.get('_chat_workspace') != profile:
    st.session_state.chat=[]
    st.session_state.assistant_actions=[]
    st.session_state['last_agent_workflow']=None
    st.session_state.pop('agent_pdf',None)
    st.session_state.pop('agent_report_draft',None)
    st.session_state['_chat_workspace']=profile
if st.session_state.get('_visible_result_profile') != profile:
    snapshot=st.session_state.results_by_profile.get(profile)
    if snapshot is None:
        saved=store.get_analysis(profile)
        snapshot=(saved[0],saved[1]) if saved else None
    if snapshot is not None:
        st.session_state.upload_name,st.session_state.results=snapshot
    else:
        st.session_state.results=None
        st.session_state.upload_name=None
    st.session_state._visible_result_profile=profile
results=st.session_state.results

# Branded top navigation stays consistent across pages.
import base64
brand_logo_b64=base64.b64encode((ROOT/'assets'/'IAS_Approved_Floral_Wordmark.png').read_bytes()).decode('ascii')
display=st.session_state.display_name.strip()
welcome=html.escape(greeting()+((', '+display) if display else '')+'.')
if page!='Dashboard':
    st.markdown(f'''<div class="ias-topbar"><div class="ias-topbar-brand"><img src="data:image/png;base64,{brand_logo_b64}" alt="IAS - Immaculate Automation Solutions"></div><div class="ias-topbar-right"><strong>{welcome}</strong><div>{html.escape(profile)} workspace · {html.escape(st.session_state.timezone)}</div></div></div>''',unsafe_allow_html=True)

if page=='Home':
    go('Dashboard')

elif page=='Start Analysis':
    st.title('Start your financial analysis')
    st.write('Start with a template or upload a file you already have. IAS will check your data before processing.')
    st.info('Only three columns are required: **date**, **description**, and **amount**. Use positive numbers for money coming in and negative numbers for money going out.')
    with st.expander('Step 1 · Download an easy starter template',expanded=True):
        col1,col2=st.columns(2)
        path=ROOT/'templates'/('IAS_Personal_Starter.xlsx' if profile=='Personal' else 'IAS_Business_Starter.xlsx')
        with col1:st.download_button('⬇ Download Excel template (.xlsx)',data=path.read_bytes(),file_name=path.name,mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
        with col2:
            blank=ROOT/'templates'/f'IAS_{profile}_Blank_Transactions.csv'
            st.download_button('⬇ Download blank CSV template',data=blank.read_bytes(),file_name=blank.name,mime='text/csv',use_container_width=True)
        st.markdown('#### How to fill in your template')
        st.markdown('**1.** Download a branded template. **2.** Enter the date, description, and amount. **3.** Money in is positive and money out is negative. **4.** Category is optional. **5.** Upload and review the results.')
        st.caption('Excel templates use IAS branding, category dropdowns and currency-formatted amounts. No subcategory column is required. Templates use $ as the default display format; other currencies are not converted automatically.')
        st.markdown('**Custom CSV template**')
        selected=st.multiselect('Extra columns (optional)',OPTIONAL,default=['category','account','notes'],help='The first three columns are always included.')
        cols=REQUIRED+selected
        st.download_button('⬇ Download my customized blank CSV',data=csv_template(cols),file_name=f'IAS_{profile}_Custom_Template.csv',mime='text/csv',use_container_width=True)
        st.markdown('**Categories**')
        st.caption('Choose a category when you know it, or leave it blank. IAS can suggest categories and flag uncertain matches. Advanced category choices remain available in Settings.')
        if st.button('Add or edit my categories'):go('Categories & Settings')
    with st.expander('Step 2 · Upload or try example data',expanded=True):
        st.checkbox('Save this analysis locally on this computer (available after restarting IAS)',key='persist_analysis',help='IAS saves the processed transactions in a local SQLite database. It does not store the original Excel file. This is a local pilot, not encrypted multi-user cloud storage.')
        uploaded=st.file_uploader('Choose a CSV or Excel file',type=['csv','xlsx'],help='Your file is processed locally by the running pilot.')
        demo=st.checkbox('Use fictional demo data instead',value=False)
        df=None; name=None
        if demo:
            sample=ROOT/'sample_data'/('demo_personal.csv' if profile=='Personal' else 'demo_business.csv')
            df=pd.read_csv(sample,dtype=str,keep_default_na=False);name='fictional_demo.csv'
        elif uploaded:
            try:df=read_upload(uploaded); name=uploaded.name
            except Exception as e:st.error(str(e))
        st.markdown('**No spreadsheet? Enter transactions here instead.**')
        manual=st.checkbox('Enter a few transactions directly on this page',value=False)
        if manual:
            if df is None:
                df=pd.DataFrame([{'date':'','description':'','amount':'','category':''} for _ in range(5)])
                name='manually_entered_transactions.csv'
        if df is not None:
            st.markdown('**Preview and edit transactions before analysis**')
            if 'category' not in df.columns:df['category']=''
            editor=st.data_editor(df,hide_index=True,use_container_width=True,num_rows='dynamic',
                column_config={'category':st.column_config.SelectboxColumn('category',options=['']+SIMPLE_CATEGORIES[profile]+[x for x in store.categories(profile) if x not in SIMPLE_CATEGORIES[profile]],help='Choose a category or leave blank for IAS to suggest one.')},
                key=f'ias_editor_{profile}_{name}')
            st.caption(f'{len(editor)} rows. Adjust category dropdowns or add rows. Date: YYYY-MM-DD. IAS treats uploaded categories as suggestions requiring verification.')
            if st.button('Analyze my transactions',type='primary',use_container_width=True):
                active=editor.loc[editor.astype(str).apply(lambda c:c.str.strip()).ne('').any(axis=1)]
                if len(active):run_data(active,name)
                else:st.warning('Enter at least one transaction first.')

elif page=='Budget Planner':
    st.title(profile+' Budget Planner')
    st.write('Create an editable monthly budget based on your goals. Figures are calculated locally and saved only when you approve.')
    existing=store.get_budget(profile) or {}
    labels=BUDGET_CATEGORIES[profile]
    past_suggestions=suggested_targets(results,profile) if results else {}
    if past_suggestions:
        st.info('IAS calculated optional starting estimates from your analyzed transactions. These are suggestions only, not a saved budget.')
    st.markdown('### Plan your monthly budget')
    with st.form('ias_budget_editor_'+profile):
        income=st.number_input('Expected monthly '+('revenue' if profile=='Business' else 'take-home income'),min_value=0.0,max_value=100000000.0,value=float(existing.get('income',0.0)),step=100.0,format='%.2f')
        st.caption('Enter the amount you expect to receive during the month. Use nonnegative amounts for expense targets.')
        targets={}
        columns=st.columns(2)
        for i,cat in enumerate(labels):
            default=float(existing.get('targets',{}).get(cat,0.0))
            with columns[i%2]:
                targets[cat]=st.number_input(cat,min_value=0.0,max_value=100000000.0,value=default,step=25.0,format='%.2f',key='budget_'+profile+'_'+str(i))
        note=st.text_area('Notes or goals (optional)',value=str(existing.get('notes','')),max_chars=500,placeholder='Example: Set aside money for an emergency fund.')
        save=st.form_submit_button('Approve and save my budget',type='primary',use_container_width=True)
    planned=sum(targets.values())
    a,b,c=st.columns(3)
    a.metric('Planned income',money(income));b.metric('Planned allocations',money(planned));c.metric('Unallocated / shortfall',money(income-planned))
    if save:
        store.save_budget(profile,{'income':income,'targets':targets,'notes':note,'currency':(store.get_workspace_setup(profile) or {}).get('currency','USD')})
        st.success('Your approved budget is saved locally for the '+profile+' workspace.')
    if past_suggestions:
        with st.expander('View suggested targets from your analyzed data'):
            st.dataframe(pd.DataFrame([{'Category':k,'Estimated monthly outflow':v} for k,v in past_suggestions.items()]),hide_index=True,use_container_width=True,column_config={'Estimated monthly outflow':st.column_config.NumberColumn(format='$%.2f')})
            st.caption('Based on the months in your current upload. Transfers, loan treatment, and unusual expenses may need review. Suggestions are not applied automatically.')
    current=store.get_budget(profile)
    if current:
        st.download_button('⬇ Download my saved budget (.xlsx)',data=export_budget_xlsx(current,profile),file_name=f'IAS_{profile}_Approved_Budget.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
    if profile=='Personal':
        with st.expander('Download the approved two-year personal budget workbook'):
            path=ROOT/'templates'/'IAS_Personal_Budget_Planner.xlsx'
            st.download_button('⬇ Download Personal Budget Planner',data=path.read_bytes(),file_name=path.name,mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    st.caption('Ask IAS can explain budget concepts using the cloud. Sharing financial figures with OpenAI remains optional and off by default.')

elif page=='Dashboard':
    # Dashboard always renders its approved layout, even for a new profile with no uploaded file.
    # Empty states are explicitly labeled. We never show invented financial figures.
    accent_b64=base64.b64encode((ROOT/'assets'/'IAS_Dashboard_Floral_Accent.png').read_bytes()).decode('ascii')
    s=results['summary'] if results else None
    budget=store.get_budget(profile)
    expenses=category_spending_summary(results) if results else {}
    trend=monthly_spending_trend(results) if results else []
    review_count=len(results['review']) if results else None
    greeting_text=html.escape(greeting()+((', '+display) if display else '')+'.')
    st.markdown(f'<div class="ias-dash-top"><div><div class="ias-dash-greeting">{greeting_text}</div><div class="ias-dash-sub">Welcome to your financial workspace.</div></div><span class="ias-dash-badge">{html.escape(profile)} Finance</span></div>',unsafe_allow_html=True)
    st.markdown(f'<div class="ias-dash-banner"><div class="ias-dash-flower" style="background-image:url(data:image/png;base64,{accent_b64})"></div><div class="ias-dash-hero-title">Feel more confident about your finances.</div><p class="ias-dash-hero-description">Understand your money, plan ahead, and make better, more informed decisions with the support of IAS.</p></div>',unsafe_allow_html=True)
    if results:
        st.caption('Analyzing: '+str(st.session_state.upload_name)+' · '+str(s['valid'])+' accepted · '+str(s['invalid'])+' invalid · Cash movement, not audited income or profit.')
    else:
        st.caption('Your dashboard is ready. Upload transactions to populate the figures and charts. All empty values are clearly marked.')
    kpis=[
        ('Money in' if profile=='Personal' else 'Cash received',money(s['inflows']) if s else '—','Received funds from accepted transactions'),
        ('Money out' if profile=='Personal' else 'Cash paid',money(s['outflows']) if s else '—','Payments from accepted transactions'),
        ('Net cash movement',money(s['net']) if s else '—','Cash received minus cash paid'),
        ('Transactions for review',str(review_count) if review_count is not None else '—','Check uncertain transactions')
    ]
    for i,(col,card) in enumerate(zip(st.columns(4,gap='small'),kpis)):
        with col:
            label,value,foot=card
            st.markdown(f'<div class="ias-metric-card m{i+1}"><div class="ias-metric-label">{html.escape(label)}</div><div class="ias-metric-value">{html.escape(value)}</div><div class="ias-metric-foot">{html.escape(foot)}</div></div>',unsafe_allow_html=True)
    if not results:
        demo_left,demo_right=st.columns(2,gap='small')
        with demo_left:
            if st.button('Explore full dashboard with fictional demo →',key='dash_v151_demo',use_container_width=True,type='primary'):
                demo_path=ROOT/'sample_data'/('IAS_Personal_Demo_115.xlsx' if profile=='Personal' else 'IAS_Business_Demo_39.xlsx')
                class DemoUpload:
                    name=demo_path.name
                    def getvalue(self):return demo_path.read_bytes()
                run_data(read_upload(DemoUpload()),demo_path.name)
        with demo_right:
            if st.button('Upload my spreadsheet →',key='dash_v151_upload',use_container_width=True):go('Start Analysis')
    elif int(s['invalid']) or int(s['duplicates']):
        st.warning(f'IAS excluded {s["invalid"]} invalid record(s) and {s["duplicates"]} potential duplicate(s). Review Reports for details.')

    st.markdown('<div class="ias-dash-section"><h3>Your money at a glance</h3><span>Clear charts • Reliable figures</span></div>',unsafe_allow_html=True)
    chart_left,chart_right,ai_col=st.columns([1.1,1.1,.72],gap='small')
    with chart_left:
        st.markdown('<div class="ias-dash-panel-title">📈 Cash movement trend</div>',unsafe_allow_html=True)
        if trend:
            fig=px.line(pd.DataFrame(trend),x='Month',y=['Money in','Money out'],markers=True,color_discrete_sequence=['#275D9A','#9CC8EF'])
            fig.update_layout(template='plotly_white',height=248,margin=dict(l=4,r=4,t=8,b=0),legend=dict(orientation='h',y=1.18,x=0),legend_title_text='',xaxis_title='',yaxis_title='',font=dict(size=11),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig,use_container_width=True,key='ias_dash_line')
        else:
            st.markdown('<div class="ias-empty-viz">📈<br>Upload dated transactions to view money in and out over time.</div>',unsafe_allow_html=True)
    with chart_right:
        st.markdown('<div class="ias-dash-panel-title">▤ Top spending categories</div>',unsafe_allow_html=True)
        if expenses:
            ranked=sorted([(str(k),float(v)) for k,v in expenses.items() if float(v)>0], key=lambda pair:pair[1],reverse=True)
            top=ranked[:7]
            other=sum(value for _,value in ranked[7:])
            if other>0:top.append(('Other categories',other))
            chart_df=pd.DataFrame(top,columns=['Category','Amount'])
            chart_df=chart_df.sort_values('Amount',ascending=True)
            fig=px.bar(chart_df,y='Category',x='Amount',orientation='h',text='Amount',color_discrete_sequence=['#2866A5'])
            fig.update_traces(texttemplate='$%{x:,.0f}',textposition='outside',cliponaxis=False,hovertemplate='%{y}: $%{x:,.2f}<extra></extra>')
            fig.update_layout(template='plotly_white',height=max(250,38*len(top)+38),margin=dict(l=4,r=58,t=10,b=10),
                              xaxis_title='',yaxis_title='',font=dict(size=11,color='#17365D'),
                              xaxis=dict(showgrid=True,gridcolor='#E7EEF7',tickprefix='$'),
                              yaxis=dict(tickfont=dict(size=11)),paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig,use_container_width=True,key='ias_dash_category_bars')
            with st.expander('View all spending categories',expanded=False):
                st.dataframe(pd.DataFrame(ranked,columns=['Category','Spending']),hide_index=True,use_container_width=True)
        else:
            st.markdown('<div class="ias-empty-viz">▤<br>Your top spending categories will appear here after analysis.</div>',unsafe_allow_html=True)
    with ai_col:
        with st.expander('☁️ Ask IAS · optional',expanded=False):
            st.markdown('<div class="ias-chat-welcome"><div class="cloud">☁️</div><strong>How can I help you today?</strong><span>Open the Ask IAS cloud at the lower right to chat.</span></div>',unsafe_allow_html=True)
            st.caption('Conversations are optional. Financial data sharing is off by default.')
        if st.button('Open Budget Planner →',key='ias_v151_quick_budget',use_container_width=True):go('Budget Planner')
    st.markdown('<div class="ias-dash-section"><h3>✨ Smart financial insights</h3><span>Click an insight to prepare a question for IAS</span></div>',unsafe_allow_html=True)
    insights=insights_for(results,profile)[:3] if results else []
    if insights:
        cols=st.columns(min(3,len(insights)),gap='small')
        for i,ins in enumerate(insights):
            with cols[i]:
                st.markdown(f'<div class="ias-insight-card"><b>Insight {i+1}</b><span>{html.escape(ins["message"])}</span></div>',unsafe_allow_html=True)
                if st.button('Ask IAS about this ↗',key=f'ias_v151_insight_{i}',use_container_width=True):
                    st.session_state['ias_chat_question']=ins['question']
                    st.info('Open the Ask IAS cloud to review your question. Financial data sharing remains off unless you opt in.')
    else:
        for col,(title,detail) in zip(st.columns(3,gap='small'),[
            ('Spending patterns','Understand where your money goes over time.'),
            ('Potential surprises','See unusual activity that deserves attention.'),
            ('Better budgeting','Explore ways to plan your monthly spending.')]):
            with col:st.markdown(f'<div class="ias-insight-card"><b>{title}</b><span>{detail}<br>Available after your first analysis.</span></div>',unsafe_allow_html=True)
    st.markdown('<div class="ias-dash-section"><h3>🗓️ Budget Planner</h3><span>Monthly allocations and progress</span></div>',unsafe_allow_html=True)
    budget_categories=list(budget['targets'].items())[:6] if budget else [('Housing',0),('Groceries',0),('Utilities',0),('Transportation',0),('Savings',0),('Other',0)]
    budget_cols=st.columns(6,gap='small')
    for col,(category,target) in zip(budget_cols,budget_categories):
        with col:
            actual=float(expenses.get(category,0)) if results and budget else 0
            target=float(target)
            pct=min(100,max(0,round(actual/target*100))) if target>0 else 0
            text_amount=(money(actual)+' / '+money(target)) if budget else 'Set a target'
            st.markdown(f'<div class="ias-budget-progress"><div class="ias-budget-name">{html.escape(str(category))}</div><div class="ias-budget-amount">{html.escape(text_amount)}</div><div class="ias-budget-bar"><div style="width:{pct}%"></div></div></div>',unsafe_allow_html=True)
    footer_left,footer_right=st.columns([3,1],vertical_alignment='center')
    with footer_left:
        if budget:
            st.caption('Approved budget saved locally. Progress uses analyzed spending and is most accurate for a single month.')
        else:st.caption('Build your first budget to turn these placeholders into monthly targets and progress indicators.')
    with footer_right:
        if st.button('Open Budget Planner →',key='ias_v151_budget_main',use_container_width=True):go('Budget Planner')
    if results:
        with st.expander('Transaction details, review flags and agent workflow',expanded=False):
            tx=results['transactions']
            if tx:st.dataframe(pd.DataFrame(tx)[['Date','Description','Amount','Category','Review required','Review reason']],hide_index=True,use_container_width=True)
            for step in results.get('agent_plan',[]):st.write(step['step']+' · '+step['status'].replace('_',' '))
            if results['review']:
                if st.button('Review flagged transactions →',key='ias_v151_go_review'):go('Review & Corrections')

elif page=='Review & Corrections':
    st.title('Review & corrections')
    st.write('Only uncertain transactions appear here. IAS asks you to verify ambiguous categories, transfers, and possible financial misclassifications. If nothing is flagged, no action is needed.')
    if not results:st.info('Analyze a CSV or Excel file to see your review queue.')
    else:
        if not results['review']:st.success('No accepted transactions currently need category review.')
        for i,item in enumerate(results['review']):
            with st.container(border=True):
                st.markdown(f"**{item['Description']}** · {item['Date']} · {money(item['Amount'])}")
                st.caption('IAS suggested: '+item['Category']+' · '+item['Review reason'])
                category_options=list(dict.fromkeys(SIMPLE_CATEGORIES[results['profile']]+[item['Category']]+store.categories(results['profile'])))
                category=st.selectbox('Correct category',category_options,index=category_options.index(item['Category']),key=f'review_{i}')
                confirm=st.checkbox('Remember this correction for matching descriptions in future files',key=f'approve_{i}')
                if st.button('Apply my category correction',key=f'save_{i}'):
                    if confirm:store.save_correction(results['profile'],item['Description'],category)
                    # Apply directly to the current analysis, without changing monetary amounts.
                    for transaction in results['transactions']:
                        if transaction['Description']==item['Description'] and transaction['Date']==item['Date'] and float(transaction['Amount'])==float(item['Amount']):
                            transaction['Category']=category
                            if category!='Uncategorized' and not any(term in str(transaction.get('Review reason','')).lower() for term in ('transfer','loan','unusual')):
                                transaction['Review required']=False
                    for review_item in results['review']:
                        if review_item['Description']==item['Description'] and review_item['Date']==item['Date'] and float(review_item['Amount'])==float(item['Amount']):
                            review_item['Category']=category
                    results['review']=[r for r in results['review'] if not (r['Description']==item['Description'] and r['Date']==item['Date'] and float(r['Amount'])==float(item['Amount']) and category!='Uncategorized' and not any(term in str(r.get('Review reason','')).lower() for term in ('transfer','loan','unusual')))]
                    st.session_state.results_by_profile[profile]=(st.session_state.upload_name,results)
                    if st.session_state.persist_analysis:store.save_analysis(profile,st.session_state.upload_name or 'analysis',results)
                    st.success('Category applied to the current analysis.'+(' Future matching descriptions will use your saved correction.' if confirm else ' This choice was not saved as a future rule.'))
                    st.rerun()
        st.divider()
        st.markdown('#### Previously approved corrections')
        corrections=store.corrections(profile)
        if corrections:
            for i,(description,category,updated) in enumerate(corrections):
                x,y=st.columns([4,1]);x.write(f'**{description}** → {category}');
                if y.button('Undo',key=f'undo_{i}'):
                    store.undo_correction(profile,description);st.rerun()
        else:st.caption('No remembered corrections for this workspace yet.')
        if st.session_state.upload_df is not None:
            if st.button('Apply latest corrections to my analysis'):
                run_data(st.session_state.upload_df,st.session_state.upload_name)
        st.caption('Approving a category does not remove loan, transfer, or unusual amount safeguards.')


elif page=='Tax Center':
    st.title('Texas Tax Center')
    st.markdown(f'**{profile} Finance · Recordkeeping pilot**')
    st.info('IAS helps you organize and export tax-related records. It does NOT calculate tax owed, confirm deductions, prepare returns, or submit filings. No financial data is sent to the OpenAI API by this feature.')
    st.markdown('### Texas guidance and official references')
    if profile=='Personal':
        st.write('Texas does not impose a personal state income tax. Federal taxes may still apply. You can mark transactions for document collection or professional review; a label is not a deduction determination.')
        st.markdown(f'[IRS tax calendar]({OFFICIAL_LINKS["IRS federal tax calendars"]}) · [IRS estimated-tax guidance]({OFFICIAL_LINKS["IRS estimated tax"]})')
    else:
        st.write('Texas state sales tax is 6.25%. Applicable local taxes may add up to 2%, making the maximum combined rate 8.25%. IAS cannot determine your correct rate, taxable transactions, exemptions, or filing frequency.')
        st.caption('Texas franchise tax: the 2026/2027 no-tax-due threshold is $2,650,000 of annualized total revenue for covered entities. This does not establish your entity’s eligibility or eliminate all information-reporting obligations.')
        st.markdown(f'[Texas sales tax]({OFFICIAL_LINKS["Texas sales tax"]}) · [Franchise tax]({OFFICIAL_LINKS["Texas franchise tax"]}) · [Official state tax dates]({OFFICIAL_LINKS["Texas tax filing dates"]})')
        st.caption('For monthly sales-tax filers, reports are generally due the 20th of the following month, with adjustments for weekends/holidays. Other filing schedules vary. Texas franchise reporting is generally due May 15 (adjusted as applicable). Verify your own requirements.')

    st.markdown('### Review and tag your uploaded transactions')
    current_tax_tags=store.tax_tags(profile)
    tagged_rows=tax_rows(profile,results,current_tax_tags)
    if not results or not tagged_rows:
        st.warning('No current analysis for this workspace. Open Start Analysis, upload the Personal or Business demo workbook, then return to Tax Center.')
    else:
        st.write('All entries begin **Not reviewed**. You select the label; IAS does not automatically flag expenses as tax-deductible.')
        st.caption('The tax notes and tags are stored locally in a separate area and do not change your financial dashboard or the original uploaded transactions.')
        shown=tagged_rows[:250]
        if len(tagged_rows)>len(shown):st.warning('Showing the first 250 rows for tagging. Export includes all rows; larger files will need additional pagination.')
        edit=pd.DataFrame([{'Record ID':x['record_id'],'Date':x['date'],'Description':x['description'],'Amount':x['amount'],'Category':x['category'],'Tax tag':x['tax_tag'],'Note':x['note']} for x in shown])
        edited=st.data_editor(edit,hide_index=True,use_container_width=True,num_rows='fixed',key=f'tax_editor_{profile}_{st.session_state.upload_name}',column_config={
            'Record ID':None,
            'Tax tag':st.column_config.SelectboxColumn('Tax tag',options=list(TAGS),required=True),
            'Amount':st.column_config.NumberColumn('Amount',format='$%.2f'),
            'Note':st.column_config.TextColumn('Note',max_chars=300),
        },disabled=['Date','Description','Amount','Category'])
        if st.button('Save my tax-record labels',type='primary',key=f'tax_save_{profile}'):
            changes={str(row['Record ID']):{'tag':str(row['Tax tag']),'note':str(row['Note']) if pd.notna(row['Note']) else ''} for _,row in edited.iterrows()}
            try:
                store.save_tax_tags(profile,changes)
                st.success('Your labels were saved locally. They are not tax determinations.')
                st.rerun()
            except ValueError as error:st.error(str(error))
        st.download_button('Download tagged transaction CSV',data=export_tax_csv(tagged_rows),file_name=f'IAS_{profile}_Tax_Record_Tags.csv',mime='text/csv',key=f'tax_tx_csv_{profile}')

    entries=store.tax_sales_entries(profile) if profile=='Business' else []
    if profile=='Business':
        st.divider()
        st.markdown('### Business sales-tax record log')
        st.caption('Enter amounts from your own sales and tax records. Collected tax is entered manually; this is not a sales-tax calculator or filing form.')
        with st.form('texas_sales_tax_record',clear_on_submit=True):
            a,b=st.columns(2)
            period=a.text_input('Reporting month (YYYY-MM)',value=date.today().strftime('%Y-%m'))
            gross=b.number_input('Gross sales ($)',min_value=0.0,value=0.0,step=100.0)
            c,d=st.columns(2)
            taxable=c.number_input('Taxable sales per your records ($)',min_value=0.0,value=0.0,step=100.0)
            collected=d.number_input('Sales tax collected ($)',min_value=0.0,value=0.0,step=1.0)
            remitted=st.number_input('Sales tax remitted ($)',min_value=0.0,value=0.0,step=1.0)
            notes=st.text_input('Notes (optional)',max_chars=300)
            if st.form_submit_button('Save sales-tax record'):
                try:
                    store.add_tax_sales_entry(profile,period,gross,taxable,collected,remitted,notes)
                    st.success('Sales-tax record saved locally. Verify amounts and filing requirements separately.')
                    st.rerun()
                except ValueError as error:st.error(str(error))
        if entries:
            st.dataframe(pd.DataFrame(entries).drop(columns=['id']),hide_index=True,use_container_width=True)
            st.caption('Collected less remitted is a bookkeeping difference, NOT a statement of tax due.')
            outstanding=sum(e['tax_collected']-e['tax_remitted'] for e in entries)
            st.metric('Collected less remitted (recordkeeping only)',f'${outstanding:,.2f}')
            st.download_button('Download sales-tax record CSV',data=export_sales_csv(entries),file_name='IAS_Business_Texas_Sales_Tax_Records.csv',mime='text/csv')
            with st.expander('Remove an incorrect sales-tax entry'):
                entry=st.selectbox('Choose entry',options=[int(x['id']) for x in entries],format_func=lambda value:next(f"{x['period']} · ${x['tax_collected']:,.2f} collected · record {x['id']}" for x in entries if x['id']==value))
                if st.button('Delete selected record'):
                    store.delete_tax_sales_entry(profile,entry);st.rerun()
    if tagged_rows or entries:
        st.divider()
        st.download_button('Download IAS-branded Tax Records PDF',data=tax_pdf(profile,tagged_rows,entries),file_name=f'IAS_{profile}_Texas_Tax_Records.pdf',mime='application/pdf',key=f'tax_pdf_{profile}')
    st.caption('Pilot limitation: classifications are manually selected; a saved tag is associated with the position and content of an analyzed row. Reordered or replaced uploaded files may require retagging. This feature does not file taxes.')

elif page=='Reports':
    st.title('Your financial reports')
    if not results:st.info('Your reports will appear here after you run an analysis.')
    else:
        files=export_files(results)
        st.write('Download your IAS-branded PDF overview, formatted Excel report, or detailed CSV files. Reports are generated locally, without AI API calls.')
        if results['summary']['valid']==0:
            st.warning('No transactions were accepted. Correct data-quality issues before relying on these reports.')
        a,b=st.columns(2)
        with a:st.download_button('⬇ Download branded PDF report',data=branded_pdf(results,st.session_state.upload_name or 'IAS analysis'),file_name=f'IAS_{results["profile"]}_Financial_Overview.pdf',mime='application/pdf',type='primary',use_container_width=True)
        with b:st.download_button('⬇ Download formatted Excel report',data=export_analysis_xlsx(results,st.session_state.upload_name or 'IAS analysis'),file_name=f'IAS_{results["profile"]}_Financial_Report.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',use_container_width=True)
        for name,data in files.items():
            with st.container(border=True):
                a,b=st.columns([3,1],vertical_alignment='center');a.subheader(name)
                b.download_button('Download CSV',data=data,file_name=f'IAS_{results["profile"]}_{name.lower().replace(" ","_")}.csv',mime='text/csv',key=name,use_container_width=True)
        st.info('These reports describe transaction cash movements and suggested categories. They are not audited statements or tax advice.')

elif page=='Reminders':
    st.title('Reminders & helpful nudges')
    st.write('Stay organized by saving reminders for bills, renewals, reviews, or other financial tasks.')
    st.info('Local pilot: reminders are shown when you open the running IAS app. They do not send email, push notifications, or alerts while the app is closed.')
    with st.form('new_reminder',clear_on_submit=True):
        title=st.text_input('What would you like to remember?',placeholder='Review insurance renewal')
        x,y=st.columns(2)
        day=x.date_input('Date',value=date.today()+timedelta(days=3))
        when=y.time_input('Time',value=time(9,0))
        recur=st.selectbox('Repeat',['Once','Weekly','Monthly'])
        if st.form_submit_button('Save reminder',type='primary'):
            if not title.strip():st.error('Please enter a reminder title.')
            else:
                store.add_reminder(title.strip(),datetime.combine(day,when).strftime('%Y-%m-%d %H:%M'),st.session_state.timezone,recur)
                st.success('Reminder saved locally.');st.rerun()
    reminders=store.reminders()
    if reminders:
        st.markdown('#### Your reminders')
        for rid,title,due,tz,recur,completed in reminders:
            with st.container(border=True):
                due_dt=datetime.strptime(due,'%Y-%m-%d %H:%M').replace(tzinfo=ZoneInfo(tz))
                now=datetime.now(ZoneInfo(tz))
                status='✅ Completed' if completed else ('🔔 Due now / overdue' if due_dt<=now else '🗓 Upcoming')
                a,b,c=st.columns([4,1,1],vertical_alignment='center')
                a.write(f'**{title}** · {due} ({tz}) · {recur} · {status}')
                if b.button('Done',key=f'done_{rid}',disabled=bool(completed)):
                    store.complete_reminder(rid);st.rerun()
                if c.button('Delete',key=f'delete_{rid}'):
                    store.delete_reminder(rid);st.rerun()
    else:st.caption('No reminders yet. Create one above to get started.')

elif page=='How It Works':
    st.title('How IAS works')
    st.write('IAS guides you through a few steps. You can try demo data first and decide what to change.')
    for n,(title,desc) in enumerate([
        ('Choose a workspace','Select Personal or Business. Your saved category preferences stay separate.'),
        ('Start with a template','Download Excel or CSV, or use your existing spreadsheet. Fill in the three required columns.'),
        ('Preview your file','See what IAS read before you approve the analysis.'),
        ('Review the analysis','Understand cash inflows, cash outflows, suggested categories, and flagged transactions.'),
        ('Teach IAS carefully','Confirm category corrections. IAS remembers them locally for matching descriptions.'),
        ('Download your reports','Export your summary, categorized transactions, review items, and data-quality findings.')],1):
        with st.container(border=True):st.markdown(f'**{n}. {title}**');st.write(desc)
    st.divider()
    st.markdown('### Interactive walkthrough')
    tour=[('1 · Select a workspace','Choose Personal or Business in the sidebar.'),('2 · Prepare transactions','Download a template or enter transactions on the website.'),('3 · Preview and analyze','Review your file before asking IAS to process it.'),('4 · Understand your results','Find cash movement totals and spending categories on Dashboard.'),('5 · Approve corrections','Review uncertain transactions and decide what IAS should remember.'),('6 · Download reports','Save summary and transaction exports in Reports.')]
    step=st.session_state.tour_step
    st.progress((step+1)/len(tour),text=f'Step {step+1} of {len(tour)}')
    with st.container(border=True):
        st.subheader(tour[step][0]);st.write(tour[step][1])
        back,next_=st.columns(2)
        if back.button('Previous step',disabled=step==0,use_container_width=True):
            st.session_state.tour_step=max(0,step-1);st.rerun()
        if next_.button('Next step' if step<len(tour)-1 else 'Finish tour',use_container_width=True):
            if step<len(tour)-1:st.session_state.tour_step=step+1;st.rerun()
            else:go('Start Analysis')
    if st.button('Skip tour and start analysis',type='primary'):go('Start Analysis')
    st.caption('IAS can use OpenAI for conversational guidance when a local API key is configured. Tool actions require your confirmation. Without a key, guided assistance is available.')

elif page=='My Profile':
    st.title('My profile')
    st.write('Set up IAS to greet you the way you prefer. These settings stay on this computer in the local pilot.')
    old=store.get_profile() or {}
    zones=['America/Chicago','America/New_York','America/Los_Angeles','America/Denver','America/Phoenix','Pacific/Honolulu','Europe/London','America/Jamaica','Asia/Kolkata','Asia/Tokyo','Australia/Sydney','UTC']
    with st.form('profile_form'):
        full_name=st.text_input('Full name (optional)',value=old.get('full_name',''))
        preferred=st.text_input('What should IAS call you?',value=old.get('preferred_name',''),placeholder='Your preferred name')
        workspace=st.selectbox('Default financial workspace',['Personal','Business'],index=['Personal','Business'].index(st.session_state.profile))
        tz=st.selectbox('My time zone',zones,index=zones.index(st.session_state.timezone) if st.session_state.timezone in zones else 0)
        company=st.text_input('Business name (optional)',value=old.get('business_name',''))
        if st.form_submit_button('Save my profile',type='primary'):
            updated=store.get_workspace_setup(workspace) or {}
            updated.update({'preferred_name':preferred.strip()[:90],'full_name':full_name.strip()[:120],'timezone':tz,'business_name':company.strip()[:140]})
            if workspace=='Business' and not updated.get('business_name'):
                st.error('A business name is required for the Business workspace.')
                st.stop()
            if not updated['preferred_name']:
                st.error('Please enter a preferred name.')
                st.stop()
            store.save_workspace_setup(workspace,updated)
            store.save_profile(full_name.strip()[:120],preferred.strip()[:90],workspace,tz,company.strip()[:140])
            st.session_state.display_name=preferred.strip()[:90]
            # Sidebar widgets keyed 'profile' and 'timezone' already exist in this run.
            # Defer their updates until the next run, before the widgets are created.
            queue_profile_preferences(st.session_state,workspace,tz)
            go('Home')
    st.caption('A single local profile is not a secure multi-user account. Do not use sensitive client data in this version.')

elif page=='Categories & Settings':
    st.title('Categories & settings')
    st.write('Choose from preset categories or add your own. Your custom categories are stored in this local pilot.')
    st.markdown(f'#### {profile} categories')
    with st.expander('Show all available categories',expanded=False):st.write(', '.join(SIMPLE_CATEGORIES[profile]))
    st.caption('Older detailed categories are still supported when imported from past files.')
    with st.form('new_category'):
        new_category=st.text_input('Add a category',placeholder='e.g., Gardening')
        if st.form_submit_button('Add category'):
            if new_category.strip():
                try:
                    store.add_category(profile,new_category)
                    if new_category.strip() not in CATEGORIES[profile]:CATEGORIES[profile].append(new_category.strip())
                    st.success('Your category has been saved.');st.rerun()
                except ValueError as error:st.error(str(error))
            else:st.warning('Enter a category name first.')
    customs=store.categories(profile)
    if customs:
        st.markdown('#### Your custom categories')
        for idx,name in enumerate(customs):
            col1,col2=st.columns([5,1]);col1.write(name)
            if col2.button('Remove',key=f'cat_remove_{idx}'):
                store.delete_category(profile,name)
                if name in CATEGORIES[profile]:CATEGORIES[profile].remove(name)
                st.rerun()
    st.info('New CSV templates can include custom category names as text. The included Excel starters have editable category lists; refresh them manually if you add a custom category here.')

# True API-powered assistant (when configured); offline guided help otherwise.
api_key=os.environ.get('OPENAI_API_KEY','').strip()
try:
    if not api_key:api_key=str(st.secrets.get('OPENAI_API_KEY','')).strip()
except Exception:pass
if api_key=='YOUR_KEY_HERE':api_key=''
api_model=os.environ.get('IAS_OPENAI_MODEL','gpt-4.1-mini')
try:api_model=str(st.secrets.get('IAS_OPENAI_MODEL',api_model))
except Exception:pass

with st.popover('☁️ Ask IAS',use_container_width=False):
    st.markdown('<div class="ias-chat-heading">☁️ &nbsp;Ask IAS</div>',unsafe_allow_html=True)
    st.caption('Your financial assistant')
    if due_count:st.warning(f'🔔 {due_count} reminder(s) are due. Open Reminders to review.')
    if api_key:
        with st.expander('Privacy settings',expanded=False):
            st.caption('Your current IAS analysis stays out of OpenAI conversations unless you choose to share it.')
            st.checkbox('Allow IAS to use my current analysis in this conversation',key='assistant_consent')
    else:
        with st.expander('Assistant connection',expanded=False):
            st.info('Guided help mode. Add your OpenAI API key to the local secrets file for open-ended conversation.')
    if results is not None:
        st.caption(f'✅ {profile} analysis is available. Ask for your financial summary without sharing records with OpenAI.')
    else:
        st.caption(f'No completed analysis loaded in the current {profile} workspace.')
    if not st.session_state.chat:
        st.markdown('<div class="ias-chat-welcome"><div class="cloud">☁️</div><strong>How can I help you today?</strong><span>Type your question below to begin.</span></div>',unsafe_allow_html=True)
    else:
        for role,message in st.session_state.chat[-12:]:
            with st.chat_message('user' if role=='user' else 'assistant'):
                st.write(message)
        if st.button('Clear conversation',key='ias_clear_conversation',use_container_width=True):
            st.session_state.chat=[]
            st.session_state.assistant_actions=[]
            st.rerun()
    # A single input replaces suggested questions, dropdowns and duplicate entry controls.
    with st.form('ias_chat_form',clear_on_submit=True):
        question=st.text_input('Your message',placeholder='Type your question here...',label_visibility='collapsed',key='ias_chat_question')
        sent=st.form_submit_button('Send message ↗',type='primary',use_container_width=True)
    if sent:
        question=question.strip()
        if question:
            history=list(st.session_state.chat)
            try:
                blocked=screen_assistant_request(question)
                if blocked:
                    reply,actions=blocked,[]
                else:
                    # The deterministic financial overview works without API credits or consent.
                    # It uses only the active workspace analysis and never sends transaction data.
                    prefs=store.get_workspace_setup(profile) or {}
                    currency_sign={'USD':'$','CAD':'C$','GBP':'£','EUR':'€','JMD':'J$'}.get(prefs.get('currency','USD'),'$')
                    # Route a custom report request to real data selection, anomaly review and drafting.
                    # No PDF bytes are created until the user explicitly approves below.
                    st.session_state.pop('agent_pdf',None)
                    st.session_state.pop('agent_report_draft',None)
                    st.session_state['last_agent_workflow']=None
                    if recognizes_combined_report(question):
                        reply,actions,audit,draft=run_combined_report(
                            results,profile,question,st.session_state.upload_name or 'Current analysis',currency_sign)
                        st.session_state['last_agent_workflow']=audit
                        if draft is not None:
                            st.session_state['agent_report_draft']=draft
                    elif recognizes_period_comparison(question):
                        audit=compare_periods(results,profile,question)
                        reply=format_comparison(audit,currency_sign)
                        actions=[]
                        st.session_state['last_agent_workflow']=audit
                    elif recognizes_custom_report(question):
                        audit=build_custom_report(results,profile,question,st.session_state.upload_name or 'Current analysis')
                        reply=format_custom_report_summary(audit)
                        actions=audit['proposed_actions']
                        st.session_state['last_agent_workflow']=audit
                        st.session_state['agent_report_draft']=audit['draft']
                    else:
                        # Existing supported goals continue to execute their original tools.
                        planned=try_local_agent(question,results,profile,store.get_budget(profile),currency_sign)
                        if planned is not None:
                            reply,actions,audit=planned
                            st.session_state['last_agent_workflow']=audit
                        else:
                            local_reply=local_financial_reply(question,results,profile,currency_sign)
                            if local_reply is not None:
                                reply,actions=local_reply,[]
                            elif api_key:
                                allow_data=bool(st.session_state.assistant_consent)
                                reply,actions=converse(api_key,api_model,history,question,results if allow_data else None,profile,st.session_state.timezone,CATEGORIES[profile],budget=store.get_budget(profile))
                            else:
                                reply,action=guided_respond(question,results)
                                actions=[action] if action else []
                st.session_state.chat=history+[('user',question),('assistant',reply)]
                st.session_state.assistant_actions=actions
                st.rerun()
            except Exception as error:
                # Do not disclose credentials or request payloads in the UI.
                error_type=type(error).__name__
                status_code=getattr(error,'status_code',None)
                st.error('The AI connection could not complete this request: '+error_type+(f' (HTTP {status_code})' if status_code is not None else '')+'. Guided help is available.')
                reply,action=guided_respond(question,results)
                st.session_state.chat=history+[('user',question),('assistant',reply)]
                st.session_state.assistant_actions=[action] if action else []
                st.rerun()
        else:
            st.warning('Please type a question before sending.')
    # A visible trace makes agent tool use and failure handling demonstrable.
    last_audit=st.session_state.get('last_agent_workflow')
    if last_audit:
        with st.expander('Agent action log (local workflow)',expanded=False):
            st.caption('Transparent steps executed for the most recent supported financial task. No financial changes occur automatically.')
            for step in last_audit['plan']:
                st.write(f"{step['tool']} — {step['status']}")
                if step.get('message'):st.caption(step['message'])
    actions=st.session_state.assistant_actions
    for i,action in enumerate(actions):
        if action['type']=='navigate':
            if st.button('Open '+action['page'],key=f'agent_nav_{i}',use_container_width=True):
                st.session_state.assistant_actions=[];go(action['page'])
        elif action['type']=='approve_custom_report':
            draft=st.session_state.get('agent_report_draft')
            if draft and draft.get('workspace')==profile and results is not None and draft.get('source')==(st.session_state.upload_name or 'Current analysis'):
                with st.expander('Review custom report details before approving',expanded=False):
                    st.write(f"Period: {draft['scope']} · Accepted rows: {draft['flow']['count']} · Review flags: {len(draft['reviews'])} · Potential unusual payments: {len(draft['unusual'])}")
                    st.caption('Possible outliers are heuristic prompts to investigate, not fraud or accounting findings.')
                    if draft['unusual']:
                        st.dataframe([{'Date':x['date'],'Description':x['description'],'Amount':float(x['amount']),'Why review':x['reason']} for x in draft['unusual']],hide_index=True)
                    if draft['increases']:
                        st.dataframe([{'Category':x['category'],'Increase':float(x['increase'])} for x in draft['increases']],hide_index=True)
                if st.button('Approve & generate tailored PDF',key=f'agent_custom_pdf_{i}',use_container_width=True):
                    # Reverify the complete, live dataset before honoring earlier approval.
                    check=build_custom_report(results,profile,draft['request'],st.session_state.upload_name or 'Current analysis')
                    if check['verified'] and check['draft']==draft:
                        st.session_state.agent_pdf=export_custom_report_pdf(draft)
                        st.rerun()
                    else:
                        st.error('Financial data or report parameters changed. Please request a new report.')
                if st.session_state.get('agent_pdf'):
                    st.success('Approved PDF generated. Your report is ready to download below.')
                    st.download_button('Download approved custom PDF',data=st.session_state.agent_pdf,
                        file_name=f'IAS_{profile}_Custom_Review_{draft["scope"].replace(" ","_")}.pdf',mime='application/pdf',
                        key=f'agent_custom_download_{i}',use_container_width=True)
            else:
                st.warning('The reporting dataset has changed. Ask IAS to prepare a new custom report.')
        elif action['type']=='reminder':
            st.info(f"Proposed: {action['title']} · {action['due_local']} · {action['repeat']} ({st.session_state.timezone}). Not saved yet.")
            if st.button('Confirm and save reminder',key=f'agent_reminder_{i}',use_container_width=True):
                store.add_reminder(action['title'],action['due_local'],st.session_state.timezone,action['repeat'])
                st.session_state.assistant_actions=[];st.success('Reminder saved locally.');st.rerun()
        elif action['type']=='correction':
            st.info(f"Proposed category: {action['description']} → {action['category']}. Not saved yet.")
            if st.button('Approve and remember correction',key=f'agent_correct_{i}',use_container_width=True):
                store.save_correction(action['profile'],action['description'],action['category'])
                st.session_state.assistant_actions=[];st.success('Category saved. Re-run analysis to apply it.');st.rerun()
    if actions and st.button('Dismiss suggestions',use_container_width=True):
        st.session_state.assistant_actions=[];st.rerun()
