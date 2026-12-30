from io import StringIO
import time
import alpaca_trade_api as tradeapi
import pandas as pd
import requests
import streamlit as st

# --- إعدادات الصفحة الأساسية ---
st.set_page_config(
    page_title="Terminal | Enterprise Trading",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# --- تنسيق CSS النظيف والثابت بدون تضليل أو مشاكل في الجوال ---
st.markdown("""
    <style>
    .stApp, header[data-testid="stHeader"], [data-testid="stToolbar"] {
        background-color: #0d1117 !important;
    }
    
    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    h1, h2, h3, h4, span, label, p {
        color: #f0f6fc !important;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        justify-content: center;
        background-color: #161b22 !important;
        padding: 6px;
        border-radius: 10px;
        border: 1px solid #30363d !important;
        flex-wrap: wrap !important;
    }
    .stTabs [data-baseweb="tab"] {
        height: auto !important;
        min-height: 40px;
        background-color: #21262d !important;
        border-radius: 8px;
        color: #c9d1d9 !important;
        font-weight: 600;
        font-size: 13px;
        border: 1px solid #30363d !important;
        padding: 8px 16px !important;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #7f1d1d 0%, #581c87 100%) !important;
        background-color: #7f1d1d !important;
        color: #ffffff !important;
        border: 1px solid #991b1b !important;
    }

    [data-testid="stMetricValue"] {
        font-size: 26px !important;
        font-weight: 800 !important;
        color: #fca5a5 !important;
    }
    [data-testid="stMetricLabel"] {
        font-size: 12px !important;
        color: #8b949e !important;
        font-weight: 600 !important;
    }

    [data-testid="stDataFrame"], [data-testid="stTable"] {
        background-color: #161b22 !important;
        border: 1px solid #30363d !important;
        border-radius: 8px;
    }

    hr {
        border-color: #30363d !important;
    }
    </style>
""", unsafe_allow_html=True)

col_head1, col_head2 = st.columns([3, 1])
with col_head1:
  st.title("💰 منصة إدارة المحافظ الآلية")
  st.caption("مركز التحكم والرقابة اللحظية على بوتات التداول")
with col_head2:
  auto_refresh = st.toggle("⏱️ تحديث تلقائي (10 ثوانٍ)", value=True)

# --- تعريف بيانات الحسابات ومفاتيح الربط وجداول السجلات السحابية ---
ACCOUNTS = {
    "الحساب الأول ($1000)": {
        "API_KEY": "PK47N5FIZ4GQSV54OGL67UYSMY",
        "SECRET_KEY": "6foD2G7dPMqr1s5abWLnNqoxRp42HHU5B5EaobnXvHie",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "https://docs.google.com/spreadsheets/d/1-cHemGWEhpangjIRDlle0QrS_hbmVpA3F2l2cIOJlug/export?format=csv",
    },
    "الحساب الثاني - bot2 ($2000)": {
        "API_KEY": "PKVU7O7SFY2CGTOWCED7SGPNCI",
        "SECRET_KEY": "9vgvGBUchUZ3SBzudpAa24EzgFHAkcbVerxs976CMs1P",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "https://docs.google.com/spreadsheets/d/19vWt12gBetvjr5lfo6JnJ-m4-IoXDQ7bWFP0VXUc4AA/export?format=csv",
    },
    "الحساب الثاني - bot_account2 ($2000)": {
        "API_KEY": "PKHCXJJ6SCPGAW3OOSR4NRYGKT",
        "SECRET_KEY": "AhmxqZNY4zZCM58MU3YFP4Dg2bpNW2tThUWzpQz3Czvb",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "https://docs.google.com/spreadsheets/d/1Snj3Y-NDVf7quCEgTRelQ3LBmBR5J1hqwgd0RVe7UgM/export?format=csv",
    },
}


@st.cache_resource
def get_alpaca_client_cached(api_key: str, secret_key: str, base_url: str):
  return tradeapi.REST(api_key, secret_key, base_url, api_version="v2")


def get_alpaca_client(acc_config):
  try:
    return get_alpaca_client_cached(
        acc_config["API_KEY"],
        acc_config["SECRET_KEY"],
        acc_config["BASE_URL"],
    )
  except Exception:
    return None


def _parse_csv_safely(source) -> pd.DataFrame:
  try:
    return pd.read_csv(source, on_bad_lines="skip")
  except Exception:
    if hasattr(source, "seek"):
      source.seek(0)
    return pd.read_csv(
        source,
        sep=None,
        engine="python",
        on_bad_lines="skip",
    )


@st.cache_data(ttl=10)
def load_sheet_csv(sheet_url: str) -> pd.DataFrame:
  url = sheet_url.strip()
  resp = requests.get(url, timeout=15)
  resp.raise_for_status()
  text = resp.text.strip()
  if not text:
    return pd.DataFrame()

  lower_text = text.lower()
  if lower_text.startswith("<!doctype html") or lower_text.startswith("<html"):
    raise ValueError(
        "الرابط يُرجع صفحة HTML وليس بيانات CSV. تأكدي من مشاركة ملف Google"
        " Sheets للعامة بصلاحية عارض (Anyone with the link - Viewer)."
    )

  if text.startswith("[") or text.startswith("{"):
    data = resp.json()
    if isinstance(data, dict):
      for key in ("data", "rows", "logs", "records"):
        if key in data and isinstance(data[key], list):
          return pd.DataFrame(data[key])
    return pd.DataFrame(data)

  return _parse_csv_safely(StringIO(text))


def color_pnl(val):
  if isinstance(val, (int, float)):
    if val > 0:
      return "color: #10b981; font-weight: bold;"
    elif val < 0:
      return "color: #ef4444; font-weight: bold;"
  return "color: #c9d1d9;"


def render_account_dashboard(account_name, acc_data):
  api = get_alpaca_client(acc_data)
  if api:
    try:
      account_info = api.get_account()
      equity = float(account_info.equity)
      cash = float(account_info.cash)
      buying_power = float(account_info.buying_power)

      positions = api.list_positions()

      total_unrealized_pl = 0.0
      if positions:
        for p in positions:
          total_unrealized_pl += float(p.unrealized_pl)

      col1, col2, col3, col4 = st.columns(4)
      col1.metric("إجمالي المحفظة", f"${equity:,.2f}")
      col2.metric("السيولة المتاحة", f"${cash:,.2f}")
      col3.metric("القوة الشرائية", f"${buying_power:,.2f}")

      pl_color_prefix = "+" if total_unrealized_pl >= 0 else ""
      col4.metric(
          "مجموع الربح/الخسارة", f"{pl_color_prefix}${total_unrealized_pl:,.2f}"
      )

      st.divider()

      st.subheader("📈 المراكز والصفقات النشطة")
      if positions:
        pos_list = []
        for p in positions:
          qty = int(float(p.qty))
          entry_price = float(p.avg_entry_price)
          total_cost = qty * entry_price
          unrealized_pl = float(p.unrealized_pl)
          unrealized_plpc = float(p.unrealized_plpc) * 100

          pos_list.append({
              "الرمز": p.symbol,
              "الكمية": qty,
              "سعر الدخول": entry_price,
              "مجموع الشراء": total_cost,
              "السعر اللحظي": float(p.current_price),
              "الربح/الخسارة ($)": unrealized_pl,
              "الربح/الخسارة (%)": unrealized_plpc,
          })

        df_pos = pd.DataFrame(pos_list)
        styled_df = df_pos.style.map(
            color_pnl, subset=["الربح/الخسارة ($)", "الربح/الخسارة (%)"]
        ).format({
            "سعر الدخول": "${:.2f}",
            "مجموع الشراء": "${:,.2f}",
            "السعر اللحظي": "${:.2f}",
            "الربح/الخسارة ($)": "${:+.2f}",
            "الربح/الخسارة (%)": "{:+.2f}%",
        })
        st.dataframe(styled_df, use_container_width=True)
      else:
        st.info("لا توجد مراكز مفتوحة حالياً لهذا الحساب.")

      st.divider()

      col_title, col_btn = st.columns([4, 1])
      with col_title:
        st.subheader("📑 سجل العمليات والتنفيذ (من Google Sheets)")
      with col_btn:
        if st.button("🔄 تحديث السجل", key=f"refresh_{account_name}"):
          load_sheet_csv.clear()
          st.rerun()

      sheet_url = acc_data["SHEET_CSV_URL"]
      try:
        df_logs = load_sheet_csv(sheet_url)
        if not df_logs.empty:
          st.caption(f"إجمالي السجلات المتاحة: {len(df_logs)} — عرض آخر 20 عملية")
          st.dataframe(df_logs.tail(20), use_container_width=True)
        else:
          st.warning("ملف جوجل شيت فارغ حالياً.")
      except Exception as e:
        st.warning(
            "تعذر قراءة بيانات جدول جوجل شيت. تأكدي من جعل الرابط متاحاً"
            f" للعامة بصلاحية عارض.\nالسبب: {e}"
        )

    except Exception as e:
      st.error(f"حدث خطأ أثناء الاتصال: {e}")
  else:
    st.error("فشل الاتصال بمنصة التداول لهذا الحساب.")


# --- التبويبات العلويّة ---
tabs = st.tabs([
    "🏛️ النظرة الشاملة",
    "💵 الحساب الأول ($1000)",
    "💶 الحساب الثاني - bot2 ($2000)",
    "💷 الحساب الثاني - bot_account2 ($2000)",
])

with tabs[0]:
  st.header("🏛️ الملخص المالي الموحد")
  total_combined_equity = 0.0
  total_combined_pl = 0.0
  summary_data = []

  for name, config in ACCOUNTS.items():
    api = get_alpaca_client(config)
    eq, cash, pos_count, acc_pl = 0.0, 0.0, 0, 0.0
    if api:
      try:
        acc = api.get_account()
        eq = float(acc.equity)
        cash = float(acc.cash)
        positions = api.list_positions()
        pos_count = len(positions)
        for p in positions:
          acc_pl += float(p.unrealized_pl)
        total_combined_equity += eq
        total_combined_pl += acc_pl
      except Exception:
        pass
    summary_data.append({
        "اسم الحساب": name,
        "إجمالي المحفظة": f"${eq:,.2f}",
        "السيولة": f"${cash:,.2f}",
        "مجموع الربح/الخسارة": f"${acc_pl:+,.2f}",
        "الصفقات المفتوحة": pos_count,
    })

  col_s1, col_s2 = st.columns(2)
  col_s1.metric("إجمالي المحافظ المدارة", f"${total_combined_equity:,.2f}")
  col_s2.metric("إجمالي الأرباح/الخسائر الموحدة", f"${total_combined_pl:+,.2f}")

  st.divider()

  df_summary = pd.DataFrame(summary_data)
  st.dataframe(df_summary, use_container_width=True)

with tabs[1]:
  render_account_dashboard(
      "الحساب الأول ($1000)", ACCOUNTS["الحساب الأول ($1000)"]
  )

with tabs[2]:
  render_account_dashboard(
      "الحساب الثاني - bot2 ($2000)", ACCOUNTS["الحساب الثاني - bot2 ($2000)"]
  )

with tabs[3]:
  render_account_dashboard(
      "الحساب الثاني - bot_account2 ($2000)",
      ACCOUNTS["الحساب الثاني - bot_account2 ($2000)"],
  )

# --- التحديث اللحظي كل 10 ثوانٍ ---
if auto_refresh:
  time.sleep(10)
  st.rerun()
