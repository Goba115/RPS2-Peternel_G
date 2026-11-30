import math
import os
from flask import Flask, render_template, request
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)

# Osnovna konfiguracija (brez 'database', ker ga ustvari SQL skripta)
BASE_CONFIG = {
    "host": "127.0.0.1",
    "user": "root",
    "password": "",  # Vnesi svoje geslo (pri XAMPP je privzeto prazno "")
    "charset": "utf8mb4",
}

IME_BAZE = "vremenska_postaja"
POT_DO_SQL = os.path.join("db", "vreme_podatki.sql")


def uvozi_sql_datoteko():
  """Preveri, ali tabela 'meritve' že obstaja. Če ne, uvozi db/vreme_podatki.sql."""
  povezava = None
  try:
    povezava = mysql.connector.connect(**BASE_CONFIG)
    kurzor = povezava.cursor()

    # Preverimo, če tabela že obstaja in ima podatke, da ne uvažamo 12.000 vrstic ob vsaki spremembi kode
    kurzor.execute(f"SHOW DATABASES LIKE '{IME_BAZE}'")
    if kurzor.fetchone():
      kurzor.execute(f"USE `{IME_BAZE}`")
      kurzor.execute("SHOW TABLES LIKE 'meritve'")
      if kurzor.fetchone():
        kurzor.execute("SELECT COUNT(*) FROM meritve")
        if kurzor.fetchone()[0] > 0:
          print("Baza in podatki že obstajajo. Preskakujem uvoz SQL datoteke.")
          return

    print("Uvažam db/vreme_podatki.sql ... Prosim počakaj.")
    with open(POT_DO_SQL, "r", encoding="utf-8") as datoteka:
      sql_skripta = datoteka.read()

    # multi=True omogoča izvedbo celotne SQL dump datoteke z več ukazi naenkrat
    for rezultat in kurzor.execute(sql_skripta, multi=True):
      pass

    povezava.commit()
    print("Uvoz SQL datoteke je uspešno zaključen!")

  except Error as e:
    print(f"Napaka pri uvozu SQL datoteke: {e}")
  except FileNotFoundError:
    print(f"Datoteka {POT_DO_SQL} ni bila najdena!")
  finally:
    if povezava and povezava.is_connected():
      kurzor.close()
      povezava.close()


def pridobi_podatke(poizvedba, parametri=None):
  """Pomožna funkcija za branje podatkov iz baze vremenska_postaja."""
  konfig = BASE_CONFIG.copy()
  konfig["database"] = IME_BAZE

  povezava = None
  try:
    povezava = mysql.connector.connect(**konfig)
    kurzor = povezava.cursor(dictionary=True)
    kurzor.execute(poizvedba, parametri or ())
    return kurzor.fetchall()
  except Error as e:
    print(f"Napaka pri poizvedbi: {e}")
    return []
  finally:
    if povezava and povezava.is_connected():
      kurzor.close()
      povezava.close()


@app.route("/")
def domov():
  na_stran = 1000
  # Iz URL-ja preberemo številko strani (?stran=1, ?stran=2 ...), privzeto je 1
  stran = request.args.get("stran", 1, type=int)
  if stran < 1:
    stran = 1

  odmik = (stran - 1) * na_stran

  # 1. Preštejemo vse vrstice za izračun števila strani
  stevilo_rezultat = pridobi_podatke("SELECT COUNT(*) AS skupaj FROM meritve")
  skupaj_vrstic = stevilo_rezultat[0]["skupaj"] if stevilo_rezultat else 0
  skupaj_strani = math.ceil(skupaj_vrstic / na_stran) if skupaj_vrstic > 0 else 1

  # 2. Pridobimo točno 1000 vrstic za trenutno stran (urejeno od najnovejših ali po ID)
  sql = """
        SELECT id, cas, epoch, uptime_ms, temperatura, tlak, napetost, rssi, snr, `vnešeno`
        FROM meritve
        ORDER BY cas DESC
        LIMIT %s OFFSET %s
    """
  meritve = pridobi_podatke(sql, (na_stran, odmik))

  return render_template(
      "index.html",
      meritve=meritve,
      stran=stran,
      skupaj_strani=skupaj_strani,
      skupaj_vrstic=skupaj_vrstic,
      na_stran=na_stran,
  )


if __name__ == "__main__":
  # Ob zagonu aplikacije najprej izvedemo SQL skripto
  uvozi_sql_datoteko()
  app.run(debug=True)
