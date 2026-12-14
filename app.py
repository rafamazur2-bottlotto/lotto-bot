
import streamlit as st
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="Lotto Bot Germany",
    page_icon="🎟️",
    layout="wide",
)

# Zachowujemy tylko trzy dotychczasowe zdrapki.
GAMES = [
    {
        "name": "Viel Glück",
        "url": "https://www.westlotto.de/rubbel-lose/online-rubbel-lose/viel-glueck-gluecksmotive-2026/viel-glueck-gluecksmotive-2026.html",
        "price": 1.00,
        "top_prize": 10000.00,
        "top_odds": 500000,
        "any_odds": 2.81,
        "series": 1_000_000,
        "prizes": [
            (2, 10000),
            (20, 100),
            (200, 10),
            (12200, 5),
            (51500, 2),
            (292000, 1),
        ],
    },
    {
        "name": "Wild Cash",
        "url": "https://www.westlotto.de/rubbel-lose/online-rubbel-lose/wild-cash-2026/wild-cash-2026.html",
        "price": 1.00,
        "top_prize": 10000.00,
        "top_odds": 700000,
        "any_odds": 3.80,
        "series": 2_800_000,
        "prizes": [
            (4, 10000),
            (400, 40),
            (4800, 20),
            (15000, 10),
            (50000, 4),
            (176000, 2),
            (490000, 1),
        ],
    },
    {
        "name": "Mega 1.000",
        "url": "https://www.westlotto.de/rubbel-lose/online-rubbel-lose/mega-1000-2024/mega-1.000-2024.html",
        "price": 10.00,
        "top_prize": 1000.00,
        "top_odds": 1000,
        "any_odds": 3.94,
        "series": 1_200_000,
        "prizes": [
            (1200, 1000),
            (3000, 200),
            (30000, 50),
            (120000, 20),
            (150000, 10),
        ],
    },
]


def euro(value):
    if value is None:
        return "Brak danych"

    return (
        f"{value:,.2f} €"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def percent(value):
    if value is None:
        return "Brak danych"

    return f"{value:.2f}%".replace(".", ",")


def calculate(game):
    total_payout = sum(
        count * amount
        for count, amount in game["prizes"]
    )

    prize_count = sum(
        count
        for count, _ in game["prizes"]
    )

    ev_payout = (
        total_payout / game["series"]
        if game["series"]
        else None
    )

    ev_net = (
        ev_payout - game["price"]
        if ev_payout is not None
        else None
    )

    any_win_pct = (
        100 / game["any_odds"]
        if game["any_odds"]
        else None
    )

    return {
        **game,
        "total_payout": total_payout,
        "prize_count": prize_count,
        "ev_payout": ev_payout,
        "ev_net": ev_net,
        "any_win_pct": any_win_pct,
        "profit_odds": None,
    }


games = [calculate(game) for game in GAMES]

now = datetime.now(
    ZoneInfo("Europe/Berlin")
)

st.title("🎟️ LOTTO BOT GERMANY")

st.caption(
    "Analiza internetowych zdrapek WestLotto"
)

st.info(
    "Bot analizuje opublikowane dane. "
    "Nie kupuje losów i nie przewiduje wyników. "
    "Nie istnieje dzień ani godzina, które zwiększają "
    "szansę wygranej. Każdy los jest niezależny."
)

st.caption(
    "Dane wbudowane w tę wersję. "
    "Uruchomienie dashboardu: "
    + now.strftime("%d.%m.%Y %H:%M")
    + " (czas Berlin)."
)

if st.button("🔄 Odśwież widok"):
    st.rerun()


# ==========================================
# NASZE ZDRAPKI
# ==========================================

st.subheader("Nasze zdrapki")

for game in games:

    with st.container(border=True):

        st.markdown(
            f"### {game['name']}"
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Cena losu",
            euro(game["price"])
        )

        c2.metric(
            "Główna nagroda",
            euro(game["top_prize"])
        )

        c3.metric(
            "Szansa na główną nagrodę",
            f"1 : {game['top_odds']:,}".replace(",", ".")
        )

        c1.write(
            "**Ogólna szansa na wygraną:** "
            + percent(game["any_win_pct"])
            + f" (1 : {game['any_odds']:.2f})"
        )

        c2.write(
            "**Wielkość serii:** "
            + f"{game['series']:,}".replace(",", ".")
        )

        c3.write(
            "**EV netto:** "
            + euro(game["ev_net"])
        )

        st.markdown(
            f"[Oficjalne źródło WestLotto]({game['url']})"
        )


# ==========================================
# RANKINGI
# ==========================================

st.divider()

st.header("📊 Trzy niezależne rankingi")


# ==========================================
# RANKING 1 - DOWOLNA WYGRANA
# ==========================================

st.subheader(
    "🎯 Ranking — dowolna wygrana"
)

rank_any = sorted(
    games,
    key=lambda x: x["any_win_pct"],
    reverse=True
)

for i, game in enumerate(rank_any, 1):

    st.write(
        f"**{i}. {game['name']}** — "
        f"{percent(game['any_win_pct'])}"
    )

st.caption(
    "Dowolna wygrana może oznaczać również "
    "zwrot ceny losu. Nie jest to równoznaczne "
    "z zyskiem."
)


# ==========================================
# RANKING 2 - ZYSK NETTO
# ==========================================

st.divider()

st.subheader(
    "💶 Ranking — zysk netto"
)

st.info(
    "Brak wiarygodnych danych do obliczenia "
    "dokładnej szansy zysku netto. "
    "Nie utożsamiamy liczby pozycji w planie nagród "
    "z liczbą unikalnych losów z zyskiem, ponieważ "
    "na jednym losie mogą wystąpić wielokrotne wygrane."
)

for game in games:

    st.write(
        f"**{game['name']}** — Brak danych"
    )


# ==========================================
# RANKING 3 - WARTOŚĆ OCZEKIWANA
# ==========================================

st.divider()

st.subheader(
    "📈 Ranking — wartość oczekiwana (EV)"
)

rank_ev = sorted(
    games,
    key=lambda x: x["ev_net"],
    reverse=True
)

for i, game in enumerate(rank_ev, 1):

    st.write(
        f"**{i}. {game['name']}** — "
        f"{euro(game['ev_net'])} netto na los "
        f"(średnia wypłata: "
        f"{euro(game['ev_payout'])})"
    )

st.caption(
    "EV obliczono jako sumę wartości nagród "
    "z opublikowanego planu podzieloną przez "
    "wielkość serii, a następnie pomniejszoną "
    "o cenę losu. Wynik zakłada kompletny plan "
    "nagród i podaną wielkość serii. "
    "Nie oznacza gwarantowanego wyniku "
    "pojedynczego losu."
)


# ==========================================
# SZCZEGÓŁOWE TABELE NAGRÓD
# ==========================================

st.divider()

st.subheader(
    "📋 Szczegóły planów nagród"
)

for game in games:

    with st.expander(
        f"{game['name']} — pokaż tabelę nagród"
    ):

        table = pd.DataFrame(
            [
                {
                    "Liczba nagród":
                        f"{count:,}".replace(",", "."),

                    "Wygrana":
                        euro(amount),

                    "Łączna wartość":
                        euro(count * amount),
                }

                for count, amount in game["prizes"]
            ]
        )

        st.dataframe(
            table,
            hide_index=True,
            use_container_width=True
        )

        st.write(
            "**Suma wartości nagród:** "
            + euro(game["total_payout"])
        )

        st.write(
            "**Liczba pozycji/nagród w planie:** "
            + f"{game['prize_count']:,}".replace(",", ".")
        )

        st.write(
            "**Wielkość serii:** "
            + f"{game['series']:,}".replace(",", ".")
        )


# ==========================================
# INFORMACJA KOŃCOWA
# ==========================================

st.warning(
    "To narzędzie służy wyłącznie do analizy "
    "statystycznej. Loteria nie jest inwestycją. "
    "Wartość oczekiwana jest ujemna dla wszystkich "
    "trzech gier według wprowadzonych planów."
)
