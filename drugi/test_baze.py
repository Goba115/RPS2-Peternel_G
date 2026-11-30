import mysql.connector
from mysql.connector import Error

try:
  # Poskus povezave na strežnik
  povezava = mysql.connector.connect(
      host="127.0.0.1",  # ali "localhost"
      port=3306,
      user="root",
      password="",  # vpiši svoje geslo, če ga imaš
  )

  if povezava.is_connected():
    info = povezava.get_server_info()
    print(f"USPEŠNO! Povezan na strežnik (verzija: {info}).")
    povezava.close()

except Error as napaka:
  print(f"NAPAKA: Povezava ni uspela -> {napaka}")
