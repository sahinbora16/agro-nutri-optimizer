import io
import sys

import uvicorn

from optimizer.model import load_ingredients, optimize_ration

# Windows konsolunda UTF-8 desteği
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def run_cli() -> None:
    print("\n=== AgroNutri Yem Rasyonu Optimizasyon Motoru ===\n")

    ingredients = load_ingredients()
    result = optimize_ration(ingredients)

    if result["durum"] != "optimal":
        print(f"HATA: {result['mesaj']}")
        sys.exit(1)

    print(f"Durum          : {result['mesaj']}")
    print(f"Toplam maliyet : {result['toplam_maliyet_tl_per_kg']:.4f} ₺/kg\n")

    print(f"{'Bileşen':<25} {'Oran %':>8} {'Maliyet Katkısı':>16}")
    print("-" * 52)
    for item in result["rasyon"]:
        print(f"{item['isim']:<25} {item['oran_yuzde']:>7.2f}% {item['maliyet_katkisi_tl']:>15.4f} ₺")

    print("\nUlaşılan Besin Değerleri:")
    d = result["ulasilan_degerler"]
    print(f"  Protein  : {d['protein_pct']:.2f} %")
    print(f"  Enerji   : {d['enerji_kcal_kg']:.1f} kcal/kg")
    print(f"  Yağ      : {d['yag_pct']:.2f} %")


def main() -> None:
    args = sys.argv[1:]

    if not args or args[0] == "api":
        print("API sunucusu başlatılıyor: http://localhost:8000")
        print("Dokümantasyon            : http://localhost:8000/docs\n")
        uvicorn.run("api.app:app", host="0.0.0.0", port=8000, reload=True)
        return

    run_cli()


if __name__ == "__main__":
    main()
