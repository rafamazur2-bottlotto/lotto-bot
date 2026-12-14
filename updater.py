
import json
import re
import logging
import requests

from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup


BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "games.json"
LOG_DIR = BASE / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "updater.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    )
}

TIMEOUT = 20


def load_games():
    if not DATA_FILE.exists():
        raise FileNotFoundError(f"Brak pliku: {DATA_FILE}")

    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError("games.json musi zawierać listę gier.")

    return data


def save_games(games):
    temp_file = DATA_FILE.with_suffix(".tmp")

    with temp_file.open("w", encoding="utf-8") as file:
        json.dump(games, file, ensure_ascii=False, indent=4)

    temp_file.replace(DATA_FILE)


def fetch_page(url):
    response = requests.get(
        url,
        headers=HEADERS,
        timeout=TIMEOUT
    )
    response.raise_for_status()
    response.encoding = response.apparent_encoding
    return response.text


def clean_text(html):
    soup = BeautifulSoup(html, "html.parser")

    for element in soup(
        ["script", "style", "noscript", "svg"]
    ):
        element.decompose()

    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def parse_number(value):
    if not value:
        return None

    value = value.strip().replace("€", "").replace(" ", "")

    if "," in value:
        value = value.replace(".", "").replace(",", ".")
    else:
        value = value.replace(".", "")

    try:
        return float(value)
    except ValueError:
        return None


def find_value(text, patterns):
    for pattern in patterns:
        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        if match:
            return parse_number(match.group(1))

    return None


def extract_data(html):
    text = clean_text(html)

    data = {}

    # Cena losu
    data["price_eur"] = find_value(text, [
        r"(?:Preis|Lospreis)\s*:?\s*([\d.,]+)\s*€"
    ])

    # Główna nagroda
    data["top_prize_eur"] = find_value(text, [
        r"(?:Hauptgewinn|Hauptpreis)\s*:?\s*([\d.,]+)\s*€"
    ])

    # Wielkość serii
    data["series_size"] = find_value(text, [
        r"(?:Losanzahl|Auflage|Anzahl der Lose)\s*:?\s*([\d.]+)"
    ])

    # Ogólna szansa na wygraną
    odds_match = re.search(
        r"(?:Gewinnchance|Gewinnwahrscheinlichkeit)"
        r".{0,80}?1\s*:\s*([\d.,]+)",
        text,
        flags=re.IGNORECASE
    )

    if odds_match:
        data["general_odds"] = parse_number(
            odds_match.group(1)
        )

    # Szansa na główną nagrodę
    top_match = re.search(
        r"(?:Hauptgewinn|Hauptpreis)"
        r".{0,100}?1\s*:\s*([\d.]+)",
        text,
        flags=re.IGNORECASE
    )

    if top_match:
        data["top_prize_odds"] = parse_number(
            top_match.group(1)
        )

    return data


def update_game(game):
    url = game.get("source_url")

    if not url:
        logging.warning(
            "Brak source_url dla gry: %s",
            game.get("name", "Nieznana")
        )
        return False

    try:
        html = fetch_page(url)
        new_data = extract_data(html)

        updated = []

        field_map = {
            "price_eur": "price_eur",
            "top_prize_eur": "top_prize_eur",
            "series_size": "series_size",
            "general_odds": "general_odds",
            "top_prize_odds": "top_prize_odds"
        }

        for source_key, target_key in field_map.items():
            value = new_data.get(source_key)

            if value is not None:
                old_value = game.get(target_key)

                if old_value != value:
                    game[target_key] = value
                    updated.append(target_key)

        game["last_checked"] = datetime.now(
            ZoneInfo("Europe/Berlin")
        ).isoformat(timespec="seconds")

        if updated:
            game["status"] = (
                "Zaktualizowano: " + ", ".join(updated)
            )
        else:
            game["status"] = (
                "Strona sprawdzona; brak jednoznacznych zmian"
            )

        logging.info(
            "%s | %s",
            game.get("name"),
            game["status"]
        )

        return True

    except Exception as error:
        logging.exception(
            "Błąd aktualizacji %s: %s",
            game.get("name", "Nieznana"),
            error
        )

        game["status"] = (
            "Błąd aktualizacji – zachowano poprzednie dane"
        )

        return False


def main():
    logging.info("Rozpoczęcie aktualizacji Lotto Bot")

    games = load_games()

    success = 0

    for game in games:
        if update_game(game):
            success += 1

    save_games(games)

    logging.info(
        "Koniec aktualizacji: %s/%s gier sprawdzonych",
        success,
        len(games)
    )

    print(
        f"Zakończono. Sprawdzono {success} z {len(games)} gier."
    )


if __name__ == "__main__":
    main()
