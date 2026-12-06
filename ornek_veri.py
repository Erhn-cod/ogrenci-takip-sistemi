import random
from datetime import date, timedelta

random.seed(42)  # her çalıştırmada aynı veri çıksın

siniflar = ["5-A", "5-B", "6-A"]

ogrenciler = [
    {"sinif": "5-A", "ad_soyad": "Elif Yılmaz", "okul_no": "5001"},
    {"sinif": "5-A", "ad_soyad": "Mert Kaya", "okul_no": "5002"},
    {"sinif": "5-A", "ad_soyad": "Zeynep Demir", "okul_no": "5003"},
    {"sinif": "5-A", "ad_soyad": "Arda Şahin", "okul_no": "5004"},
    {"sinif": "5-A", "ad_soyad": "Defne Çelik", "okul_no": "5005"},
    {"sinif": "5-A", "ad_soyad": "Ege Aydın", "okul_no": "5006"},
    {"sinif": "5-A", "ad_soyad": "İrem Koç", "okul_no": "5007"},
    {"sinif": "5-A", "ad_soyad": "Kerem Arslan", "okul_no": "5008"},
    {"sinif": "5-B", "ad_soyad": "Ada Yıldız", "okul_no": "5101"},
    {"sinif": "5-B", "ad_soyad": "Can Özdemir", "okul_no": "5102"},
    {"sinif": "5-B", "ad_soyad": "Eylül Kurt", "okul_no": "5103"},
    {"sinif": "5-B", "ad_soyad": "Bora Aksoy", "okul_no": "5104"},
    {"sinif": "5-B", "ad_soyad": "Nehir Polat", "okul_no": "5105"},
    {"sinif": "5-B", "ad_soyad": "Emir Kılıç", "okul_no": "5106"},
    {"sinif": "5-B", "ad_soyad": "Asya Güneş", "okul_no": "5107"},
    {"sinif": "5-B", "ad_soyad": "Kaan Yalçın", "okul_no": "5108"},
    {"sinif": "6-A", "ad_soyad": "Mina Şimşek", "okul_no": "6001"},
    {"sinif": "6-A", "ad_soyad": "Atlas Taş", "okul_no": "6002"},
    {"sinif": "6-A", "ad_soyad": "Yağmur Bulut", "okul_no": "6003"},
    {"sinif": "6-A", "ad_soyad": "Deniz Eren", "okul_no": "6004"},
    {"sinif": "6-A", "ad_soyad": "Sude Avcı", "okul_no": "6005"},
    {"sinif": "6-A", "ad_soyad": "Umut Tekin", "okul_no": "6006"},
    {"sinif": "6-A", "ad_soyad": "Lara Doğan", "okul_no": "6007"},
    {"sinif": "6-A", "ad_soyad": "Yiğit Şen", "okul_no": "6008"},
]

olumlu_nedenler = ["Derse katılım", "Ödevini tamamladı", "Arkadaşına yardım etti"]
olumsuz_nedenler = ["Derse geç kaldı", "Ödevini getirmedi", "Sınıf kurallarını ihlal etti"]

bugun = date.today()

puan_kayitlari = []
for ogrenci in ogrenciler:
    kayit_sayisi = random.randint(5, 10)
    gunler = sorted(random.sample(range(30), kayit_sayisi))
    for gun_once in gunler:
        olumlu = random.random() < 0.7  # kayıtların yaklaşık %70'i artı
        puan_kayitlari.append({
            "okul_no": ogrenci["okul_no"],
            "tarih": (bugun - timedelta(days=gun_once)).isoformat(),
            "puan": 1 if olumlu else -1,
            "neden": random.choice(olumlu_nedenler if olumlu else olumsuz_nedenler),
        })

odev_basliklari = [
    ["Kesirler çalışma kâğıdı", "Problem çözme alıştırmaları", "Doğal sayılar testi"],
    ["Okuma günlüğü", "Sözcük türleri etkinliği", "Hikâye özeti"],
    ["Kesirlerle işlemler", "Geometri çalışma kâğıdı", "Problem çözme etkinliği"],
]

odevler = []
for sinif, basliklar in zip(siniflar, odev_basliklari):
    sinif_ogrencileri = [o for o in ogrenciler if o["sinif"] == sinif]
    for sira, baslik in enumerate(basliklar):
        odevler.append({
            "sinif": sinif,
            "baslik": baslik,
            "tarih": (bugun - timedelta(days=sira * 7 + 2)).isoformat(),
            "durumlar": {
                o["okul_no"]: random.choice(["yapıldı", "yapılmadı", "eksik"])
                for o in sinif_ogrencileri
            },
        })

