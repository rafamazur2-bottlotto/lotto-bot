
import re
import urllib.request
from html.parser import HTMLParser
from datetime import datetime
from zoneinfo import ZoneInfo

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
        return float(value.replace(".", "").replace(",", "."))
    return float(value.replace(".", ""))


def get_series(text):
    match = re.search(
        r"Auflagenhöhe von\s*([\d.,]+)\s*(Mio\.?|Millionen)?\s*Losen",
        text,
        re.I
    )
    if not match:
        return None

    number = german_number(match.group(1))
    if match.group(2):
        number *= 1_000_000
    return number


def get_prizes(tables):
    prizes = []

    for table in tables:
        for row in table:
            if len(row) < 2:
                continue

            count_match = re.search(
                r"([\d.]+)\s*[x×]",
                row[0],
                re.I
            )
            amount_match = re.search(
                r"([\d.]+)\s*€",
                row[1]
            )

            if count_match and amount_match:
                count = int(count_match.group(1).replace(".", ""))
                amount = german_number(amount_match.group(1))
                prizes.append((count, amount))

    return prizes


def extract_game(name, url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 LottoBotGermany"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        html = response.read().decode("utf-8", errors="replace")

    parser = PageParser()
    parser.feed(html)
    text = " ".join(parser.text)

    price_match = re.search(
        r"Preis:\s*([\d.,]+)\s*EUR?",
        text,
        re.I
    )
    top_match = re.search(
        r"Spitzengewinn:\s*([\d.]+)\s*EUR?",
        text,
        re.I
    )
    general_match = re.search(
        r"Allgemeine Gewinnchance\s*=\s*1\s*:\s*([\d.,]+)",
        text,
        re.I
    )
    top_odds_match = re.search(
        r"Chance auf den Spitzengewinn\s*=\s*1\s*:\s*([\d.,]+)",
        text,
        re.I
    )

    price = german_number(price_match.group(1)) if price_match else None
    top_prize = german_number(top_match.group(1)) if top_match else None
    general_odds = german_number(general_match.group(1)) if general_match else None
    top_odds = german_number(top_odds_match.group(1)) if top_odds_match else None

    series = get_series(text)
    prizes = get_prizes(parser.tables)

    any_win = 100 / general_odds if general_odds else None

    ev = None
    if series and prizes:
        total_prizes = sum(count * amount for count, amount in prizes)
        if price is not None:
            ev = total_prizes / series - price

    return {
        "name": name,
        "price": price,
        "top_prize": top_prize,
        "any_win": any_win,
        "top_odds": top_odds,
        "net_profit": None,
        "ev": ev,
        "series": series,
        "prizes": len(prizes),
        "status": "OK" if price is not None and any_win is not None else "Niepełne dane",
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
                "net_profit": None,
                "ev": None,
                "series": None,
                "prizes": 0,
                "status": "Błąd pobierania: " + str(error)[:120],
                "url": info["url"]
            })
    return results


st.title("🎟️ LOTTO BOT GERMANY")
st.caption("Analiza trzech internetowych zdrapek WestLotto")

st.info(
    "Bot analizuje publiczne dane. Nie kupuje losów. "
    "Nie istnieje gwarantowana metoda wygranej."
)

with st.spinner("Pobieram dane z oficjalnych stron WestLotto..."):
    games = load_games()

now = datetime.now(ZoneInfo("Europe/Berlin"))

st.caption(
    "Ostatnie pobranie danych: " +
    now.strftime("%d.%m.%Y, %H:%M:%S")
)

if st.button("🔄 Odśwież dane teraz", use_container_width=True):
    st.cache_data.clear()
    st.rerun()

st.subheader("Nasze zdrapki")

for game in games:
    with st.container(border=True):
        st.markdown("### " + game["name"])
        st.write("Status danych:", game["status"])
        st.write(
            "Cena:",
            f"{game['price']:.2f} €" if game["price"] is not None else "Brak danych"
        )
        st.write(
            "Główna nagroda:",
            f"{game['top_prize']:,.0f} €" if game["top_prize"] is not None else "Brak danych"
        )
        st.write(
            "Ogólna szansa na wygraną:",
            f"{game['any_win']:.2f}%" if game["any_win"] is not None else "Brak danych"
        )
        st.write(
            "Szansa na główną nagrodę:",
            f"1 : {game['top_odds']:,.0f}" if game["top_odds"] is not None else "Brak danych"
        )
        st.markdown(f"[Oficjalne źródło WestLotto]({game['url']})")

df = pd.DataFrame(games)

st.divider()
st.header("📊 Trzy niezależne rankingi")

st.subheader("🎯 Ranking – dowolna wygrana")
available = df.dropna(subset=["any_win"]).sort_values(
    "any_win", ascending=False
)

if available.empty:
    st.warning("Brak danych do rankingu.")
else:
    for position, (_, game) in enumerate(available.iterrows(), 1):
        st.write(
            f"**{position}. {game['name']}** — "
            f"{game['any_win']:.2f}%"
        )

st.divider()
st.subheader("💰 Ranking – zysk netto")

st.info(
    "Brak danych: oficjalne strony nie podają dokładnej "
    "łącznej szansy na wygraną większą niż cena losu. "
    "Wielokrotne wygrane na jednym losie mogą mieć znaczenie."
)

for game in games:
    st.write(f"**{game['name']}** — Brak danych")

st.divider()
st.subheader("📈 Ranking – wartość oczekiwana netto")

ev_available = df.dropna(subset=["ev"]).sort_values(
    "ev", ascending=False
)

if ev_available.empty:
    st.warning(
        "Brak danych do obliczenia EV. "
        "Sprawdź dostępność pełnego planu nagród."
    )
else:
    for position, (_, game) in enumerate(ev_available.iterrows(), 1):
        st.write(
            f"**{position}. {game['name']}** — "
            f"{game['ev']:.2f} € na los"
        )

st.caption(
    "EV obliczane z opublikowanego planu nagród i wielkości serii. "
    "Wynik nie gwarantuje wygranej."
)

st.divider()
st.subheader("📅 Aktualizacja danych")

st.write(
    "Dane są pobierane przy uruchomieniu aplikacji i odświeżane "
    "maksymalnie raz na 24 godziny. Przycisk pozwala wymusić "
    "ponowne pobranie."
)

st.warning(
    "To nie jest jeszcze niezależny harmonogram działający codziennie "
    "bez otwierania aplikacji. Taki harmonogram dodamy w kolejnym etapie."
)

st.caption(
    "Udział w grach hazardowych jest przeznaczony wyłącznie dla osób "
    "pełnoletnich. Gra wiąże się z ryzykiem utraty pieniędzy."
)
