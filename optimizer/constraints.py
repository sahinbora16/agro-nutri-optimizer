from dataclasses import dataclass, field
from typing import Optional


@dataclass
class NutrientBound:
    min_value: Optional[float] = None
    max_value: Optional[float] = None


@dataclass
class AnimalProfile:
    name: str
    description: str
    # Besin değerleri toplam rasyon yüzdesi (g/100g KM), enerji MJ/kg
    protein: NutrientBound = field(default_factory=NutrientBound)
    energy: NutrientBound = field(default_factory=NutrientBound)
    fat: NutrientBound = field(default_factory=NutrientBound)
    fiber: NutrientBound = field(default_factory=NutrientBound)
    calcium: NutrientBound = field(default_factory=NutrientBound)
    phosphorus: NutrientBound = field(default_factory=NutrientBound)


ANIMAL_PROFILES: dict[str, AnimalProfile] = {
    "dairy_cow": AnimalProfile(
        name="Süt İneği",
        description="Yüksek verimli süt ineği konsantre rasyon gereksinimleri",
        protein=NutrientBound(min_value=16.0, max_value=20.0),
        energy=NutrientBound(min_value=12.5, max_value=14.5),
        fat=NutrientBound(min_value=3.0, max_value=6.0),
        fiber=NutrientBound(min_value=6.0, max_value=18.0),
        calcium=NutrientBound(min_value=0.60, max_value=1.00),
        phosphorus=NutrientBound(min_value=0.35, max_value=0.60),
    ),
    "beef_cattle": AnimalProfile(
        name="Besi Sığırı",
        description="Besi sığırı büyütme konsantre rasyon gereksinimleri",
        protein=NutrientBound(min_value=12.0, max_value=16.0),
        energy=NutrientBound(min_value=12.0, max_value=14.0),
        fat=NutrientBound(min_value=2.0, max_value=5.0),
        fiber=NutrientBound(min_value=5.0, max_value=18.0),
        calcium=NutrientBound(min_value=0.40, max_value=0.80),
        phosphorus=NutrientBound(min_value=0.25, max_value=0.50),
    ),
    "broiler": AnimalProfile(
        name="Etlik Piliç",
        description="Etlik piliç büyütme rasyon gereksinimleri",
        protein=NutrientBound(min_value=20.0, max_value=24.0),
        energy=NutrientBound(min_value=13.0, max_value=14.5),
        fat=NutrientBound(min_value=3.0, max_value=8.0),
        fiber=NutrientBound(min_value=2.0, max_value=5.0),
        calcium=NutrientBound(min_value=0.90, max_value=1.10),
        phosphorus=NutrientBound(min_value=0.40, max_value=0.55),
    ),
    "layer": AnimalProfile(
        name="Yumurta Tavuğu",
        description="Yumurta tavuğu üretim rasyon gereksinimleri",
        protein=NutrientBound(min_value=15.0, max_value=18.0),
        energy=NutrientBound(min_value=11.5, max_value=12.5),
        fat=NutrientBound(min_value=2.5, max_value=6.0),
        fiber=NutrientBound(min_value=3.0, max_value=7.0),
        calcium=NutrientBound(min_value=3.50, max_value=4.50),
        phosphorus=NutrientBound(min_value=0.30, max_value=0.45),
    ),
    "swine": AnimalProfile(
        name="Domuz (Besi)",
        description="Besi domuzu büyütme rasyon gereksinimleri",
        protein=NutrientBound(min_value=14.0, max_value=18.0),
        energy=NutrientBound(min_value=13.0, max_value=14.5),
        fat=NutrientBound(min_value=2.0, max_value=6.0),
        fiber=NutrientBound(min_value=3.0, max_value=8.0),
        calcium=NutrientBound(min_value=0.60, max_value=0.90),
        phosphorus=NutrientBound(min_value=0.45, max_value=0.65),
    ),
}


def get_profile(animal_type: str) -> AnimalProfile:
    if animal_type not in ANIMAL_PROFILES:
        available = ", ".join(ANIMAL_PROFILES.keys())
        raise ValueError(
            f"Bilinmeyen hayvan türü: '{animal_type}'. "
            f"Mevcut türler: {available}"
        )
    return ANIMAL_PROFILES[animal_type]


def list_profiles() -> list[dict]:
    return [
        {"id": k, "name": v.name, "description": v.description}
        for k, v in ANIMAL_PROFILES.items()
    ]
