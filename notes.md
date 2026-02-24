# BIST Quant Trader - Geliştirici Notları

## Proje Yapısı

| Dosya | Açıklama |
|-------|----------|
| `run.py` | Ana giriş noktası — Flask sunucusunu başlatır, tarayıcıyı açar |
| `app.py` | Flask web uygulaması, API endpoint'leri ve route'lar |
| `strategies.py` | 10 strateji motoru, kompozit skor hesaplama |
| `scanner.py` | Yahoo Finance üzerinden BIST hisse taraması |
| `backtest.py` | Strateji backtesting motoru (2019-2024 dönemi) |
| `optimizer.py` | Strateji ağırlık ve parametre optimizasyonu |
| `signal_tracker.py` | Günlük sinyal takibi ve performans kaydı |
| `database.py` | SQLite veritabanı işlemleri (peewee ORM) |
| `config.py` | Tüm konfigürasyon sabitleri ve strateji tanımları |
| `build_exe.py` | PyInstaller ile Windows EXE oluşturma scripti |
| `BISTQuant.bat` | Windows tek tık başlatıcı |
| `BISTQuant.command` | macOS tek tık başlatıcı |

## Başlatıcı Dosyaları

Her iki başlatıcı (`.bat` ve `.command`) aynı mantığı izler:

1. Python kurulu mu kontrol et
2. `.venv` sanal ortamı yoksa oluştur
3. Sanal ortamı aktifleştir
4. İlk çalıştırmada `requirements.txt` ile bağımlılıkları kur
5. `run.py` ile uygulamayı başlat

Bağımlılıklar başarıyla kurulduktan sonra `.deps_installed` dosyası oluşturulur ve sonraki çalıştırmalarda kurulum atlanır. Sıfırdan kurmak için `.deps_installed` ve `.venv` klasörünü silin.

## Strateji Sistemi

Sistem 10 farklı stratejiyi performans bazlı ağırlıklarla birleştirir:

- **High ROE + Low PE** (%18) — En yüksek ağırlık, karlılık odaklı
- **Multi-Factor** (%15) — Çoklu faktör kombinasyonu
- **Quality Momentum** (%13) — Kalite + momentum birleşimi
- **GARP + ROE** (%12) — Makul fiyata büyüme
- **Value + Quality** (%10) — Değer ve kalite dengesi
- **Pure Momentum** (%9) — Saf fiyat momentumu
- **Value Quality + ROE** (%8) — Değer + kalite + karlılık
- **Deep Value** (%6) — Derin değer yatırımı
- **Dividend + Value** (%5) — Temettü odaklı
- **Defensive Quality** (%4) — Savunmacı kalite

Her strateji, hisse metriklerini (F/K, PD/DD, ROE, Piotroski, momentum vb.) normalize edip ağırlıklı skor üretir. Nihai kompozit skor 0-100 arasıdır.

## Çıkış Kriterleri

- Skor eşiğinin altına düşerse (varsayılan: 60)
- Stop loss: -%15
- Dinamik kar hedefi: Baz %30 + skor bonusu

## Konfigürasyon

Temel ayarlar `config.py` dosyasındadır:

- `portfolio_size`: 5 hisse
- `holding_period`: 6 ay
- `transaction_cost`: %0.01
- `stop_loss`: -%15
- `scan_hour`: 18:00 (günlük tarama)
- Piyasa değeri filtresi: 0 - 100 Milyar TL

## Teknik Notlar

- Veri kaynağı: Yahoo Finance (`yfinance` kütüphanesi)
- Veritabanı: SQLite (`data/bistquant.db`)
- Web framework: Flask (port 5050)
- SSL sertifika sorunu için `certifi` kullanılır (özellikle Windows/Türkçe karakter sorunu)
- Backtest dönemi: 2019-2024

## Uyarı

Bu yazılım yatırım tavsiyesi niteliği taşımaz. Yatırım kararlarınız tamamen size aittir.
