import json
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

DATA_FILE = Path("data/games.json")

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_data(self, data):
        value = " ".join(data.split())
        if value:
            self.parts.append(value)

def number_de(value):
    value = value.strip().replace(".", "").replace(",", ".")
    return float(value)

def fetch_text(url):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; LottoBotGermany/1.0)"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read().decode("utf-8", errors="replace")
    parser = TextParser()
    parser.feed(raw)
    return " ".join(parser.parts)

def first_float(pattern, text):
    match = re.search(pattern, text, re.IGNORECASE)
    return number_de(match.group(1)) if match else None

def update_game(game):
    text = fetch_text(game["url"])
    changes = []

    price = first_float(r"Preis\s*:\s*([\d.]+(?:,\d+)?)\s*EUR?", text)
    top_prize = first_float(r"Spitzengewinn\s*:\s*([\d.]+(?:,\d+)?)\s*EUR?", text)
    any_odds = first_float(r"Allgemeine Gewinnchance\s*=\s*1\s*:\s*([\d.,]+)", text)
    top_odds = first_float(r"Chance auf den Spitzengewinn\s*=\s*1\s*:\s*([\d.,]+)", text)

    for key, value in (
        ("price", price),
        ("top_prize", top_prize),
        ("any_odds", any_odds),
        ("top_odds", top_odds),
    ):
        if value is not None and value > 0 and game.get(key) != value:
            game[key] = int(value) if key == "top_odds" else value
            changes.append(key)

    series_match = re.search(
        r"Gewinnplan basiert auf einer Auflagenhöhe von\s*([\d.]+)\s*(Mio\.?|Millionen)?\s*Losen",
        text, re.IGNORECASE
    )
    if series_match:
        series = int(number_de(series_match.group(1)))
        if series_match.group(2):
            series *= 1_000_000
        if series > 0 and game.get("series") != series:
            game["series"] = series
            changes.append("series")

    # Gewinnplantabelle nur ersetzen, wenn tatsächlich Zeilen im erwarteten Format
    # gefunden werden. Sonst bleiben die letzten bekannten Werte erhalten.
    prize_rows = re.findall(
        r"([\d.]+)\s*x\s*([\d.]+)\s*€",
        text, re.IGNORECASE
    )
    parsed_prizes = []
    for count_text, amount_text in prize_rows:
        count = int(number_de(count_text))
        amount = number_de(amount_text)
        if count > 0 and amount > 0:
            parsed_prizes.append([count, amount])

    if parsed_prizes and len(parsed_prizes) >= 3:
        if game.get("prizes") != parsed_prizes:
            game["prizes"] = parsed_prizes
            changes.append("prizes")

    game["last_checked"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    game["source_status"] = (
        "Aktualizacja OK" if changes else
        "Strona sprawdzona; brak wykrytych zmian lub nie wszystkie pola są publikowane"
    )
    return changes

def main():
    games = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    for game in games:
        try:
            changed = update_game(game)
            print(f"{game['name']}: sprawdzono; zmiany: {changed or 'brak'}")
        except Exception as exc:
            game["source_status"] = f"Błąd aktualizacji: {type(exc).__name__}: {exc}"
            print(f"{game['name']}: BŁĄD: {exc}")

    DATA_FILE.write_text(
        json.dumps(games, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

if __name__ == "__main__":
    main()
