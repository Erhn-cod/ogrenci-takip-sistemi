# Öğrenci Takip Sistemi

Öğretmenlerin sınıflarını, öğrencilerini, ders içi artı/eksi puanlarını ve ödev durumlarını takip edebildiği bir Windows masaüstü uygulaması. Ablam öğretmen olduğu için onun ihtiyacına göre yaptım.

## Özellikler
- Sınıf listesi, sınıf ve öğrenci ekleme, düzenleme, silme
- Yoklama: sadece derste olan öğrencilere artı/eksi puan verilebilir
- Son puanı geri alma
- Ödev kontrolü: yapıldı / eksik / yapılmadı
- Aylık lig tablosu
- Ayın öğrencisi: program öneri yapar, öğretmen onaylar
- Veriler bilgisayarda SQLite dosyasında tutulur

## Kullanılan araçlar
Python, CustomTkinter, SQLite, PyInstaller

## Nasıl çalıştırılır
```
pip install -r requirements.txt
python main.py
```
Script olarak çalışınca sahte örnek veriyle (demo modu) açılır.

## Geliştirme notu
Bu projeyi Claude'un yardımıyla geliştirdim. İhtiyaçları ve özellikleri ben belirledim, arayüz renklerini ve düzenini seçtim, kodu projeye yerleştirip test ettim, çıkan hataları takip edip çözüm sürecini yürüttüm, .exe paketlemeyi yaptım ve ablamdan geri bildirim aldım. Python ve C öğreniyorum, kodu okuyup anlayarak ilerliyorum.
