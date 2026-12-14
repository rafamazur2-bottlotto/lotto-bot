
import re
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo
from html.parser import HTMLParser

import streamlit as st
import pandas as pd


st.set_page_config(
    page_title="Lotto Bot Germany",
    page_icon="🎟️",
    layout="wide"
)

GAMES = {
    "Viel Glück": {
        "url": "https://www.westlotto.de/rubbel-lose/online-rubbel-lose/viel-glueck-gluecksmotive-2026/viel-glueck-gluecksmotive-2026.html"
    },
    "Wild Cash": {
        "url": "https://www.westlotto.de/rubbel-lose/online-rubbel-lose/wild-cash-2026/wild-cash-2026.html"
    },
    "Mega 1000": {
        "url": "https://www.westlotto.de/rubbel-lose/online-rubbel-lose/mega-1000-2024/mega-1.000-2024.html"
    }
}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []
        self.tables = []
        self.in_table = False
        self.in_row = False
        self.in_cell = False
        self.current_table = []
        self.current_row = []
        self.current_cell = []

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.in_table = True
            self.current_table = []
        elif tag == "tr" and self.in_table:
            self.in_row = True
            self.current_row = []
        elif tag in ("td", "th") and self.in_row:
            self.in_cell = True
            self.current_cell = []

    def handle_data(self, data):
        value = data.strip()
        if value:
            self.text.append(value)
            if self.in_cell:
                self.current_cell.append(value)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.in_cell:
            self.current_row.append(" ".join(self.current_cell))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            if self.current_row:
                self.current_table.append(self.current_row)
            self.in_row = False
        elif tag == "table" and self.in_table:
            if self.current_table:
                self.tables.append(self.current_table)
            self.in_table = False


def german_number(value):
    value = value.strip().replace(" ", "")
    if "," in value:
        value = value.replace(".", "").replace(",", ".")
    else:
        value = value.replace(".", "")
    try:
        return float(value)
    except ValueError:
        return None


def find_number(pattern, text):
    match = re.search(pattern, text, re.I)
    if not match:
        return None
    return german_number(match.group(1))


def extract_game(name, url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 LottoBotGermany"}
    )

    with urllib.request.urlopen(request, timeout=25) as response:
        html = response.read().decode("utf-8", errors="replace")

    parser = PageParser()
    parser.feed(html)

        text = " ".join(parser.text)
    text = re.sub(r"\s+", " ", text)

    st.subheader("Diagnostyka pobranej strony")
    st.code(text[:8000])

    price = find_number(
        r"Preis\s*:?\s*([\d.,]+)\s*€",
        text
    )

    top_prize = find_number(
        r"Spitzengewinn\s*:?\s*([\d.,]+)\s*€",
        text
    )

    general_odds = find_number(
        r"(?:Allgemeine\s+)?Gewinnchance.{0,100}?"
        r"1\s*(?::|/|zu)\s*([\d.,]+)",
        text
    )

    top_odds = find_number(
        r"Chance\s+auf\s+den\s+Spitzengewinn.{0,100}?"
        r"1\s*(?::|/|zu)\s*([\d.,]+)",
        text
    )

    series = None
    series_match = re.search(
        r"Auflagehöhe von\s*([\d.,]+)\s*(Mio\.?|Millionen)?\s*Losen",
        text,
        re.I
    )

    if series_match:
        series = german_number(series_match.group(1))
        if series_match.group(2):
            series *= 1_000_000

    prizes = []

    for table in parser.tables:
        for row in table:
            if len(row) < 2:
                continue

            count_match = re.search(r"([\d.]+)\s*[x×]", row[0], re.I)
            amount_match = re.search(r"([\d.,]+)\s*€", row[1], re.I)

            if count_match and amount_match:
                count = int(count_match.group(1).replace(".", ""))
                amount = german_number(amount_match.group(1))
                if amount is not None:
                    prizes.append((count, amount))

    any_win = 100 / general_odds if general_odds else None

    ev = None
    if series and prizes and price is not None:
        total_prizes = sum(count * amount for count, amount in prizes)
        ev = total_prizes / series - price

    status = "OK"
    if price is None or general_odds is None:
        status = "Niepełne dane"
    elif not prizes or not series:
        status = "Brak pełnego planu nagród"

    return {
        "name": name,
        "price": price,
        "top_prize": top_prize,
        "any_win": any_win,
        "top_odds": top_odds,
        "series": series,
        "prizes": len(prizes),
        "ev": ev,
        "status": status,
        "url": url
    }


@st.cache_data(ttl=86400, show_spinner=False)
def load_games():
    results = []

    for name, info in GAMES.items():
        try:
            results.append(extract_game(name, info["url"]))
        except Exception as error:
            results.append({
                "name": name,
                "price": None,
                "top_prize": None,
                "any_win": None,
                "top_odds": None,
                "series": None,
                "prizes": 0,
                "ev": None,
                "status": "Błąd pobierania: " + str(error)[:100],
                "url": info["url"]
            })

    return results


def euro(value):
    if value is None:
        return "Brak danych"
    return f"{value:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def percent(value):
    if value is None:
        return "Brak danych"
    return f"{value:.2f}%"


st.title("🎟️ LOTTO BOT GERMANY")
st.caption("Analiza internetowych zdrapek WestLotto")

st.info(
    "Bot analizuje publiczne dane. Nie kupuje losów. "
    "Nie istnieje gwarantowana metoda wygranej."
)

if st.button("🔄 Odśwież dane teraz", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

with st.spinner("Pobieram dane z WestLotto..."):
    games = load_games()

now = datetime.now(ZoneInfo("Europe/Berlin"))
st.caption("Ostatnie pobranie: " + now.strftime("%d.%m.%Y, %H:%M:%S"))

st.subheader("Nasze zdrapki")

for game in games:
    with st.container(border=True):
        st.markdown("### " + game["name"])
        st.write("Status danych: " + game["status"])
        st.write("Cena: " + euro(game["price"]))
        st.write("Główna nagroda: " + euro(game["top_prize"]))
        st.write("Ogólna szansa na wygraną: " + percent(game["any_win"]))

        if game["top_odds"] is not None:
            st.write(f"Szansa na główną nagrodę: 1 : {game['top_odds']:,.0f}")
        else:
            st.write("Szansa na główną nagrodę: Brak danych")

        st.markdown(f"[Oficjalne źródło WestLotto]({game['url']})")

st.divider()
st.header("📊 Trzy niezależne rankingi")

st.subheader("🎯 Ranking – dowolna wygrana")

available = [
    game for game in games
    if game["any_win"] is not None
]

available.sort(key=lambda x: x["any_win"], reverse=True)

if available:
    for position, game in enumerate(available, 1):
        st.write(
            f"**{position}. {game['name']}** — "
            f"{percent(game['any_win'])}"
        )
else:
    st.warning("Brak danych do rankingu.")

st.divider()
st.subheader("💰 Ranking – zysk netto")

st.info(
    "Brak danych, jeśli oficjalne źródła nie podają "
    "wiarygodnej łącznej szansy na wygraną większą niż cena losu. "
    "Nie utożsamiamy dowolnej wygranej z zyskiem netto."
)

for game in games:
    st.write(f"**{game['name']}** — Brak danych")

st.divider()
st.subheader("📈 Ranking – wartość oczekiwana netto")

ev_available = [
    game for game in games
    if game["ev"] is not None
    and game["status"] == "OK"
]

ev_available.sort(key=lambda x: x["ev"], reverse=True)

if ev_available:
    for position, game in enumerate(ev_available, 1):
        st.write(
            f"**{position}. {game['name']}** — "
            f"{euro(game['ev'])} na los"
        )
else:
    st.warning(
        "Brak danych do obliczenia EV. "
        "Potrzebny jest pełny plan nagród i wielkość serii."
    )

st.caption(
    "EV obliczane z opublikowanego planu nagród i wielkości serii. "
    "Jeśli plan jest niepełny lub nie da się go odczytać, wynik nie jest prezentowany."
)

st.divider()
st.subheader("📅 Aktualizacja danych")

st.write(
    "Dane są pobierane przy uruchomieniu aplikacji i przechowywane "
    "w pamięci podręcznej maksymalnie 24 godziny. "
    "Przycisk odświeżania wymusza ponowne pobranie."
)

st.warning(
    "Bot nie przewiduje wyników losowania. "
    "Każdy los jest niezależny, a gra wiąże się z ryzykiem utraty pieniędzy."
)
