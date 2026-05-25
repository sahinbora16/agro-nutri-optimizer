"""
LP Formülasyonu
---------------
min  Z = Σ c_i * x_i          (maliyet minimize et)

s.t. Σ protein_i * x_i >= min_protein    (protein alt sınırı  %)
     Σ enerji_i  * x_i >= min_enerji     (enerji alt sınırı   kcal/kg)
     Σ yag_i     * x_i <= max_yag        (yağ üst sınırı      %)
     Σ x_i              = 1              (toplam karışım = 1 kg)
     x_i >= 0                             (negatif miktar olmaz)
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import linprog

INGREDIENTS_PATH = Path(__file__).parent.parent / "data" / "ingredients.json"

# Birim dönüşümü: JSON'daki enerji değeri MJ/kg cinsinden saklanıyor.
# 1 MJ = 239.006 kcal
MJ_TO_KCAL = 239.006


@dataclass
class Ingredient:
    id: str
    name: str
    maliyet: float        # TL/kg
    protein_orani: float  # g protein / 100 g yem  (%)
    enerji: float         # kcal/kg
    yag_orani: float      # g yağ / 100 g yem  (%)
    min_dahil: float      # minimum dahil edilme oranı  [0, 1]
    max_dahil: float      # maksimum dahil edilme oranı [0, 1]


def load_ingredients(path: Path = INGREDIENTS_PATH) -> list[Ingredient]:
    """JSON dosyasından bileşenleri yükler; enerjiyi MJ/kg → kcal/kg çevirir."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    result = []
    for item in data["ingredients"]:
        n = item["nutrients"]
        result.append(Ingredient(
            id=item["id"],
            name=item["name"],
            maliyet=item["cost_per_kg"],
            protein_orani=n["protein_pct"],
            enerji=n["energy_mj_per_kg"] * MJ_TO_KCAL,
            yag_orani=n["fat_pct"],
            min_dahil=item["min_inclusion"],
            max_dahil=item["max_inclusion"],
        ))
    return result


def optimize_ration(
    ingredients: list[Ingredient] | None = None,
    min_protein: float = 18.0,   # %
    min_enerji: float = 2800.0,  # kcal/kg
    max_yag: float = 6.0,        # %
) -> dict[str, Any]:
    """
    Verilen kısıtları sağlayan minimum maliyetli rasyonu hesaplar.

    Dönüş değeri (dict):
      durum                    : "optimal" | "çözümsüz"
      mesaj                    : açıklama
      toplam_maliyet_tl_per_kg : optimum maliyet
      rasyon                   : bileşen listesi (oran ve maliyet katkısı)
      ulasilan_degerler        : gerçekleşen protein / enerji / yağ değerleri
    """
    if ingredients is None:
        ingredients = load_ingredients()

    n = len(ingredients)

    # Amaç fonksiyonu: c vektörü
    c = [ing.maliyet for ing in ingredients]

    # ── Eşitsizlik kısıtları  A_ub @ x <= b_ub ──────────────────────────────
    # protein >= min_protein  →  -Σ(protein_i * x_i) <= -min_protein
    # enerji  >= min_enerji   →  -Σ(enerji_i  * x_i) <= -min_enerji
    # yag     <= max_yag      →   Σ(yag_i     * x_i) <=  max_yag
    A_ub = [
        [-ing.protein_orani for ing in ingredients],
        [-ing.enerji        for ing in ingredients],
        [ ing.yag_orani     for ing in ingredients],
    ]
    b_ub = [-min_protein, -min_enerji, max_yag]

    # ── Eşitlik kısıtı  Σ x_i = 1 ───────────────────────────────────────────
    A_eq = [[1.0] * n]
    b_eq = [1.0]

    # ── Değişken sınırları  0 <= x_i <= max_dahil ───────────────────────────
    bounds = [(ing.min_dahil, ing.max_dahil) for ing in ingredients]

    res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                  bounds=bounds, method="highs")

    if res.status != 0:
        return {
            "durum": "çözümsüz",
            "mesaj": f"Optimizasyon başarısız: {res.message}",
            "toplam_maliyet_tl_per_kg": None,
            "rasyon": [],
            "ulasilan_degerler": {},
        }

    x: np.ndarray = res.x

    rasyon = [
        {
            "id": ing.id,
            "isim": ing.name,
            "oran": round(float(x[i]), 4),
            "oran_yuzde": round(float(x[i]) * 100, 2),
            "maliyet_katkisi_tl": round(float(x[i]) * ing.maliyet, 4),
        }
        for i, ing in enumerate(ingredients)
        if x[i] > 1e-4
    ]

    ulasilan = {
        "protein_pct":    round(sum(x[i] * ing.protein_orani for i, ing in enumerate(ingredients)), 2),
        "enerji_kcal_kg": round(sum(x[i] * ing.enerji        for i, ing in enumerate(ingredients)), 1),
        "yag_pct":        round(sum(x[i] * ing.yag_orani     for i, ing in enumerate(ingredients)), 2),
    }

    return {
        "durum": "optimal",
        "mesaj": "Optimum rasyon başarıyla hesaplandı.",
        "toplam_maliyet_tl_per_kg": round(float(res.fun), 4),
        "rasyon": rasyon,
        "ulasilan_degerler": ulasilan,
    }
