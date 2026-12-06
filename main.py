import sqlite3
import sys
from datetime import date
from tkinter import messagebox
import customtkinter as ctk
import veritabani

ctk.set_appearance_mode("light")

# Script olarak (PyCharm) çalışırken demo, .exe olunca gerçek mod
DEMO_MODU = not getattr(sys, "frozen", False)

ARKA = "#ECEFF3"  # istediğin gri tonuyla değiştirebilirsin
KART = "#FFFFFF"
KENAR = "#E2E8F0"
MAVI = "#2563EB"
YESIL = "#16A34A"
KIRMIZI = "#DC2626"
ALTIN = "#D97706"
GUMUS = "#94A3B8"
BRONZ = "#B45309"
METIN = "#0F172A"
METIN_SOLUK = "#64748B"

PODYUM = {1: ALTIN, 2: GUMUS, 3: BRONZ}

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

# (veritabanındaki değer, butondaki yazı, koyu renk, açık renk)
ODEV_DURUMLARI = [
    ("yapıldı", "Yapıldı", YESIL, "#DCFCE7"),
    ("eksik", "Eksik", ALTIN, "#FEF3C7"),
    ("yapılmadı", "Yapılmadı", KIRMIZI, "#FEE2E2"),
]


def turkce_kucult(yazi):
    # Python'un lower() fonksiyonu İ ve I harflerini Türkçe'ye göre çevirmez
    return yazi.replace("İ", "i").replace("I", "ı").lower()


def ay_yazisi(ay):
    # "2026-11" -> "Kasım 2026"
    yil, ay_no = ay.split("-")
    return f"{AYLAR[int(ay_no) - 1]} {yil}"


class FormPenceresi(ctk.CTkToplevel):
    """Önceden doldurulmuş alanlarla küçük düzenleme penceresi.

    kaydet: alan değerlerini alan bir fonksiyon. Hata varsa hata yazısını,
    sorun yoksa None döndürür.
    """

    def __init__(self, ana, baslik, alanlar, kaydet):
        super().__init__(ana)
        self.title(baslik)
        self.geometry(f"360x{150 + 75 * len(alanlar)}")
        self.configure(fg_color=ARKA)
        self.resizable(False, False)
        self.transient(ana)
        self.kaydet = kaydet
        self.girdiler = []

        for etiket, deger in alanlar:
            ctk.CTkLabel(self, text=etiket, text_color=METIN).pack(
                anchor="w", padx=24, pady=(16, 2))
            giris = ctk.CTkEntry(self, width=312)
            giris.insert(0, deger)
            giris.pack(padx=24)
            self.girdiler.append(giris)

        self.hata = ctk.CTkLabel(self, text="", text_color=KIRMIZI)
        self.hata.pack(pady=(10, 0))

        satir = ctk.CTkFrame(self, fg_color="transparent")
        satir.pack(pady=8)
        ctk.CTkButton(satir, text="Kaydet", width=120, fg_color=MAVI,
                      command=self.tamam).pack(side="left", padx=6)
        ctk.CTkButton(satir, text="İptal", width=120, fg_color=METIN_SOLUK,
                      command=self.destroy).pack(side="left", padx=6)

        self.after(150, self.odakla)

    def odakla(self):
        self.grab_set()
        self.girdiler[0].focus()

    def tamam(self):
        degerler = [g.get().strip() for g in self.girdiler]
        if not all(degerler):
            self.hata.configure(text="Alanlar boş bırakılamaz")
            return
        hata = self.kaydet(*degerler)
        if hata:
            self.hata.configure(text=hata)
        else:
            self.destroy()


class Uygulama(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Öğrenci Takip Sistemi")
        self.geometry("900x700")
        self.configure(fg_color=ARKA)

        self.baglanti = veritabani.baglan(DEMO_MODU)
        veritabani.tablolari_olustur(self.baglanti)
        veritabani.yoklama_tablosu_olustur(self.baglanti)
        veritabani.ayin_ogrencisi_tablosu_olustur(self.baglanti)
        if DEMO_MODU:
            veritabani.ornek_veriyi_yukle(self.baglanti)

        self.bugun = date.today().isoformat()
        self.aktif_sinif = None   # (sinif_id, ad)
        self.aktif_odev = None    # seçili ödevin id'si
        self.son_kayit = None     # (kayit_id, öğrenci adı, puan)

        self.icerik = ctk.CTkFrame(self, fg_color="transparent")
        self.icerik.pack(fill="both", expand=True)

        self.sinif_listesi_goster()

    def temizle(self):
        for parca in self.icerik.winfo_children():
            parca.destroy()

    def mesaj_goster(self, yazi, hata=False):
        self.durum.configure(text=yazi, text_color=KIRMIZI if hata else METIN_SOLUK)

    # ---------------- EKRAN 1: SINIF LİSTESİ ----------------

    def sinif_listesi_goster(self):
        self.temizle()
        self.aktif_sinif = None

        ust = ctk.CTkFrame(self.icerik, fg_color="transparent")
        ust.pack(fill="x", padx=24, pady=(24, 8))
        ctk.CTkLabel(ust, text="Sınıflarım", font=("Segoe UI", 26, "bold"),
                     text_color=METIN).pack(side="left")
        ctk.CTkButton(ust, text="+ Yeni Sınıf", fg_color=MAVI,
                      command=self.sinif_ekle).pack(side="right")

        self.liste = ctk.CTkScrollableFrame(self.icerik, fg_color="transparent")
        self.liste.pack(fill="both", expand=True, padx=24, pady=8)

        self.durum = ctk.CTkLabel(self.icerik, text="Bir sınıfa tıkla",
                                  text_color=METIN_SOLUK)
        self.durum.pack(pady=(0, 12))

        self.siniflari_ciz()

    def siniflari_ciz(self):
        for kart in self.liste.winfo_children():
            kart.destroy()

        for sinif_id, ad, ogrenci_sayisi in veritabani.siniflari_getir(self.baglanti):
            kart = ctk.CTkFrame(self.liste, fg_color=KART, border_width=1,
                                border_color=KENAR, corner_radius=12)
            kart.pack(fill="x", pady=6)

            # Sağdaki butonlar önce yerleştirilir ki yazı alanı kalan yeri alsın
            ctk.CTkButton(kart, text="Sil", width=60, fg_color="#FEE2E2",
                          text_color=KIRMIZI, hover_color="#FECACA",
                          command=lambda i=sinif_id, a=ad: self.sinif_sil(i, a)
                          ).pack(side="right", padx=(4, 16), pady=14)
            ctk.CTkButton(kart, text="Düzenle", width=80, fg_color="#E2E8F0",
                          text_color=METIN, hover_color="#CBD5E1",
                          command=lambda i=sinif_id, a=ad: self.sinif_duzenle(i, a)
                          ).pack(side="right", padx=4, pady=14)

            yazi_alani = ctk.CTkFrame(kart, fg_color="transparent")
            yazi_alani.pack(side="left", fill="x", expand=True)
            baslik = ctk.CTkLabel(yazi_alani, text=ad, font=("Segoe UI", 20, "bold"),
                                  text_color=METIN)
            baslik.pack(anchor="w", padx=20, pady=(14, 0))
            alt = ctk.CTkLabel(yazi_alani, text=f"{ogrenci_sayisi} öğrenci",
                               text_color=METIN_SOLUK)
            alt.pack(anchor="w", padx=20, pady=(0, 14))

            # Kartın boş yerlerine ve yazılara tıklayınca sınıf açılır
            for parca in (kart, yazi_alani, baslik, alt):
                parca.bind("<Button-1>",
                           lambda olay, i=sinif_id, a=ad: self.detay_goster(i, a))
                parca.configure(cursor="hand2")

    def sinif_ekle(self):
        pencere = ctk.CTkInputDialog(text="Sınıf adı:", title="Yeni Sınıf")
        ad = pencere.get_input()
        if not ad or not ad.strip():
            return
        try:
            veritabani.sinif_ekle(self.baglanti, ad.strip())
        except sqlite3.IntegrityError:
            self.mesaj_goster("Bu sınıf zaten var", hata=True)
            return
        self.siniflari_ciz()

    def sinif_duzenle(self, sinif_id, ad):
        def kaydet(yeni_ad):
            try:
                veritabani.sinif_adini_degistir(self.baglanti, sinif_id, yeni_ad)
            except sqlite3.IntegrityError:
                return "Bu isimde bir sınıf zaten var"
            self.siniflari_ciz()
            return None

        FormPenceresi(self, "Sınıfı Düzenle", [("Sınıf adı", ad)], kaydet)

    def sinif_sil(self, sinif_id, ad):
        onay = messagebox.askyesno(
            "Sınıfı Sil",
            f"'{ad}' sınıfı; öğrencileri, puanları ve ödevleriyle birlikte silinecek.\n"
            "Bu işlem geri alınamaz. Silinsin mi?",
            parent=self)
        if onay:
            veritabani.sinif_sil(self.baglanti, sinif_id)
            self.after(10, self.siniflari_ciz)

    # ---------------- ORTAK PARÇALAR ----------------

    def alt_ekran_ust(self, baslik):
        # Sınıf detayından açılan ekranların ortak üst çubuğu
        sinif_id, ad = self.aktif_sinif
        ust = ctk.CTkFrame(self.icerik, fg_color="transparent")
        ust.pack(fill="x", padx=24, pady=(24, 8))
        ctk.CTkButton(ust, text=f"← {ad}", width=100, fg_color="#E2E8F0",
                      text_color=METIN, hover_color="#CBD5E1",
                      command=lambda: self.detay_goster(sinif_id, ad)).pack(side="left")
        ctk.CTkLabel(ust, text=baslik, font=("Segoe UI", 26, "bold"),
                     text_color=METIN).pack(side="left", padx=16)
        return ust

    def ay_secici_yap(self, ust, ekran_fonksiyonu, secili_ay):
        # Ay menüsü: seçilince aynı ekran o ay için yeniden çizilir
        sinif_id, _ = self.aktif_sinif
        aylar = veritabani.aylari_getir(self.baglanti, sinif_id)
        aylar.append(self.bugun[:7])
        aylar.append(secili_ay)
        aylar = sorted(set(aylar), reverse=True)

        etiketler = {ay_yazisi(a): a for a in aylar}
        menu = ctk.CTkOptionMenu(ust, values=list(etiketler.keys()), width=150,
                                 fg_color=MAVI,
                                 command=lambda e: ekran_fonksiyonu(etiketler[e]))
        menu.set(ay_yazisi(secili_ay))
        menu.pack(side="right")

    # ---------------- EKRAN 2: SINIF DETAYI ----------------

    def detay_goster(self, sinif_id, ad):
        self.temizle()
        self.aktif_sinif = (sinif_id, ad)
        self.son_kayit = None

        ust = ctk.CTkFrame(self.icerik, fg_color="transparent")
        ust.pack(fill="x", padx=24, pady=(24, 8))
        ctk.CTkButton(ust, text="← Sınıflar", width=100, fg_color="#E2E8F0",
                      text_color=METIN, hover_color="#CBD5E1",
                      command=self.sinif_listesi_goster).pack(side="left")
        ctk.CTkLabel(ust, text=ad, font=("Segoe UI", 26, "bold"),
                     text_color=METIN).pack(side="left", padx=16)
        ctk.CTkButton(ust, text="Ödev Kontrolü", width=110, fg_color=MAVI,
                      command=lambda: self.odev_ekrani_goster()).pack(side="right", padx=4)
        ctk.CTkButton(ust, text="Lig", width=60, fg_color=MAVI,
                      command=lambda: self.lig_ekrani_goster()).pack(side="right", padx=4)
        ctk.CTkButton(ust, text="Ayın Öğrencisi", width=120, fg_color=ALTIN,
                      hover_color=BRONZ,
                      command=lambda: self.ayin_ogrencisi_ekrani_goster()).pack(side="right", padx=4)
        self.geri_al_dugme = ctk.CTkButton(ust, text="Geri Al", width=80,
                                           fg_color=METIN_SOLUK, state="disabled",
                                           command=self.geri_al)
        self.geri_al_dugme.pack(side="right", padx=4)

        orta = ctk.CTkFrame(self.icerik, fg_color="transparent")
        orta.pack(fill="x", padx=24, pady=(0, 8))
        self.arama = ctk.StringVar()
        ctk.CTkEntry(orta, textvariable=self.arama, width=260,
                     placeholder_text="Ad veya numara ara...").pack(side="left")
        ctk.CTkButton(orta, text="+ Öğrenci", width=90, fg_color=YESIL,
                      command=self.ogrenci_ekle).pack(side="left", padx=8)
        self.derste_etiketi = ctk.CTkLabel(orta, text="", text_color=METIN_SOLUK)
        self.derste_etiketi.pack(side="right")

        self.satirlar = ctk.CTkScrollableFrame(self.icerik, fg_color="transparent")
        self.satirlar.pack(fill="both", expand=True, padx=24, pady=8)

        self.durum = ctk.CTkLabel(
            self.icerik, text="Önce öğrenciyi 'Derste' olarak işaretle, sonra puan ver",
            text_color=METIN_SOLUK)
        self.durum.pack(pady=(0, 12))

        self.arama.trace_add("write", lambda *args: self.ogrencileri_ciz())
        self.ogrencileri_ciz()

    def ogrencileri_ciz(self):
        sinif_id, _ = self.aktif_sinif
        tum = veritabani.ogrencileri_getir(self.baglanti, sinif_id, self.bugun)

        derste_sayisi = sum(1 for o in tum if o[4])
        self.derste_etiketi.configure(text=f"Derste: {derste_sayisi}/{len(tum)}")

        aranan = turkce_kucult(self.arama.get().strip())

        for parca in self.satirlar.winfo_children():
            parca.destroy()

        for ogr_id, ad, okul_no, toplam, derste in tum:
            if aranan and aranan not in turkce_kucult(ad) and aranan not in okul_no:
                continue

            satir = ctk.CTkFrame(self.satirlar, fg_color=KART, border_width=1,
                                 border_color=KENAR, corner_radius=10)
            satir.pack(fill="x", pady=4)

            buton_durumu = "normal" if derste else "disabled"

            ctk.CTkButton(satir, text="+", width=40, height=36,
                          fg_color="#DCFCE7", text_color=YESIL, hover_color="#BBF7D0",
                          state=buton_durumu,
                          command=lambda i=ogr_id, a=ad: self.puan_ver(i, a, 1)
                          ).pack(side="right", padx=(4, 14), pady=10)
            ctk.CTkButton(satir, text="-", width=40, height=36,
                          fg_color="#FEE2E2", text_color=KIRMIZI, hover_color="#FECACA",
                          state=buton_durumu,
                          command=lambda i=ogr_id, a=ad: self.puan_ver(i, a, -1)
                          ).pack(side="right", padx=4, pady=10)

            kutu_degeri = ctk.BooleanVar(value=bool(derste))
            ctk.CTkCheckBox(satir, text="Derste", variable=kutu_degeri, width=80,
                            command=lambda i=ogr_id, v=kutu_degeri: self.yoklama_degisti(i, v)
                            ).pack(side="right", padx=12)

            renk = YESIL if toplam > 0 else KIRMIZI if toplam < 0 else METIN_SOLUK
            ctk.CTkLabel(satir, text=f"{toplam:+d}" if toplam else "0",
                         font=("Segoe UI", 18, "bold"), text_color=renk, width=60
                         ).pack(side="right", padx=8)

            # Düzenle ve Sil: puan butonlarından ayrı, soluk renkte
            ctk.CTkButton(satir, text="Sil", width=46, height=30,
                          fg_color="#FEE2E2", text_color=KIRMIZI, hover_color="#FECACA",
                          command=lambda i=ogr_id, a=ad: self.ogrenci_sil(i, a)
                          ).pack(side="right", padx=(8, 2), pady=10)
            ctk.CTkButton(satir, text="Düzenle", width=70, height=30,
                          fg_color="#E2E8F0", text_color=METIN, hover_color="#CBD5E1",
                          command=lambda i=ogr_id, a=ad, n=okul_no: self.ogrenci_duzenle(i, a, n)
                          ).pack(side="right", padx=2, pady=10)

            isim_alani = ctk.CTkFrame(satir, fg_color="transparent")
            isim_alani.pack(side="left", padx=16, pady=8)
            ctk.CTkLabel(isim_alani, text=ad, font=("Segoe UI", 16, "bold"),
                         text_color=METIN).pack(anchor="w")
            ctk.CTkLabel(isim_alani, text=f"No: {okul_no}",
                         text_color=METIN_SOLUK).pack(anchor="w")

    def ogrenci_ekle(self):
        sinif_id, _ = self.aktif_sinif
        ad = ctk.CTkInputDialog(text="Öğrencinin adı soyadı:", title="Yeni Öğrenci").get_input()
        if not ad or not ad.strip():
            return
        no = ctk.CTkInputDialog(text="Okul numarası:", title="Yeni Öğrenci").get_input()
        if not no or not no.strip():
            return
        try:
            veritabani.ogrenci_ekle(self.baglanti, sinif_id, ad.strip(), no.strip())
        except sqlite3.IntegrityError:
            self.mesaj_goster("Bu okul numarası zaten kayıtlı", hata=True)
            return
        self.mesaj_goster(f"{ad.strip()} eklendi")
        self.ogrencileri_ciz()

    def ogrenci_duzenle(self, ogrenci_id, ad, okul_no):
        def kaydet(yeni_ad, yeni_no):
            try:
                veritabani.ogrenci_guncelle(self.baglanti, ogrenci_id, yeni_ad, yeni_no)
            except sqlite3.IntegrityError:
                return "Bu okul numarası başka bir öğrencide kayıtlı"
            self.ogrencileri_ciz()
            return None

        FormPenceresi(self, "Öğrenciyi Düzenle",
                      [("Ad soyad", ad), ("Okul numarası", okul_no)], kaydet)

    def ogrenci_sil(self, ogrenci_id, ad):
        onay = messagebox.askyesno(
            "Öğrenciyi Sil",
            f"'{ad}' öğrencisi; puanları, yoklaması ve ödev durumlarıyla birlikte silinecek.\n"
            "Bu işlem geri alınamaz. Silinsin mi?",
            parent=self)
        if onay:
            veritabani.ogrenci_sil(self.baglanti, ogrenci_id)
            self.son_kayit = None
            self.geri_al_dugme.configure(state="disabled")
            self.mesaj_goster(f"{ad} silindi")
            self.after(10, self.ogrencileri_ciz)

    def yoklama_degisti(self, ogrenci_id, kutu_degeri):
        veritabani.yoklama_kaydet(self.baglanti, ogrenci_id, self.bugun,
                                  int(kutu_degeri.get()))
        self.after(10, self.ogrencileri_ciz)

    def puan_ver(self, ogrenci_id, ad, puan):
        kayit_id = veritabani.puan_ekle(self.baglanti, ogrenci_id, self.bugun, puan)
        self.son_kayit = (kayit_id, ad, puan)
        self.geri_al_dugme.configure(state="normal")
        isaret = "+1" if puan > 0 else "-1"
        self.mesaj_goster(f"{ad}: {isaret} verildi")
        self.after(10, self.ogrencileri_ciz)

    def geri_al(self):
        if not self.son_kayit:
            return
        kayit_id, ad, puan = self.son_kayit
        veritabani.puan_sil(self.baglanti, kayit_id)
        self.son_kayit = None
        self.geri_al_dugme.configure(state="disabled")
        self.mesaj_goster(f"{ad}: son puan geri alındı")
        self.after(10, self.ogrencileri_ciz)

    # ---------------- EKRAN 3: ÖDEV KONTROLÜ ----------------

    def odev_ekrani_goster(self, secili_odev_id=None):
        self.temizle()
        sinif_id, ad = self.aktif_sinif
        odevler = veritabani.odevleri_getir(self.baglanti, sinif_id)

        # Menüde görünen yazıdan ödevin id'sine ulaşmak için sözlük
        self.odev_etiketleri = {}
        for odev_id, baslik, tarih in odevler:
            etiket = f"{baslik} ({tarih})"
            if etiket in self.odev_etiketleri:
                etiket += f" #{odev_id}"
            self.odev_etiketleri[etiket] = odev_id

        if secili_odev_id is None and odevler:
            secili_odev_id = odevler[0][0]
        self.aktif_odev = secili_odev_id

        ust = ctk.CTkFrame(self.icerik, fg_color="transparent")
        ust.pack(fill="x", padx=24, pady=(24, 8))
        ctk.CTkButton(ust, text=f"← {ad}", width=100, fg_color="#E2E8F0",
                      text_color=METIN, hover_color="#CBD5E1",
                      command=lambda: self.detay_goster(sinif_id, ad)).pack(side="left")
        ctk.CTkLabel(ust, text="Ödev Kontrolü", font=("Segoe UI", 26, "bold"),
                     text_color=METIN).pack(side="left", padx=16)
        ctk.CTkButton(ust, text="+ Yeni Ödev", fg_color=MAVI,
                      command=self.odev_ekle).pack(side="right")

        if not odevler:
            ctk.CTkLabel(self.icerik, text="Bu sınıfta henüz ödev yok. '+ Yeni Ödev' ile ekle.",
                         text_color=METIN_SOLUK).pack(pady=40)
            return

        orta = ctk.CTkFrame(self.icerik, fg_color="transparent")
        orta.pack(fill="x", padx=24, pady=(0, 4))
        menu = ctk.CTkOptionMenu(orta, values=list(self.odev_etiketleri.keys()),
                                 width=320, fg_color=MAVI,
                                 command=self.odev_secildi)
        for etiket, odev_id in self.odev_etiketleri.items():
            if odev_id == secili_odev_id:
                menu.set(etiket)
        menu.pack(side="left")
        ctk.CTkButton(orta, text="Ödevi Sil", width=80, fg_color="#FEE2E2",
                      text_color=KIRMIZI, hover_color="#FECACA",
                      command=self.odev_sil).pack(side="left", padx=8)
        ctk.CTkButton(orta, text="İşaretlenmeyenleri 'Yapıldı' yap", fg_color=YESIL,
                      command=self.toplu_yapildi).pack(side="right")

        alt_cubuk = ctk.CTkFrame(self.icerik, fg_color="transparent")
        alt_cubuk.pack(fill="x", padx=24, pady=(4, 8))
        self.sadece_sorunlular = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(alt_cubuk, text="Sadece eksik / yapılmayanlar",
                        variable=self.sadece_sorunlular,
                        command=self.odev_satirlarini_ciz).pack(side="left")
        self.ozet_etiketi = ctk.CTkLabel(alt_cubuk, text="", text_color=METIN_SOLUK)
        self.ozet_etiketi.pack(side="right")

        self.odev_satirlari = ctk.CTkScrollableFrame(self.icerik, fg_color="transparent")
        self.odev_satirlari.pack(fill="both", expand=True, padx=24, pady=8)

        self.odev_satirlarini_ciz()

    def odev_secildi(self, etiket):
        self.odev_ekrani_goster(self.odev_etiketleri[etiket])

    def odev_ekle(self):
        pencere = ctk.CTkInputDialog(text="Ödev başlığı:", title="Yeni Ödev")
        baslik = pencere.get_input()
        if not baslik or not baslik.strip():
            return
        sinif_id, _ = self.aktif_sinif
        yeni_id = veritabani.odev_ekle(self.baglanti, sinif_id, baslik.strip(), self.bugun)
        self.odev_ekrani_goster(yeni_id)

    def odev_sil(self):
        onay = messagebox.askyesno(
            "Ödevi Sil",
            "Bu ödev ve öğrencilerin ödev durumları silinecek.\n"
            "Bu işlem geri alınamaz. Silinsin mi?",
            parent=self)
        if onay:
            veritabani.odev_sil(self.baglanti, self.aktif_odev)
            self.after(10, self.odev_ekrani_goster)

    def toplu_yapildi(self):
        sinif_id, _ = self.aktif_sinif
        veritabani.odev_isaretlenmeyenleri_yapildi_yap(self.baglanti, self.aktif_odev, sinif_id)
        self.odev_satirlarini_ciz()

    def odev_satirlarini_ciz(self):
        sinif_id, _ = self.aktif_sinif
        tum = veritabani.odev_durumlari_getir(self.baglanti, self.aktif_odev, sinif_id)

        yapildi = sum(1 for o in tum if o[3] == "yapıldı")
        eksik = sum(1 for o in tum if o[3] == "eksik")
        yapilmadi = sum(1 for o in tum if o[3] == "yapılmadı")
        isaretsiz = sum(1 for o in tum if o[3] is None)
        self.ozet_etiketi.configure(
            text=f"Yapıldı: {yapildi}  ·  Eksik: {eksik}  ·  Yapılmadı: {yapilmadi}  ·  İşaretsiz: {isaretsiz}")

        for parca in self.odev_satirlari.winfo_children():
            parca.destroy()

        for ogr_id, ad, okul_no, durum in tum:
            if self.sadece_sorunlular.get() and durum not in ("eksik", "yapılmadı"):
                continue

            satir = ctk.CTkFrame(self.odev_satirlari, fg_color=KART, border_width=1,
                                 border_color=KENAR, corner_radius=10)
            satir.pack(fill="x", pady=4)

            for deger, yazi, koyu, acik in reversed(ODEV_DURUMLARI):
                secili = (durum == deger)
                ctk.CTkButton(satir, text=yazi, width=90, height=34,
                              fg_color=koyu if secili else acik,
                              text_color="white" if secili else koyu,
                              hover_color=koyu if secili else acik,
                              command=lambda i=ogr_id, d=deger: self.odev_durumu_ver(i, d)
                              ).pack(side="right", padx=4, pady=10)

            isim_alani = ctk.CTkFrame(satir, fg_color="transparent")
            isim_alani.pack(side="left", padx=16, pady=8)
            ctk.CTkLabel(isim_alani, text=ad, font=("Segoe UI", 16, "bold"),
                         text_color=METIN).pack(anchor="w")
            ctk.CTkLabel(isim_alani, text=f"No: {okul_no}",
                         text_color=METIN_SOLUK).pack(anchor="w")

    def odev_durumu_ver(self, ogrenci_id, durum):
        veritabani.odev_durumu_kaydet(self.baglanti, self.aktif_odev, ogrenci_id, durum)
        self.after(10, self.odev_satirlarini_ciz)

    # ---------------- EKRAN 4: LİG TABLOSU ----------------

    def lig_ekrani_goster(self, ay=None):
        self.temizle()
        ay = ay or self.bugun[:7]
        sinif_id, ad = self.aktif_sinif

        ust = self.alt_ekran_ust(f"Lig · {ad}")
        self.ay_secici_yap(ust, self.lig_ekrani_goster, ay)

        # (id, ad, no, puan, yapıldı, eksik, yapılmadı): puana göre azalan sırala,
        # puan eşitse ödevi çok yapan öne geçsin, o da eşitse isme göre
        satirlar = veritabani.lig_getir(self.baglanti, sinif_id, ay)
        satirlar.sort(key=lambda s: (-s[3], -s[4], s[1]))

        kayit_var = any(s[3] or s[4] or s[5] or s[6] for s in satirlar)

        liste = ctk.CTkScrollableFrame(self.icerik, fg_color="transparent")
        liste.pack(fill="both", expand=True, padx=24, pady=8)

        if not kayit_var:
            ctk.CTkLabel(liste, text=f"{ay_yazisi(ay)} ayında henüz kayıt yok.",
                         text_color=METIN_SOLUK).pack(pady=30)

        sira = 0
        onceki = None
        for sayac, (ogr_id, ogr_ad, okul_no, puan, yapildi, eksik, yapilmadi) in enumerate(satirlar, start=1):
            # Eşit puan ve eşit ödev sayısı aynı sırayı alır
            if (puan, yapildi) != onceki:
                sira = sayac
                onceki = (puan, yapildi)

            podyum_rengi = PODYUM.get(sira) if kayit_var else None

            satir = ctk.CTkFrame(liste, fg_color=KART, corner_radius=10,
                                 border_width=2 if podyum_rengi else 1,
                                 border_color=podyum_rengi or KENAR)
            satir.pack(fill="x", pady=4)

            ctk.CTkLabel(satir, text=str(sira), width=40, height=40, corner_radius=20,
                         fg_color=podyum_rengi or "#E2E8F0",
                         text_color="white" if podyum_rengi else METIN_SOLUK,
                         font=("Segoe UI", 18, "bold")
                         ).pack(side="left", padx=(14, 4), pady=10)

            isim_alani = ctk.CTkFrame(satir, fg_color="transparent")
            isim_alani.pack(side="left", padx=12, pady=8)
            ctk.CTkLabel(isim_alani, text=ogr_ad, font=("Segoe UI", 16, "bold"),
                         text_color=METIN).pack(anchor="w")
            ctk.CTkLabel(isim_alani,
                         text=f"No: {okul_no}  ·  Ödev: {yapildi} yapıldı, {eksik} eksik, {yapilmadi} yapılmadı",
                         text_color=METIN_SOLUK).pack(anchor="w")

            renk = YESIL if puan > 0 else KIRMIZI if puan < 0 else METIN_SOLUK
            ctk.CTkLabel(satir, text=f"{puan:+d}" if puan else "0",
                         font=("Segoe UI", 22, "bold"), text_color=renk, width=70
                         ).pack(side="right", padx=16)

    # ---------------- EKRAN 5: AYIN ÖĞRENCİSİ ----------------

    def ayin_ogrencisi_ekrani_goster(self, ay=None):
        self.temizle()
        ay = ay or self.bugun[:7]
        sinif_id, ad = self.aktif_sinif

        ust = self.alt_ekran_ust(f"Ayın Öğrencisi · {ad}")
        self.ay_secici_yap(ust, self.ayin_ogrencisi_ekrani_goster, ay)

        # Skor = ay puanı + yapılan ödev - yapılmayan ödev (eksik ödev skoru etkilemez)
        adaylar = veritabani.lig_getir(self.baglanti, sinif_id, ay)
        adaylar.sort(key=lambda s: (-(s[3] + s[4] - s[6]), -s[4], s[1]))
        kayit_var = any(s[3] or s[4] or s[5] or s[6] for s in adaylar)
        kazanan = veritabani.ayin_ogrencisi_getir(self.baglanti, sinif_id, ay)

        # Vitrin kartı
        kart = ctk.CTkFrame(self.icerik, fg_color=KART, border_width=2,
                            border_color=ALTIN, corner_radius=16)
        kart.pack(fill="x", padx=24, pady=8)
        ctk.CTkLabel(kart, text=f"★  {ay_yazisi(ay)} Ayın Öğrencisi",
                     font=("Segoe UI", 16, "bold"), text_color=ALTIN).pack(pady=(16, 0))
        if kazanan:
            ctk.CTkLabel(kart, text=kazanan[1], font=("Segoe UI", 30, "bold"),
                         text_color=METIN).pack(pady=(4, 16))
        else:
            ctk.CTkLabel(kart, text="Henüz seçilmedi", font=("Segoe UI", 22, "bold"),
                         text_color=METIN_SOLUK).pack(pady=(4, 16))

        ctk.CTkLabel(self.icerik,
                     text="Skor = ay puanı + yapılan ödev − yapılmayan ödev",
                     text_color=METIN_SOLUK).pack()

        if not kayit_var:
            ctk.CTkLabel(self.icerik, text=f"{ay_yazisi(ay)} ayında henüz kayıt yok.",
                         text_color=METIN_SOLUK).pack(pady=12)
        else:
            en_iyi = adaylar[0]
            skor = en_iyi[3] + en_iyi[4] - en_iyi[6]
            oneri = (f"Önerilen: {en_iyi[1]}  "
                     f"(skor {skor}: puan {en_iyi[3]:+d}, ödev {en_iyi[4]} yapıldı, "
                     f"{en_iyi[6]} yapılmadı)")
            if len(adaylar) > 1:
                ikinci = adaylar[1]
                ikinci_skor = ikinci[3] + ikinci[4] - ikinci[6]
                if (skor, en_iyi[4]) == (ikinci_skor, ikinci[4]):
                    oneri += "\nEşitlik var, seçimi sen yap."
            ctk.CTkLabel(self.icerik, text=oneri, text_color=METIN,
                         justify="center").pack(pady=(8, 4))

            # Öğretmen öneriyi kabul edebilir ya da başka öğrenci seçebilir
            secenekler = {f"{s[1]} ({s[2]})": s[0] for s in adaylar}
            varsayilan = f"{en_iyi[1]} ({en_iyi[2]})"
            if kazanan:
                for etiket, ogr_id in secenekler.items():
                    if ogr_id == kazanan[0]:
                        varsayilan = etiket

            secim_satiri = ctk.CTkFrame(self.icerik, fg_color="transparent")
            secim_satiri.pack(pady=4)
            secim = ctk.CTkOptionMenu(secim_satiri, values=list(secenekler.keys()),
                                      width=280, fg_color=MAVI)
            secim.set(varsayilan)
            secim.pack(side="left", padx=6)
            ctk.CTkButton(secim_satiri, text="Değiştir" if kazanan else "Onayla",
                          fg_color=YESIL,
                          command=lambda: self.ayin_ogrencisi_onayla(ay, secenekler[secim.get()])
                          ).pack(side="left", padx=6)

        # Geçmiş aylar
        ctk.CTkLabel(self.icerik, text="Geçmiş Aylar", font=("Segoe UI", 18, "bold"),
                     text_color=METIN).pack(anchor="w", padx=24, pady=(16, 4))
        gecmis = ctk.CTkScrollableFrame(self.icerik, fg_color="transparent", height=140)
        gecmis.pack(fill="both", expand=True, padx=24, pady=(0, 16))

        kayitlar = veritabani.gecmis_kazananlar(self.baglanti, sinif_id)
        if not kayitlar:
            ctk.CTkLabel(gecmis, text="Henüz onaylanmış ayın öğrencisi yok.",
                         text_color=METIN_SOLUK).pack(anchor="w", pady=4)
        for ay_kodu, ogr_ad in kayitlar:
            ctk.CTkLabel(gecmis, text=f"★  {ay_yazisi(ay_kodu)}  —  {ogr_ad}",
                         text_color=METIN).pack(anchor="w", pady=2)

    def ayin_ogrencisi_onayla(self, ay, ogrenci_id):
        sinif_id, _ = self.aktif_sinif
        veritabani.ayin_ogrencisi_kaydet(self.baglanti, sinif_id, ay, ogrenci_id)
        self.after(10, lambda: self.ayin_ogrencisi_ekrani_goster(ay))


if __name__ == "__main__":
    Uygulama().mainloop()
