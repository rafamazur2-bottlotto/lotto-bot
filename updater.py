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
LOG_DIR = BASE / "logs"
LOG_DIR.mkdir(exist_ok=True)
BERLIN = ZoneInfo("Europe/Berlin")
TIMEOUT = 25

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
}

FIELDS_TO_READ = {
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
logger = logging.getLogger("lotto_updater")


def now_berlin():
    return datetime.now(BERLIN).isoformat(timespec="seconds")


def load_games():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Brak pliku: {DATA_FILE}")
    with DATA_FILE.open("r", encoding="utf-8") as file:
        games = json.load(file)
    if not isinstance(games, list):
        raise ValueError("games.json musi zawierać listę gier.")
    if not all(isinstance(game, dict) for game in games):
        raise ValueError("Każdy wpis w games.json musi być obiektem JSON.")
    return games


def save_games(games):
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_file = DATA_FILE.with_suffix(".tmp")
    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(games, file, ensure_ascii=False, indent=4)
        file.write("\n")
    temp_file.replace(DATA_FILE)


def fetch_page(url):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    if not response.encoding or response.encoding.lower() == "iso-8859-1":
        response.encoding = response.apparent_encoding
    return response.text


def clean_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for element in soup(["script", "style", "noscript", "svg"]):
        element.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def parse_number(value):
    """Odczytuje niemieckie liczby, np. 10.000,00 albo 2,81."""
    if value is None:
        return None
    value = str(value).strip().replace("€", "").replace("\u00a0", "").replace(" ", "")
    if not value:
        return None
    if "," in value:
        value = value.replace(".", "").replace(",", ".")
    elif "." in value:
        parts = value.split(".")
        if len(parts) > 1 and all(len(part) == 3 for part in parts[1:]):
            value = "".join(parts)
    try:
        number = float(value)
        return number if not number.is_integer() else int(number)
    except (ValueError, TypeError):
        return None


def find_value(text, patterns):
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            value = parse_number(match.group(1))
            if value is not None:
                return value
    return None


def extract_data(html):
    """
    Odczytuje parametry z oficjalnych stron WestLotto.
    Nazwy są dopasowane do aktualnego tekstu stron:
    Preis, Spitzengewinn, Allgemeine Gewinnchance,
    Chance auf den Spitzengewinn oraz Auflagenhöhe.
    """
    text = clean_text(html)

    def find_money(patterns):
        for pattern in patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                value = parse_number(match.group(1))
                if value is not None:
                    return value
        return None

    price = find_money([
        r"\bPreis\s*:?\s*([\d.,]+)\s*(?:€|EUR)(?=\s|$)",
        r"\bLospreis\s*:?\s*([\d.,]+)\s*(?:€|EUR)(?=\s|$)",
        r"\bPreis\s+pro\s+Los\s*:?\s*([\d.,]+)\s*(?:€|EUR)(?=\s|$)",
    ])

    top_prize = find_money([
        r"\bSpitzengewinn\s*:?\s*([\d.,]+)\s*(?:€|EUR)(?=\s|$)",
        r"\bHauptgewinn\s*:?\s*([\d.,]+)\s*(?:€|EUR)(?=\s|$)",
        r"\bHauptpreis\s*:?\s*([\d.,]+)\s*(?:€|EUR)(?=\s|$)",
    ])

    # Wielkość serii na stronach WestLotto jest opisana np.
    # "Auflagenhöhe von 1 Mio. Losen" albo "2,8 Mio. Losen".
    series_size = None
    series_patterns = [
        r"\bAuflagenhöhe\s+(?:von|:)?\s*([\d.,]+)\s*(Mio\.?|Millionen?)\s+Losen\b",
        r"\b(?:Losanzahl|Anzahl\s+der\s+Lose|Auflage)\s*:?\s*([\d.]+)\b",
    ]
    for pattern in series_patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if not match:
            continue
        number = parse_number(match.group(1))
        if number is None:
            continue
        if len(match.groups()) > 1 and match.group(2):
            series_size = int(number * 1_000_000)
        else:
            series_size = int(number)
        break

    # Rozdzielamy dwa rodzaje szans, aby nie pomylić szansy głównej
    # z ogólną szansą na dowolną wygraną.
    general_odds = None
    general_match = re.search(
        r"\bAllgemeine\s+Gewinnchance\s*=?\s*1\s*:\s*([\d.,]+)",
        text,
        flags=re.IGNORECASE,
    )
    if general_match:
        general_odds = parse_number(general_match.group(1))

    top_prize_odds = None
    top_match = re.search(
        r"\bChance\s+auf\s+den\s+Spitzengewinn\s*=?\s*1\s*:\s*([\d.,]+)",
        text,
        flags=re.IGNORECASE,
    )
    if top_match:
        top_prize_odds = parse_number(top_match.group(1))

    # Awaryjne warianty etykiet spotykane w starszych opisach.
    if general_odds is None:
        general_match = re.search(
            r"(?:Gewinnchance|Gewinnwahrscheinlichkeit).{0,120}?\b1\s*:\s*([\d.,]+)",
            text,
            flags=re.IGNORECASE,
        )
        if general_match:
            general_odds = parse_number(general_match.group(1))

    if top_prize_odds is None:
        top_match = re.search(
            r"(?:Chance\s+auf\s+den?\s+Hauptgewinn|"
            r"Wahrscheinlichkeit\s+auf\s+den?\s+Hauptgewinn|"
            r"Hauptgewinn|Hauptpreis).{0,140}?\b1\s*:\s*([\d.,]+)",
            text,
            flags=re.IGNORECASE,
        )
        if top_match:
            top_prize_odds = parse_number(top_match.group(1))

    return {
        "price_eur": price,
        "top_prize_eur": top_prize,
        "series_size": series_size,
        "general_odds": general_odds,
        "top_prize_odds": top_prize_odds,
    }


def update_game(game):
    checked_at = now_berlin()
    name = game.get("name", "Nieznana")
    url = game.get("source_url")

    game["last_checked"] = checked_at
    game["last_check_fields_found"] = []
    game["last_check_fields_missing"] = list(FIELDS_TO_READ.values())
    game["last_changed_fields"] = []

    if not url:
        game["status"] = "Brak adresu źródła; danych nie zmieniono"
        logger.warning("%s | Brak source_url", name)
        return False

    try:
        logger.info("%s | Pobieranie strony: %s", name, url)
        html = fetch_page(url)
        page_hash = hashlib.sha256(html.encode("utf-8")).hexdigest()
        new_data = extract_data(html)

        found, missing, changed = [], [], []
        for source_key, target_key in FIELDS_TO_READ.items():
            value = new_data.get(source_key)
            if value is None:
                missing.append(target_key)
                continue
            found.append(target_key)
            if game.get(target_key) != value:
                game[target_key] = value
                changed.append(target_key)

        game["last_check_fields_found"] = found
        game["last_check_fields_missing"] = missing
        game["last_changed_fields"] = changed
        game["last_page_sha256"] = page_hash
        game["last_successful_check"] = checked_at

        if changed:
            game["status"] = "Odczytano dane; zmieniono: " + ", ".join(changed)
        elif found:
            game["status"] = (
                f"Strona pobrana; odczytano {len(found)} z 5 parametrów; brak zmian"
            )
        else:
            game["status"] = (
                "Strona pobrana, ale nie znaleziono parametrów. "
                "Zachowano poprzednie wartości"
            )

        logger.info(
            "%s | %s | znalezione: %s | brak: %s",
            name, game["status"], ", ".join(found) or "brak", ", ".join(missing) or "brak",
        )
        return True

    except requests.RequestException as error:
        game["status"] = "Błąd pobierania strony; zachowano poprzednie dane"
        logger.exception("%s | Błąd HTTP/sieci: %s", name, error)
        return False
    except Exception as error:
        game["status"] = "Błąd odczytu danych; zachowano poprzednie wartości"
        logger.exception("%s | Nieoczekiwany błąd: %s", name, error)
        return False


def main():
    logger.info("========== START AKTUALIZACJI LOTTO BOT ==========")
    games = load_games()
    checked = failed = 0

    for game in games:
        if update_game(game):
            checked += 1
        else:
            failed += 1

    # Zapisujemy także statusy błędów, nie tylko udane odczyty.
    save_games(games)
    logger.info(
        "KONIEC | pobrane strony: %s/%s | błędy/brak źródła: %s",
        checked, len(games), failed,
    )
    print(f"Zakończono. Pobrano strony: {checked}/{len(games)}. Błędy/brak źródła: {failed}.")


if __name__ == "__main__":
    main()
