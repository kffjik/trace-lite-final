import html
import io
from datetime import date, timedelta

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from bonus import explain, communities, crypto_links
from risk import load, score, accounts, results, W


st.set_page_config(
    page_title="TRACE Lite | Financial Intelligence",
    page_icon="🔎",
    layout="wide"
)

# =========================
# DESIGN SYSTEM
# =========================

st.markdown("""
<style>
.stApp {
    background: #0b1020;
    color: #e8edf7;
}
[data-testid="stHeader"] {
    background: #0b1020;
}
[data-testid="stSidebar"] {
    background: #10182a;
}
.hero {
    background: linear-gradient(120deg,#101c35,#243c70,#542e82);
    padding: 30px;
    border-radius: 18px;
    border: 1px solid #35466d;
    margin-bottom: 22px;
}
.hero h1 {
    color: white;
    font-size: 38px;
    margin: 0;
}
.hero p {
    color: #c3cde0;
    margin-bottom: 0;
}
[data-testid="stMetric"] {
    background: #141e33;
    border: 1px solid #293957;
    border-radius: 14px;
    padding: 16px;
}
[data-testid="stMetricValue"] {
    color: #ffffff;
}
.panel {
    background: #141e33;
    padding: 18px;
    border: 1px solid #293957;
    border-radius: 14px;
    margin-bottom: 12px;
}
.alert {
    background: #251a2b;
    border-left: 5px solid #ef5350;
    border-radius: 10px;
    padding: 14px;
    margin-bottom: 10px;
}
.tag {
    display: inline-block;
    background: #25375a;
    color: #b8d2ff;
    padding: 5px 10px;
    border-radius: 20px;
    font-size: 12px;
}
hr {
    border-color: #26334c;
}
.stButton button {
    border-radius: 9px;
    border: 1px solid #4566a0;
}
</style>

<div class="hero">
    <h1>🔎 TRACE Lite</h1>
    <p>Financial Intelligence & Transaction Analysis</p>
    <p>Follow the money. Understand the risk.</p>
</div>
""", unsafe_allow_html=True)


# =========================
# DATA UPLOAD
# =========================

with st.expander("How TRACE calculates risk"):
    st.write(
        "Risk score is based on detected transaction patterns. "
        "It is an analytical indicator, not proof of wrongdoing."
    )

    names = {
        "drop": "Mass collection",
        "cycle": "Circular transfers",
        "split": "Split and collect",
        "amount": "Large amount",
        "transit": "Rapid transit",
        "series": "Repeated amounts",
        "night": "Night activity",
        "burst": "Transaction burst",
        "fanin": "Multiple senders",
        "new": "New account",
        "threshold": "Near-threshold amount"
    }

    st.table([
        {"Indicator": names.get(k, k), "Points": v}
        for k, v in sorted(W.items(), key=lambda x: -x[1])
    ])

file = st.file_uploader("Upload transaction CSV", type="csv")

if file is None:
    st.info("Upload a CSV file to start your investigation.")
    st.stop()

try:
    df, chains = score(load(file))
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    acc = accounts(df)

except Exception as e:
    st.error(f"Could not process the file: {e}")
    st.stop()

if df.empty:
    st.warning("The uploaded file contains no transactions.")
    st.stop()


# =========================
# CONSTANTS
# =========================

RU = {
    "transaction_id": "Transaction ID",
    "timestamp": "Date and time",
    "sender_account": "Sender",
    "receiver_account": "Receiver",
    "amount": "Amount",
    "channel": "Channel",
    "city": "City",
    "sender_account_age_days": "Account age",
    "account": "Account",
    "risk_score": "Risk score",
    "level": "Risk level",
    "reasons": "Detected indicators"
}

def dark(fig, height=350):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#141e33",
        plot_bgcolor="#141e33",
        height=height,
        margin=dict(l=15, r=15, t=50, b=15)
    )
    return fig


def risk_color(value):
    if value >= 70:
        return "#ef5350"
    if value >= 40:
        return "#f59e0b"
    return "#22c55e"


def account_transactions(account):
    return df[
        (df.sender_account == account) |
        (df.receiver_account == account)
    ].sort_values("timestamp")


# =========================
# NAVIGATION
# =========================

st.sidebar.title("🔎 TRACE Lite")
st.sidebar.caption("Financial Intelligence Platform")

page = st.sidebar.radio(
    "Navigation",
    [
        "🏠 Dashboard",
        "🔍 Advanced Search",
        "🛡️ Smart Investigation",
        "📈 Transaction Timeline",
        "🕸️ Network Intelligence",
        "📄 Investigation Report",
        "🪙 Crypto Analysis"
    ],
    label_visibility="collapsed"
)

st.sidebar.divider()
st.sidebar.metric("Transactions", len(df))
st.sidebar.metric("Accounts", len(acc))

st.sidebar.caption("TRACE Lite | Analytical decision support")


# =========================
# 1. DASHBOARD
# =========================

if page == "🏠 Dashboard":

    st.title("Financial Overview")
    st.caption("Overview of uploaded transaction activity.")

    high = int((df.risk_score >= 70).sum())
    medium = int(df.risk_score.between(40, 69).sum())
    low = int((df.risk_score < 40).sum())

    a, b, c, d = st.columns(4)

    a.metric("Transactions", len(df))
    b.metric("Accounts", len(acc))
    c.metric("High-risk alerts", high)
    d.metric("Total amount", f"{df.amount.sum():,.0f} ₸")

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Risk distribution")

        fig = go.Figure(go.Pie(
            labels=["High", "Medium", "Low"],
            values=[high, medium, low],
            hole=0.65,
            marker_colors=["#ef5350", "#f59e0b", "#22c55e"]
        ))

        st.plotly_chart(dark(fig), use_container_width=True)

    with right:
        st.subheader("Transaction activity")

        daily = df.dropna(subset=["timestamp"]).groupby(
            df.dropna(subset=["timestamp"])["timestamp"].dt.date
        ).size()

        fig = go.Figure(go.Scatter(
            x=daily.index,
            y=daily.values,
            mode="lines+markers",
            fill="tozeroy",
            line=dict(color="#818cf8", width=3)
        ))

        fig.update_layout(title="Transactions per day")
        st.plotly_chart(dark(fig), use_container_width=True)

    st.divider()
    st.subheader("Latest transactions")

    st.dataframe(
        df.sort_values("timestamp", ascending=False).head(15),
        hide_index=True,
        use_container_width=True,
        column_config=RU
    )

    st.subheader("Highest risk transactions")

    hot = df[df.risk_score >= 70].sort_values(
        "risk_score", ascending=False
    ).head(5)

    if hot.empty:
        st.success("No high-risk transactions detected.")
    else:
        for r in hot.itertuples():
            st.markdown(
                f"""
                <div class="alert">
                <b>{html.escape(str(r.sender_account))} →
                {html.escape(str(r.receiver_account))}</b>
                <br>
                Risk score: {r.risk_score}/100
                <br>
                <small>{html.escape(str(r.reasons))}</small>
                </div>
                """,
                unsafe_allow_html=True
            )


# =========================
# 2. ADVANCED SEARCH
# =========================

elif page == "🔍 Advanced Search":

    st.title("Advanced Search")
    st.caption("Find transactions using multiple parameters.")

    c1, c2 = st.columns(2)

    with c1:
        sender = st.text_input("Sender account")

        amount_min = float(df.amount.min())
        amount_max = float(df.amount.max())

        min_amount, max_amount = st.slider(
            "Amount range (₸)",
            min_value=amount_min,
            max_value=max(amount_max, amount_min + 1),
            value=(amount_min, amount_max)
        )

    with c2:
        receiver = st.text_input("Receiver account")

        risk_filter = st.multiselect(
            "Risk level",
            ["низкий", "средний", "высокий"],
            default=["низкий", "средний", "высокий"]
        )

    valid_dates = df.timestamp.dropna()

    if not valid_dates.empty:
        date_range = st.date_input(
            "Transaction date range",
            value=(
                valid_dates.min().date(),
                valid_dates.max().date()
            )
        )
    else:
        date_range = None

    filtered = df.copy()

    if sender:
        filtered = filtered[
            filtered.sender_account.astype(str).str.contains(
                sender, case=False, na=False
            )
        ]

    if receiver:
        filtered = filtered[
            filtered.receiver_account.astype(str).str.contains(
                receiver, case=False, na=False
            )
        ]

    filtered = filtered[
        filtered.amount.between(min_amount, max_amount)
    ]

    filtered = filtered[filtered.level.isin(risk_filter)]

    if date_range and len(date_range) == 2:
        start, end = date_range
        filtered = filtered[
            filtered.timestamp.dt.date.between(start, end)
        ]

    st.divider()

    a, b, c = st.columns(3)
    a.metric("Matching transactions", len(filtered))
    b.metric("Total amount", f"{filtered.amount.sum():,.0f} ₸")
    c.metric(
        "High-risk matches",
        int((filtered.risk_score >= 70).sum())
    )

    st.dataframe(
        filtered.sort_values("risk_score", ascending=False),
        hide_index=True,
        use_container_width=True,
        column_config=RU
    )

    st.download_button(
        "Download search results",
        results(filtered),
        "search_results.csv",
        "text/csv"
    )


# =========================
# 3. SMART INVESTIGATION
# =========================

elif page == "🛡️ Smart Investigation":

    st.title("Smart Investigation")
    st.caption("Detailed analysis of a selected transaction.")

    transaction_ids = df.transaction_id.astype(str).tolist()

    selected_id = st.selectbox(
        "Select transaction",
        transaction_ids
    )

    row = df[
        df.transaction_id.astype(str) == selected_id
    ].iloc[0]

    score_value = int(row.risk_score)

    st.divider()

    a, b, c = st.columns(3)

    a.metric("Risk score", f"{score_value}/100")
    b.metric("Risk level", str(row.level))
    c.metric("Amount", f"{row.amount:,.0f} ₸")

    st.subheader("Transaction details")

    x, y = st.columns(2)

    with x:
        st.markdown("**Sender**")
        st.write(row.sender_account)

        st.markdown("**Receiver**")
        st.write(row.receiver_account)

    with y:
        st.markdown("**Date and time**")
        st.write(str(row.timestamp))

        st.markdown("**Transaction ID**")
        st.write(selected_id)

    st.divider()

    st.subheader("Detected indicators")

    if pd.isna(row.reasons) or not str(row.reasons).strip():
        st.info("No specific indicators were recorded.")
    else:
        st.warning(str(row.reasons))

    st.subheader("Investigation explanation")

    st.write(
        "The following assessment is based on the existing "
        "TRACE Lite risk-scoring model."
    )

    if st.button("Generate analysis", type="primary"):

        if score_value >= 70:
            st.error(
                "High-priority review: multiple risk indicators "
                "may require additional examination."
            )
        elif score_value >= 40:
            st.warning(
                "Further review may be useful. "
                "The transaction has some detected risk indicators."
            )
        else:
            st.success(
                "Low model-assessed risk. "
                "This does not guarantee that the transaction is legitimate."
            )

        st.write("Recorded reasons:")
        st.write(row.reasons)

    st.divider()

    st.subheader("Related transactions")

    related = df[
        (df.sender_account == row.sender_account) |
        (df.receiver_account == row.sender_account) |
        (df.sender_account == row.receiver_account) |
        (df.receiver_account == row.receiver_account)
    ]

    st.dataframe(
        related,
        hide_index=True,
        use_container_width=True,
        column_config=RU
    )

    if st.button("Explain sender account"):
        st.info(explain(df, row.sender_account, chains))


# =========================
# 4. TRANSACTION TIMELINE
# =========================

elif page == "📈 Transaction Timeline":

    st.title("Transaction Timeline")
    st.caption("Chronological account activity.")

    selected_account = st.selectbox(
        "Select account",
        acc.account.tolist()
    )

    history = account_transactions(selected_account)

    st.divider()

    sent = history[
        history.sender_account == selected_account
    ]

    received = history[
        history.receiver_account == selected_account
    ]

    a, b, c = st.columns(3)

    a.metric("Total operations", len(history))
    b.metric("Money sent", f"{sent.amount.sum():,.0f} ₸")
    c.metric("Money received", f"{received.amount.sum():,.0f} ₸")

    st.subheader("Activity over time")

    timeline = history.dropna(subset=["timestamp"]).copy()

    if not timeline.empty:

        timeline["direction"] = timeline.apply(
            lambda r: "Sent" if r.sender_account == selected_account
            else "Received",
            axis=1
        )

        daily = timeline.groupby([
            timeline.timestamp.dt.date,
            "direction"
        ]).amount.sum().unstack(fill_value=0)

        fig = go.Figure()

        for direction, color in [
            ("Received", "#22c55e"),
            ("Sent", "#ef5350")
        ]:
            if direction in daily.columns:
                fig.add_trace(go.Bar(
                    x=daily.index,
                    y=daily[direction],
                    name=direction,
                    marker_color=color
                ))

        fig.update_layout(
            barmode="group",
            title="Incoming and outgoing amounts",
            xaxis_title="Date",
            yaxis_title="Amount (₸)"
        )

        st.plotly_chart(dark(fig, 400), use_container_width=True)

    st.subheader("Transaction history")

    st.dataframe(
        history,
        hide_index=True,
        use_container_width=True,
        column_config=RU
    )


# =========================
# 5. NETWORK INTELLIGENCE
# =========================

elif page == "🕸️ Network Intelligence":

    st.title("Network Intelligence")
    st.caption("Explore connections between financial accounts.")

    pick = st.selectbox(
        "Select central account",
        acc.account.tolist()
    )

    hops = st.radio(
        "Connection depth",
        [1, 2],
        horizontal=True
    )

    full = nx.DiGraph()

    for r in df.itertuples():
        full.add_edge(r.sender_account, r.receiver_account)

    neighborhood = nx.ego_graph(
        full.to_undirected(),
        pick,
        radius=hops
    )

    g = full.subgraph(neighborhood.nodes).copy()

    pos = nx.spring_layout(g, seed=1)

    risk_map = dict(zip(acc.account, acc.risk_score))

    fig = go.Figure()

    for u, v in g.edges:
        fig.add_annotation(
            x=pos[v][0],
            y=pos[v][1],
            ax=pos[u][0],
            ay=pos[u][1],
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowcolor="#64748b",
            arrowwidth=1
        )

    nodes = list(g.nodes)

    fig.add_trace(go.Scatter(
        x=[pos[n][0] for n in nodes],
        y=[pos[n][1] for n in nodes],
        mode="markers+text",
        text=[str(n) for n in nodes],
        textposition="top center",
        hovertext=[
            f"Account: {n}<br>Risk: {risk_map.get(n, 0)}"
            for n in nodes
        ],
        hoverinfo="text",
        marker=dict(
            size=[30 if n == pick else 19 for n in nodes],
            color=[
                risk_color(risk_map.get(n, 0))
                for n in nodes
            ],
            line=dict(width=2, color="white")
        )
    ))

    fig.update_layout(
        height=600,
        paper_bgcolor="#141e33",
        plot_bgcolor="#141e33",
        showlegend=False,
        xaxis_visible=False,
        yaxis_visible=False
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Account investigation")

    row = acc[acc.account == pick].iloc[0]

    st.metric("Account risk score", int(row.risk_score))
    st.write("Risk level:", row.level)
    st.write("Recorded indicators:", row.reasons)

    mine = account_transactions(pick)

    st.dataframe(
        mine,
        hide_index=True,
        use_container_width=True,
        column_config=RU
    )

    if st.button("Explain this account"):
        st.info(explain(df, pick, chains))

    st.subheader("Connected transaction chains")

    found_chains = [ch for ch in chains if pick in ch]

    if found_chains:
        for chain in found_chains:
            st.write(" → ".join(map(str, chain)))
    else:
        st.info("No recorded chains involving this account.")

    st.subheader("Account communities")

    st.dataframe(
        communities(df),
        hide_index=True,
        use_container_width=True,
        column_config=RU
    )


# =========================
# 6. INVESTIGATION REPORT
# =========================

elif page == "📄 Investigation Report":

    st.title("Investigation Report")
    st.caption("Prepare a structured report for analyst review.")

    selected_account = st.selectbox(
        "Account for investigation",
        acc.account.tolist(),
        key="report_account"
    )

    history = account_transactions(selected_account)

    account_row = acc[
        acc.account == selected_account
    ].iloc[0]

    high = history[history.risk_score >= 70]

    st.divider()

    a, b, c = st.columns(3)

    a.metric("Operations", len(history))
    b.metric("High-risk operations", len(high))
    c.metric("Total amount", f"{history.amount.sum():,.0f} ₸")

    st.subheader("Executive summary")

    st.markdown(f"""
    **Account:** {selected_account}

    **Risk score:** {account_row.risk_score}/100

    **Risk level:** {account_row.level}

    **Recorded indicators:** {account_row.reasons}
    """)

    st.subheader("Potential anomalies")

    if high.empty:
        st.success("No high-risk transactions found for this account.")
    else:
        st.dataframe(
            high,
            hide_index=True,
            use_container_width=True,
            column_config=RU
        )

    st.subheader("Complete transaction history")

    st.dataframe(
        history,
        hide_index=True,
        use_container_width=True,
        column_config=RU
    )

    st.download_button(
        "Download investigation CSV",
        history.rename(columns=RU).to_csv(
            index=False
        ).encode("utf-8-sig"),
        f"investigation_{selected_account}.csv",
        "text/csv"
    )

    report_text = f"""
TRACE LITE
INVESTIGATION REPORT

Account: {selected_account}
Risk score: {account_row.risk_score}
Risk level: {account_row.level}

Total operations: {len(history)}
High-risk operations: {len(high)}
Total amount: {history.amount.sum():,.0f} KZT

Recorded indicators:
{account_row.reasons}

This report is generated automatically from uploaded data.
Risk indicators are analytical signals, not proof of wrongdoing.
All findings require human review.
"""

    st.download_button(
        "Download text report",
        report_text.encode("utf-8"),
        f"investigation_{selected_account}.txt",
        "text/plain"
    )


# =========================
# 7. CRYPTO ANALYSIS
# =========================

elif page == "🪙 Crypto Analysis":

    st.title("Crypto Analysis")

    st.write(
        "Upload a second CSV with wallet, amount (in KZT), "
        "and timestamp columns."
    )

    st.info(
        "A possible link is identified when funds arrive at an account "
        "and a wallet records a transfer of 90–100% of that amount "
        "within two hours. A match does not prove that the funds are identical."
    )

    crypto = st.file_uploader(
        "Upload crypto transactions",
        type="csv",
        key="crypto"
    )

    if crypto:

        try:
            links = crypto_links(df, crypto)

            st.metric("Potential links detected", len(links))

            st.dataframe(
                links,
                hide_index=True,
                use_container_width=True
            )

            st.download_button(
                "Download crypto analysis",
                links.to_csv(index=False).encode("utf-8-sig"),
                "crypto_analysis.csv",
                "text/csv"
            )

        except Exception as e:
            st.error(f"Could not analyze crypto data: {e}")


# =========================
# FOOTER
# =========================

st.divider()

st.caption(
    "TRACE Lite | Financial Intelligence Platform | "
    "Risk scores are decision-support indicators. "
    "Final conclusions require human verification."
)
