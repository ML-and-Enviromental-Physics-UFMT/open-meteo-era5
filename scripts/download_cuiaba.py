import io

import pandas as pd
import requests

url = (
    "https://archive-api.open-meteo.com/v1/archive"
    "?latitude=-15.6&longitude=-56.1"
    "&start_date=2005-01-01&end_date=2024-12-31"
    "&hourly=temperature_2m,relative_humidity_2m,precipitation"
    "&models=era5&elevation=nan&timezone=GMT&format=csv"
)
r = requests.get(url, timeout=60)
r.raise_for_status()
cabecalho = pd.read_csv(io.StringIO(r.text), nrows=1)   # célula da grade, elevação e fuso
dados = pd.read_csv(io.StringIO(r.text), skiprows=3, parse_dates=["time"])
