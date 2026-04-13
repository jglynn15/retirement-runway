"""
Retirement Runway — Streamlit Application
Run locally:  streamlit run app.py
Deploy free:  https://share.streamlit.io
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import io
import re

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor, white

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Retirement Runway",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  #MainMenu, footer, header {visibility: hidden;}
  .main {background: #F8FAFC;}
  .block-container {padding-top: 1.5rem;}

  .runway-card {
    background: linear-gradient(135deg, #EEF2FF 0%, #F0FDF4 100%);
    border-radius: 16px; padding: 28px;
    border: 1px solid #C7D2FE; margin-bottom: 8px;
  }
  .runway-number {
    font-size: 68px; font-weight: 900;
    line-height: 1; margin-bottom: 4px;
  }
  .plain-english {
    background: white; border-radius: 10px;
    padding: 14px 18px; border-left: 4px solid #6366F1;
    font-size: 14px; color: #334155; margin-top: 14px; line-height: 1.6;
  }
  .section-label {
    font-size: 11px; font-weight: 700; color: #94A3B8;
    text-transform: uppercase; letter-spacing: .08em; margin-bottom: 2px;
  }
</style>
""", unsafe_allow_html=True)

# ── Constants ──────────────────────────────────────────────────────────────────
CATEGORIES = [
    "Housing", "Groceries", "Medical", "Utilities", "Transport",
    "Dining", "Entertainment", "Insurance", "Personal", "Income", "Other",
]
CAT_COLORS = {
    "Housing": "#6366F1", "Groceries": "#22C55E", "Medical": "#F43F5E",
    "Utilities": "#F59E0B", "Transport": "#3B82F6", "Dining": "#A855F7",
    "Entertainment": "#14B8A6", "Insurance": "#F97316", "Personal": "#EC4899",
    "Income": "#10B981", "Other": "#94A3B8",
}
KEYWORDS = {
    "Housing":       ["rent", "body corp", "strata", "mortgage", "council rates"],
    "Groceries":     ["woolworths", "coles", "aldi", "iga", "harris farm", "supermarket"],
    "Medical":       ["pharmacy", "chemist", "doctor", "dr ", "medical", "dental",
                      "pathology", "hospital", "optical", "physio", "bupa", "medibank"],
    "Utilities":     ["agl", "energy", "electricity", "gas ", "water ", "telstra",
                      "optus", "vodafone", "internet", "broadband", "origin "],
    "Transport":     ["fuel", "petrol", "bp ", "caltex", "shell ", "uber", "taxi",
                      "opal", "myki", "rego", "car wash"],
    "Dining":        ["restaurant", "cafe", "coffee", "pub ", "bar ", "pizza", "burger",
                      "sushi", "menulog", "ubereats", "doordash", "deliveroo",
                      "mcdonald", "hungry jacks", "kfc", "subway", "nandos"],
    "Entertainment": ["netflix", "stan ", "disney", "spotify", "apple music",
                      "cinema", "hoyts", "village ", "theatre", "concert", "ticket"],
    "Insurance":     ["insurance", "nrma", "gio ", "allianz", "racv", "racq", "youi"],
    "Personal":      ["haircut", "hairdresser", "salon", "barber", "myer",
                      "david jones", "target ", "kmart", "cotton on", "uniqlo"],
    "Income":        ["pension", "centrelink", "salary", "payroll", "wage",
                      "interest", "dividend", "rental income"],
}

SAMPLE_ROWS = [
    ("2026-03-01","PENSION PAYMENT",600,"Income"),
    ("2026-03-02","WOOLWORTHS 3472",-112.40,"Groceries"),
    ("2026-03-03","AGL ENERGY",-94.20,"Utilities"),
    ("2026-03-05","RENT / BODY CORP",-850.00,"Housing"),
    ("2026-03-07","THE PANTRY CAFE",-34.50,"Dining"),
    ("2026-03-08","COLES EXPRESS FUEL",-82.60,"Transport"),
    ("2026-03-10","BUPA HEALTH INSURANCE",-145.00,"Insurance"),
    ("2026-03-11","PRICELINE PHARMACY",-62.80,"Medical"),
    ("2026-03-12","NETFLIX SUBSCRIPTION",-22.99,"Entertainment"),
    ("2026-03-13","COLES SUPERMARKET",-89.30,"Groceries"),
    ("2026-03-15","PENSION PAYMENT",600,"Income"),
    ("2026-03-15","COUNCIL RATES",-250.00,"Housing"),
    ("2026-03-17","DR SARAH CHEN",-85.00,"Medical"),
    ("2026-03-18","TELSTRA MOBILE",-55.00,"Utilities"),
    ("2026-03-19","WOOLWORTHS 3472",-96.80,"Groceries"),
    ("2026-03-20","UBER TRIP",-18.50,"Transport"),
    ("2026-03-21","HARRIS FARM MARKET",-67.40,"Groceries"),
    ("2026-03-22","THE LOCAL PUB",-48.00,"Dining"),
    ("2026-03-24","SPOTIFY PREMIUM",-11.99,"Entertainment"),
    ("2026-03-25","CHEMIST WAREHOUSE",-44.20,"Medical"),
    ("2026-03-26","BP FUEL",-78.40,"Transport"),
    ("2026-03-29","HAIRDRESSER",-85.00,"Personal"),
    ("2026-03-30","ALDI SUPERMARKET",-54.30,"Groceries"),
    ("2026-03-31","INTERNET (AUSSIE BB)",-79.00,"Utilities"),
    ("2026-02-01","PENSION PAYMENT",600,"Income"),
    ("2026-02-03","WOOLWORTHS",-98.60,"Groceries"),
    ("2026-02-04","AGL ENERGY",-87.40,"Utilities"),
    ("2026-02-05","RENT / BODY CORP",-850.00,"Housing"),
    ("2026-02-06","CAFE CORNER",-28.50,"Dining"),
    ("2026-02-08","COLES EXPRESS FUEL",-75.20,"Transport"),
    ("2026-02-10","BUPA HEALTH INSURANCE",-145.00,"Insurance"),
    ("2026-02-11","PRICELINE PHARMACY",-38.50,"Medical"),
    ("2026-02-12","NETFLIX SUBSCRIPTION",-22.99,"Entertainment"),
    ("2026-02-14","COLES SUPERMARKET",-82.10,"Groceries"),
    ("2026-02-15","PENSION PAYMENT",600,"Income"),
    ("2026-02-16","COUNCIL RATES",-250.00,"Housing"),
    ("2026-02-18","TELSTRA MOBILE",-55.00,"Utilities"),
    ("2026-02-19","WOOLWORTHS",-72.40,"Groceries"),
    ("2026-02-20","RESTAURANT BELLA",-65.00,"Dining"),
    ("2026-02-22","HARRIS FARM MARKET",-54.30,"Groceries"),
    ("2026-02-24","SPOTIFY PREMIUM",-11.99,"Entertainment"),
    ("2026-02-25","DR SARAH CHEN",-85.00,"Medical"),
    ("2026-02-26","BP FUEL",-64.80,"Transport"),
    ("2026-02-27","CHEMIST WAREHOUSE",-29.50,"Medical"),
    ("2026-02-28","INTERNET (AUSSIE BB)",-79.00,"Utilities"),
    ("2026-01-02","PENSION PAYMENT",600,"Income"),
    ("2026-01-03","WOOLWORTHS",-124.60,"Groceries"),
    ("2026-01-04","AGL ENERGY",-112.40,"Utilities"),
    ("2026-01-05","RENT / BODY CORP",-850.00,"Housing"),
    ("2026-01-07","NEW YEAR DINNER",-95.00,"Dining"),
    ("2026-01-09","COLES EXPRESS FUEL",-88.40,"Transport"),
    ("2026-01-10","BUPA HEALTH INSURANCE",-145.00,"Insurance"),
    ("2026-01-12","PRICELINE PHARMACY",-52.80,"Medical"),
    ("2026-01-14","NETFLIX SUBSCRIPTION",-22.99,"Entertainment"),
    ("2026-01-15","PENSION PAYMENT",600,"Income"),
    ("2026-01-16","COUNCIL RATES",-250.00,"Housing"),
    ("2026-01-17","WOOLWORTHS",-108.30,"Groceries"),
    ("2026-01-19","TELSTRA MOBILE",-55.00,"Utilities"),
    ("2026-01-20","BEACH CAFE",-42.00,"Dining"),
    ("2026-01-22","HARRIS FARM MARKET",-78.40,"Groceries"),
    ("2026-01-24","SPOTIFY PREMIUM",-11.99,"Entertainment"),
    ("2026-01-26","BP FUEL",-92.40,"Transport"),
    ("2026-01-27","DR SARAH CHEN",-85.00,"Medical"),
    ("2026-01-28","CHEMIST WAREHOUSE",-38.50,"Medical"),
    ("2026-01-29","NEW CLOTHES",-145.00,"Personal"),
    ("2026-01-31","INTERNET (AUSSIE BB)",-79.00,"Utilities"),
]

# ── Helpers ────────────────────────────────────────────────────────────────────

def auto_categorise(desc: str) -> str:
    d = desc.lower()
    for cat, kws in KEYWORDS.items():
        if any(kw in d for kw in kws):
            return cat
    return "Other"


def parse_csv(f) -> pd.DataFrame | None:
    try:
        raw = pd.read_csv(f, thousands=",", on_bad_lines="skip")
    except Exception as e:
        st.error(f"Could not read file: {e}")
        return None

    raw.columns = raw.columns.str.strip()
    cl = {c.lower(): c for c in raw.columns}

    # Find date column
    date_col = next((cl[k] for k in ["date","transaction date","txn date","value date","posting date"] if k in cl), None)
    # Find description column
    desc_col = next((cl[k] for k in ["description","narration","details","merchant",
                                      "reference","particulars","transaction description","memo"] if k in cl), None)
    # Find amount column(s)
    amt_col = next((cl[k] for k in ["amount","transaction amount","value"] if k in cl), None)
    deb_col = next((cl[k] for k in ["debit","withdrawals","withdrawal"] if k in cl), None)
    cre_col = next((cl[k] for k in ["credit","deposits","deposit"] if k in cl), None)

    if not date_col or not desc_col or (not amt_col and not (deb_col and cre_col)):
        st.warning("⚠️ Couldn't auto-detect columns. Please map them:")
        c1, c2, c3 = st.columns(3)
        date_col = c1.selectbox("Date column", raw.columns.tolist(), key="dc")
        desc_col = c2.selectbox("Description column", raw.columns.tolist(), key="de")
        amt_col  = c3.selectbox("Amount column", raw.columns.tolist(), key="am")

    def clean_num(s):
        s = s.astype(str).str.replace(r"[,$]", "", regex=True)
        s = s.str.replace(r"^\((.+)\)$", r"-\1", regex=True)
        return pd.to_numeric(s, errors="coerce")

    out = pd.DataFrame()
    out["date"]        = pd.to_datetime(raw[date_col], dayfirst=True, errors="coerce")
    out["description"] = raw[desc_col].astype(str).str.strip()

    if amt_col:
        out["amount"] = clean_num(raw[amt_col])
    else:
        out["amount"] = clean_num(raw[cre_col]).fillna(0) - clean_num(raw[deb_col]).fillna(0)

    out = out.dropna(subset=["date", "amount"]).sort_values("date")
    out["category"] = out["description"].apply(auto_categorise)
    out["month"]    = out["date"].dt.to_period("M")
    return out


def make_sample_df() -> pd.DataFrame:
    df = pd.DataFrame(SAMPLE_ROWS, columns=["date","description","amount","category"])
    df["date"]  = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M")
    return df


# ── PDF report ─────────────────────────────────────────────────────────────────

def generate_pdf(client_name, savings, income, runway_years, end_year,
                 net_burn, last_month_label, last_month_total,
                 last_month_df, monthly_trend) -> bytes:

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2.5*cm)

    INDIGO  = HexColor("#6366F1")
    SLATE   = HexColor("#334155")
    LIGHT   = HexColor("#F8FAFC")
    BORDER  = HexColor("#E2E8F0")
    PURPLE_BG = HexColor("#EEF2FF")
    run_col = "#22C55E" if runway_years > 15 else "#F59E0B" if runway_years > 8 else "#EF4444"
    status  = "On Track" if runway_years > 15 else "Review Advised" if runway_years > 8 else "Action Needed"

    h1   = ParagraphStyle("h1",  fontName="Helvetica-Bold", fontSize=13,  textColor=SLATE, spaceBefore=16, spaceAfter=6)
    body = ParagraphStyle("body",fontName="Helvetica",       fontSize=10,  textColor=SLATE, leading=15)
    tiny = ParagraphStyle("tiny",fontName="Helvetica",       fontSize=8.5, textColor=HexColor("#64748B"), leading=12)
    bold = ParagraphStyle("bold",fontName="Helvetica-Bold",  fontSize=11,  textColor=INDIGO, leading=14)

    story = []

    # ── Header ──────────────────────────────────────────────────────────────────
    hdr = Table([[
        Paragraph(f"<font color='white'><b>Retirement Runway Report</b></font>",
                  ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=18, textColor=white)),
        Paragraph(f"<font color='#C7D2FE'>{client_name} &nbsp;·&nbsp; {datetime.today().strftime('%d %B %Y')}</font>",
                  ParagraphStyle("s", fontName="Helvetica", fontSize=10, textColor=HexColor("#C7D2FE"))),
    ]], colWidths=[11*cm, 6*cm])
    hdr.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), INDIGO),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 18),
        ("BOTTOMPADDING", (0,0), (-1,-1), 18),
        ("LEFTPADDING",   (0,0), (0,-1),  18),
        ("RIGHTPADDING",  (-1,0),(-1,-1), 18),
    ]))
    story += [hdr, Spacer(1, 16)]

    # ── Runway summary ──────────────────────────────────────────────────────────
    story.append(Paragraph("Runway Summary", h1))
    summ = Table(
        [["YEARS OF RUNWAY","TOTAL SAVINGS","MONTHLY SPEND","MONTHLY INCOME"],
         [f"{runway_years:.1f} yrs", f"${savings:,.0f}", f"${net_burn+income:,.0f}", f"${income:,.0f}"]],
        colWidths=[4.25*cm]*4,
    )
    summ.setStyle(TableStyle([
        ("BACKGROUND",   (0,0),(-1,0), SLATE),
        ("TEXTCOLOR",    (0,0),(-1,0), white),
        ("FONTNAME",     (0,0),(-1,0), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0),(-1,0), 8),
        ("BACKGROUND",   (0,1),(-1,1), LIGHT),
        ("FONTNAME",     (0,1),(-1,1), "Helvetica-Bold"),
        ("FONTSIZE",     (0,1),(-1,1), 14),
        ("TEXTCOLOR",    (0,1),(0,1),  HexColor(run_col)),
        ("TEXTCOLOR",    (1,1),(-1,1), SLATE),
        ("ALIGN",        (0,0),(-1,-1),"CENTER"),
        ("VALIGN",       (0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",   (0,0),(-1,-1), 10),
        ("BOTTOMPADDING",(0,0),(-1,-1), 10),
        ("GRID",         (0,0),(-1,-1), 0.5, BORDER),
    ]))
    story += [summ, Spacer(1, 10)]

    # Plain-English sentence
    sentence = (
        f"At the current spending rate, <b>{client_name}</b>'s savings are projected to last until "
        f"<b>{end_year}</b> — approximately <b>{runway_years:.1f} years</b> from now. "
        f"The net monthly drawdown (spending minus income) is <b>${net_burn:,.0f}</b>. "
        f"Status: <b><font color='{run_col}'>{status}</font></b>."
    )
    box = Table([[Paragraph(sentence, body)]], colWidths=[17*cm])
    box.setStyle(TableStyle([
        ("BACKGROUND",   (0,0),(-1,-1), PURPLE_BG),
        ("LEFTPADDING",  (0,0),(-1,-1), 14),
        ("RIGHTPADDING", (0,0),(-1,-1), 14),
        ("TOPPADDING",   (0,0),(-1,-1), 12),
        ("BOTTOMPADDING",(0,0),(-1,-1), 12),
        ("LINEBEFORE",   (0,0),(0,-1),  4, INDIGO),
    ]))
    story += [box, Spacer(1, 18)]

    # ── Last month breakdown ────────────────────────────────────────────────────
    story.append(Paragraph(f"Last Month: {last_month_label}", h1))
    rows = [["Category", "Amount ($)", "Share"]]
    for _, r in last_month_df.iterrows():
        pct = r["amount"] / last_month_total if last_month_total else 0
        rows.append([r["category"], f"${r['amount']:,.2f}", f"{pct:.0%}"])
    rows.append(["Total", f"${last_month_total:,.2f}", "100%"])

    cat_tbl = Table(rows, colWidths=[7*cm, 5*cm, 5*cm])
    cat_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0),  SLATE),
        ("TEXTCOLOR",     (0,0),(-1,0),  white),
        ("FONTNAME",      (0,0),(-1,0),  "Helvetica-Bold"),
        ("BACKGROUND",    (0,-1),(-1,-1), LIGHT),
        ("FONTNAME",      (0,-1),(-1,-1), "Helvetica-Bold"),
        ("ROWBACKGROUNDS",(0,1),(-1,-2), [white, HexColor("#F8FAFC")]),
        ("FONTSIZE",      (0,0),(-1,-1), 10),
        ("ALIGN",         (1,0),(-1,-1), "RIGHT"),
        ("ALIGN",         (0,0),(0,-1),  "LEFT"),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("GRID",          (0,0),(-1,-1), 0.5, BORDER),
        ("TOPPADDING",    (0,0),(-1,-1), 7),
        ("BOTTOMPADDING", (0,0),(-1,-1), 7),
        ("LEFTPADDING",   (0,0),(0,-1),  12),
    ]))
    story += [cat_tbl, Spacer(1, 18)]

    # ── 12-month trend ──────────────────────────────────────────────────────────
    story.append(Paragraph("12-Month Spending Trend", h1))
    avg = monthly_trend["total"].mean() if len(monthly_trend) else 0
    trend_rows = [["Month", "Total Spend ($)", "vs Average"]]
    for _, r in monthly_trend.iterrows():
        diff = r["total"] - avg
        sign = f"+${diff:,.0f}" if diff >= 0 else f"(${abs(diff):,.0f})"
        trend_rows.append([str(r["month"]), f"${r['total']:,.0f}", sign])

    tr_tbl = Table(trend_rows, colWidths=[6*cm, 5.5*cm, 5.5*cm])
    tr_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0),  SLATE),
        ("TEXTCOLOR",     (0,0),(-1,0),  white),
        ("FONTNAME",      (0,0),(-1,0),  "Helvetica-Bold"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1), [white, HexColor("#F8FAFC")]),
        ("FONTSIZE",      (0,0),(-1,-1), 10),
        ("ALIGN",         (1,0),(-1,-1), "RIGHT"),
        ("ALIGN",         (0,0),(0,-1),  "LEFT"),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("GRID",          (0,0),(-1,-1), 0.5, BORDER),
        ("TOPPADDING",    (0,0),(-1,-1), 7),
        ("BOTTOMPADDING", (0,0),(-1,-1), 7),
        ("LEFTPADDING",   (0,0),(0,-1),  12),
    ]))
    story += [tr_tbl, Spacer(1, 20)]

    # ── Footer ──────────────────────────────────────────────────────────────────
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "This report is generated from imported bank transaction data and is intended as a planning tool only. "
        "It does not constitute financial advice. Please consult a licensed financial adviser for personalised guidance.",
        tiny,
    ))

    doc.build(story)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## 👤 Client Details")
    client_name = st.text_input("Client name", value="Margaret")
    savings = st.number_input("Total savings ($)", value=487500, step=1000, min_value=0,
                               help="Bank accounts, term deposits, investments, accessible super")
    income  = st.number_input("Monthly income ($)", value=1200, step=100, min_value=0,
                               help="Pension, part-time work, rental — anything received regularly")
    st.divider()
    st.markdown("""
**How to use**
1. Enter client details above
2. Upload a bank statement CSV
3. Review & fix categories if needed
4. Dashboard updates instantly
5. Click **Generate PDF Report**
""")
    st.divider()
    st.caption("🔒 All data stays in this browser session. Nothing is saved or shared.")


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN CONTENT
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown(f"# 📊 Retirement Runway — {client_name}")
st.caption(f"As at {datetime.today().strftime('%d %B %Y')}")

# ── Upload / sample data ───────────────────────────────────────────────────────
uploaded = st.file_uploader(
    "Upload bank statement CSV",
    type=["csv"],
    help="Download a CSV export from your bank's website, then upload it here.",
)

if uploaded is not None:
    parsed = parse_csv(uploaded)
    if parsed is not None:
        st.session_state["df"] = parsed
        st.session_state["source"] = uploaded.name
elif "df" not in st.session_state:
    st.session_state["df"]     = make_sample_df()
    st.session_state["source"] = "sample data"

if st.session_state.get("source") == "sample data":
    st.info("💡 Showing **sample data**. Upload a real bank CSV to see your numbers.", icon="ℹ️")

df: pd.DataFrame = st.session_state["df"].copy()

# ── Calculations ───────────────────────────────────────────────────────────────
expenses = df[df["amount"] < 0].copy()
expenses["abs_amt"] = expenses["amount"].abs()

all_months = sorted(df["month"].unique())
# Last complete month = second-to-last (avoid partial current month)
last_month = all_months[-2] if len(all_months) >= 2 else all_months[-1]

# 3-month average for runway (more stable than one month)
recent = all_months[-4:-1] if len(all_months) >= 4 else all_months[:-1]
avg_spend = (
    expenses[expenses["month"].isin(recent)]["abs_amt"].sum() / max(len(recent), 1)
)

net_burn    = max(1.0, avg_spend - income)
runway_yrs  = savings / net_burn / 12
end_year    = datetime.today().year + int(runway_yrs)
run_color   = "#22C55E" if runway_yrs > 15 else "#F59E0B" if runway_yrs > 8 else "#EF4444"
status_text = "On track ✓" if runway_yrs > 15 else "Worth reviewing" if runway_yrs > 8 else "Action needed ⚠️"

last_exp = expenses[expenses["month"] == last_month]
last_by_cat = (
    last_exp.groupby("category")["abs_amt"].sum()
    .reset_index().rename(columns={"abs_amt": "amount"})
    .sort_values("amount", ascending=False)
)
last_total = last_by_cat["amount"].sum()
last_label = str(last_month)

monthly = (
    expenses.groupby("month")["abs_amt"].sum()
    .reset_index().rename(columns={"abs_amt": "total"})
)
monthly["month_str"] = monthly["month"].astype(str)

# ── Runway hero card ───────────────────────────────────────────────────────────
col_l, col_r = st.columns([1, 2], gap="large")

with col_l:
    st.markdown(f"""
    <div class="runway-card">
      <div class="section-label">Years of Runway Remaining</div>
      <div class="runway-number" style="color:{run_color}">{runway_yrs:.1f}</div>
      <div style="font-size:13px;color:#64748B">
        years &nbsp;·&nbsp; <b style="color:{run_color}">{status_text}</b>
      </div>
      <div class="plain-english">
        At the current rate, <b>{client_name}</b>'s savings will last until <b>{end_year}</b> —
        drawing down <b>${net_burn:,.0f}/mo</b> more than income.
      </div>
    </div>
    """, unsafe_allow_html=True)

with col_r:
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Savings",    f"${savings:,.0f}")
    m2.metric("Avg Monthly Spend",f"${avg_spend:,.0f}")
    m3.metric("Monthly Income",   f"${income:,.0f}")
    m4.metric("Net Monthly Burn", f"${net_burn:,.0f}")
    pct = min(runway_yrs / 25, 1.0)
    st.progress(pct, text=f"{runway_yrs:.1f} of 25 years")

st.divider()

# ── Charts ─────────────────────────────────────────────────────────────────────
c_left, c_right = st.columns(2, gap="large")

with c_left:
    st.markdown(f"#### Last Month: {last_label}")
    if not last_by_cat.empty:
        fig = px.bar(
            last_by_cat, x="amount", y="category", orientation="h",
            color="category",
            color_discrete_map={c: CAT_COLORS.get(c,"#94A3B8") for c in last_by_cat["category"]},
            text=last_by_cat["amount"].map(lambda v: f"${v:,.0f}"),
            labels={"amount":"", "category":""},
        )
        fig.update_layout(
            showlegend=False, plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=0,r=20,t=8,b=0), height=340,
            xaxis=dict(showgrid=True, gridcolor="#F1F5F9", tickprefix="$", tickformat=",.0f"),
            yaxis=dict(categoryorder="total ascending"),
            font=dict(family="Arial", size=13),
        )
        fig.update_traces(textposition="outside", cliponaxis=False)
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Total spend: **${last_total:,.0f}**")

with c_right:
    st.markdown("#### 12-Month Spending Trend")
    if not monthly.empty:
        avg_line = avg_spend
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=monthly["month_str"], y=monthly["total"],
            mode="lines+markers", fill="tozeroy",
            fillcolor="rgba(99,102,241,0.12)",
            line=dict(color="#6366F1", width=2.5),
            marker=dict(size=7, color="#6366F1"),
            hovertemplate="%{x}: $%{y:,.0f}<extra></extra>",
        ))
        fig2.add_hline(
            y=avg_line, line_dash="dash", line_color="#94A3B8",
            annotation_text=f"Avg ${avg_line:,.0f}",
            annotation_position="bottom right",
        )
        fig2.update_layout(
            showlegend=False, plot_bgcolor="white", paper_bgcolor="white",
            margin=dict(l=0,r=10,t=8,b=0), height=340,
            xaxis=dict(showgrid=False, tickangle=-30),
            yaxis=dict(showgrid=True, gridcolor="#F1F5F9",
                       tickprefix="$", tickformat=",.0f"),
            font=dict(family="Arial", size=13),
        )
        st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ── Transactions ───────────────────────────────────────────────────────────────
st.markdown("#### Transactions")
tab1, tab2 = st.tabs(["All transactions", "⚠️ Needs category review"])

display = df[["date","description","amount","category"]].copy()
display["date"] = display["date"].dt.strftime("%d/%m/%Y")
display = display.sort_values("date", ascending=False)

col_cfg = {
    "date":        st.column_config.TextColumn("Date", width="small"),
    "description": st.column_config.TextColumn("Description", width="large"),
    "amount":      st.column_config.NumberColumn("Amount ($)", format="$%.2f"),
    "category":    st.column_config.SelectboxColumn("Category", options=CATEGORIES, width="medium"),
}

with tab1:
    edited = st.data_editor(display, column_config=col_cfg,
                            use_container_width=True, hide_index=True, num_rows="fixed")
    # Push category edits back into session state
    if not edited.equals(display):
        df_updated = st.session_state["df"].copy()
        df_updated["category"] = edited["category"].values
        st.session_state["df"] = df_updated
        st.rerun()

with tab2:
    others = display[display["category"] == "Other"]
    if others.empty:
        st.success("✓ All transactions have a category assigned.")
    else:
        st.caption(f"{len(others)} transaction(s) need a category — fix them in the All transactions tab.")
        st.dataframe(others, use_container_width=True, hide_index=True)

st.divider()

# ── PDF report ─────────────────────────────────────────────────────────────────
st.markdown("#### Download Report")
col_btn, col_note = st.columns([1, 3])

with col_btn:
    if st.button("📄 Generate PDF Report", type="primary", use_container_width=True):
        with st.spinner("Building report..."):
            pdf = generate_pdf(
                client_name=client_name, savings=savings, income=income,
                runway_years=runway_yrs, end_year=end_year, net_burn=net_burn,
                last_month_label=last_label, last_month_total=last_total,
                last_month_df=last_by_cat,
                monthly_trend=monthly[["month_str","total"]].rename(columns={"month_str":"month"}),
            )
        st.download_button(
            label="⬇️  Download PDF",
            data=pdf,
            file_name=f"retirement-runway-{client_name.lower().replace(' ','-')}.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

with col_note:
    st.caption(
        "Generates a professional PDF with runway summary, plain-English projection, "
        "last month expense breakdown, and 12-month trend table. "
        "Ready to email or print for the client."
    )
