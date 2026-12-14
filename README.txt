LOTTO BOT GERMANY — wersja do Streamlit Cloud / komputera

ZAWARTOŚĆ
- app.py                 dashboard i trzy rankingi
- updater.py             ostrożna aktualizacja danych z publicznych stron
- data/games.json        stała lista trzech gier i dane początkowe
- requirements.txt       wymagane biblioteki
- logs/                  logi aktualizacji

LISTA GIER
Zachowano wyłącznie: Viel Glück, Wild Cash i Mega 1000.
Nie dodawaj sezonowych zdrapek.

WAŻNE O DANYCH
- „Dowolna wygrana” nie oznacza automatycznie zysku netto.
- Szansa zysku netto pozostaje „Brak danych”, jeśli nie jest oficjalnie podana.
- Mega 1000: plan nagród i seria zostały przepisane ze zrzutu ekranu. Cena 10 EUR wynika z informacji podanej w rozmowie. Nie udało się potwierdzić adresu oficjalnej strony ani szans, dlatego pola te pozostają puste.
- EV Mega 1000 (-4 EUR) to obliczenie z planu nagród: 7 200 000 EUR / 1 200 000 losów = 6 EUR wypłaty brutto na los; minus cena 10 EUR. To EV planu, nie prognoza wyniku konkretnego losu.
- Dla Viel Glück i Wild Cash EV netto wynosi -0,52 EUR na los na podstawie planu nagród i serii.
- Bot nie kupuje losów i nie przewiduje wyników.

URUCHOMIENIE NA KOMPUTERZE WINDOWS
1. Zainstaluj Python 3.12 lub nowszy.
2. Otwórz PowerShell w folderze LottoBot_AutoUpdate.
3. Wykonaj:
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   streamlit run app.py

RĘCZNA AKTUALIZACJA
W aktywnym środowisku uruchom:
   python updater.py

STREAMLIT CLOUD
Wgraj zawartość folderu do repozytorium GitHub, zachowując folder data i jego plik games.json. W ustawieniach aplikacji wybierz app.py jako plik główny.
Samo uruchomienie dashboardu nie zapewnia codziennego harmonogramu aktualizacji. Streamlit Cloud nie uruchamia automatycznie updater.py codziennie.

Jeżeli WestLotto zmieni układ strony, parser może nie rozpoznać danych. W takim przypadku zachowa ostatnie zapisane wartości i dopisze błąd do logs/updater.log.
