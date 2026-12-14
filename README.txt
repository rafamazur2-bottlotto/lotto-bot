LOTTO BOT GERMANY — automatyczna aktualizacja

Zawartość:
- app.py: dashboard Streamlit
- updater.py: pobieranie aktualnych danych z trzech zapisanych stron WestLotto
- data/games.json: dane i tabela nagród
- .github/workflows/daily-update.yml: codzienna aktualizacja GitHub Actions

INSTALACJA W REPOZYTORIUM:
1. Zastąp app.py plikiem z paczki.
2. Dodaj updater.py do głównego katalogu repozytorium.
3. Dodaj katalog data wraz z games.json.
4. Dodaj requirements.txt.
5. Dodaj .github/workflows/daily-update.yml (z zachowaniem ścieżki).
6. W GitHub otwórz zakładkę Actions i sprawdź, czy workflow jest włączony.
7. Uruchom go ręcznie raz przez Actions > Daily WestLotto data update > Run workflow.

HARMONOGRAM:
Cron 06:00 UTC = 07:00 w Niemczech zimą i 08:00 latem.
GitHub Actions może rozpocząć zadanie z kilkuminutowym opóźnieniem.

WAŻNE:
- Lista gier pozostaje stała: Viel Glück, Wild Cash, Mega 1.000.
- Gdy parser nie znajdzie wartości, zachowuje ostatnią znaną wartość i zapisuje status.
- Mega 1.000 może nie publikować kompletnego planu nagród w parsowalnej części strony; w takim wypadku trzeba sprawdzić status i nie traktować zachowanej tabeli jako potwierdzonej aktualizacji.
- To nie jest zakupowy bot. Nie ma funkcji kupowania losów.
