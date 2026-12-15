import hashlib
import json
import logging
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "games.json"
HISTORY_FILE = BASE / "data" / "history.jsonl"
LOG_DIR = BASE / "logs"
LOG_DIR.mkdir(exist_ok=True)
BERLIN = ZoneInfo("Europe/Berlin")
TIMEOUT = 25
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
}
FIELDS = {
    "price_eur": "price",
    "top_prize_eur": "top_prize",
    "series_size": "series",
    "general_odds": "general_odds",
    "top_prize_odds": "top_odds",
}
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_DIR / "updater.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("lotto_updater")


def now_berlin():
    return datetime.now(BERLIN).isoformat(timespec="seconds")


def load_games():
    with DATA_FILE.open("r", encoding="utf-8") as f:
        games = json.load(f)
    if not isinstance(games, list) or not all(isinstance(x, dict) for x in games):
        raise ValueError("games.json musi zawierać listę obiektów.")
    return games


def save_games(games):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = DATA_FILE.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(games, f, ensure_ascii=False, indent=4)
        f.write("\n")
    tmp.replace(DATA_FILE)


def history_append(event):
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")


def fetch_page(url):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    if not response.encoding or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding
    return response.text


def clean_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for node in soup(["script", "style", "noscript", "svg"]):
        node.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def number(value):
    if value is None:
        return None
    s = str(value).strip().replace("€", "").replace("\u00a0", "").replace(" ", "")
    s = s.replace("x", "").replace("X", "")
    if not s:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif "." in s:
        parts = s.split(".")
        if len(parts) > 1 and all(len(p) == 3 for p in parts[1:]):
            s = "".join(parts)
    try:
        n = float(s)
        return n if not n.is_integer() else int(n)
    except (ValueError, TypeError):
        return None


def first_match(text, patterns):
    for pattern in patterns:
        m = re.search(pattern, text, re.I)
        if m:
            value = number(m.group(1))
            if value is not None:
                return value
    return None


def extract_parameters(html):
    text = clean_text(html)
    price = first_match(text, [
        r"\bPreis\s*:?\s*([\d.,]+)\s*(?:€|EUR)",
        r"\bLospreis\s*:?\s*([\d.,]+)\s*(?:€|EUR)",
        r"\bPreis\s+pro\s+Los\s*:?\s*([\d.,]+)\s*(?:€|EUR)",
    ])
    top = first_match(text, [
        r"\bSpitzengewinn\s*:?\s*([\d.,]+)\s*(?:€|EUR)",
        r"\bHauptgewinn\s*:?\s*([\d.,]+)\s*(?:€|EUR)",
        r"\bHauptpreis\s*:?\s*([\d.,]+)\s*(?:€|EUR)",
    ])
    series = None
    for pattern in [
        r"\bAuflagenhöhe\s+(?:von|:)?\s*([\d.,]+)\s*(Mio\.?|Millionen?)\s+Losen\b",
        r"\bAuflagenhöhe\s+(?:von\s+)?([\d.]+)\s+Losen\b",
        r"\b(?:Losanzahl|Anzahl\s+der\s+Lose|Auflage)\s*:?\s*([\d.]+)\b",
    ]:

        m = re.search(pattern, text, re.I)
        if m:
            n = number(m.group(1))
            if n is not None:
                series = int(n * 1_000_000) if m.lastindex and m.lastindex > 1 and m.group(2) else int(n)
                break
    gm = re.search(r"\bAllgemeine\s+Gewinnchance\s*=?\s*1\s*:\s*([\d.,]+)", text, re.I)
    tm = re.search(r"\bChance\s+auf\s+den\s+Spitzengewinn\s*=?\s*1\s*:\s*([\d.,]+)", text, re.I)
    general = number(gm.group(1)) if gm else None
    top_odds = number(tm.group(1)) if tm else None
    return {
        "price": price, "top_prize": top, "series": series,
        "general_odds": general, "top_odds": top_odds,
    }


def extract_prizes(html, expected_top, expected_series):
    soup = BeautifulSoup(html, "html.parser")
    options = []
    for table in soup.find_all("table"):
        rows = []
        for tr in table.find_all("tr"):
            cells = tr.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            a = cells[0].get_text(" ", strip=True)
            b = cells[1].get_text(" ", strip=True)
            cm = re.search(r"([\d.]+)\s*[x×]\s*", a, re.I)
            pm = re.search(r"([\d.,]+)\s*€", b, re.I)
            if cm and pm:
                count, prize = number(cm.group(1)), number(pm.group(1))
                if count and prize and count > 0 and prize > 0:
                    rows.append([int(count), float(prize)])
        if len(rows) >= 2:
            options.append(rows)
    if not options:
        return None, "Nie znaleziono tabeli z wierszami liczba x kwota €."
    rows = max(options, key=len)
    if expected_top is not None and abs(max(x[1] for x in rows) - float(expected_top)) > 0.01:
        return None, "Najwyższa nagroda w tabeli nie zgadza się z parametrem strony."
    if expected_series and sum(x[0] for x in rows) > int(expected_series) * 1.05:
        return None, "Suma liczby nagród przekracza wielkość serii."
    merged = {}
    for count, prize in rows:
        merged[prize] = merged.get(prize, 0) + count
    return [[count, prize] for prize, count in sorted(merged.items(), reverse=True)], None


def calculate_ev(prizes, series, price):
    if not prizes or not series or price is None or int(series) <= 0:
        return None, None
    payout = sum(int(count) * float(prize) for count, prize in prizes)
    gross = payout / int(series)
    return round(gross, 6), round(gross - float(price), 6)
def calculate_net_profit_odds(prizes, series, price):
    """
    Oblicza szansę na zysk netto dla pełnej pierwotnej serii.
    Zwraca mianownik 1:N, zgodny z formatem general_odds.
    """
    if not prizes or not series or price is None or int(series) <= 0:
        return None

    winning_tickets = sum(
        int(count)
        for count, prize in prizes
        if float(prize) > float(price)
    )

    if winning_tickets <= 0:
        return None

    return round(int(series) / winning_tickets, 6)

def update_game(game):
    checked = now_berlin()
    name = game.get("name", "Nieznana")
    url = game.get("source_url")
    game["last_checked"] = checked
    game["last_check_fields_found"] = []
    game["last_check_fields_missing"] = list(FIELDS.values())
    game["last_changed_fields"] = []

    if not url:
        game["status"] = "Brak adresu źródła; danych nie zmieniono"
        game["ev_status"] = "Brak źródła; EV niezweryfikowane"
        log.warning("%s | Brak source_url", name)
        return False

    try:
        log.info("%s | Pobieranie strony: %s", name, url)
        html = fetch_page(url)
        params = extract_parameters(html)
        found, missing, changed = [], [], []
        for key, target in FIELDS.items():
            value = params.get(target)
            if value is None:
                missing.append(target)
            else:
                found.append(target)
                if game.get(target) != value:
                    game[target] = value
                    changed.append(target)

        game["last_check_fields_found"] = found
        game["last_check_fields_missing"] = missing
        game["last_changed_fields"] = changed
        game["last_page_sha256"] = hashlib.sha256(html.encode("utf-8")).hexdigest()
        game["last_successful_check"] = checked

        
        prizes, error = extract_prizes(
            html,
            params.get("top_prize"),
            params.get("series")
        )

        prizes_changed = False

        if prizes is not None:
            prizes_changed = game.get("prizes") != prizes
            game["prizes"] = prizes

            # Szansa na zysk netto pozostaje niepotwierdzona.
            old_net_odds = game.get("net_profit_chance")
            game["net_profit_chance"] = None

            if old_net_odds is not None:
                changed.append("net_profit_chance")

            # EV liczymy tylko z danych potwierdzonych podczas tej aktualizacji.
            required_fields = {"price", "series", "top_prize"}

            if required_fields.issubset(set(found)):
                game["prize_table_last_verified"] = checked
                game["prize_table_sha256"] = hashlib.sha256(
                    json.dumps(prizes, sort_keys=True).encode()
                ).hexdigest()

                gross, net = calculate_ev(
                    prizes,
                    params.get("series"),
                    params.get("price")
                )

                if net is not None:
                    old_net = game.get("ev_net")
                    game["ev_gross"] = gross
                    game["ev_net"] = net
                    game["ev_calculated_at"] = checked
                    game["ev_status"] = (
                        "EV przeliczone z aktualnie potwierdzonych danych"
                    )

                    if old_net != net:
                        changed.append("ev_net")
                else:
                    game["ev_gross"] = None
                    game["ev_net"] = None
                    game["ev_status"] = "Brak danych do obliczenia EV"

            else:
                old_net = game.get("ev_net")
                game["ev_gross"] = None
                game["ev_net"] = None
                game["ev_status"] = (
                    "Brak świeżo potwierdzonej ceny, serii lub głównej nagrody"
                )

                if old_net is not None:
                    changed.append("ev_net")

            if prizes_changed:
                changed.append("prizes")

        else:
            old_net = game.get("ev_net")
            game["ev_gross"] = None
            game["ev_net"] = None
            game["net_profit_chance"] = None
            game["ev_status"] = (
                "Tabela nagród niezweryfikowana: " +
                (error or "brak danych")
            )

            if old_net is not None:
                changed.append("ev_net")

            log.warning("%s | %s", name, error)



        changed = list(dict.fromkeys(changed))
        game["last_changed_fields"] = changed
        game["status"] = (
            "Odczytano dane; zmieniono: " + ", ".join(changed)
            if changed else f"Strona pobrana; odczytano {len(found)} z 5 parametrów; brak zmian"
        )

        if changed or (prizes is not None and not game.get("history_initialized")):
            history_append({
                "timestamp": checked,
                "game": name,
                "event": "data_change" if changed else "prize_table_verified",
                "changed_fields": changed,
                "price": game.get("price"),
                "top_prize": game.get("top_prize"),
                "series": game.get("series"),
                "general_odds": game.get("general_odds"),
                "top_odds": game.get("top_odds"),
                "prizes": game.get("prizes"),
                "ev_gross": game.get("ev_gross"),
                "ev_net": game.get("ev_net"),
                "ev_status": game.get("ev_status"),
            })
            game["history_initialized"] = True

        log.info("%s | %s | znalezione: %s | brak: %s | EV: %s",
                 name, game["status"], ", ".join(found) or "brak",
                 ", ".join(missing) or "brak", game.get("ev_status"))
        return True
    except requests.RequestException as exc:
        game["status"] = "Błąd pobierania strony; zachowano poprzednie dane"
        game["ev_status"] = "Nie udało się sprawdzić tabeli; zachowano poprzednie EV"
        log.exception("%s | Błąd HTTP/sieci: %s", name, exc)
        return False
    except Exception as exc:
        game["status"] = "Błąd odczytu danych; zachowano poprzednie wartości"
        game["ev_status"] = "Błąd weryfikacji tabeli; zachowano poprzednie EV"
        log.exception("%s | Błąd: %s", name, exc)
        return False


def main():
    log.info("========== START AKTUALIZACJI LOTTO BOT ==========")
    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.touch(exist_ok=True)
    games = load_games()
    checked = failed = 0
    for game in games:
        if update_game(game):
            checked += 1
        else:
            failed += 1
    save_games(games)
    log.info("KONIEC | pobrane strony: %s/%s | błędy/brak źródła: %s",
             checked, len(games), failed)
    print(f"Zakończono. Pobrano strony: {checked}/{len(games)}. Błędy/brak źródła: {failed}.")


if __name__ == "__main__":
    main()
