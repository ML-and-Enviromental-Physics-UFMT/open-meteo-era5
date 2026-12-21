"""NDVI do Sentinel-2 (GEE) e chuva do ERA5 (Open-Meteo) no Parque Mãe Bonifácia, 2024."""

import os

import ee
import pandas as pd
import requests

PROJETO = os.environ.get("EE_PROJECT", "seu-projeto-gcp")
if PROJETO == "seu-projeto-gcp":
    raise SystemExit("Defina EE_PROJECT ou edite PROJETO com o ID do seu projeto.")

LAT, LON = -15.57505, -56.11032  # mesmo ponto do notebook 02 do repositório
JANELA_DIAS = 30  # chuva acumulada antes de cada passagem
MIN_COBERTURA = 0.70  # fração mínima de pixels válidos no buffer
LIMIAR_NUVEM = 40  # probabilidade (%) do s2cloudless acima da qual o pixel é nuvem

ee.Initialize(project=PROJETO)

# 1. Série de NDVI: preparação do notebook 02_series_temporais_e_exportacao,
#    com a máscara SCL reforçada pela probabilidade de nuvem do s2cloudless
#    (sem a etapa de sombras do tutorial; as sombras ficam com a classe 3 da SCL)
poligono = ee.Geometry.Point([LON, LAT]).buffer(100)


def preparar(imagem):
    scl = imagem.select("SCL")
    mascara_scl = scl.remap([0, 1, 3, 8, 9, 10, 11], [0] * 7, 1).eq(1)
    prob = ee.Image(imagem.get("s2cloudless")).select("probability")
    mascara = mascara_scl.And(prob.lte(LIMIAR_NUVEM))
    bandas = imagem.select(["B4", "B8"]).multiply(0.0001).updateMask(mascara)
    ndvi = bandas.normalizedDifference(["B8", "B4"]).rename("NDVI")
    return ndvi.copyProperties(imagem, ["system:time_start"])


def resumir(imagem):
    stats = imagem.reduceRegion(
        reducer=ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=True),
        geometry=poligono,
        crs="EPSG:32721",
        scale=10,
    )
    return ee.Feature(None, {
        "data": imagem.date().format("YYYY-MM-dd"),
        "ndvi": stats.get("NDVI_mean"),
        "pixels": stats.get("NDVI_count"),
    })


sr = (
    ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
    .filterBounds(poligono)
    .filter(ee.Filter.eq("MGRS_TILE", "21LWC"))
    .filterDate("2024-01-01", "2025-01-01")
)
nuvem = (
    ee.ImageCollection("COPERNICUS/S2_CLOUD_PROBABILITY")
    .filterBounds(poligono)
    .filterDate("2024-01-01", "2025-01-01")
)
# Junta cada cena à sua probabilidade de nuvem pelo system:index
colecao = ee.ImageCollection(
    ee.Join.saveFirst("s2cloudless").apply(
        sr, nuvem, ee.Filter.equals(leftField="system:index", rightField="system:index")
    )
).map(preparar)
feicoes = colecao.map(resumir).getInfo()["features"]
ndvi = pd.DataFrame([f["properties"] for f in feicoes])
ndvi["data"] = pd.to_datetime(ndvi["data"])
ndvi = ndvi.sort_values("data").reset_index(drop=True)
validas = ndvi[
    ndvi["ndvi"].notna() & (ndvi["pixels"] >= ndvi["pixels"].max() * MIN_COBERTURA)
].copy()

# 2. Chuva diária do ERA5 pelo Open-Meteo, com folga para a janela de janeiro
r = requests.get(
    "https://archive-api.open-meteo.com/v1/archive",
    params={
        "latitude": LAT, "longitude": LON,
        "start_date": "2023-11-01", "end_date": "2024-12-31",
        "daily": "precipitation_sum",
        "models": "era5",
        "timezone": "America/Cuiaba",  # soma diária no dia local
    },
    timeout=60,
)
r.raise_for_status()
js = r.json()
chuva = pd.Series(js["daily"]["precipitation_sum"],
                  index=pd.to_datetime(js["daily"]["time"]), name="chuva_mm")
print(f"Célula ERA5 usada: {js['latitude']}; {js['longitude']}")

# 3. Chuva acumulada nos JANELA_DIAS anteriores a cada passagem (sem o dia da passagem)
acumulada = chuva.rolling(JANELA_DIAS).sum().shift(1)
validas["chuva_30d_mm"] = validas["data"].map(acumulada)

print(f"Passagens: {len(ndvi)} | com cobertura >= {MIN_COBERTURA:.0%}: {len(validas)}")
print(validas[["data", "ndvi", "pixels", "chuva_30d_mm"]].to_string(index=False,
                                                                    float_format="%.2f"))
# Spearman = Pearson sobre os postos (dispensa o scipy)
rho = validas["ndvi"].rank().corr(validas["chuva_30d_mm"].rank())
print(f"Correlação de Spearman NDVI x chuva 30 d: {rho:.2f}")
