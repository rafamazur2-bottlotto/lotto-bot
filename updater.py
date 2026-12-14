"""Conservative updater: refreshes only fields that can be read unambiguously.
Unknown or unparsed values remain unchanged and are never guessed.
"""
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from html.parser import HTMLParser

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "data" / "games.json"
LOG_FILE = BASE / "logs" / "updater.log"

class TextParser(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts=[]
    def handle_data(self, data):
        value = " ".join(data.split())
        if value: self.parts.append(value)

def log(message):
    LOG_FILE.parent.mkdir(exist_ok=True)
    stamp = datetime.now(ZoneInfo("Europe/Berlin")).isoformat(timespec="seconds")
    with LOG_FILE.open("a", encoding="utf-8") as f: f.write(f"{stamp} | {message}\n")

def read_page(url):
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 LottoBotGermany/1.0"})
    with urllib.request.urlopen(req, timeout=25) as response:
        raw = response.read()
        charset = response.headers.get_content_charset() or "utf-8"
    html = raw.decode(charset, errors="replace")
    parser=TextParser(); parser.feed(html)
    return re.sub(r"\s+", " ", " ".join(parser.parts))

def parse_german_number(value):
    value=value.replace(".", "").replace(",", ".")
    try: return float(value)
    except ValueError: return None

def find_number(pattern, text):
    match=re.search(pattern, text, re.I)
    return parse_german_number(match.group(1)) if match else None

def main():
    games=json.loads(DATA_FILE.read_text(encoding="utf-8"))
    for game in games:
        url=game.get("source_url")
        if not url:
            game["status"]="Brak adresu oficjalnej strony — bez aktualizacji"
            continue
        try:
            text=read_page(url)
            # Update only when a clear labelled value is found.
            price=find_number(r"Preis\s*:?\s*(\d+(?:[.,]\d+)?)\s*€", text)
            top=find_number(r"Spitzengewinn\s*:?\s*(\d+(?:[.,.]\d+)?)\s*€", text)
            general=find_number(r"Gewinnchance[^0-9]{0,40}1\s*:\s*([\d.]+)", text)
            if price is not None: game["price"]=price
            if top is not None: game["top_prize"]=top
            if general is not None: game["general_odds"]=general
            # EV is refreshed only from the verified stored prize plan and series.
            if game.get("series") and game.get("prizes") and game.get("price") is not None:
                gross=sum(int(count)*float(amount) for count,amount in game["prizes"])/game["series"]
                game["ev_net"]=round(gross-game["price"], 4)
            game["status"]="Pobrano stronę; zaktualizowano tylko jednoznacznie rozpoznane pola"
            game["last_checked"]=datetime.now(ZoneInfo("Europe/Berlin")).isoformat(timespec="seconds")
            log(f"OK {game['name']}")
        except Exception as exc:
            game["status"]=f"Błąd pobierania; zachowano poprzednie dane ({type(exc).__name__})"
            log(f"ERROR {game['name']}: {exc}")
    DATA_FILE.write_text(json.dumps(games,ensure_ascii=False,indent=2),encoding="utf-8")
    log("Zapisano games.json")

if __name__=="__main__": main()
