"""Bildirimleri SQLite veritabanında saklar."""

import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .dilekce import dilekce_yaz

YENI = "Yeni İhbar"
INCELEMEDE = "İncelemede"
YONLENDIRILDI = "Saha Ekibi Yönlendirildi"
COZULDU = "Çözüldü"
DURUMLAR = (YENI, INCELEMEDE, YONLENDIRILDI, COZULDU)

# Türkiye yıl boyunca UTC+3 kullanır. Sabit fark, Windows'ta ek paket gerektirmez.
TURKIYE = timezone(timedelta(hours=3))

SEMA = """
CREATE TABLE bildirim (
    no TEXT PRIMARY KEY,
    zaman TEXT NOT NULL,
    sorun TEXT NOT NULL,
    aciklama TEXT NOT NULL,
    konum TEXT NOT NULL,
    enlem REAL,
    boylam REAL,
    risk INTEGER NOT NULL CHECK (risk BETWEEN 1 AND 5),
    durum TEXT NOT NULL,
    dilekce TEXT NOT NULL,
    foto BLOB,
    ornek INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE durum_gecmisi (
    id INTEGER PRIMARY KEY,
    no TEXT NOT NULL REFERENCES bildirim(no) ON DELETE CASCADE,
    zaman TEXT NOT NULL,
    durum TEXT NOT NULL
);
"""

ORNEKLER = [
    ("ENG-482910", "2026-10-24T10:00:00+03:00", "Tıkalı Yağmur Gideri",
     "Gider tıkandığı için su birikiyor, yaya ve engelli geçişi engelleniyor.",
     "Merkez Mah. No:12", 41.3887, 33.7827, 5, YONLENDIRILDI),
    ("ENG-829102", "2026-10-23T10:00:00+03:00", "Bozuk Kaldırım",
     "Kaldırım taşlarında çökme ve bozulma var.",
     "İnönü Cad. No:4", 41.3921, 33.7790, 3, INCELEMEDE),
    ("ENG-391029", "2026-10-22T10:00:00+03:00", "Çevre Kirliliği",
     "Meydan çevresinde atık birikmiş.",
     "Cumhuriyet Meydanı", 41.3850, 33.7880, 2, COZULDU),
]


def tarih_yaz(zaman, saat=False):
    return datetime.fromisoformat(zaman).strftime("%d.%m.%Y %H:%M" if saat else "%d.%m.%Y")


def _simdi():
    return datetime.now(TURKIYE).isoformat(timespec="seconds")


class Kayitlar:
    def __init__(self, yol=None):
        self.yol = Path(yol or os.environ.get("ENGELRADAR_DB") or "data/engelradar.db")
        self.yol.parent.mkdir(parents=True, exist_ok=True)
        self._kur()

    @contextmanager
    def _baglan(self):
        bag = sqlite3.connect(self.yol, timeout=10, isolation_level=None)
        bag.row_factory = sqlite3.Row
        try:
            bag.execute("PRAGMA foreign_keys = ON")
            bag.execute("BEGIN IMMEDIATE")
            yield bag
            bag.execute("COMMIT")
        except BaseException:
            if bag.in_transaction:
                bag.execute("ROLLBACK")
            raise
        finally:
            bag.close()

    def _kur(self):
        with self._baglan() as bag:
            if bag.execute("PRAGMA user_version").fetchone()[0]:
                return
            for komut in SEMA.split(";"):
                bag.execute(komut)
            for no, zaman, sorun, aciklama, konum, enlem, boylam, risk, durum in ORNEKLER:
                self._yaz(bag, no, zaman, sorun, aciklama, konum, (enlem, boylam),
                          risk, durum, None, ornek=1)
            bag.execute("PRAGMA user_version = 1")

    @staticmethod
    def _yaz(bag, no, zaman, sorun, aciklama, konum, nokta, risk, durum, foto, ornek=0):
        enlem, boylam = nokta or (None, None)
        dilekce = dilekce_yaz(no, tarih_yaz(zaman), konum, sorun, aciklama, risk)
        bag.execute(
            "INSERT INTO bildirim VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (no, zaman, sorun, aciklama, konum, enlem, boylam, risk, durum, dilekce, foto, ornek),
        )
        bag.execute("INSERT INTO durum_gecmisi (no, zaman, durum) VALUES (?,?,?)",
                    (no, zaman, durum))

    def ekle(self, sorun, aciklama, konum, nokta, risk, foto):
        """Bildirimi kaydeder ve takip numarasını döndürür."""
        sorun, konum = sorun.strip(), konum.strip()
        if not sorun or not konum:
            raise ValueError("Sorun ve konum boş olamaz")
        with self._baglan() as bag:
            while True:
                no = f"ENG-{secrets.randbelow(900_000) + 100_000}"
                if not bag.execute("SELECT 1 FROM bildirim WHERE no = ?", (no,)).fetchone():
                    break
            self._yaz(bag, no, _simdi(), sorun, aciklama.strip(), konum, nokta, risk, YENI, foto)
        return no

    def listele(self):
        """Yeniden eskiye bütün bildirimler. Fotoğraf dahil değildir, `foto` ile okunur."""
        with self._baglan() as bag:
            return [dict(s) for s in bag.execute(
                "SELECT no, zaman, sorun, aciklama, konum, enlem, boylam, risk, durum,"
                " dilekce, ornek FROM bildirim ORDER BY zaman DESC, rowid DESC")]

    def bul(self, no):
        no = no.strip().upper()
        if no.isdigit():
            no = f"ENG-{no}"
        return next((k for k in self.listele() if k["no"] == no), None)

    def foto(self, no):
        with self._baglan() as bag:
            satir = bag.execute("SELECT foto FROM bildirim WHERE no = ?", (no,)).fetchone()
        return satir["foto"] if satir else None

    def gecmis(self, no):
        with self._baglan() as bag:
            return [dict(s) for s in bag.execute(
                "SELECT zaman, durum FROM durum_gecmisi WHERE no = ? ORDER BY id", (no,))]

    def durum_degistir(self, no, durum):
        """Durumu günceller. Durum zaten aynıysa geçmişe satır eklemez ve False döndürür."""
        if durum not in DURUMLAR:
            raise ValueError(f"Bilinmeyen durum: {durum}")
        with self._baglan() as bag:
            degisti = bag.execute("UPDATE bildirim SET durum = ? WHERE no = ? AND durum <> ?",
                                  (durum, no, durum)).rowcount
            if degisti:
                bag.execute("INSERT INTO durum_gecmisi (no, zaman, durum) VALUES (?,?,?)",
                            (no, _simdi(), durum))
        return bool(degisti)

    def ornekleri_sil(self):
        with self._baglan() as bag:
            bag.execute("DELETE FROM bildirim WHERE ornek = 1")
