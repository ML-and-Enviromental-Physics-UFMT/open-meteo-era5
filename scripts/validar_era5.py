"""Compara um ano do ERA5 ou do ERA5-Land baixado pelo Open-Meteo com a cópia do Google Earth Engine."""
import os

import ee
import numpy as np
import pandas as pd
import requests

PROJETO = os.environ.get("EE_PROJECT", "seu-projeto-gcp")  # projeto Google Cloud registrado no Earth Engine
REANALISE = "era5"            # "era5" ou "era5_land"
LAT, LON = -15.60, -56.10     # Cuiabá
ANO = 2010

if PROJETO == "seu-projeto-gcp":
    raise SystemExit("Defina PROJETO no script ou a variável de ambiente EE_PROJECT.")

# Coleção no Earth Engine, variáveis comparadas e bandas necessárias.
# Do ERA5-Land, o Open-Meteo guarda só temperatura e ponto de orvalho (além de solo
# e neve); a umidade relativa é calculada a partir das duas. Chuva, vento e radiação
# vêm vazios, por isso o ERA5-Land compara menos variáveis.
CONFIG = {
    "era5": {
        "colecao": "ECMWF/ERA5/HOURLY",
        "variaveis": ["temperature_2m", "dew_point_2m", "relative_humidity_2m",
                      "precipitation", "wind_speed_10m", "shortwave_radiation"],
        "bandas": ["temperature_2m", "dewpoint_temperature_2m", "total_precipitation",
                   "surface_solar_radiation_downwards",
                   "u_component_of_wind_10m", "v_component_of_wind_10m"],
    },
    "era5_land": {
        "colecao": "ECMWF/ERA5_LAND/HOURLY",
        "variaveis": ["temperature_2m", "dew_point_2m", "relative_humidity_2m"],
        "bandas": ["temperature_2m", "dewpoint_temperature_2m"],
    },
}
cfg = CONFIG[REANALISE]

# 1. Open-Meteo: modelo fixo, sem correção de altitude, horários em UTC, vento em m/s
r = requests.get(
    "https://archive-api.open-meteo.com/v1/archive",
    params={
        "latitude": LAT, "longitude": LON,
        "start_date": f"{ANO}-01-01", "end_date": f"{ANO}-12-31",
        "hourly": ",".join(cfg["variaveis"]),
        "models": REANALISE, "elevation": "nan",
        "timezone": "GMT", "wind_speed_unit": "ms",
    },
    timeout=60,
)
r.raise_for_status()
js = r.json()
lat_grade, lon_grade = js["latitude"], js["longitude"]  # célula da grade que a API usou
om = pd.DataFrame(js["hourly"])
om["time"] = pd.to_datetime(om["time"])
om = om.set_index("time")
print(f"{REANALISE}: célula usada pelo Open-Meteo: {lat_grade}; {lon_grade}")

# 2. Earth Engine: mesma célula, mesmo ano
ee.Initialize(project=PROJETO)
ponto = ee.Geometry.Point(lon_grade, lat_grade)
# Usa a grade nativa da coleção. Com scale em metros, o getRegion reamostra numa
# grade deslocada meia célula e pode pegar a célula vizinha sem avisar.
proj = (ee.ImageCollection(cfg["colecao"]).filterDate(f"{ANO}-01-01", f"{ANO + 1}-01-01")
        .first().select(cfg["bandas"][0]).projection().getInfo())
partes = []
for mes in range(1, 13):  # um mês por chamada; o ano inteiro estoura a memória do Earth Engine
    inicio = ee.Date.fromYMD(ANO, mes, 1)
    col = (ee.ImageCollection(cfg["colecao"])
           .filterDate(inicio, inicio.advance(1, "month"))
           .select(cfg["bandas"]))
    linhas = col.getRegion(ponto, crs=proj["crs"], crsTransform=proj["transform"]).getInfo()
    partes.append(pd.DataFrame(linhas[1:], columns=linhas[0]))
ge = pd.concat(partes)

# Confere se o pixel do Earth Engine é a mesma célula do Open-Meteo
pixel = ge[["latitude", "longitude"]].drop_duplicates().round(3)
print(f"Centro do pixel no Earth Engine: {pixel.iloc[0].tolist()}")
if len(pixel) != 1 or not np.allclose(pixel.iloc[0], [lat_grade, lon_grade], atol=0.01):
    print("Aviso: o pixel do Earth Engine não coincide com a célula do Open-Meteo.")

ge["time"] = pd.to_datetime(ge["time"], unit="ms")
ge = ge.set_index("time")[cfg["bandas"]].astype(float)

# 3. Conversão para as unidades pedidas ao Open-Meteo (°C, %, mm, m/s, W/m²)
def pressao_saturacao(x):
    """Pressão de vapor de saturação relativa (Magnus), x em °C."""
    return np.exp(17.625 * x / (243.04 + x))

gee = pd.DataFrame(index=ge.index)
gee["temperature_2m"] = ge["temperature_2m"] - 273.15                   # K -> °C
gee["dew_point_2m"] = ge["dewpoint_temperature_2m"] - 273.15            # K -> °C
gee["relative_humidity_2m"] = (100 * pressao_saturacao(gee["dew_point_2m"])
                               / pressao_saturacao(gee["temperature_2m"]))
if "precipitation" in cfg["variaveis"]:
    # No ERA5 estas bandas são horárias. No ERA5-Land elas vêm acumuladas desde
    # 00 UTC, e as horárias têm o sufixo _hourly.
    gee["precipitation"] = ge["total_precipitation"] * 1000             # m -> mm
    gee["wind_speed_10m"] = np.hypot(ge["u_component_of_wind_10m"],     # u, v -> m/s
                                     ge["v_component_of_wind_10m"])
    gee["shortwave_radiation"] = ge["surface_solar_radiation_downwards"] / 3600  # J/m² na hora -> W/m²

# 4. Diferenças por variável (Open-Meteo menos Earth Engine)
df = om.join(gee, how="inner", suffixes=("_om", "_gee"))
print(f"Horas: {len(om)} no Open-Meteo, {len(gee)} no Earth Engine, {len(df)} em comum")
resumo = []
for v in cfg["variaveis"]:
    d = df[f"{v}_om"] - df[f"{v}_gee"]
    resumo.append({"variável": v, "horas válidas": int(d.notna().sum()), "viés": d.mean(),
                   "erro abs. máximo": d.abs().max(),
                   "correlação": df[f"{v}_om"].corr(df[f"{v}_gee"])})
print(pd.DataFrame(resumo).round(3).to_string(index=False))
