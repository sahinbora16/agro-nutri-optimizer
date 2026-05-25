import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from optimizer.model import load_ingredients, optimize_ration

# ── Uygulama ─────────────────────────────────────────────────────────────────

app = FastAPI(
    title="AgroNutri Yem Rasyonu Optimizasyon Motoru",
    description="""
## AgroNutri A.Ş. — Yem Rasyonu API

Doğrusal programlama (LP) ile **minimum maliyetli** yem rasyonu hesaplar.

### LP Formülasyonu
```
min  Z = Σ c_i · x_i

s.t. Σ protein_i · x_i  ≥  min_protein   (%)
     Σ enerji_i  · x_i  ≥  min_enerji    (kcal/kg)
     Σ yağ_i     · x_i  ≤  max_yağ       (%)
     Σ x_i               =  1             (toplam 1 kg)
     x_i                 ≥  0             (negatif miktar yok)
```

### Endpoints
| Metot | Yol | Açıklama |
|-------|-----|----------|
| `GET` | `/ingredients` | Kayıtlı bileşen listesi |
| `POST` | `/ingredients` | Yeni bileşen ekle |
| `POST` | `/optimize` | Optimum rasyon hesapla |
""",
    version="2.0.0",
    contact={"name": "AgroNutri A.Ş.", "email": "destek@agronutri.com.tr"},
    license_info={"name": "MIT"},
)

# ── CORS ─────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],       # üretimde spesifik origin listesi verin
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=False,
)

# ── Sabitler ─────────────────────────────────────────────────────────────────

_DATA_PATH = Path(__file__).parent.parent / "data" / "ingredients.json"


def _read_raw() -> dict:
    return json.loads(_DATA_PATH.read_text(encoding="utf-8"))


def _write_raw(data: dict) -> None:
    _DATA_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# ── Pydantic şemaları ─────────────────────────────────────────────────────────

class NutrientsIn(BaseModel):
    """Bileşenin 100 g kuru maddedeki besin içerikleri."""

    protein_pct: float = Field(..., ge=0, le=100, description="Ham protein (%)", examples=[8.5])
    energy_mj_per_kg: float = Field(..., ge=0, description="Metabolik enerji (MJ ME/kg)", examples=[14.2])
    fat_pct: float = Field(..., ge=0, le=100, description="Ham yağ (%)", examples=[3.8])
    fiber_pct: float = Field(default=0.0, ge=0, le=100, description="Ham selüloz (%)")
    calcium_pct: float = Field(default=0.0, ge=0, description="Kalsiyum (%)")
    phosphorus_pct: float = Field(default=0.0, ge=0, description="Fosfor (%)")


class IngredientIn(BaseModel):
    """Yeni bileşen eklemek için istek gövdesi."""

    id: str = Field(..., min_length=2, max_length=50, description="Benzersiz bileşen ID", examples=["rapeseed_meal"])
    name: str = Field(..., min_length=2, max_length=100, description="Türkçe bileşen adı", examples=["Kolza Küspesi"])
    aciklama: str = Field(default="", max_length=300, description="Kısa açıklama")
    cost_per_kg: float = Field(..., gt=0, description="Maliyet (TL/kg)", examples=[14.50])
    nutrients: NutrientsIn
    min_inclusion: float = Field(default=0.0, ge=0.0, le=1.0, description="Minimum dahil edilme oranı [0–1]")
    max_inclusion: float = Field(default=1.0, gt=0.0, le=1.0, description="Maksimum dahil edilme oranı [0–1]")

    @field_validator("max_inclusion")
    @classmethod
    def max_gte_min(cls, v: float, info: Any) -> float:
        min_val = (info.data or {}).get("min_inclusion", 0.0)
        if v < min_val:
            raise ValueError("max_inclusion, min_inclusion değerinden küçük olamaz.")
        return v


class IngredientOut(BaseModel):
    """GET /ingredients yanıt öğesi."""

    id: str
    isim: str
    aciklama: str
    maliyet_tl_per_kg: float
    min_dahil_pct: float
    max_dahil_pct: float
    besin_degerleri: dict[str, float]


class OptimizeRequest(BaseModel):
    """POST /optimize istek gövdesi."""

    min_protein: float = Field(
        default=18.0, ge=0, le=100,
        description="Minimum protein oranı (%)",
        examples=[18.0],
    )
    min_enerji: float = Field(
        default=2800.0, ge=0,
        description="Minimum metabolik enerji (kcal/kg)",
        examples=[2800.0],
    )
    max_yag: float = Field(
        default=6.0, ge=0, le=100,
        description="Maksimum yağ oranı (%)",
        examples=[6.0],
    )
    excluded_ingredients: list[str] = Field(
        default_factory=list,
        description="Rasyona dahil edilmeyecek bileşen ID'leri",
        examples=[["fish_meal"]],
    )


class RasyonItem(BaseModel):
    id: str
    isim: str
    oran: float
    oran_yuzde: float
    maliyet_katkisi_tl: float


class OptimizeResponse(BaseModel):
    """POST /optimize yanıt gövdesi."""

    durum: str
    mesaj: str
    toplam_maliyet_tl_per_kg: float | None
    kisitlar: dict[str, float]
    rasyon: list[RasyonItem]
    ulasilan_degerler: dict[str, float]


# ── Endpoint'ler ──────────────────────────────────────────────────────────────

@app.get(
    "/ingredients",
    response_model=list[IngredientOut],
    summary="Bileşen listesi",
    tags=["Bileşenler"],
)
def get_ingredients() -> list[IngredientOut]:
    """Kayıtlı tüm yem bileşenlerini ve besin değerlerini döndürür."""
    return [
        IngredientOut(
            id=ing.id,
            isim=ing.name,
            aciklama="",          # model.py'de aciklama alanı yok; JSON'dan okunabilir
            maliyet_tl_per_kg=ing.maliyet,
            min_dahil_pct=round(ing.min_dahil * 100, 2),
            max_dahil_pct=round(ing.max_dahil * 100, 2),
            besin_degerleri={
                "protein_pct":    ing.protein_orani,
                "enerji_kcal_kg": round(ing.enerji, 1),
                "yag_pct":        ing.yag_orani,
            },
        )
        for ing in load_ingredients()
    ]


@app.post(
    "/ingredients",
    response_model=IngredientOut,
    status_code=status.HTTP_201_CREATED,
    summary="Yeni bileşen ekle",
    tags=["Bileşenler"],
)
def add_ingredient(body: IngredientIn) -> IngredientOut:
    """
    Yeni bir yem bileşenini `data/ingredients.json` dosyasına kalıcı olarak ekler.

    - `id` benzersiz olmalıdır; çakışma varsa **409 Conflict** döner.
    - `max_inclusion` ≥ `min_inclusion` olmalıdır.
    """
    data = _read_raw()
    existing_ids = {item["id"] for item in data["ingredients"]}

    if body.id in existing_ids:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"'{body.id}' ID'li bileşen zaten mevcut.",
        )

    new_item = {
        "id": body.id,
        "name": body.name,
        "aciklama": body.aciklama,
        "cost_per_kg": body.cost_per_kg,
        "nutrients": {
            "protein_pct":      body.nutrients.protein_pct,
            "energy_mj_per_kg": body.nutrients.energy_mj_per_kg,
            "fat_pct":          body.nutrients.fat_pct,
            "fiber_pct":        body.nutrients.fiber_pct,
            "calcium_pct":      body.nutrients.calcium_pct,
            "phosphorus_pct":   body.nutrients.phosphorus_pct,
        },
        "min_inclusion": body.min_inclusion,
        "max_inclusion": body.max_inclusion,
    }

    data["ingredients"].append(new_item)
    _write_raw(data)

    MJ_TO_KCAL = 239.006
    return IngredientOut(
        id=body.id,
        isim=body.name,
        aciklama=body.aciklama,
        maliyet_tl_per_kg=body.cost_per_kg,
        min_dahil_pct=body.min_inclusion * 100,
        max_dahil_pct=body.max_inclusion * 100,
        besin_degerleri={
            "protein_pct":    body.nutrients.protein_pct,
            "enerji_kcal_kg": round(body.nutrients.energy_mj_per_kg * MJ_TO_KCAL, 1),
            "yag_pct":        body.nutrients.fat_pct,
        },
    )


@app.post(
    "/optimize",
    response_model=OptimizeResponse,
    summary="Optimum rasyon hesapla",
    tags=["Optimizasyon"],
)
def optimize(body: OptimizeRequest) -> OptimizeResponse:
    """
    Doğrusal programlama ile **minimum maliyetli** yem rasyonunu hesaplar.

    Çözüm bulunamazsa (kısıtlar karşılanamıyorsa) **422 Unprocessable Entity** döner.
    """
    ingredients = load_ingredients()

    if body.excluded_ingredients:
        ingredients = [
            ing for ing in ingredients
            if ing.id not in body.excluded_ingredients
        ]

    if not ingredients:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tüm bileşenler dışlandı; optimizasyon için en az bir bileşen gereklidir.",
        )

    result = optimize_ration(
        ingredients,
        min_protein=body.min_protein,
        min_enerji=body.min_enerji,
        max_yag=body.max_yag,
    )

    if result["durum"] != "optimal":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result["mesaj"],
        )

    return OptimizeResponse(
        durum=result["durum"],
        mesaj=result["mesaj"],
        toplam_maliyet_tl_per_kg=result["toplam_maliyet_tl_per_kg"],
        kisitlar={
            "min_protein_pct":    body.min_protein,
            "min_enerji_kcal_kg": body.min_enerji,
            "max_yag_pct":        body.max_yag,
        },
        rasyon=[RasyonItem(**item) for item in result["rasyon"]],
        ulasilan_degerler=result["ulasilan_degerler"],
    )
