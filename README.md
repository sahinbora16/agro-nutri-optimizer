# AgroNutri Yem Rasyonu Optimizasyon Motoru

**AgroNutri A.Ş.** için geliştirilmiş, doğrusal programlama (LP) tabanlı minimum maliyetli yem rasyonu hesaplama sistemi.

---

## İçindekiler

- [Proje Hakkında](#proje-hakkında)
- [Kurulum](#kurulum)
- [Çalıştırma](#çalıştırma)
- [API Kullanımı](#api-kullanımı)
- [Proje Yapısı](#proje-yapısı)
- [Matematiksel Model](#matematiksel-model)

---

## Proje Hakkında

Hayvancılık sektöründe yem maliyeti toplam üretim giderlerinin **%60–70'ini** oluşturmaktadır. Bu sistem, belirlenen besin kısıtlarını karşılayan **en düşük maliyetli yem karışımını** otomatik olarak hesaplar.

### Özellikler

- Scipy HiGHS solver ile kesin optimum çözüm
- Protein, enerji ve yağ kısıtları kullanıcı tarafından ayarlanabilir
- Bileşen eklenebilir JSON tabanlı veri katmanı
- FastAPI ile RESTful API ve otomatik Swagger dokümantasyonu
- CORS desteği (front-end entegrasyona hazır)

---

## Kurulum

Python 3.11 veya üzeri gereklidir.

```bash
# Sanal ortam oluştur
python -m venv .venv

# Aktif et
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

# Bağımlılıkları yükle
pip install -r requirements.txt
```

---

## Çalıştırma

### API Sunucusu

```bash
python -m uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload
```

Sunucu ayağa kalktıktan sonra:

| URL | Açıklama |
|-----|----------|
| `http://localhost:8000/docs` | Swagger UI (interaktif API dokümantasyonu) |
| `http://localhost:8000/redoc` | ReDoc dokümantasyonu |

### CLI

```bash
# Varsayılan kısıtlarla optimizasyon (protein ≥ 18%, enerji ≥ 2800 kcal/kg, yağ ≤ 6%)
python -m main

# API sunucusunu CLI üzerinden başlat
python -m main api
```

---

## API Kullanımı

### `GET /ingredients` — Bileşen listesi

```bash
curl http://localhost:8000/ingredients
```

```json
[
  {
    "id": "corn",
    "isim": "Mısır",
    "maliyet_tl_per_kg": 9.5,
    "besin_degerleri": {
      "protein_pct": 8.5,
      "enerji_kcal_kg": 3393.9,
      "yag_pct": 3.8
    }
  }
]
```

---

### `POST /ingredients` — Yeni bileşen ekle

```bash
curl -X POST http://localhost:8000/ingredients \
  -H "Content-Type: application/json" \
  -d '{
    "id": "rapeseed_meal",
    "name": "Kolza Küspesi",
    "cost_per_kg": 14.50,
    "nutrients": {
      "protein_pct": 34.0,
      "energy_mj_per_kg": 12.4,
      "fat_pct": 3.5
    },
    "max_inclusion": 0.15
  }'
```

**Yanıt:** `201 Created` — eklenen bileşen  
**Hata:** `409 Conflict` — aynı `id` zaten kayıtlıysa

---

### `POST /optimize` — Optimum rasyon hesapla

```bash
curl -X POST http://localhost:8000/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "min_protein": 18.0,
    "min_enerji": 2800.0,
    "max_yag": 6.0,
    "excluded_ingredients": []
  }'
```

```json
{
  "durum": "optimal",
  "mesaj": "Optimum rasyon başarıyla hesaplandı.",
  "toplam_maliyet_tl_per_kg": 10.76,
  "kisitlar": {
    "min_protein_pct": 18.0,
    "min_enerji_kcal_kg": 2800.0,
    "max_yag_pct": 6.0
  },
  "rasyon": [
    { "isim": "Mısır",         "oran_yuzde": 35.97, "maliyet_katkisi_tl": 3.42 },
    { "isim": "Soya Küspesi",  "oran_yuzde": 23.39, "maliyet_katkisi_tl": 5.15 },
    { "isim": "Buğday Kepeği", "oran_yuzde": 30.00, "maliyet_katkisi_tl": 2.04 },
    { "isim": "Kireçtaşı",     "oran_yuzde": 10.64, "maliyet_katkisi_tl": 0.16 }
  ],
  "ulasilan_degerler": {
    "protein_pct": 18.0,
    "enerji_kcal_kg": 2800.0,
    "yag_pct": 3.05
  }
}
```

**Hata:** `422 Unprocessable Entity` — kısıtlar mevcut bileşenlerle karşılanamıyorsa

---

## Proje Yapısı

```
agro-nutri-optimizer/
├── main.py                  # CLI giriş noktası
├── requirements.txt
├── optimizer/
│   ├── __init__.py
│   ├── model.py             # LP motoru — Ingredient, load_ingredients, optimize_ration
│   └── constraints.py       # Hayvan profilleri (opsiyonel genişletme)
├── data/
│   └── ingredients.json     # 6 yem bileşeni (AgroNutri A.Ş. stoku)
└── api/
    └── app.py               # FastAPI uygulaması
```

---

## Matematiksel Model

Doğrusal programlama (LP) formülasyonu:

```
min  Z = Σ c_i · x_i                  (toplam maliyet, TL/kg)

s.t.
     Σ protein_i · x_i  ≥  P_min      (protein alt sınırı, %)
     Σ enerji_i  · x_i  ≥  E_min      (enerji alt sınırı, kcal/kg)
     Σ yağ_i     · x_i  ≤  Y_max      (yağ üst sınırı, %)
     Σ x_i               =  1          (toplam karışım = 1 kg)
     lb_i  ≤  x_i  ≤  ub_i            (dahil edilme sınırları)
     x_i                 ≥  0          (negatif miktar yok)
```

| Sembol | Tanım |
|--------|-------|
| `c_i` | Bileşen `i` birim maliyeti (TL/kg) |
| `x_i` | Bileşen `i` karışım oranı [0, 1] |
| `protein_i` | Bileşen `i` ham protein oranı (%) |
| `enerji_i` | Bileşen `i` metabolik enerjisi (kcal/kg) |
| `yağ_i` | Bileşen `i` ham yağ oranı (%) |

Çözücü: **SciPy HiGHS** (revised simplex / interior-point)

---

*AgroNutri A.Ş. — Akıllı Hayvancılık Çözümleri*
