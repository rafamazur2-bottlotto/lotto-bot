import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "games.json"

st.set_page_config(page_title="Lotto Bot Germany", page_icon="🎟️", layout="wide")


def load_games():
    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def money(value):
    if value is None:
        return "Brak danych"
    return f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(value):
    return "Brak danych" if value is None else f"{value:.2f}%".replace(".", ",")


def odds(value):
    if value is None:
        return "Brak danych"

    try:
        number = float(value)
        if number < 1000:
            formatted = f"{number:.2f}".replace(".", ",")
        else:
            formatted = f"{number:,.0f}".replace(",", ".")
        return f"1 : {formatted}"
    except (ValueError, TypeError):
        return "Brak danych"


def rank_games(games, field, reverse=False):
    valid = [g for g in games if g.get(field) is not None]
    return sorted(valid, key=lambda g: g[field], reverse=reverse)


games = load_games()
now = datetime.now(ZoneInfo("Europe/Berlin"))

st.title("🎟️ LOTTO BOT GERMANY")
st.caption("Analiza internetowych zdrapek WestLotto — stała lista gier")
st.info("Bot analizuje publiczne dane. Nie kupuje losów i nie przewiduje wyników. Każdy los jest niezależny.")
st.caption(f"Ostatnie uruchomienie dashboardu: {now:%d.%m.%Y %H:%M} (czas Berlin)")

if st.button("🔄 Odśwież widok"):
    st.rerun()

st.header("Nasze zdrapki")
for game in games:
    with st.container(border=True):
        st.subheader(game["name"])
        c1, c2, c3 = st.columns(3)
        c1.metric("Cena losu", money(game.get("price")))
        c2.metric("Ogólna szansa na wygraną", odds(game.get("general_odds")))
        c3.metric("Główna nagroda", money(game.get("top_prize")))
        c4, c5, c6 = st.columns(3)
        c4.metric("Wielkość serii", "Brak danych" if game.get("series") is None else f"{game['series']:,}".replace(",", "."))
        c5.metric("Szansa na główną nagrodę", odds(game.get("top_odds")))
        c6.metric("EV netto", money(game.get("ev_net")))
        st.caption("Status danych: " + game.get("status", "Niezweryfikowane"))
        if game.get("source_url"):
            st.markdown(f"[Oficjalne źródło WestLotto]({game['source_url']})")
        if game.get("prizes"):
            with st.expander("Plan nagród zapisany w danych"):
                st.dataframe(pd.DataFrame(game["prizes"], columns=["Liczba nagród", "Wygrana"]), hide_index=True, use_container_width=True)

st.divider()
st.header("📊 Trzy niezależne rankingi")
st.subheader("🎯 Ranking — dowolna wygrana")
st.caption("Niższy mianownik oznacza większą szansę. Dowolna wygrana może oznaczać tylko zwrot ceny losu.")
ranked = rank_games(games, "general_odds")
if ranked:
    for i, g in enumerate(ranked, 1):
        st.write(f"**{i}. {g['name']}** — {odds(g['general_odds'])}")
else:
    st.warning("Brak zweryfikowanych danych do rankingu.")

st.divider()
st.subheader("💶 Ranking — zysk netto")
st.caption("Zysk netto oznacza nagrodę większą niż cena losu. Nie wyliczamy go z samej liczby pozycji w planie nagród, jeśli nie jest znana metodologia liczenia unikalnych losów.")
for g in games:
    st.write(f"**{g['name']}** — {pct(g.get('net_profit_chance'))}")

st.divider()
st.subheader("📈 Ranking — wartość oczekiwana")
ev_rank = rank_games(games, "ev_net", reverse=True)
if ev_rank:
    for i, g in enumerate(ev_rank, 1):
        st.write(f"**{i}. {g['name']}** — {money(g['ev_net'])} na los")
else:
    st.warning("Brak pełnych danych do obliczenia EV.")

st.divider()
st.subheader("📅 Aktualizacja danych")
st.write("Dane są pobierane przez osobny skrypt updater.py. W Streamlit Cloud uruchomienie dashboardu nie oznacza automatycznej codziennej aktualizacji — harmonogram trzeba skonfigurować osobno.")
st.warning("Bot nie przewiduje wyników losowania. Nie istnieje dzień ani godzina zakupu, które zwiększają prawdopodobieństwo wygranej.")
