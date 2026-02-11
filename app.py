import streamlit as st
import pandas as pd
from geopy.distance import geodesic
from datetime import datetime, timedelta
from io import BytesIO

BAZA = {"Nazwa": "BAZA", "Szerokosc": 52.2297, "Dlugosc": 21.0122}
MAKS_KLIENTOW = 11
CZAS_WIZYTY_H = 1
PREDKOSC_KMH = 60
MAKS_CZAS_PRACY_H = 8

st.title("🚗 Generator Trasówki")

uploaded_file = st.file_uploader("Wgraj plik Excel", type=["xlsx"])
dzien = st.selectbox("Wybierz dzień", ["Pon", "Wt", "Sr", "Czw", "Pt"])

if uploaded_file and st.button("Generuj trasówkę"):
    df = pd.read_excel(uploaded_file)
    df = df[df["Dzien"] == dzien].copy()

    if df.empty:
        st.warning("Brak klientów na wybrany dzień.")
    else:
        df["Godzina_od"] = pd.to_datetime(df["Godzina_od"], format="%H:%M").dt.time
        df["Godzina_do"] = pd.to_datetime(df["Godzina_do"], format="%H:%M").dt.time

        nieodwiedzeni = df.to_dict("records")
        aktualny = BAZA.copy()
        aktualny_czas = datetime.strptime("08:00", "%H:%M")
        koniec_pracy = aktualny_czas + timedelta(hours=MAKS_CZAS_PRACY_H)
        trasa = []
        licznik = 0

        while nieodwiedzeni and licznik < MAKS_KLIENTOW:
            mozliwi = []

            for klient in nieodwiedzeni:
                dystans = geodesic(
                    (aktualny["Szerokosc"], aktualny["Dlugosc"]),
                    (klient["Szerokosc"], klient["Dlugosc"])
                ).km
                czas_dojazdu = timedelta(hours=dystans / PREDKOSC_KMH)
                przyjazd = aktualny_czas + czas_dojazdu
                wyjazd = przyjazd + timedelta(hours=CZAS_WIZYTY_H)
                godz_od = datetime.combine(przyjazd.date(), klient["Godzina_od"])
                godz_do = datetime.combine(przyjazd.date(), klient["Godzina_do"])

                if godz_od <= przyjazd <= godz_do and wyjazd <= koniec_pracy:
                    mozliwi.append((klient, dystans))

            if not mozliwi:
                break

            klient, _ = min(mozliwi, key=lambda x: x[1])
            dystans = geodesic(
                (aktualny["Szerokosc"], aktualny["Dlugosc"]),
                (klient["Szerokosc"], klient["Dlugosc"])
            ).km
            czas_dojazdu = timedelta(hours=dystans / PREDKOSC_KMH)
            przyjazd = aktualny_czas + czas_dojazdu
            wyjazd = przyjazd + timedelta(hours=CZAS_WIZYTY_H)

            trasa.append({
                "Kolejnosc": licznik + 1,
                "Klient": klient["Nazwa"],
                "Przyjazd": przyjazd.strftime("%H:%M"),
                "Wyjazd": wyjazd.strftime("%H:%M")
            })

            aktualny_czas = wyjazd
            aktualny = klient
            nieodwiedzeni.remove(klient)
            licznik += 1

        dystans_powrot = geodesic(
            (aktualny["Szerokosc"], aktualny["Dlugosc"]),
            (BAZA["Szerokosc"], BAZA["Dlugosc"])
        ).km
        czas_powrot = timedelta(hours=dystans_powrot / PREDKOSC_KMH)
        przyjazd_baza = aktualny_czas + czas_powrot

        trasa.append({
            "Kolejnosc": licznik + 1,
            "Klient": "POWRÓT DO BAZY",
            "Przyjazd": przyjazd_baza.strftime("%H:%M"),
            "Wyjazd": "-"
        })

        wynik_df = pd.DataFrame(trasa)
        st.success("Trasówka wygenerowana!")
        st.dataframe(wynik_df)

        output = BytesIO()
        wynik_df.to_excel(output, index=False)
        st.download_button(
            label="⬇ Pobierz trasówkę w Excel",
            data=output.getvalue(),
            file_name=f"trasowka_{dzien}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
