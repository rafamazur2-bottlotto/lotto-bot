import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "games.json"

st.set_page_config(
    page_title="Lotto Bot Germany",
    page_icon="🎟️",
    layout="wide",
)

# ----------------------------
# Odczyt i formatowanie danych
# ----------------------------

def load_games():
    with DATA_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def money(value):
    if value is None:
        return "Brak danych"
    return f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(value):
    if value is None:
        return "Brak danych"
    return f"{value:.4f}%".replace(".", ",")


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


def series_number(value):
    if value is None:
        return "Brak danych"
    return f"{int(value):,}".replace(",", ".")


def win_probability_percent(denominator):
    """Przelicza oficjalne 1:N na procent; nie jest to prognoza."""
    if denominator is None:
        return None
    try:
        denominator = float(denominator)
        if denominator <= 0:
            return None
        return 100.0 / denominator
    except (TypeError, ValueError):
        return None


def ranking_frame(games, field, ascending=True):
    rows = []
    for game in games:
        value = game.get(field)
        if value is None:
            continue
        rows.append({
            "Zdrapka": game.get("name", "Nieznana"),
            "Wartość": float(value),
        })

    if not rows:
        return pd.DataFrame(columns=["Miejsce", "Zdrapka", "Wartość"])

    frame = pd.DataFrame(rows).sort_values(
        "Wartość",
        ascending=ascending,
        kind="stable",
    ).reset_index(drop=True)
    frame.insert(0, "Miejsce", range(1, len(frame) + 1))
    return frame


games = load_games()
now = datetime.now(ZoneInfo("Europe/Berlin"))

# ----------------------------
# Nagłówek
# ----------------------------

st.title("🎟️ LOTTO BOT GERMANY")
st.caption("Analiza internetowych zdrapek WestLotto — zachowana stała lista gier")
st.info(
    "Bot analizuje publiczne dane. Nie kupuje losów i nie przewiduje wyników. "
    "Wynik losu jest niezależny od dnia i godziny zakupu."
)
st.caption(f"Dashboard otwarto: {now:%d.%m.%Y %H:%M} (czas Berlin)")

if st.button("🔄 Odśwież widok"):
    st.rerun()

# ----------------------------
# Karty zdrapek
# ----------------------------

st.header("Nasze zdrapki")

for game in games:
    with st.container(border=True):
        st.subheader(game.get("name", "Nieznana zdrapka"))

        c1, c2, c3 = st.columns(3)
        c1.metric("Cena losu", money(game.get("price")))
        c2.metric("Ogólna szansa na wygraną", odds(game.get("general_odds")))
        c3.metric("Główna nagroda", money(game.get("top_prize")))

        c4, c5, c6 = st.columns(3)
        c4.metric("Wielkość serii", series_number(game.get("series")))
        c5.metric("Szansa na główną nagrodę", odds(game.get("top_odds")))
        c6.metric("EV netto", money(game.get("ev_net")))

        st.caption("Status danych: " + game.get("status", "Niezweryfikowane"))

        if game.get("last_successful_check"):
            st.caption("Ostatnia udana kontrola źródła: " + game["last_successful_check"])

        if game.get("source_url"):
            st.markdown(f"[Oficjalne źródło WestLotto]({game['source_url']})")
        else:
            st.caption("Brak adresu źródła — parametry nie są obecnie odświeżane.")

        if game.get("prizes"):
            with st.expander("Plan nagród zapisany w danych"):
                prize_df = pd.DataFrame(
                    game["prizes"],
                    columns=["Liczba nagród w planie", "Wartość nagrody (€)"],
                )
                st.dataframe(prize_df, hide_index=True, use_container_width=True)

# ----------------------------
# Ranking 1: dowolna wygrana
# ----------------------------

st.divider()
st.subheader("1. 🎯 Największa szansa na dowolną wygraną")

st.caption(
    "Ranking wykorzystuje oficjalną ogólną szansę WestLotto 1:N. "
    "Im mniejszy mianownik N, tym większe prawdopodobieństwo wygranej. "
    "Wygrana może oznaczać również zwrot ceny losu."
)

any_win_rows = []

for game in games:
    denominator = game.get("general_odds")
    probability = win_probability_percent(denominator)

    any_win_rows.append({
        "Zdrapka": game.get("name", "Nieznana"),
        "Oficjalna szansa": odds(denominator),
        "Szansa (%)": probability,
        "Ostatnia kontrola": (
            game.get("last_successful_check")
            or "Brak kontroli"
        ),
    })

# Najpierw gry z potwierdzoną szansą, potem brak danych
any_win_rows.sort(
    key=lambda x: (
        x["Szansa (%)"] is None,
        -(x["Szansa (%)"] or 0)
    )
)

confirmed = [
    row for row in any_win_rows
    if row["Szansa (%)"] is not None
]

if confirmed:
    leader = confirmed[0]

    st.success(
        f"🏆 AKTUALNY LIDER: {leader['Zdrapka']} — "
        f"{leader['Szansa (%)']:.4f}% szansy na dowolną wygraną "
        f"({leader['Oficjalna szansa']})"
    )

    c1, c2 = st.columns(2)

    c1.metric(
        "Największa potwierdzona szansa",
        f"{leader['Szansa (%)']:.4f}%"
    )

    c2.metric(
        "Lider rankingu",
        leader["Zdrapka"]
    )

    if len(confirmed) >= 2:
        difference = (
            confirmed[0]["Szansa (%)"]
            - confirmed[1]["Szansa (%)"]
        )

        st.info(
            f"Przewaga lidera nad drugim miejscem: "
            f"{difference:.4f} punktu procentowego."
        )

    display_rows = []

    for index, row in enumerate(any_win_rows, start=1):
        display_rows.append({
            "Miejsce": (
                index if row["Szansa (%)"] is not None else "—"
            ),
            "Zdrapka": row["Zdrapka"],
            "Oficjalna szansa": row["Oficjalna szansa"],
            "Szansa (%)": (
                f"{row['Szansa (%)']:.4f}%".replace(".", ",")
                if row["Szansa (%)"] is not None
                else "Brak danych"
            ),
            "Ostatnia kontrola": row["Ostatnia kontrola"],
        })

    st.dataframe(
        pd.DataFrame(display_rows),
        hide_index=True,
        use_container_width=True
    )

else:
    st.warning(
        "Brak potwierdzonych danych do rankingu szans na wygraną."
    )

st.caption(
    "Ważne: ranking pokazuje prawdopodobieństwo wynikające z "
    "oficjalnych danych gry, a nie prognozę wyniku kolejnego losu."
)



# ----------------------------
# Ranking 2: zysk netto
# ----------------------------


st.divider()
st.subheader("2. 💶 Największa szansa na zysk netto")

st.caption(
    "Zysk netto oznacza nagrodę większą niż cena losu. "
    "Pokazujemy wyłącznie wartości z potwierdzonym źródłem. "
    "Nie szacujemy prawdopodobieństwa na podstawie samej liczby nagród."
)

net_rows = []

for game in games:
    probability = None

    # Wartość pokazujemy tylko wtedy, gdy została jawnie zweryfikowana.
    if game.get("net_profit_chance_verified") is True:
        probability = win_probability_percent(
            game.get("net_profit_chance")
        )

    net_rows.append({
        "Zdrapka": game.get("name", "Nieznana"),
        "Szansa na zysk netto": (
            f"{probability:.4f}%".replace(".", ",")
            if probability is not None
            else "Brak danych"
        ),
        "_sort": probability,
    })

net_rows.sort(
    key=lambda x: (
        x["_sort"] is None,
        -(x["_sort"] or 0)
    )
)

confirmed_net = [
    row for row in net_rows
    if row["_sort"] is not None
]

if confirmed_net:
    leader = confirmed_net[0]

    st.success(
        f"🏆 LIDER: {leader['Zdrapka']} — "
        f"{leader['Szansa na zysk netto']} szansy na zysk netto"
    )
else:
    st.warning(
        "Brak potwierdzonych danych do wskazania lidera "
        "rankingu zysku netto."
    )

display_net = []

for i, row in enumerate(net_rows, start=1):
    display_net.append({
        "Miejsce": i if row["_sort"] is not None else "—",
        "Zdrapka": row["Zdrapka"],
        "Szansa na zysk netto": row["Szansa na zysk netto"],
        "Status": (
            "Potwierdzone dane"
            if row["_sort"] is not None
            else "Brak danych"
        ),
    })

st.dataframe(
    pd.DataFrame(display_net),
    hide_index=True,
    use_container_width=True
)

st.caption(
    "Wielokrotne wygrane na jednym losie wymagają znajomości "
    "łącznego rozkładu wypłat. Nie obliczamy ich przez proste "
    "sumowanie liczby nagród."
)




# ----------------------------
# Ranking 3: EV netto
# ----------------------------

st.divider()
st.subheader("3. 📈 Najlepsza wartość oczekiwana (EV netto)")
st.caption(
    "EV netto pokazuje średni wynik matematyczny na jeden los według "
    "zapisanych danych. Kontrola strony nie oznacza automatycznej weryfikacji "
    "tabeli nagród ani ponownego obliczenia EV. Wyższa wartość jest "
    "korzystniejsza matematycznie, ale nie oznacza gwarantowanej wygranej."
)

ev_rows = []
for game in games:
    value = game.get("ev_net")
    if value is not None:
        ev_rows.append({
            "Zdrapka": game["name"],
            "EV netto na los": money(value),
            "_sort": float(value),
            "Status EV": (
                game.get("ev_status")
                or "Wartość zapisana; tabela nagród niezweryfikowana"
            ),
            "Kontrola strony": (
                "Parametry strony odczytane"
                if game.get("last_successful_check")
                else "Brak aktualnej kontroli strony"
            ),
        })

if ev_rows:
    ev_df = pd.DataFrame(ev_rows).sort_values(
        "_sort", ascending=False, kind="stable"
    ).drop(columns=["_sort"]).reset_index(drop=True)
    ev_df.insert(0, "Miejsce", range(1, len(ev_df) + 1))
    st.dataframe(ev_df, hide_index=True, use_container_width=True)
else:
    st.warning("Brak danych do obliczenia EV netto.")

# ----------------------------
# Metodologia i aktualizacja
# ----------------------------

st.divider()
st.subheader("ℹ️ Jak czytać rankingi?")
st.markdown(
    """
    - **Dowolna wygrana:** obejmuje również zwrot ceny losu.
    - **Zysk netto:** nagroda musi być wyższa od ceny losu.
    - **EV netto:** średnia matematyczna na los, a nie prognoza wyniku konkretnego losu.
    - **Brak danych:** parametr nie jest potwierdzony i nie jest zgadywany.
    """
)

st.subheader("📅 Aktualizacja danych")
st.write(
    "Dane pobiera osobny skrypt `updater.py`, uruchamiany przez GitHub Actions. "
    "Odświeżenie dashboardu pokazuje ostatnie dane zapisane w repozytorium; "
    "samo otwarcie dashboardu nie uruchamia aktualizatora."
)
st.warning(
    "Loteria nie jest inwestycją. Nie istnieje dzień ani godzina zakupu, "
    "które zwiększają prawdopodobieństwo wygranej."
)


# ----------------------------
# Historia zmian
# ----------------------------
st.divider()
st.subheader("🕘 Historia zmian tabel nagród i parametrów")
HISTORY_FILE = BASE / "data" / "history.jsonl"


def load_history():
    if not HISTORY_FILE.exists():
        return []
    result = []
    with HISTORY_FILE.open("r", encoding="utf-8") as file:
        for line in file:
            try:
                if line.strip():
                    result.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return result


history = load_history()
if history:
    game_names = ["Wszystkie"] + [g.get("name", "Nieznana") for g in games]
    selected = st.selectbox("Filtruj historię według zdrapki", game_names)
    selected_history = [
        item for item in history
        if selected == "Wszystkie" or item.get("game") == selected
    ]
    rows = []
    for item in reversed(selected_history):
        rows.append({
            "Data": item.get("timestamp", "Brak daty"),
            "Zdrapka": item.get("game", "Nieznana"),
            "Zdarzenie": "Zmiana danych" if item.get("event") == "data_change" else "Weryfikacja tabeli",
            "Zmienione pola": ", ".join(item.get("changed_fields", [])) or "—",
            "EV netto": money(item.get("ev_net")),
            "Status EV": item.get("ev_status", "Brak danych"),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True)

    # Wykres historii EV netto
    st.subheader("📈 Historia EV netto")

    chart_rows = []

    for item in selected_history:
            value = item.get("ev_net")
            timestamp = item.get("timestamp")

    if value is not None and timestamp:
                chart_rows.append({
                    "Data": pd.to_datetime(timestamp),
                    "Zdrapka": item.get("game", "Nieznana"),
                    "EV netto (€)": float(value)
                })

    if chart_rows:
            chart_df = pd.DataFrame(chart_rows)
            chart_df = chart_df.sort_values("Data")

            chart_pivot = chart_df.pivot_table(
                index="Data",
                columns="Zdrapka",
                values="EV netto (€)",
                aggfunc="last"
            )

            st.line_chart(chart_pivot)
    else:
            st.info("Brak danych do narysowania wykresu EV netto.")
        
    # Historia oficjalnej szansy na dowolna wygrana
    st.divider()
    st.subheader("🎯 Historia oficjalnej szansy na wygraną")

    odds_chart_rows = []

    for item in selected_history:
            denominator = item.get("general_odds")
            timestamp = item.get("timestamp")

            if denominator is not None and timestamp:
                try:
                    denominator = float(denominator)

                    if denominator > 0:
                        odds_chart_rows.append({
                            "Data": pd.to_datetime(timestamp),
                            "Zdrapka": item.get("game", "Nieznana"),
                            "Szansa na wygraną (%)": 100 / denominator
                        })
                except (ValueError, TypeError):
                    continue

    
    if odds_chart_rows:
            odds_df = pd.DataFrame(odds_chart_rows)
            odds_df = odds_df.sort_values("Data")

            odds_pivot = odds_df.pivot_table(
                index="Data",
                columns="Zdrapka",
                values="Szansa na wygraną (%)",
                aggfunc="last"
            )

            st.line_chart(odds_pivot)

            st.caption(
                "Wykres przedstawia oficjalną ogólną szansę "
                "na dowolną wygraną. Wyższy procent oznacza "
                "większe prawdopodobieństwo wygranej."
            )
    else:
            st.info(
                "Brak danych historycznych o oficjalnej "
                "szansie na dowolną wygraną."
            )
else:
        st.info("Historia pojawi się po pierwszej aktualizacji danych.")
