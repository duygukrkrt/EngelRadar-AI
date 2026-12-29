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

# Sürüm 2: vatandaş hesapları. Eski veritabanlarına da uygulanır, kayıtlara dokunmaz.
SEMA_2 = """
CREATE TABLE kullanici (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT NOT NULL,
    soyad TEXT NOT NULL,
    eposta TEXT UNIQUE,
    telefon TEXT UNIQUE,
    tuz BLOB NOT NULL,
    ozet BLOB NOT NULL,
    zaman TEXT NOT NULL,
    CHECK (eposta IS NOT NULL OR telefon IS NOT NULL)
);
CREATE TABLE giris_denemesi (kimlik TEXT NOT NULL, zaman REAL NOT NULL);
ALTER TABLE bildirim ADD COLUMN kullanici_id INTEGER REFERENCES kullanici(id) ON DELETE SET NULL;
"""

# Sürüm 3: belediyeye gönderim kayıtları.
SEMA_3 = """
CREATE TABLE gonderim (
    id INTEGER PRIMARY KEY,
    no TEXT NOT NULL REFERENCES bildirim(no) ON DELETE CASCADE,
    zaman TEXT NOT NULL,
    belediye TEXT NOT NULL,
    gercek INTEGER NOT NULL
);
"""

# Sürüm 4: hatırlanan girişler. Anahtarın kendisi değil özeti saklanır.
SEMA_4 = """
CREATE TABLE oturum (
    ozet TEXT PRIMARY KEY,
    kullanici_id INTEGER NOT NULL REFERENCES kullanici(id) ON DELETE CASCADE,
    bitis REAL NOT NULL
);
"""

# Hesabın kötüye kullanılmasını ve Gmail'in günlük sınırını aşmayı önler.
GUNLUK_GONDERIM = 100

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
    def baglan(self):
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
        with self.baglan() as bag:
            surum = bag.execute("PRAGMA user_version").fetchone()[0]
            if surum < 1:
                for komut in SEMA.split(";"):
                    bag.execute(komut)
                for no, zaman, sorun, aciklama, konum, enlem, boylam, risk, durum in ORNEKLER:
                    self._yaz(bag, no, zaman, sorun, aciklama, konum, (enlem, boylam),
                              risk, durum, None, ornek=1)
            if surum < 2:
                for komut in SEMA_2.split(";"):
                    bag.execute(komut)
            if surum < 3:
                for komut in SEMA_3.split(";"):
                    bag.execute(komut)
            if surum < 4:
                for komut in SEMA_4.split(";"):
                    bag.execute(komut)
                bag.execute("PRAGMA user_version = 4")

    @staticmethod
    def _yaz(bag, no, zaman, sorun, aciklama, konum, nokta, risk, durum, foto, ornek=0):
        enlem, boylam = nokta or (None, None)
        dilekce = dilekce_yaz(no, tarih_yaz(zaman), konum, sorun, aciklama, risk)
        bag.execute(
            "INSERT INTO bildirim (no, zaman, sorun, aciklama, konum, enlem, boylam, risk, durum,"
            " dilekce, foto, ornek) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (no, zaman, sorun, aciklama, konum, enlem, boylam, risk, durum, dilekce, foto, ornek),
        )
        bag.execute("INSERT INTO durum_gecmisi (no, zaman, durum) VALUES (?,?,?)",
                    (no, zaman, durum))

    def ekle(self, sorun, aciklama, konum, nokta, risk, foto, kullanici_id=None):
        """Bildirimi kaydeder ve takip numarasını döndürür."""
        sorun, konum = sorun.strip(), konum.strip()
        if not sorun or not konum:
            raise ValueError("Sorun ve konum boş olamaz")
        with self.baglan() as bag:
            while True:
                no = f"ENG-{secrets.randbelow(900_000) + 100_000}"
                if not bag.execute("SELECT 1 FROM bildirim WHERE no = ?", (no,)).fetchone():
                    break
            self._yaz(bag, no, _simdi(), sorun, aciklama.strip(), konum, nokta, risk, YENI, foto)
            bag.execute("UPDATE bildirim SET kullanici_id = ? WHERE no = ?", (kullanici_id, no))
        return no

    def listele(self):
        """Yeniden eskiye bütün bildirimler. Fotoğraf dahil değildir, `foto` ile okunur."""
        with self.baglan() as bag:
            return [dict(s) for s in bag.execute(
                "SELECT no, zaman, sorun, aciklama, konum, enlem, boylam, risk, durum,"
                " dilekce, ornek, kullanici_id FROM bildirim ORDER BY zaman DESC, rowid DESC")]

    def bul(self, no):
        no = no.strip().upper()
        if no.isdigit():
            no = f"ENG-{no}"
        return next((k for k in self.listele() if k["no"] == no), None)

    def foto(self, no):
        with self.baglan() as bag:
            satir = bag.execute("SELECT foto FROM bildirim WHERE no = ?", (no,)).fetchone()
        return satir["foto"] if satir else None

    def gecmis(self, no):
        with self.baglan() as bag:
            return [dict(s) for s in bag.execute(
                "SELECT zaman, durum FROM durum_gecmisi WHERE no = ? ORDER BY id", (no,))]

    def durum_degistir(self, no, durum):
        """Durumu günceller. Durum zaten aynıysa geçmişe satır eklemez ve False döndürür."""
        if durum not in DURUMLAR:
            raise ValueError(f"Bilinmeyen durum: {durum}")
        with self.baglan() as bag:
            degisti = bag.execute("UPDATE bildirim SET durum = ? WHERE no = ? AND durum <> ?",
                                  (durum, no, durum)).rowcount
            if degisti:
                bag.execute("INSERT INTO durum_gecmisi (no, zaman, durum) VALUES (?,?,?)",
                            (no, _simdi(), durum))
        return bool(degisti)

    def gonderim_ayir(self, no, belediye, gercek):
        """Göndermeden önce kayıt açar, böylece aynı dilekçe iki kez gitmez. İzin yoksa None."""
        with self.baglan() as bag:
            gitti = bag.execute("SELECT 1 FROM gonderim WHERE no = ? AND gercek = 1", (no,)).fetchone()
            bugun = bag.execute("SELECT COUNT(*) FROM gonderim WHERE zaman >= ?",
                                (_simdi()[:10],)).fetchone()[0]
            if (gercek and gitti) or bugun >= GUNLUK_GONDERIM:
                return None
            return bag.execute("INSERT INTO gonderim (no, zaman, belediye, gercek) VALUES (?,?,?,?)",
                               (no, _simdi(), belediye, int(gercek))).lastrowid

    def gonderim_iptal(self, gonderim_id):
        with self.baglan() as bag:
            bag.execute("DELETE FROM gonderim WHERE id = ?", (gonderim_id,))

    def son_gonderim(self, no):
        """Varsa gerçek gönderimi, yoksa son test gönderimini döndürür."""
        with self.baglan() as bag:
            satir = bag.execute("SELECT zaman, belediye, gercek FROM gonderim WHERE no = ?"
                                " ORDER BY gercek DESC, id DESC", (no,)).fetchone()
        return dict(satir) if satir else None

    def ornekleri_sil(self):
        with self.baglan() as bag:
            bag.execute("DELETE FROM bildirim WHERE ornek = 1")
