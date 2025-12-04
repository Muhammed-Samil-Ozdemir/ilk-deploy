import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS kayitlar (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    surname TEXT,
    team TEXT,
    date TEXT,
    giris_saat TEXT,
    cikis_saat TEXT
)
""")

conn.commit()
conn.close()

print("SQLite veritabanı oluşturuldu!")
