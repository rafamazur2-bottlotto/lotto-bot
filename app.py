
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Lotto Bot Germany",
    page_icon="🎟️",
    layout="wide"
)

st.title("🎟️ LOTTO BOT GERMANY")
st.caption("Analiza internetowych zdrapek WestLotto")

st.info(
    "Panel analityczny. Wyniki będą wyświetlane "
    "na podstawie zweryfikowanych danych WestLotto."
)

games = ["Viel Glück", "Wild Cash", "Mega 1000"]

st.subheader("Nasze zdrapki")

for game in games:
    st.write(f"🎫 **{game}**")

st.divider()
st.subheader("Rankingi")

st.write("### 1. Szansa na dowolną wygraną")
st.warning("Brak aktualnych zweryfikowanych danych.")

st.write("### 2. Szansa na zysk netto")
st.warning("Brak aktualnych zweryfikowanych danych.")

st.write("### 3. Wartość oczekiwana (EV)")
st.warning("Brak aktualnych zweryfikowanych danych.")

st.divider()
st.caption(
    "Lotto Bot nie kupuje losów. "
    "Nie gwarantuje wygranej."
)
