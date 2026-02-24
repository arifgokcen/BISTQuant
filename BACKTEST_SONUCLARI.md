# BISTQuant Backtest Sonuçları Karşılaştırması

**Oluşturulma Tarihi:** 1 Şubat 2026

---

## 1. Orijinal Backtest Sonuçları (2020-2025, 50 Hisse)

### Parametreler
| Parametre | Değer |
|-----------|-------|
| Başlangıç Tarihi | 01/01/2020 |
| Bitiş Tarihi | 31/12/2025 |
| Başlangıç Sermayesi | ₺100.000 |
| Portföy Boyutu | 7 Hisse |
| Tutma Süresi | 6 Ay |
| Stop Loss | -10% |
| Kar Al (Take Profit) | 50% |
| Min Skor | 60 |
| Rebalans Sıklığı | Aylık |
| Test Edilen Hisse | 50 |
| Takip Eden Stop | ❌ Kapalı |
| Skor Bazlı Çıkış | ✅ Açık (Eşik: 40) |

### Performans Sonuçları
| Metrik | Değer |
|--------|-------|
| **Toplam Getiri** | **+2058.27%** |
| **CAGR** | **66.88%** |
| **Sharpe Oranı** | **2.70** |
| **Max Drawdown** | -35.77% |
| **Win Rate** | 44.97% |
| **Profit Factor** | 2.58 |
| **XU100 Getiri** | 884.19% |
| **Alpha** | **+1174.08%** |

### Yorum
- 5 yıllık dönemde olağanüstü performans
- COVID sonrası toparlanma döneminden (2020-2021) büyük fayda sağlandı
- XU100'ü %1174 oranında geride bıraktı
- Drawdown biraz yüksek (-35%) ama getiri ile orantılı

---

## 2. Optimizasyon Sonuçları (2022-2024, 30 Hisse)

### En İyi 10 Kombinasyon

| Sıra | Parametreler | Getiri | CAGR | Sharpe | Max DD | Win Rate | Alpha |
|------|-------------|--------|------|--------|--------|----------|-------|
| 1 | exit_threshold:30, holding:12ay, min_score:60, SL:-20%, TP:40%, trailing:5% | +455.18% | 77.14% | 2.83 | -23.24% | 70.2% | +44.95% |
| 2 | exit_threshold:30, holding:12ay, min_score:60, SL:-20%, TP:40%, trailing:10% | +455.18% | 77.14% | 2.83 | -23.24% | 70.2% | +44.95% |
| 3 | exit_threshold:30, holding:12ay, min_score:60, SL:-20%, TP:40%, trailing:15% | +455.18% | 77.14% | 2.83 | -23.24% | 70.2% | +44.95% |
| 4 | exit_threshold:30, holding:12ay, min_score:60, SL:-20%, TP:40%, trailing:20% | +455.18% | 77.14% | 2.83 | -23.24% | 70.2% | +44.95% |
| 5 | exit_threshold:30, holding:9ay, min_score:70, SL:-25%, TP:40%, trailing:5% | +410.33% | 72.23% | 2.78 | -23.19% | 76.9% | +0.10% |
| 6 | exit_threshold:30, holding:9ay, min_score:70, SL:-25%, TP:40%, trailing:10% | +410.33% | 72.23% | 2.78 | -23.19% | 76.9% | +0.10% |
| 7 | exit_threshold:30, holding:9ay, min_score:70, SL:-25%, TP:40%, trailing:15% | +410.33% | 72.23% | 2.78 | -23.19% | 76.9% | +0.10% |
| 8 | exit_threshold:30, holding:9ay, min_score:70, SL:-25%, TP:40%, trailing:20% | +410.33% | 72.23% | 2.78 | -23.19% | 76.9% | +0.10% |
| 9 | exit_threshold:30, holding:9ay, min_score:70, SL:-25%, TP:40%, trailing:5% | +360.41% | 66.42% | 2.78 | -19.89% | 74.0% | -49.82% |
| 10 | exit_threshold:30, holding:9ay, min_score:70, SL:-25%, TP:40%, trailing:10% | +360.41% | 66.42% | 2.78 | -19.89% | 74.0% | -49.82% |

### Optimizasyondan Çıkan En İyi Parametreler
| Parametre | Önerilen Değer |
|-----------|----------------|
| Çıkış Skor Eşiği | 30 |
| Tutma Süresi | 12 Ay |
| Min Skor | 60 |
| Stop Loss | -20% |
| Kar Al | 40% |
| Takip Eden Stop | Aktif |

---

## 3. Karşılaştırma ve Analiz

### ⚠️ UYARI: Farklı Test Koşulları!

| Koşul | Orijinal | Optimizasyon |
|-------|----------|--------------|
| Dönem | 2020-2025 (5 yıl) | 2022-2024 (2 yıl) |
| Hisse Sayısı | 50 | 30 |

**Bu yüzden doğrudan karşılaştırma yapılamaz!**

### Risk-Ayarlı Performans Karşılaştırması
| Metrik | Orijinal | Optimizasyon | Kazanan |
|--------|----------|--------------|---------|
| Sharpe Oranı | 2.70 | 2.83 | 🏆 Optimizasyon |
| Max Drawdown | -35.77% | -23.24% | 🏆 Optimizasyon |
| Win Rate | 44.97% | 70.2% | 🏆 Optimizasyon |
| CAGR | 66.88% | 77.14% | 🏆 Optimizasyon |

### Sonuç
Optimizasyon **risk-ayarlı bazda** daha iyi sonuçlar veriyor:
- Daha düşük drawdown
- Daha yüksek win rate
- Daha yüksek Sharpe oranı

Ancak aynı dönemde test edilmediği için kesin yargıya varmak zor.

---

## 4. Önerilen Sonraki Adımlar

1. **Aynı koşullarda test yapın:**
   - Optimizasyonu 2020-2025 ve 50 hisse ile tekrarlayın
   - Bu şekilde gerçek karşılaştırma yapılabilir

2. **Hibrit strateji deneyin:**
   - Orijinal parametreler: SL:-10%, TP:50%, Holding:6ay
   - Optimizasyon önerileri: SL:-20%, TP:40%, Holding:12ay
   - Orta yol: SL:-15%, TP:45%, Holding:9ay

3. **Walk-Forward analizi:**
   - 2020-2022'de optimize et
   - 2023-2025'te test et
   - Gerçek out-of-sample performans görülür

---

## 5. Dosya Bilgileri

- **Uygulama:** BISTQuant v11.0
- **Strateji:** Piotroski F-Score + Multi-Factor
- **Veri Kaynağı:** Yahoo Finance
- **Benchmark:** BIST XU100
