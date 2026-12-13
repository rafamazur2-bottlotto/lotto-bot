
import streamlit as st
from datetime import datetime
import pandas as pd

st.set_page_config(
    page_title="Lotto Bot Germany",
    page_icon="🎟️",
    layout="centered"
)

# =====================================
# LOTTO BOT GERMANY
# Dane historyczne z poprzedniego zestawienia
# Nie są potwierdzeniem aktualnych planów nagród.
# =====================================

GAMES = [
    {
        "name": "Viel Glück",
        "price": 1.00,
        "any_win": 35.59,
        "net_profit": 6.39,
        "ev": -0.52
    },
    {
        "name": "Wild Cash",
        "price": 1.00,
        "any_win": 26.29,
        "net_profit": 8.79,
        "ev": -0.52
    },
    {
        "name": "Mega 1000",
        "price": 10.00,
        "any_win": 25.35,
        "net_profit": 2.85,
        "ev": -4.00
    }
]

st.title("🎟️ LOTTO BOT GERMANY")
st.caption("Analiza internetowych zdrapek WestLotto")

st.info(
    "Bot analityczny. Nie kupuje losów i nie gwarantuje wygranej."
)

st.subheader("Nasze zdrapki")

for game in GAMES:
    st.write(
        f"🎫 **{game['name']}** — "
        f"Cena: {game['price']:.2f} €"
    )

st.divider()

st.subheader("📊 Rankingi")

st.warning(
    "UWAGA: poniższe wartości pochodzą z poprzedniego "
    "zestawienia. Nie są aktualnie zweryfikowane "
    "z planami nagród WestLotto."
)

df = pd.DataFrame(GAMES)

def show_ranking(title, column, suffix):
    st.markdown(f"### {title}")

    ranked = df.sort_values(
        by=column,
        ascending=False
    )

    for position, (_, game) in enumerate(
        ranked.iterrows(), start=1
    ):
        value = game[column]

        st.markdown(
            f"**Miejsce {position} — {game['name']}**"
        )

        st.markdown(
            f"### {value:.2f}{suffix}"
        )

        st.caption(
            f"Cena losu: {game['price']:.2f} €"
        )

        st.divider()

show_ranking(
    "🎯 Ranking – dowolna wygrana",
    "any_win",
    "%"
)

show_ranking(
    "💰 Ranking – zysk netto",
    "net_profit",
    "%"
)

show_ranking(
    "📈 Ranking – wartość oczekiwana (EV)",
    "ev",
    " €"
)

st.subheader("📅 Aktualizacja")

st.write(
    "Ostatnie otwarcie lub odświeżenie panelu:"
)

st.write(
    datetime.now().strftime("%d.%m.%Y, %H:%M:%S")
)

st.caption(
    "Ta wersja nie pobiera jeszcze automatycznie "
    "aktualnych planów nagród. Data oznacza czas "
    "wyświetlenia panelu, a nie aktualizację danych WestLotto."
)

st.divider()

st.subheader("⚠️ Ważne informacje")

st.write(
    "- Dowolna wygrana może oznaczać również zwrot ceny losu."
)

st.write(
    "- Zysk netto oznacza nagrodę większą niż cena losu."
)

st.write(
    "- Wartość oczekiwana nie oznacza gwarantowanego wyniku."
)

st.write(
    "- Brak aktualnych danych nie powinien być zastępowany zgadywaniem."
)

st.markdown(
    "[Oficjalna strona WestLotto]"
    "(https://www.westlotto.de/rubbel-lose/online-rubbel-lose/uebersicht.html)"
)
