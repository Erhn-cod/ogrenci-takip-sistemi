import os
import sqlite3
from ornek_veri import siniflar, ogrenciler, puan_kayitlari, odevler


def db_yolu(demo):
    if demo:
        return "demo.db"
    klasor = os.path.join(os.getenv("APPDATA", "."), "OgrenciTakip")
    os.makedirs(klasor, exist_ok=True)
    return os.path.join(klasor, "ogrenci_takip.db")


def baglan(demo=False):
    baglanti = sqlite3.connect(db_yolu(demo))
    baglanti.execute("PRAGMA foreign_keys = ON")
    return baglanti


def tablolari_olustur(baglanti):
    baglanti.executescript("""
        CREATE TABLE IF NOT EXISTS siniflar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ad TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS ogrenciler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sinif_id INTEGER NOT NULL REFERENCES siniflar(id),
            ad_soyad TEXT NOT NULL,
            okul_no TEXT NOT NULL UNIQUE
        );
        CREATE TABLE IF NOT EXISTS puan_kayitlari (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ogrenci_id INTEGER NOT NULL REFERENCES ogrenciler(id),
            tarih TEXT NOT NULL,
            puan INTEGER NOT NULL,
            neden TEXT
        );
        CREATE TABLE IF NOT EXISTS odevler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sinif_id INTEGER NOT NULL REFERENCES siniflar(id),
            baslik TEXT NOT NULL,
            tarih TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS odev_durumlari (
            odev_id INTEGER NOT NULL REFERENCES odevler(id),
            ogrenci_id INTEGER NOT NULL REFERENCES ogrenciler(id),
            durum TEXT NOT NULL,
            PRIMARY KEY (odev_id, ogrenci_id)
        );
    """)
    baglanti.commit()


def ornek_veriyi_yukle(baglanti):
    # Veritabanı doluysa tekrar yükleme
    if baglanti.execute("SELECT COUNT(*) FROM siniflar").fetchone()[0] > 0:
        return

    sinif_idleri = {}
    for ad in siniflar:
        imlec = baglanti.execute("INSERT INTO siniflar (ad) VALUES (?)", (ad,))
        sinif_idleri[ad] = imlec.lastrowid

    ogrenci_idleri = {}
    for o in ogrenciler:
        imlec = baglanti.execute(
            "INSERT INTO ogrenciler (sinif_id, ad_soyad, okul_no) VALUES (?, ?, ?)",
            (sinif_idleri[o["sinif"]], o["ad_soyad"], o["okul_no"]),
        )
        ogrenci_idleri[o["okul_no"]] = imlec.lastrowid

    for p in puan_kayitlari:
        baglanti.execute(
            "INSERT INTO puan_kayitlari (ogrenci_id, tarih, puan, neden) VALUES (?, ?, ?, ?)",
            (ogrenci_idleri[p["okul_no"]], p["tarih"], p["puan"], p["neden"]),
        )

    for odev in odevler:
        imlec = baglanti.execute(
            "INSERT INTO odevler (sinif_id, baslik, tarih) VALUES (?, ?, ?)",
            (sinif_idleri[odev["sinif"]], odev["baslik"], odev["tarih"]),
        )
        odev_id = imlec.lastrowid
        for okul_no, durum in odev["durumlar"].items():
            baglanti.execute(
                "INSERT INTO odev_durumlari (odev_id, ogrenci_id, durum) VALUES (?, ?, ?)",
                (odev_id, ogrenci_idleri[okul_no], durum),
            )

    baglanti.commit()


def siniflari_getir(baglanti):
    # Her sınıf için: (id, ad, öğrenci sayısı)
    return baglanti.execute("""
        SELECT s.id, s.ad, COUNT(o.id)
        FROM siniflar s
        LEFT JOIN ogrenciler o ON o.sinif_id = s.id
        GROUP BY s.id
        ORDER BY s.ad
    """).fetchall()


def sinif_ekle(baglanti, ad):
    baglanti.execute("INSERT INTO siniflar (ad) VALUES (?)", (ad,))
    baglanti.commit()


def yoklama_tablosu_olustur(baglanti):
    baglanti.execute("""
        CREATE TABLE IF NOT EXISTS yoklama (
            ogrenci_id INTEGER NOT NULL REFERENCES ogrenciler(id),
            tarih TEXT NOT NULL,
            var INTEGER NOT NULL,
            PRIMARY KEY (ogrenci_id, tarih)
        )
    """)
    baglanti.commit()


def ogrencileri_getir(baglanti, sinif_id, tarih):
    # Her öğrenci için: (id, ad_soyad, okul_no, toplam puan, bugün derste mi)
    return baglanti.execute("""
        SELECT o.id, o.ad_soyad, o.okul_no,
               COALESCE((SELECT SUM(p.puan) FROM puan_kayitlari p
                         WHERE p.ogrenci_id = o.id), 0),
               COALESCE((SELECT y.var FROM yoklama y
                         WHERE y.ogrenci_id = o.id AND y.tarih = ?), 0)
        FROM ogrenciler o
        WHERE o.sinif_id = ?
        ORDER BY o.ad_soyad
    """, (tarih, sinif_id)).fetchall()


def yoklama_kaydet(baglanti, ogrenci_id, tarih, var):
    baglanti.execute(
        "INSERT OR REPLACE INTO yoklama (ogrenci_id, tarih, var) VALUES (?, ?, ?)",
        (ogrenci_id, tarih, var),
    )
    baglanti.commit()


def puan_ekle(baglanti, ogrenci_id, tarih, puan, neden=""):
    imlec = baglanti.execute(
        "INSERT INTO puan_kayitlari (ogrenci_id, tarih, puan, neden) VALUES (?, ?, ?, ?)",
        (ogrenci_id, tarih, puan, neden),
    )
    baglanti.commit()
    return imlec.lastrowid  # geri almak için kaydın numarası


def puan_sil(baglanti, kayit_id):
    baglanti.execute("DELETE FROM puan_kayitlari WHERE id = ?", (kayit_id,))
    baglanti.commit()


def odevleri_getir(baglanti, sinif_id):
    # En yeni ödev en üstte: (id, başlık, tarih)
    return baglanti.execute(
        "SELECT id, baslik, tarih FROM odevler WHERE sinif_id = ? ORDER BY tarih DESC, id DESC",
        (sinif_id,),
    ).fetchall()


def odev_ekle(baglanti, sinif_id, baslik, tarih):
    imlec = baglanti.execute(
        "INSERT INTO odevler (sinif_id, baslik, tarih) VALUES (?, ?, ?)",
        (sinif_id, baslik, tarih),
    )
    baglanti.commit()
    return imlec.lastrowid


def odev_durumlari_getir(baglanti, odev_id, sinif_id):
    # Her öğrenci için: (id, ad_soyad, okul_no, durum). Durum işaretlenmediyse None gelir.
    return baglanti.execute("""
        SELECT o.id, o.ad_soyad, o.okul_no, d.durum
        FROM ogrenciler o
        LEFT JOIN odev_durumlari d ON d.ogrenci_id = o.id AND d.odev_id = ?
        WHERE o.sinif_id = ?
        ORDER BY o.ad_soyad
    """, (odev_id, sinif_id)).fetchall()


def odev_durumu_kaydet(baglanti, odev_id, ogrenci_id, durum):
    baglanti.execute(
        "INSERT OR REPLACE INTO odev_durumlari (odev_id, ogrenci_id, durum) VALUES (?, ?, ?)",
        (odev_id, ogrenci_id, durum),
    )
    baglanti.commit()


def odev_isaretlenmeyenleri_yapildi_yap(baglanti, odev_id, sinif_id):
    # INSERT OR IGNORE: zaten durumu olan öğrencilere dokunmaz
    baglanti.execute("""
        INSERT OR IGNORE INTO odev_durumlari (odev_id, ogrenci_id, durum)
        SELECT ?, id, 'yapıldı' FROM ogrenciler WHERE sinif_id = ?
    """, (odev_id, sinif_id))
    baglanti.commit()


def ayin_ogrencisi_tablosu_olustur(baglanti):
    baglanti.execute("""
        CREATE TABLE IF NOT EXISTS ayin_ogrencisi (
            sinif_id INTEGER NOT NULL REFERENCES siniflar(id),
            ay TEXT NOT NULL,
            ogrenci_id INTEGER NOT NULL REFERENCES ogrenciler(id),
            PRIMARY KEY (sinif_id, ay)
        )
    """)
    baglanti.commit()


def aylari_getir(baglanti, sinif_id):
    # Sınıfta puan ya da ödev kaydı olan aylar, "2026-11" biçiminde
    satirlar = baglanti.execute("""
        SELECT substr(p.tarih, 1, 7) FROM puan_kayitlari p
        JOIN ogrenciler o ON o.id = p.ogrenci_id
        WHERE o.sinif_id = ?
        UNION
        SELECT substr(tarih, 1, 7) FROM odevler WHERE sinif_id = ?
    """, (sinif_id, sinif_id)).fetchall()
    return [s[0] for s in satirlar]


def lig_getir(baglanti, sinif_id, ay):
    # Her öğrenci için: (id, ad_soyad, okul_no, ay puanı, yapıldı, eksik, yapılmadı)
    return baglanti.execute("""
        SELECT o.id, o.ad_soyad, o.okul_no,
               COALESCE((SELECT SUM(p.puan) FROM puan_kayitlari p
                         WHERE p.ogrenci_id = o.id AND substr(p.tarih, 1, 7) = ?), 0),
               (SELECT COUNT(*) FROM odev_durumlari d JOIN odevler od ON od.id = d.odev_id
                WHERE d.ogrenci_id = o.id AND d.durum = 'yapıldı'
                  AND substr(od.tarih, 1, 7) = ?),
               (SELECT COUNT(*) FROM odev_durumlari d JOIN odevler od ON od.id = d.odev_id
                WHERE d.ogrenci_id = o.id AND d.durum = 'eksik'
                  AND substr(od.tarih, 1, 7) = ?),
               (SELECT COUNT(*) FROM odev_durumlari d JOIN odevler od ON od.id = d.odev_id
                WHERE d.ogrenci_id = o.id AND d.durum = 'yapılmadı'
                  AND substr(od.tarih, 1, 7) = ?)
        FROM ogrenciler o
        WHERE o.sinif_id = ?
    """, (ay, ay, ay, ay, sinif_id)).fetchall()


def ayin_ogrencisi_kaydet(baglanti, sinif_id, ay, ogrenci_id):
    baglanti.execute(
        "INSERT OR REPLACE INTO ayin_ogrencisi (sinif_id, ay, ogrenci_id) VALUES (?, ?, ?)",
        (sinif_id, ay, ogrenci_id),
    )
    baglanti.commit()


def ayin_ogrencisi_getir(baglanti, sinif_id, ay):
    # Kayıtlıysa (ogrenci_id, ad_soyad), değilse None
    return baglanti.execute("""
        SELECT o.id, o.ad_soyad FROM ayin_ogrencisi a
        JOIN ogrenciler o ON o.id = a.ogrenci_id
        WHERE a.sinif_id = ? AND a.ay = ?
    """, (sinif_id, ay)).fetchone()


def gecmis_kazananlar(baglanti, sinif_id):
    # En yeni ay en üstte: (ay, ad_soyad)
    return baglanti.execute("""
        SELECT a.ay, o.ad_soyad FROM ayin_ogrencisi a
        JOIN ogrenciler o ON o.id = a.ogrenci_id
        WHERE a.sinif_id = ?
        ORDER BY a.ay DESC
    """, (sinif_id,)).fetchall()


def ogrenci_ekle(baglanti, sinif_id, ad_soyad, okul_no):
    baglanti.execute(
        "INSERT INTO ogrenciler (sinif_id, ad_soyad, okul_no) VALUES (?, ?, ?)",
        (sinif_id, ad_soyad, okul_no),
    )
    baglanti.commit()


def sinif_adini_degistir(baglanti, sinif_id, yeni_ad):
    baglanti.execute("UPDATE siniflar SET ad = ? WHERE id = ?", (yeni_ad, sinif_id))
    baglanti.commit()


def ogrenci_guncelle(baglanti, ogrenci_id, ad_soyad, okul_no):
    baglanti.execute(
        "UPDATE ogrenciler SET ad_soyad = ?, okul_no = ? WHERE id = ?",
        (ad_soyad, okul_no, ogrenci_id),
    )
    baglanti.commit()


def ogrenci_sil(baglanti, ogrenci_id):
    # Önce öğrenciye bağlı kayıtlar, en son öğrencinin kendisi silinir
    for tablo in ("puan_kayitlari", "yoklama", "odev_durumlari", "ayin_ogrencisi"):
        baglanti.execute(f"DELETE FROM {tablo} WHERE ogrenci_id = ?", (ogrenci_id,))
    baglanti.execute("DELETE FROM ogrenciler WHERE id = ?", (ogrenci_id,))
    baglanti.commit()


def odev_sil(baglanti, odev_id):
    baglanti.execute("DELETE FROM odev_durumlari WHERE odev_id = ?", (odev_id,))
    baglanti.execute("DELETE FROM odevler WHERE id = ?", (odev_id,))
    baglanti.commit()


def sinif_sil(baglanti, sinif_id):
    ogrenciler_alt = "(SELECT id FROM ogrenciler WHERE sinif_id = ?)"
    odevler_alt = "(SELECT id FROM odevler WHERE sinif_id = ?)"
    baglanti.execute(f"DELETE FROM puan_kayitlari WHERE ogrenci_id IN {ogrenciler_alt}", (sinif_id,))
    baglanti.execute(f"DELETE FROM yoklama WHERE ogrenci_id IN {ogrenciler_alt}", (sinif_id,))
    baglanti.execute(f"DELETE FROM odev_durumlari WHERE ogrenci_id IN {ogrenciler_alt}", (sinif_id,))
    baglanti.execute(f"DELETE FROM odev_durumlari WHERE odev_id IN {odevler_alt}", (sinif_id,))
    baglanti.execute("DELETE FROM ayin_ogrencisi WHERE sinif_id = ?", (sinif_id,))
    baglanti.execute("DELETE FROM odevler WHERE sinif_id = ?", (sinif_id,))
    baglanti.execute("DELETE FROM ogrenciler WHERE sinif_id = ?", (sinif_id,))
    baglanti.execute("DELETE FROM siniflar WHERE id = ?", (sinif_id,))
    baglanti.commit()
