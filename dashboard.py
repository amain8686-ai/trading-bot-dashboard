from io import StringIO
import re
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
st.markdown(
    """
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
""",
    unsafe_allow_html=True,
)

col_head1, col_head2 = st.columns([3, 1])
with col_head1:
  st.title("💰 منصة إدارة المحافظ الآلية")
  st.caption("مركز التحكم والرقابة اللحظية على بوتات التداول")
with col_head2:
  auto_refresh = st.toggle("⏱️ تحديث تلقائي (10 ثوانٍ)", value=False)

# --- تعريف بيانات الحسابات ومفاتيح الربط وجداول السجلات السحابية ---
ACCOUNTS = {
    "الحساب الأول ($1000)": {
        "API_KEY": "PKUT4C6CI4VVAHPYU7GA74FOMB",
        "SECRET_KEY": "BfedKiSscrEduLg5vr4PmQZs7WC7bdqBwB7FihAb52Nu",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "https://docs.google.com/spreadsheets/d/1-cHemGWEhpangjIRDlle0QrS_hbmVpA3F2l2cIOJlug/export?format=csv",
        "WEBHOOK_URL": "https://script.google.com/macros/s/AKfycbw65tY92DG0sZvLoQDZ__wbqrR6pXFE0jJMSB3hDRXu6hagImXxJM66HFmS9T3U8R1f/exec",
    },
    "الحساب الثاني - bot2 ($2000)": {
        "API_KEY": "PKHFNJDQC26HGBWQFO73Y7HDSY",
        "SECRET_KEY": "36eRTiJbWcXwL3KtVVV6r8Ffwv1qbHH22sPukDmZi8DM",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "https://docs.google.com/spreadsheets/d/19vWt12gBetvjr5lfo6JnJ-m4-IoXDQ7bWFP0VXUc4AA/export?format=csv",
        "WEBHOOK_URL": "",
    },
    "الحساب الثاني - bot_account2 ($2000)": {
        "API_KEY": "PKLH6GLYVFCPPTCJHVQSKCLLZZ",
        "SECRET_KEY": "CWECUP7EUZQ53VTwTgmPoYCdEcwu9kwMJNnim7ZcQ14A",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "https://docs.google.com/spreadsheets/d/1Snj3Y-NDVf7quCEgTRelQ3LBmBR5J1hqwgd0RVe7UgM/export?format=csv",
        "WEBHOOK_URL": "",
    },
    "الحساب الثاني - bot22 ($1000)": {
        "API_KEY": "PKTZJVALDFGKCH5XDJL2HUFSVI",
        "SECRET_KEY": "EWZCVnAoXTYuWqsozzTCuMqHbJHGBykGpZZ8vpzhkBgr",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "",
        "WEBHOOK_URL": "",
    },
    "الحساب الثاني - bot23 ($2000)": {
        "API_KEY": "PKHYXVSLBBAERI36NKOLIYFMSF",
        "SECRET_KEY": "7zFRnzkXdfQwzxmjMTJpBZY8iPuL3GNwJgDRmQUWr1D2",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "",
        "WEBHOOK_URL": "",
    },
    "الحساب الثاني - bot24 ($2000)": {
        "API_KEY": "PKBXYOEOPKWAGHQ7XPV3DPQTN7",
        "SECRET_KEY": "9LykXzdHmGQ4wzrvoVpoqxboatXfnpuXymLgLQyzvUrM",
        "BASE_URL": "https://paper-api.alpaca.markets",
        "SHEET_CSV_URL": "",
        "WEBHOOK_URL": "",
    },
}


def extract_sheet_edit_url(sheet_url: str) -> str:
  match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", sheet_url or "")
  if match:
    return f"https://docs.google.com/spreadsheets/d/{match.group(1)}/edit"
  return sheet_url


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


@st.cache_data(ttl=15)
def fetch_live_price_for_symbol(
    api_key: str, secret_key: str, base_url: str, symbol: str
):
  sym = (symbol or "").strip().upper()
  if not sym or not sym.isalpha():
    return None
  try:
    client = get_alpaca_client_cached(api_key, secret_key, base_url)
    trade = client.get_latest_trade(sym)
    px = getattr(trade, "price", None)
    if px is not None and float(px) > 0:
      return float(px)
  except Exception:
    pass
  return None


def _is_header_like_row(values) -> bool:
  known_headers = {
      "trade_id",
      "timestamp",
      "entry_timestamp",
      "symbol",
      "exchange",
      "action",
      "side",
      "qty",
      "entry_price",
      "exit_price",
      "gross_pnl_usd",
      "fees_usd",
      "net_pnl_usd",
      "pnl_pct",
      "win_loss",
      "details",
  }
  cleaned = {str(v).strip().lower() for v in values if str(v).strip()}
  return len(cleaned.intersection(known_headers)) >= 2


def _parse_csv_safely(source) -> pd.DataFrame:
  try:
    df = pd.read_csv(source, on_bad_lines="skip")
  except Exception:
    if hasattr(source, "seek"):
      source.seek(0)
    df = pd.read_csv(
        source,
        sep=None,
        engine="python",
        on_bad_lines="skip",
    )

  if df.empty and len(df.columns) > 0:
    if not _is_header_like_row(df.columns):
      if hasattr(source, "seek"):
        source.seek(0)
      try:
        raw_df = pd.read_csv(source, header=None, on_bad_lines="skip")
      except Exception:
        if hasattr(source, "seek"):
          source.seek(0)
        raw_df = pd.read_csv(
            source, header=None, sep=None, engine="python", on_bad_lines="skip"
        )
      if not raw_df.empty:
        raw_df.columns = [f"العمود {i + 1}" for i in range(len(raw_df.columns))]
        return raw_df

  return df


def fetch_sheet_raw_and_df(sheet_url: str):
  url = sheet_url.strip()
  resp = requests.get(url, timeout=15)
  resp.raise_for_status()
  text = resp.text.strip()

  if not text:
    return resp.status_code, 0, pd.DataFrame()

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
          df = pd.DataFrame(data[key])
          return resp.status_code, len(text), df
    df = pd.DataFrame(data)
    return resp.status_code, len(text), df

  df = _parse_csv_safely(StringIO(text))
  return resp.status_code, len(text), df


@st.cache_data(ttl=10)
def load_sheet_csv(sheet_url: str) -> pd.DataFrame:
  _, _, df = fetch_sheet_raw_and_df(sheet_url)
  return df


def _to_float_clean(val):
  if val is None or (isinstance(val, float) and pd.isna(val)):
    return None
  s = str(val).strip().replace("$", "").replace("%", "").replace("+", "")
  if not s:
    return None
  if "," in s and "." not in s:
    s = s.replace(",", ".")
  else:
    s = s.replace(",", "")
  try:
    return float(s)
  except Exception:
    return None


def format_logs_custom_columns(
    df_logs: pd.DataFrame, acc_data: dict, live_prices: dict = None
) -> pd.DataFrame:
  live_prices = dict(live_prices or {})
  rows = []

  for _, r in df_logs.iterrows():
    cols = list(df_logs.columns)
    lower_map = {str(c).strip().lower(): c for c in cols}

    # التاريخ
    date_val = ""
    for k in ("timestamp", "entry_timestamp", "date", "العمود 1"):
      if k in lower_map and pd.notna(r[lower_map[k]]):
        date_val = str(r[lower_map[k]]).strip()
        break
    if not date_val and len(cols) >= 1:
      date_val = str(r[cols[0]]).strip()

    # اسم الشركة
    symbol_val = ""
    for k in ("symbol", "ticker", "العمود 2"):
      if k in lower_map and pd.notna(r[lower_map[k]]):
        symbol_val = str(r[lower_map[k]]).strip()
        break
    if not symbol_val and len(cols) >= 2:
      symbol_val = str(r[cols[1]]).strip()

    # الكمية (في الشيت الحالي: العمود 5)
    qty_val = None
    for k in ("qty", "quantity", "العمود 5"):
      if k in lower_map:
        qty_val = _to_float_clean(r[lower_map[k]])
        if qty_val is not None:
          break
    if qty_val is None and len(cols) >= 5:
      qty_val = _to_float_clean(r[cols[4]])

    # سعر الدخول (في الشيت الحالي: العمود 6)
    entry_val = None
    for k in ("entry_price", "price", "العمود 6"):
      if k in lower_map:
        entry_val = _to_float_clean(r[lower_map[k]])
        if entry_val is not None:
          break
    if entry_val is None and len(cols) >= 6:
      entry_val = _to_float_clean(r[cols[5]])

    # السعر اللحظي
    sym_upper = symbol_val.upper()
    cur_px = live_prices.get(sym_upper)
    if cur_px is None and sym_upper:
      fetched_px = fetch_live_price_for_symbol(
          acc_data["API_KEY"],
          acc_data["SECRET_KEY"],
          acc_data["BASE_URL"],
          sym_upper,
      )
      if fetched_px is not None:
        cur_px = fetched_px
        live_prices[sym_upper] = cur_px
    if cur_px is None:
      cur_px = entry_val if entry_val is not None else 0.0

    # الربح والخسارة والنسبة
    pnl_val = None
    for k in ("net_pnl_usd", "gross_pnl_usd", "pnl", "profit"):
      if k in lower_map:
        pnl_val = _to_float_clean(r[lower_map[k]])
        if pnl_val is not None:
          break

    pnl_pct_val = None
    for k in ("pnl_pct", "profit_pct", "return_pct"):
      if k in lower_map:
        pnl_pct_val = _to_float_clean(r[lower_map[k]])
        if pnl_pct_val is not None:
          break

    if entry_val and entry_val > 0 and qty_val:
      if pnl_val is None:
        pnl_val = (cur_px - entry_val) * qty_val
      if pnl_pct_val is None:
        pnl_pct_val = ((cur_px - entry_val) / entry_val) * 100.0

    rows.append({
        "التاريخ": date_val,
        "اسم الشركة": symbol_val,
        "الكمية": (
            int(qty_val)
            if qty_val is not None and qty_val.is_integer()
            else (qty_val if qty_val is not None else 0)
        ),
        "سعر الدخول": entry_val if entry_val is not None else 0.0,
        "السعر اللحظي": cur_px,
        "الربح والخسارة": pnl_val if pnl_val is not None else 0.0,
        "نسبة الربح أو الخسارة": (
            pnl_pct_val if pnl_pct_val is not None else 0.0
        ),
    })

  return pd.DataFrame(rows)


def color_pnl(val):
  if isinstance(val, (int, float)):
    if val > 0:
      return "color: #10b981; font-weight: bold;"
    elif val < 0:
      return "color: #ef4444; font-weight: bold;"
  return "color: #c9d1d9;"


def render_sheet_section(
    account_name: str, acc_data: dict, live_prices: dict = None
):
  sheet_url = (acc_data.get("SHEET_CSV_URL") or "").strip()
  webhook_url = (acc_data.get("WEBHOOK_URL") or "").strip()

  st.divider()
  col_title, col_btn = st.columns([4, 1])
  with col_title:
    st.subheader("📑 سجل العمليات والتنفيذ (من Google Sheets)")
  with col_btn:
    if st.button("🔄 تحديث السجل", key=f"refresh_{account_name}"):
      load_sheet_csv.clear()
      fetch_live_price_for_symbol.clear()
      st.rerun()

  if not sheet_url:
    st.info(
        "لم يتم ربط رابط Google Sheets (`SHEET_CSV_URL`) لهذا الحساب بعد."
    )
    return

  edit_url = extract_sheet_edit_url(sheet_url)

  try:
    df_logs = load_sheet_csv(sheet_url)
    if not df_logs.empty:
      formatted_logs = format_logs_custom_columns(
          df_logs.tail(20), acc_data=acc_data, live_prices=live_prices
      )
      st.caption(
          f"إجمالي السجلات المتاحة: {len(df_logs)} — عرض آخر 20 عملية"
      )
      styled_logs = formatted_logs.style.map(
          color_pnl, subset=["الربح والخسارة", "نسبة الربح أو الخسارة"]
      ).format({
          "سعر الدخول": "${:.2f}",
          "السعر اللحظي": "${:.2f}",
          "الربح والخسارة": "${:+.2f}",
          "نسبة الربح أو الخسارة": "{:+.2f}%",
      })
      st.dataframe(styled_logs, use_container_width=True)
    else:
      st.warning(
          "ملف جوجل شيت فارغ حالياً — لا توجد صفوف بيانات في رابط التصدير"
          " المرتبط بهذا الحساب."
      )
  except Exception as e:
    st.warning(f"تعذر قراءة بيانات جدول جوجل شيت.\nالسبب: {e}")

  with st.expander("🔍 فحص حالة رابط الشيت والاتصال"):
    st.markdown(f"- **فتح ملف Google Sheets مباشرة:** [اضغطي هنا]({edit_url})")
    st.code(sheet_url, language="text")
    if webhook_url:
      st.caption("رابط Webhook المرتبط بالبوت:")
      st.code(webhook_url, language="text")

    if st.button("اختبار جلب الرابط الآن", key=f"diag_{account_name}"):
      try:
        status_code, char_len, diag_df = fetch_sheet_raw_and_df(sheet_url)
        st.success(
            f"حالة الاتصال: HTTP {status_code} | حجم البيانات المستلمة:"
            f" {char_len} حرف | عدد الصفوف: {len(diag_df)} | عدد الأعمدة:"
            f" {len(diag_df.columns)}"
        )
        if not diag_df.empty:
          st.dataframe(diag_df.head(5), use_container_width=True)
      except Exception as diag_err:
        st.error(f"فشل اختبار الرابط: {diag_err}")


def render_account_dashboard(account_name, acc_data):
  live_prices = {}
  api = get_alpaca_client(acc_data)
  if api:
    try:
      account_info = api.get_account()
      equity = float(account_info.equity)
      cash = float(account_info.cash)
      buying_power = float(account_info.buying_power)

      positions = api.list_positions()
      total_unrealized_pl = (
          sum(float(p.unrealized_pl) for p in positions) if positions else 0.0
      )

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
          cur_price = float(p.current_price)
          live_prices[str(p.symbol).upper()] = cur_price
          total_cost = qty * entry_price
          unrealized_pl = float(p.unrealized_pl)
          unrealized_plpc = float(p.unrealized_plpc) * 100

          pos_list.append({
              "الرمز": p.symbol,
              "الكمية": qty,
              "سعر الدخول": entry_price,
              "مجموع الشراء": total_cost,
              "السعر اللحظي": cur_price,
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
    except Exception as e:
      st.error(f"حدث خطأ أثناء الاتصال بـ Alpaca: {e}")
  else:
    st.error("فشل الاتصال بمنصة التداول لهذا الحساب.")

  render_sheet_section(account_name, acc_data, live_prices=live_prices)


account_names = list(ACCOUNTS.keys())
tab_labels = ["🏛️ النظرة الشاملة"] + [f"💼 {name}" for name in account_names]
tabs = st.tabs(tab_labels)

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
        acc_pl = (
            sum(float(p.unrealized_pl) for p in positions) if positions else 0.0
        )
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
  st.dataframe(pd.DataFrame(summary_data), use_container_width=True)

for idx, name in enumerate(account_names, start=1):
  with tabs[idx]:
    render_account_dashboard(name, ACCOUNTS[name])

if auto_refresh:
  time.sleep(10)
  st.rerun()
