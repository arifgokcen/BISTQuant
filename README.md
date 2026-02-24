# BIST Quant Trader

Quantitative trading sistemi - BIST (Borsa Istanbul) hisseleri icin.

## Ozellikler

- 10 farkli strateji ile kompozit skorlama
- Yahoo Finance'den canli veri cekimi
- Piotroski F-Score analizi
- Gunluk tarama ve sinyal uretimi
- Portfolyo takibi ve performans analizi
- XU100 benchmark karsilastirmasi
- Excel'e veri aktarimi
- SQLite veritabani

## Kurulum

### Windows'ta Calistirma

1. Python 3.9+ yukleyin
2. Gerekli paketleri yukleyin:
   ```
   pip install -r requirements.txt
   ```
3. Uygulamayi baslatın:
   ```
   python run.py
   ```

### EXE Olusturma

Windows'ta EXE olusturmak icin:
```
python build_exe.py
```

Olusturulan EXE dosyasi `dist/BISTQuantTrader.exe` konumunda olacaktir.

## Kullanim

1. Uygulamayi baslattiginizda tarayicinizda otomatik acilir
2. "Tarama Baslat" butonuna tiklayarak hisse taramasi yapin
3. En iyi skorlu hisseleri inceleyin
4. Portfolyonuze pozisyon ekleyin
5. Performansinizi takip edin

## Stratejiler

Sistem asagidaki 10 stratejiyi performans bazli agirliklendirarak kullanir:

1. **High ROE + Low PE** (18%) - +1238.9% getiri
2. **Multi-Factor** (15%) - +1096.8% getiri
3. **Quality Momentum** (13%) - +990.8% getiri
4. **GARP + ROE** (12%) - +878.4% getiri
5. **Value + Quality** (10%) - +768.2% getiri
6. **Pure Momentum** (9%) - +669.9% getiri
7. **Value Quality + ROE** (8%) - +657.5% getiri
8. **Deep Value** (6%) - +474.8% getiri
9. **Dividend + Value** (5%) - +655.3% getiri
10. **Defensive Quality** (4%) - +535.0% getiri

## Cikis Kriterleri

- Skor esiginin altina duserse (varsayilan: 60)
- Stop loss (%15)
- Dinamik kar hedefi (baz %30 + skor bonusu)

## Uyari

Bu yazilim yatirim tavsiyesi niteligi tasimaz. Yatirim kararlariniz tamamen size aittir.
