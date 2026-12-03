from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Digital Wallet & Bank Transfer Reliability Monitor",
    page_icon="💳",
    layout="wide",
)

DATA_PATH = Path(__file__).parent / "transactions_data.csv"


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["hour"] = df["hour"].astype(int)
    df["amount"] = df["amount"].astype(float)
    df["latency_ms"] = df["latency_ms"].astype(int)
    return df


if not DATA_PATH.exists():
    st.error("ملف transactions_data.csv غير موجود. شغّلي generate_data.py أولاً.")
    st.stop()

df = load_data(DATA_PATH)

st.title("Digital Wallet & Bank Transfer Reliability Monitor")
st.caption("مراقبة موثوقية التحويلات البنكية والمحافظ الرقمية، زمن الاستجابة، ورموز الأخطاء")

# فلاتر الشريط الجانبي
st.sidebar.header("فلاتر التحليل")

platforms = st.sidebar.multiselect(
    "المنصة (Platform)",
    options=sorted(df["platform"].unique()),
    default=sorted(df["platform"].unique()),
)

channels = st.sidebar.multiselect(
    "القناة (Channel)",
    options=sorted(df["channel"].unique()),
    default=sorted(df["channel"].unique()),
)

providers = st.sidebar.multiselect(
    "مزوّد الخدمة (Provider)",
    options=sorted(df["provider"].unique()),
    default=sorted(df["provider"].unique()),
)

statuses = st.sidebar.multiselect(
    "حالة المعاملة (Status)",
    options=["Success", "Stuck / Pending", "Failed"],
    default=["Success", "Stuck / Pending", "Failed"],
)

hour_range = st.sidebar.slider(
    "نطاق الساعات (Hour)",
    min_value=0,
    max_value=23,
    value=(0, 23),
)

filtered_df = df[
    df["platform"].isin(platforms)
    & df["channel"].isin(channels)
    & df["provider"].isin(providers)
    & df["status"].isin(statuses)
    & (df["hour"] >= hour_range[0])
    & (df["hour"] <= hour_range[1])
].copy()

if filtered_df.empty:
    st.warning("لا توجد معاملات مطابقة للفلاتر المختارة.")
    st.stop()

# مؤشرات الأداء الرئيسية (KPIs)
total_tx = len(filtered_df)
success_rate = (filtered_df["status"] == "Success").mean() * 100
fail_pending_rate = (filtered_df["status"] != "Success").mean() * 100
avg_latency = filtered_df["latency_ms"].mean()
total_volume = filtered_df["amount"].sum()
at_risk_volume = filtered_df.loc[filtered_df["status"] != "Success", "amount"].sum()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("إجمالي المعاملات", f"{total_tx:,}")
k2.metric("نسبة النجاح", f"{success_rate:.1f}%")
k3.metric("تعثر أو فشل", f"{fail_pending_rate:.1f}%")
k4.metric("متوسط زمن الاستجابة", f"{avg_latency:,.0f} ms")
k5.metric("إجمالي القيمة", f"${total_volume:,.2f}", delta=f"معرّض للخطر: ${at_risk_volume:,.2f}", delta_color="inverse")

st.divider()

# الصف الأول من الرسوم البيانية
col1, col2 = st.columns(2)

with col1:
    st.subheader("معدل الفشل والتعثر حسب الساعة")
    hourly_stats = (
        filtered_df.assign(is_issue=filtered_df["status"] != "Success")
        .groupby("hour", as_index=False)["is_issue"]
        .mean()
    )
    hourly_stats["issue_rate_pct"] = hourly_stats["is_issue"] * 100
    fig_hour = px.line(
        hourly_stats,
        x="hour",
        y="issue_rate_pct",
        markers=True,
        labels={"hour": "الساعة (0-23)", "issue_rate_pct": "نسبة التعثر/الفشل (%)"},
    )
    fig_hour.update_layout(xaxis=dict(dtick=2), height=340)
    st.plotly_chart(fig_hour, use_container_width=True)

with col2:
    st.subheader("توزيع حالات المعاملات حسب مزوّد الخدمة")
    prov_status = (
        filtered_df.groupby(["provider", "status"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )
    fig_prov = px.bar(
        prov_status,
        x="provider",
        y="count",
        color="status",
        barmode="group",
        labels={"provider": "مزوّد الخدمة", "count": "عدد المعاملات", "status": "الحالة"},
    )
    fig_prov.update_layout(height=340)
    st.plotly_chart(fig_prov, use_container_width=True)

# الصف الثاني من الرسوم البيانية (تحليلات إضافية)
col3, col4 = st.columns(2)

with col3:
    st.subheader("أكثر رموز الأخطاء تكراراً (باستثناء النجاح)")
    err_df = filtered_df[filtered_df["status"] != "Success"]
    if not err_df.empty:
        err_counts = (
            err_df.groupby(["error_code", "failure_reason"], as_index=False)
            .size()
            .rename(columns={"size": "count"})
            .sort_values("count", ascending=True)
        )
        fig_err = px.bar(
            err_counts,
            x="count",
            y="error_code",
            color="failure_reason",
            orientation="h",
            labels={"count": "عدد المعاملات", "error_code": "رمز الخطأ", "failure_reason": "سبب الفشل"},
        )
        fig_err.update_layout(height=340)
        st.plotly_chart(fig_err, use_container_width=True)
    else:
        st.info("لا توجد معاملات متعثرة أو فاشلة ضمن الفلاتر الحالية.")

with col4:
    st.subheader("توزيع قيمة المعاملات حسب القناة")
    fig_amt = px.box(
        filtered_df,
        x="channel",
        y="amount",
        color="channel",
        labels={"channel": "القناة", "amount": "قيمة المعاملة (USD)"},
    )
    fig_amt.update_layout(showlegend=False, height=340)
    st.plotly_chart(fig_amt, use_container_width=True)

st.divider()

# جدول البيانات وزر التصدير
st.subheader("سجل المعاملات المفلترة")
csv_bytes = filtered_df.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    label="⬇️ تحميل البيانات المفلترة (CSV)",
    data=csv_bytes,
    file_name="filtered_transactions.csv",
    mime="text/csv",
)

st.dataframe(filtered_df, use_container_width=True, hide_index=True)

