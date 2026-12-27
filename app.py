import networkx as nx
import plotly.graph_objects as go
import streamlit as st
from risk import load, score, accounts, results, W

st.set_page_config(page_title="TRACE Lite", layout="wide")
st.markdown("""<style>
.hero{background:linear-gradient(120deg,#2b1055,#7c3aed);color:#fff;padding:24px 28px;border-radius:16px;margin-bottom:16px}
.hero h1{color:#fff;margin:0;padding:0}.hero p{margin:6px 0 0;opacity:.9}
[data-testid="stMetric"]{border:1px solid #7c3aed55;border-left:6px solid #7c3aed;border-radius:12px;padding:12px 16px}
</style>
<div class="hero"><h1>🔎 TRACE Lite</h1><p><b>Follow the money.</b> Риск-скор — подсказка аналитику, а не обвинение. Решение принимает человек.</p></div>""",
            unsafe_allow_html=True)
with st.expander("Как считается риск"):
    st.write("Риск = 3 + баллы найденных признаков, максимум 100. Низкий: 0–39, средний: 40–69, высокий: 70–100.")
    names = {"drop": "Массовый сбор", "cycle": "Деньги по кругу", "split": "Разделил и собрал", "amount": "Крупная сумма",
             "transit": "Транзит за час", "series": "Серия сумм ниже порога", "night": "Ночь", "burst": "Серия за 15 минут",
             "fanin": "5+ отправителей за сутки", "new": "Новый счёт и крупная сумма", "threshold": "Чуть ниже порога"}
    st.table([{"Признак": names[k], "Баллы": v} for k, v in sorted(W.items(), key=lambda x: -x[1])])
file = st.file_uploader("CSV с транзакциями", type="csv")
if not file:
    st.stop()
try:
    df, chains = score(load(file))
except Exception as e:
    st.error(f"Не удалось обработать файл. {e}")
    st.stop()
acc = accounts(df)
t1, t2, t3 = st.tabs(["Данные", "Риски", "Граф"])

with t1:
    a, b, c = st.columns(3)
    a.metric("Транзакций", len(df))
    b.metric("Счетов", len(acc))
    c.metric("Сумма, ₸", f"{df.amount.sum():,.0f}")
    st.dataframe(df.drop(columns=["risk_score", "reasons", "level"]), hide_index=True)

def paint(table):
    color = {"высокий": "#ef444433", "средний": "#f59e0b33", "низкий": "#22c55e22"}
    return table.style.apply(lambda r: [f"background-color: {color[r.level]}"] * len(r), axis=1)

with t2:
    x, y, z = st.columns(3)
    x.metric("🔴 Высокий риск", int((df.risk_score >= 70).sum()))
    y.metric("🟠 Средний риск", int(df.risk_score.between(40, 69).sum()))
    z.metric("🟢 Низкий риск", int((df.risk_score < 40).sum()))
    low = st.slider("Показывать с оценкой от", 0, 100, 70)
    st.subheader("Транзакции")
    cols = ["transaction_id", "risk_score", "level", "reasons", "timestamp", "sender_account", "receiver_account", "amount"]
    st.dataframe(paint(df[df.risk_score >= low].sort_values("risk_score", ascending=False)[cols]), hide_index=True)
    st.subheader("Счета")
    st.dataframe(paint(acc[acc.risk_score >= low]), hide_index=True)
    st.download_button("Скачать results.csv", results(df), "results.csv")

with t3:
    pick = st.selectbox("Счёт (сначала самые рискованные)", acc.account)
    hops = st.radio("Шагов от счёта", [1, 2], horizontal=True)
    full = nx.DiGraph()
    for r in df.itertuples():
        full.add_edge(r.sender_account, r.receiver_account)
    g = full.subgraph(nx.ego_graph(full.to_undirected(), pick, radius=hops).nodes)
    pos = nx.spring_layout(g, seed=1)
    risk = dict(zip(acc.account, acc.risk_score))
    fig = go.Figure()
    for u, v in g.edges:
        fig.add_annotation(x=pos[v][0], y=pos[v][1], ax=pos[u][0], ay=pos[u][1], xref="x", yref="y",
                           axref="x", ayref="y", showarrow=True, arrowhead=3, arrowcolor="gray", standoff=10, text="")
    fig.add_scatter(x=[pos[n][0] for n in g], y=[pos[n][1] for n in g], mode="markers+text",
                    text=list(g), textposition="top center",
                    hovertext=[f"{n}: {risk[n]}" for n in g], hoverinfo="text",
                    marker=dict(size=[28 if n == pick else 18 for n in g],
                                color=["crimson" if risk[n] >= 70 else "orange" if risk[n] >= 40 else "seagreen" for n in g]))
    fig.update_layout(height=600, showlegend=False, xaxis_visible=False, yaxis_visible=False)
    st.plotly_chart(fig)
    row = acc[acc.account == pick].iloc[0]
    st.write(f"**{pick}: {row.risk_score}, {row.level} риск.** {row.reasons}")
    mine = df[(df.sender_account == pick) | (df.receiver_account == pick)]
    st.dataframe(mine[["transaction_id", "timestamp", "sender_account", "receiver_account", "amount", "risk_score"]], hide_index=True)
    st.download_button("Скачать отчёт по счёту", mine.to_csv(index=False), f"report_{pick}.csv")
    if st.checkbox("Отметить для проверки", key=f"check_{pick}"):
        st.info("Счёт отмечен аналитиком (до закрытия страницы).")
    st.subheader("Цепочки посредников")
    for ch in [c for c in chains if pick in c] or chains[:5]:
        st.write(" → ".join(ch))
    if not chains:
        st.write("Цепочки не найдены.")
    st.subheader("Группы рискованных счетов")
    sus = df[df.risk_score >= 70]
    groups = nx.connected_components(nx.from_pandas_edgelist(sus, "sender_account", "receiver_account"))
    for i, grp in enumerate(sorted(groups, key=len, reverse=True)[:5], 1):
        st.write(f"Группа {i}: " + ", ".join(sorted(grp)))
