from flask import Flask, render_template, request, send_file
from datetime import datetime, time as time_obj
import sqlite3
import threading
import time
import pandas as pd
import io

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "1234"

app = Flask(__name__)

# --- SQLite Bağlantısı ---
def get_db():
    conn = sqlite3.connect("database.db", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# --- Otomatik Çıkış Thread ---
def auto_exit_worker():
    while True:
        now = datetime.now()

        if now.hour == 19 and now.minute == 0:
            print("Otomatik çıkış işlemi çalıştı.")

            connection = get_db()
            cursor = connection.cursor()

            cursor.execute("""
                SELECT id FROM kayitlar
                WHERE date=? AND cikis_saat IS NULL
            """, (now.date().isoformat(),))

            rows = cursor.fetchall()

            for row in rows:
                cursor.execute("""
                    UPDATE kayitlar SET cikis_saat=?
                    WHERE id=?
                """, (time_obj(19, 0).isoformat(), row["id"]))

            connection.commit()
            cursor.close()
            connection.close()

        time.sleep(60)


# --- THREAD BAŞLAT ---
threading.Thread(target=auto_exit_worker, daemon=True).start()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():
    name = request.form["name"].upper()
    surname = request.form["surname"].upper()
    team = request.form["team"].upper()
    action = request.form["action"]  # in veya out

    now = datetime.now()
    today = now.date().isoformat()

    connection = get_db()
    cursor = connection.cursor()

    # Bugünün kaydı var mı?
    cursor.execute("""
        SELECT id, giris_saat, cikis_saat FROM kayitlar
        WHERE name=? AND surname=? AND team=? AND date=?
    """, (name, surname, team, today))

    result = cursor.fetchone()

    # --- GİRİŞ ---
    if action == "in":
        if result is None:
            cursor.execute("""
                INSERT INTO kayitlar (name, surname, team, date, giris_saat)
                VALUES (?, ?, ?, ?, ?)
            """, (name, surname, team, today, now.time().isoformat()))
        else:
            return "Bugün zaten giriş yapılmış!"

    # --- ÇIKIŞ ---
    elif action == "out":
        if result is None:
            return "Önce giriş yapmalısınız!"
        else:
            cursor.execute("""
                UPDATE kayitlar SET cikis_saat=?
                WHERE id=?
            """, (now.time().isoformat(), result["id"]))

    connection.commit()
    cursor.close()
    connection.close()

    return render_template(
        "sonuc.html",
        mesaj="İşlem Kaydedildi",
        saat=now.strftime("%H:%M"),
        durum_class="success"
    )


@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "GET":
        return render_template("admin_login.html")

    username = request.form["username"]
    password = request.form["password"]

    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        return render_template("admin_panel.html")
    else:
        return "Hatalı giriş! <a href='/admin'>Tekrar dene</a>"


@app.route("/download_excel")
def download_excel():
    conn = sqlite3.connect("database.db")
    df = pd.read_sql_query("SELECT * FROM kayitlar", conn)
    conn.close()

    output = io.BytesIO()
    df.to_excel(output, index=False, sheet_name="Kayitlar")
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="kayitlar.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0")
