import html
import networkx as nx
import plotly.graph_objects as go
import streamlit as st
from bonus import explain, communities, crypto_links
from risk import load, score, accounts, results, W

st.set_page_config(page_title="TRACE Lite", layout="wide")
st.markdown("""<style>
.hero{background:linear-gradient(120deg,#2b1055,#7c3aed);color:#fff;padding:24px 28px;border-radius:16px;margin-bottom:16px}
.hero h1{color:#fff;margin:0;padding:0}.hero p{margin:6px 0 0;opacity:.9}
[data-testid="stMetric"]{border:1px solid #7c3aed55;border-left:6px solid #7c3aed;border-radius:12px;padding:12px 16px}
.stApp{background:linear-gradient(180deg,#f3edff 0,#ffffff 420px)}
.hero{background:linear-gradient(120deg,#0f0c29,#5b21b6,#db2777)!important;box-shadow:0 12px 32px #5b21b655}
.stTabs [data-baseweb="tab-list"]{gap:8px}
.stTabs [data-baseweb="tab"]{background:#ede9fe;border-radius:999px;padding:6px 22px}
.stTabs [aria-selected="true"]{background:#7c3aed}.stTabs [aria-selected="true"] p{color:#fff}
.stTabs [data-baseweb="tab-highlight"],.stTabs [data-baseweb="tab-border"]{display:none}
.cards{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.card{flex:1;min-width:160px;color:#fff;border-radius:16px;padding:16px 20px;box-shadow:0 8px 20px #0002}
.card b{display:block;font-size:34px}
.alert{background:#1e1b2e;color:#fff;border-radius:14px;padding:12px 16px;margin-bottom:10px;border-left:8px solid #f43f5e}
.alert span{float:right;background:#f43f5e;border-radius:999px;padding:2px 14px;font-weight:700}
.alert small{color:#c4b5fd}
.stApp{background:#0f0c24!important;color:#ede9fe}
[data-testid="stHeader"]{background:#0f0c24}
[data-testid="stSidebar"]{background:#17132f}
.stApp p,.stApp h1,.stApp h2,.stApp h3,.stApp label,.stApp li,[data-testid="stMetricValue"]{color:#ede9fe}
.hero{background:url('data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA2MDAgMTYwIiBwcmVzZXJ2ZUFzcGVjdFJhdGlvPSJ4TWF4WU1heCBzbGljZSI+PHBhdGggZD0iTTE1MCAxNjBMMjkwIDU1bDQ1IDM1IDU1LTY1IDcwIDc1IDQwLTMwIDEwMCA5MHoiIGZpbGw9IiM2ZDI4ZDkiIG9wYWNpdHk9Ii41NSIvPjxwYXRoIGQ9Ik0yMzAgMTYwbDExMC03MCA1MCAzNSA3MC01NSAxNDAgOTB6IiBmaWxsPSIjMmUxMDY1Ii8+PHBhdGggZD0iTTU0OCAxNjBWNjBtLTkgNGgxOCIgc3Ryb2tlPSIjYzRiNWZkIiBzdHJva2Utd2lkdGg9IjQiLz48Y2lyY2xlIGN4PSI1NDgiIGN5PSI2NCIgcj0iOCIgZmlsbD0iI2Y5YThkNCIvPjwvc3ZnPg==') right bottom/cover no-repeat,linear-gradient(120deg,#1e1b4b,#5b21b6)!important;min-height:150px}
[data-testid="stMetric"]{background:#1b1738}
[data-testid="stFileUploaderDropzone"]{background:#1b1738}
.stApp button{background:#2a2352;border-color:#7c3aed}
[data-testid="stExpander"] summary{background:#1b1738}
</style>
<div class="hero"><h1>🔎 TRACE Lite</h1><p><b>Follow the money.</b> Риск-скор — подсказка аналитику, а не обвинение. Решение принимает человек.</p></div>""",
            unsafe_allow_html=True)
with st.expander("Как считается риск"):
    st.write("Риск = 3 + баллы найденных признаков, максимум 100. Низкий: 0–39, средний: 40–69, высокий: 70–100.")
    names = {"drop": "Массовый сбор", "cycle": "Деньги по кругу", "split": "Разделил и собрал", "amount": "Крупная сумма",
             "transit": "Транзит за час", "series": "Серия сумм ниже порога", "night": "Ночь", "burst": "Серия за 15 минут",
             "fanin": "5+ отправителей за сутки", "new": "Новый счёт и крупная сумма", "threshold": "Чуть ниже порога"}
    st.table([{"Признак": names[k], "Баллы": v} for k, v in sorted(W.items(), key=lambda x: -x[1])])
RU = {"transaction_id": "Номер операции", "timestamp": "Дата и время", "sender_account": "Отправитель",
      "receiver_account": "Получатель", "amount": "Сумма, ₸", "channel": "Канал", "city": "Город",
      "sender_account_age_days": "Возраст счёта, дней", "account": "Счёт", "risk_score": "Риск (0–100)",
      "level": "Уровень", "reasons": "Причины"}
file = st.file_uploader("CSV с транзакциями", type="csv")
if not file:
    st.stop()
try:
    df, chains = score(load(file))
except Exception as e:
    st.error(f"Не удалось обработать файл. {e}")
    st.stop()
acc = accounts(df)
st.sidebar.title("📈 TRACE Lite")
page = st.sidebar.radio("Меню", ["🏠 Главная", "🛡️ Риски", "🕸️ Граф", "🪙 Крипто"], label_visibility="collapsed")
def dark(f):
    f.update_layout(template="plotly_dark", paper_bgcolor="#1b1738", plot_bgcolor="#1b1738", height=320,
                    margin=dict(l=10, r=10, t=50, b=10))
    return f

if page.endswith("Главная"):
    a, b, c = st.columns(3)
    a.metric("Транзакций", len(df))
    b.metric("Счетов", len(acc))
    c.metric("Сумма, ₸", f"{df.amount.sum():,.0f}")
    l, r = st.columns(2)
    ch = df.channel.value_counts()
    pie = go.Figure(go.Pie(labels=ch.index, values=ch.values, hole=0.65,
                           marker_colors=["#7c3aed", "#f59e0b", "#3b82f6", "#ec4899"]))
    l.plotly_chart(dark(pie.update_layout(title="Операции по каналам")), theme=None)
    day = df.groupby(df.timestamp.dt.date).size()
    line = go.Figure(go.Scatter(x=list(day.index), y=day.values, fill="tozeroy", line_color="#8b5cf6"))
    r.plotly_chart(dark(line.update_layout(title="Операций по дням")), theme=None)
    st.dataframe(df.drop(columns=["risk_score", "reasons", "level"]), hide_index=True, column_config=RU)

def paint(table):
    color = {"высокий": "#ef444433", "средний": "#f59e0b33", "низкий": "#22c55e22"}
    return table.style.apply(lambda r: [f"background-color: {color[r.level]}"] * len(r), axis=1)

if page.endswith("Риски"):
    counts = [int((df.risk_score >= 70).sum()), int(df.risk_score.between(40, 69).sum()), int((df.risk_score < 40).sum())]
    labels = ["Высокий риск", "Средний риск", "Низкий риск"]
    colors = ["#e11d48", "#f59e0b", "#10b981"]
    st.markdown('<div class="cards">' + "".join(f'<div class="card" style="background:{c}">{l}<b>{n}</b></div>'
                for l, n, c in zip(labels, counts, colors)) + "</div>", unsafe_allow_html=True)
    left, right = st.columns(2)
    donut = go.Figure(go.Pie(labels=labels, values=counts, hole=0.65, marker_colors=colors, sort=False))
    donut.update_layout(title="Все операции", height=330, margin=dict(l=10, r=10, t=50, b=10))
    left.plotly_chart(dark(donut), theme=None)
    hot = df[df.risk_score >= 70]
    signs = {"массовый сбор": "массовый сбор", "по кругу": "деньги по кругу", "разделили": "разделил и собрал",
             "транзит": "транзит за час", "переслал": "переслали дальше", "дробление": "дробление",
             "ночи": "ночь", "серия из": "серия переводов", "крупная сумма": "крупная сумма", "раз выше": "сумма выше обычной"}
    found = sorted(((int(hot.reasons.str.contains(k).sum()), v) for k, v in signs.items()))
    bars = go.Figure(go.Bar(x=[n for n, _ in found], y=[v for _, v in found], orientation="h", marker_color="#7c3aed"))
    bars.update_layout(title="Что встречается в тревогах", height=330, margin=dict(l=10, r=10, t=50, b=10))
    right.plotly_chart(dark(bars), theme=None)
    st.subheader("🚨 Топ-5 тревог")
    for r in hot.sort_values(["risk_score", "amount"], ascending=False).head(5).itertuples():
        st.markdown(f'<div class="alert"><span>{r.risk_score}</span><b>{html.escape(str(r.sender_account))} → '
                    f'{html.escape(str(r.receiver_account))} · {r.amount:,.0f} ₸</b><br>'
                    f'<small>{html.escape(str(r.transaction_id))}: {r.reasons}</small></div>', unsafe_allow_html=True)
    low = st.slider("Показывать с оценкой от", 0, 100, 70)
    st.subheader("Транзакции")
    cols = ["transaction_id", "risk_score", "level", "reasons", "timestamp", "sender_account", "receiver_account", "amount"]
    st.dataframe(paint(df[df.risk_score >= low].sort_values("risk_score", ascending=False)[cols]), hide_index=True, column_config=RU)
    st.subheader("Счета")
    st.dataframe(paint(acc[acc.risk_score >= low]), hide_index=True, column_config=RU)
    st.download_button("Скачать results.csv", results(df), "results.csv")

if page.endswith("Граф"):
    pick = st.selectbox("Счёт (сначала самые рискованные)", acc.account)
    hops = st.radio("Шагов от счёта", [1, 2], horizontal=True)
    full = nx.DiGraph()
    for r in df.itertuples():
        full.add_edge(r.sender_account, r.receiver_account)
    g = full.subgraph(nx.ego_graph(full.to_undirected(), pick, radius=hops).nodes)
    pos = nx.spring_layout(g, seed=1)
    risk = dict(zip(acc.account, acc.risk_score))
    sus = df[df.risk_score >= 70]
    sent = sus.groupby("sender_account").receiver_account.nunique().to_dict()
    got = sus.groupby("receiver_account").sender_account.nunique().to_dict()
    def role(n):
        i, o = got.get(n, 0), sent.get(n, 0)
        if o >= 3: return "распределитель"
        if i >= 3: return "сборщик"
        if i and o: return "транзитный"
        return "источник" if o else "получатель" if i else ""
    links = {(a, b) for ch in chains for a, b in zip(ch, ch[1:])}
    st.caption("Стрелка показывает, куда ушли деньги. Жёлтая стрелка — цепочка посредников. Под номером — роль счёта.")
    fig = go.Figure()
    for u, v in g.edges:
        fig.add_annotation(x=pos[v][0], y=pos[v][1], ax=pos[u][0], ay=pos[u][1], xref="x", yref="y",
                           axref="x", ayref="y", showarrow=True, arrowhead=3, arrowcolor="#fbbf24" if (u, v) in links else "#6d6a8a", arrowwidth=3 if (u, v) in links else 1, standoff=10, text="")
    fig.add_scatter(x=[pos[n][0] for n in g], y=[pos[n][1] for n in g], mode="markers+text",
                    text=[f"{n}<br>{role(n)}" for n in g], textposition="top center", textfont_color="#ffffff",
                    hovertext=[f"{n}: {risk[n]}" for n in g], hoverinfo="text",
                    marker=dict(size=[28 if n == pick else 18 for n in g],
                                line=dict(width=3, color="#ffffff"),
                                color=["#f43f5e" if risk[n] >= 70 else "#f59e0b" if risk[n] >= 40 else "#10b981" for n in g]))
    fig.update_layout(height=600, paper_bgcolor="#151226", plot_bgcolor="#151226", margin=dict(l=10, r=10, t=10, b=10), showlegend=False, xaxis_visible=False, yaxis_visible=False)
    st.plotly_chart(fig, theme=None)
    st.download_button("Скачать граф (картинка в HTML)", fig.to_html(include_plotlyjs="cdn"), f"graph_{pick}.html")
    if st.button("🤖 Объясни этот счёт"):
        st.info(explain(df, pick, chains))
    row = acc[acc.account == pick].iloc[0]
    st.write(f"**{pick}: {row.risk_score}, {row.level} риск.** {row.reasons}")
    mine = df[(df.sender_account == pick) | (df.receiver_account == pick)]
    st.dataframe(mine[["transaction_id", "timestamp", "sender_account", "receiver_account", "amount", "risk_score"]], hide_index=True, column_config=RU)
    st.download_button("Скачать отчёт по счёту", mine.rename(columns=RU).to_csv(index=False).encode("utf-8-sig"), f"report_{pick}.csv")
    if st.checkbox("Отметить для проверки", key=f"check_{pick}"):
        st.info("Счёт отмечен аналитиком (до закрытия страницы).")
    st.subheader("Цепочки посредников")
    for ch in [c for c in chains if pick in c] or chains[:5]:
        st.write(" → ".join(ch))
    if not chains:
        st.write("Цепочки не найдены.")
    st.subheader("Сообщества в графе (Louvain)")
    st.dataframe(communities(df), hide_index=True, column_config=RU)

if page.endswith("Крипто"):
    st.write("Второй CSV с колонками wallet, amount (в тенге), timestamp. Связь: деньги пришли на счёт, "
             "и в течение 2 часов кошелёк провёл 90–100% этой суммы. Совпадение не доказывает, что это те же деньги.")
    crypto = st.file_uploader("CSV с крипто-переводами", type="csv", key="crypto")
    if crypto:
        try:
            links = crypto_links(df, crypto)
            st.write(f"Найдено связей: {len(links)}")
            st.dataframe(links, hide_index=True, column_config=RU)
        except Exception as e:
            st.error(f"Не удалось обработать файл. {e}")
