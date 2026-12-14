import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Lotto Bot Germany", page_icon="🎟️", layout="wide")

DATA_FILE = Path("data/games.json")

def load_games():
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))

def euro(value):
    if value is None:
        return "Brak danych"
    return f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")

def percent(value):
    if value is None:
        return "Brak danych"
    return f"{value:.2f}%".replace(".", ",")

def calc(game):
    prizes = game.get("prizes", [])
    series = game.get("series")
    price = game.get("price")
    payout = sum(row[0] * row[1] for row in prizes) if prizes else None
    ev_payout = payout / series if payout is not None and series else None
    ev_net = ev_payout - price if ev_payout is not None and price is not None else None
    odds = game.get("any_odds")
    return {**game, "any_win_pct": 100 / odds if odds else None,
            "ev_payout": ev_payout, "ev_net": ev_net, "total_payout": payout}

games = [calc(g) for g in load_games()]
now = datetime.now(ZoneInfo("Europe/Berlin"))

st.title("🎟️ LOTTO BOT GERMANY")
st.caption("Analiza internetowych zdrapek WestLotto — stała lista gier")
st.info("Bot analizuje publiczne dane. Nie kupuje losów i nie przewiduje wyników. Każdy los jest niezależny.")
st.caption(f"Ostatnie uruchomienie dashboardu: {now:%d.%m.%Y %H:%M} (czas Berlin)")

if st.button("🔄 Odśwież widok"):
    st.rerun()

st.subheader("Nasze zdrapki")
for game in games:
    with st.container(border=True):
        st.markdown(f"### {game['name']}")
        c1, c2, c3 = st.columns(3)
        c1.metric("Cena losu", euro(game.get("price")))
        c2.metric("Główna nagroda", euro(game.get("top_prize")))
        odds = game.get("top_odds")
        c3.metric("Szansa na główną nagrodę", f"1 : {odds:,.0f}".replace(",", ".") if odds else "Brak danych")
        st.write(f"**Ogólna szansa na wygraną:** {percent(game['any_win_pct'])}")
        st.write(f"**Wielkość serii:** {game.get('series'):,}".replace(",", ".") if game.get("series") else "**Wielkość serii:** Brak danych")
        st.write(f"**EV netto:** {euro(game['ev_net'])}")
        st.caption(f"Status źródła: {game.get('source_status', 'Brak statusu')}")
        st.caption(f"Ostatnie sprawdzenie: {game.get('last_checked') or 'Jeszcze nie sprawdzono przez updater'}")
        st.markdown(f"[Oficjalne źródło WestLotto]({game['url']})")

st.divider()
st.header("📊 Trzy niezależne rankingi")

st.subheader("🎯 Ranking — dowolna wygrana")
rank_any = sorted([g for g in games if g["any_win_pct"] is not None],
                  key=lambda x: x["any_win_pct"], reverse=True)
for i, game in enumerate(rank_any, 1):
    st.write(f"**{i}. {game['name']}** — {percent(game['any_win_pct'])}")

st.caption("Dowolna wygrana może oznaczać zwrot ceny losu; nie jest tym samym co zysk netto.")

st.divider()
st.subheader("💶 Ranking — zysk netto")
st.info("Dokładna szansa zysku netto: brak danych, jeśli WestLotto jej nie publikuje wprost. Nie wyliczamy jej z liczby pozycji w tabeli, ponieważ możliwe są wielokrotne wygrane na jednym losie.")
for game in games:
    st.write(f"**{game['name']}** — Brak danych")

st.divider()
st.subheader("📈 Ranking — wartość oczekiwana")
rank_ev = sorted([g for g in games if g["ev_net"] is not None],
                 key=lambda x: x["ev_net"], reverse=True)
for i, game in enumerate(rank_ev, 1):
    st.write(f"**{i}. {game['name']}** — {euro(game['ev_net'])} netto na los (średnia wypłata: {euro(game['ev_payout'])})")

st.caption("EV jest obliczane z planu nagród i wielkości serii zapisanych w data/games.json. Jeśli plan jest niepełny, wynik może być niepełny.")

st.divider()
st.subheader("📋 Szczegóły planów nagród")
for game in games:
    with st.expander(f"{game['name']} — tabela nagród"):
        rows = game.get("prizes", [])
        if rows:
            df = pd.DataFrame([{
                "Liczba nagród": f"{count:,}".replace(",", "."),
                "Wygrana": euro(amount),
                "Łączna wartość": euro(count * amount),
            } for count, amount in rows])
            st.dataframe(df, hide_index=True, use_container_width=True)
            st.write(f"**Suma wartości nagród:** {euro(game['total_payout'])}")
        else:
            st.warning("Brak danych o planie nagród.")

st.warning("Loteria nie jest inwestycją. Statystyki nie gwarantują wygranej.")
