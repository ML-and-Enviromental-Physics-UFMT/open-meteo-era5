# Open-Meteo e ERA5: guia de acesso a dados meteorológicos

Bruno Martins Mendes Vieira · 21/12/2026

Os scripts do guia também estão na pasta [scripts](scripts/): `download_cuiaba.py` (seção Download em Python), `validar_era5.py` (Script de validação no Earth Engine) e `ndvi_chuva.py` (Exemplo: NDVI e chuva no Parque Mãe Bonifácia).

## O que é o Open-Meteo

O Open-Meteo é uma API meteorológica de código aberto que entrega previsões e dados históricos por HTTP, sem chave e sem cadastro para uso não comercial. O código do servidor está em [open-meteo/open-meteo](https://github.com/open-meteo/open-meteo), sob licença AGPLv3, e os dados são distribuídos sob CC BY 4.0.

O projeto baixa por dia mais de 5 TB de saídas de modelos numéricos de serviços meteorológicos nacionais (NOAA, DWD, ECMWF, Météo-France, JMA, entre outros). Esses dados são convertidos para um formato próprio de séries temporais comprimidas, o [OM-File-Format](https://github.com/open-meteo/om-file-format). Com isso, uma consulta de um ponto devolve a série inteira em JSON, CSV ou XLSX, sem que o usuário precise lidar com GRIB, grades ou projeções.

Há três formas de uso:

1. Chamar a API pública em `api.open-meteo.com`, de graça para uso não comercial. O uso gratuito tem limite de menos de 10.000 chamadas por dia, 5.000 por hora, 600 por minuto e 300.000 por mês; acima disso é preciso um plano pago ou uma instância própria. Consultas longas ou com muitas variáveis contam como mais de uma chamada.
2. Usar um SDK oficial: [Python](https://github.com/open-meteo/python-requests), [TypeScript](https://github.com/open-meteo/typescript) ou [Kotlin](https://github.com/open-meteo/open-meteo-api-kotlin).
3. Rodar uma instância própria por Docker. Ela pode ler a base pública do AWS sob demanda e guardar um cache local. Requer no mínimo 8 GB de RAM e 100 GB de disco.

Exemplo mínimo (temperatura horária em Cuiabá):

```bash
curl "https://api.open-meteo.com/v1/forecast?latitude=-15.60&longitude=-56.10&hourly=temperature_2m&timezone=America/Cuiaba"
```

A mesma URL também abre direto no navegador, o que serve de primeiro teste sem terminal.

## Tipos de dados

Cada tipo de dado tem uma API própria, com endereço próprio. A lista segue o `ApiType` do arquivo [ForecastapiController.swift](https://github.com/open-meteo/open-meteo/blob/main/Sources/App/Controllers/ForecastapiController.swift). O construtor em [open-meteo.com/en/docs](https://open-meteo.com/en/docs) mostra todas as variáveis de cada uma e gera a URL pronta.

| API | Endereço | O que entrega |
| --- | --- | --- |
| Previsão | `api.open-meteo.com` | Até 16 dias à frente, horário, diário e condições atuais; com `past_days` também devolve dias anteriores |
| Histórico | `archive-api.open-meteo.com` | Reanálises ERA5 (desde 1940), ERA5-Land (desde 1950) e ECMWF IFS de 9 km (desde 2017) |
| Previsões arquivadas | `historical-forecast-api``.open-meteo.com` e `previous-runs-api``.open-meteo.com` | O que cada modelo previu no passado, a partir de 2021 ou 2022 conforme o modelo |
| Ensemble | `ensemble-api.open-meteo.com` | Todos os membros dos conjuntos ICON, GFS, ECMWF e GEM |
| Sazonal | `seasonal-api.open-meteo.com` | ECMWF SEAS5, EC46 e NCEP CFSv2, de semanas a meses |
| Clima | `climate-api.open-meteo.com` | Modelos CMIP6 HighResMIP, diário, de 1950 a 2050 |
| Marinha | `marine-api.open-meteo.com` | Ondas, swell, temperatura da superfície do mar, correntes e nível do mar |
| Qualidade do ar | `air-quality-api.open-meteo.com` | PM10, PM2,5, CO, NO₂, SO₂, O₃, poeira, aerossóis e índices AQI (CAMS) |
| Enchentes | `flood-api.open-meteo.com` | Vazão de rios do GloFAS |
| Satélite | `satellite-api.open-meteo.com` | Radiação solar estimada por satélite e precipitação NASA IMERG |
| Elevação e geocodificação | `api.open-meteo.com/v1/elevation` e `geocoding-api``.open-meteo.com` | Altitude pelo modelo digital de elevação (DEM) Copernicus de 90 m e coordenadas a partir de nomes |

Na API de previsão, as variáveis horárias cobrem:

- Superfície: temperatura a 2 m, umidade relativa, ponto de orvalho, sensação térmica, pressão, visibilidade e código de tempo WMO.
- Precipitação: total, chuva, pancadas, neve e probabilidade de precipitação.
- Nuvens: cobertura total e separada em baixa, média e alta.
- Vento: velocidade, direção e rajadas a 10, 80, 120 e 180 m.
- Radiação: onda curta, direta, difusa, DNI, irradiância em plano inclinado, índice UV e duração do brilho solar.
- Solo e agricultura: temperatura e umidade do solo em várias profundidades, evapotranspiração, ET₀ FAO-56 e déficit de pressão de vapor.
- Atmosfera: CAPE, altura da isoterma de 0 °C e níveis de pressão de 1000 a 30 hPa.

As unidades (°C ou °F, km/h, m/s ou nós, mm ou polegadas) e o fuso horário são configuráveis na própria URL.

## Cobertura no Brasil

No Brasil só há modelos globais. Os modelos regionais de alta resolução (1,5 a 7 km) cobrem Europa, América do Norte, Japão e Coreia, conforme o [DomainRegistry.swift](https://github.com/open-meteo/open-meteo/blob/main/Sources/App/Helper/DomainRegistry.swift). Não há modelos de agências sul-americanas como INMET, CPTEC/INPE ou SMN.

Os modelos globais disponíveis para o Brasil têm resolução entre cerca de 9 e 25 km:

- ECMWF IFS e AIFS
- UKMO Global (10 km)
- DWD ICON Global
- NOAA GFS (0,11° e 0,25°) e GraphCast
- CMC GEM GDPS (15 km)
- ARPEGE World, JMA GSM, KMA GDPS, CMA GRAPES e BOM ACCESS

No modo padrão (`best_match`), a API escolhe o modelo global de melhor resolução para a coordenada. Ela também ajusta a temperatura à altitude real do ponto usando o Copernicus DEM de 90 m.

Quem precisar de modelo regional para a América do Sul deve buscar fora do Open-Meteo: CPTEC/INPE (Eta, BRAMS), INMET ou o WRF de 4 km do SMN argentino, que cobre Argentina, Chile, Uruguai, Paraguai e partes da Bolívia e do Brasil, publicado no AWS Open Data (`s3://smn-ar-wrf`).

## Dados históricos e banco aberto

A previsão cobre só os próximos 16 dias, mas a API histórica recua até 1940. Os arquivos do projeto também ficam abertos no AWS.

A API histórica (`archive-api.open-meteo.com/v1/archive`) usa três fontes, listadas no README de [open-meteo/open-data](https://github.com/open-meteo/open-data):

| Modelo | Resolução | Desde | Atraso em relação ao tempo real |
| --- | --- | --- | --- |
| `copernicus_era5` | 0,25° (\~28 km) | 1940-01-01 | 5 dias |
| `copernicus_era5_land` | 0,1° (\~11 km) | 1950-01-01 | 5 dias |
| `ecmwf_ifs` | 9 km | 2017-01-01 | 2 dias |

Na URL, `models=era5` e `models=copernicus_era5` devolvem a mesma série, e o mesmo vale para `era5_land` e `copernicus_era5_land`. O nome com prefixo é o da pasta no banco aberto do AWS, descrito adiante; este guia usa a forma curta.

Sem o parâmetro `models`, a API não entrega ERA5: ela escolhe o modelo sozinha (`best_match`) e pode misturar fontes ao longo da série. Para Cuiabá em 2020, a consulta sem `models` usou a célula -15,64; -56,10, de outra grade, e a temperatura da primeira hora saiu 27,2 °C, contra 26,6 °C do ERA5. Em trabalho com reanálise, informe sempre `models=era5` ou `models=era5_land`.

Do ERA5-Land, o Open-Meteo guarda só temperatura a 2 m, ponto de orvalho, temperatura e umidade do solo e profundidade de neve. A umidade relativa e o déficit de pressão de vapor saem calculados a partir da temperatura a 2 m e do ponto de orvalho. Pedidos de chuva, vento ou radiação com `models=era5_land` devolvem colunas vazias, sem mensagem de erro. A lista de pastas em `data/copernicus_era5_land/` no bucket confirma isso. Para essas variáveis, use `models=era5`.

O atraso aparece no fim de qualquer consulta que chegue perto da data atual: os últimos dias vêm com valores nulos, e isso não indica erro. Em 19/12/2026, a série ERA5 de Cuiabá ia até 13/12.

O banco fica no bucket público `s3://openmeteo` (região `us-west-2`), pelo programa AWS Open Data. Pode ser lido sem conta na AWS e navegado pelo [S3 explorer](https://openmeteo.s3.amazonaws.com/index.html#data/). Os mesmos dados aparecem em três layouts:

- `data/<modelo>/<variável>/<bloco>.om`: série temporal contínua que alimenta a API. Os anos históricos ficam em arquivos como `year_2010.om` e são mantidos indefinidamente.
- `data_spatial/<modelo>/<rodada>/<horário>.om`: grade inteira por horário, com todas as variáveis. Feito para mapas e retido por 7 dias.
- `data_run/<modelo>/<rodada>/<variável>.om`: rodadas de previsão completas, retidas por 3 meses no AWS.

Entram no bucket os modelos de previsão, o histórico, os modelos de ondas, o CAMS e o DEM de 90 m. Clima (CMIP6), enchentes, satélite e ensembles ficam fora por causa do volume, e só estão na API.

Os arquivos `.om` são lidos pela biblioteca do [om-file-format](https://github.com/open-meteo/om-file-format), que tem pacote para Python (omfiles), ou por uma instância própria do servidor apontada para o bucket. Para séries de poucos pontos, a API é mais simples. Para grades inteiras ou centenas de pontos ou mais, compensa ler o bucket direto.

## Tempo de download: Open-Meteo e Copernicus CDS

Pelo Open-Meteo, 20 anos de dados horários de um ponto chegam em 2 a 3 segundos, numa única requisição. O teste foi feito em 18/12/2026 para Cuiabá (2005 a 2024, 175.320 horas), em CSV:

| Modelo | Variáveis | Tempo | Tamanho |
| --- | --- | --- | --- |
| ERA5 | temperatura | 2,4 s | 3,9 MB |
| ERA5-Land | temperatura | 2,2 s | 3,9 MB |
| ERA5 | temperatura, umidade, chuva, vento, radiação | 3,1 s | 6,9 MB |
| ERA5-Land | as mesmas 5 (só temperatura e umidade vêm preenchidas) | 2,6 s | 6,5 MB |

```bash
curl -o cuiaba_era5.csv "https://archive-api.open-meteo.com/v1/archive?latitude=-15.6&longitude=-56.1&start_date=2005-01-01&end_date=2024-12-31&hourly=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,shortwave_radiation&models=era5&elevation=nan&timezone=GMT&format=csv"
```

No comando, `elevation=nan` desliga a correção de altitude (ver a seção sobre uso em artigo) e `timezone=GMT` entrega os horários em UTC, como o ERA5 original. Para totais e médias diárias no horário local, troque por `timezone=America/Cuiaba` (ver a seção sobre fuso horário).

O tempo de download no CDS não foi medido. Pela documentação:

- O dataset em grade `reanalysis-era5-single-levels` passa por fila, tem limite de tamanho por pedido e devolve a grade. Para 20 anos horários é preciso dividir o pedido e recortar o ponto depois. A espera varia de minutos a horas, conforme a carga do servidor.
- O dataset [ERA5 hourly time-series data on single levels](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries), publicado em 2025, guarda séries longas de um ponto e entrega CSV ou NetCDF. É o que alimenta o ERA Explorer. Deve ser bem mais rápido que a grade, mas ainda passa pela fila do CDS.

O Open-Meteo também entrega as variáveis já convertidas (°C, km/h, umidade relativa, precipitação desacumulada). No CDS vêm temperatura em K, vento em componentes u e v, ponto de orvalho no lugar de umidade relativa, precipitação em metros e radiação em J/m² acumulados.

## Download em Python

O código abaixo baixa 20 anos de temperatura, umidade relativa e precipitação de Cuiabá num `DataFrame` do pandas. Precisa de `pip install pandas requests` e foi testado em 19/12/2026 (175.320 linhas).

```python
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
```

O CSV começa com três linhas de metadados antes da tabela: o cabeçalho, uma linha de valores e uma linha vazia. Por isso o código pula essas linhas com `skiprows=3`.

No CSV, o nome de cada coluna traz a unidade, como `temperature_2m (°C)`; confira `dados.columns` antes de indexar. O `skiprows=3` foi testado só em consultas de um ponto.

### Ponto de grade

A API não interpola: ela devolve os valores de uma única célula da grade, em geral a mais próxima da coordenada pedida. Por padrão (`cell_selection=land`), a API prefere uma célula em terra com altitude parecida com a do ponto; `cell_selection=nearest` força a célula mais próxima. A célula usada vem em `latitude` e `longitude` nos metadados do CSV ou na raiz do JSON. Para Cuiabá, o pedido em -15,6; -56,1 devolve a célula ERA5 em -15,5; -56,0. Use essa mesma célula ao comparar com o Earth Engine ou o CDS e informe as coordenadas dela na metodologia.

### Fuso horário

O ERA5 é distribuído em UTC no CDS e no Earth Engine. Com `timezone=America/Cuiaba`, o Open-Meteo desloca os horários em 4 horas. Isso é útil para totais e médias diárias no horário local, mas atrapalha qualquer comparação hora a hora. Para validar, baixe com `timezone=GMT`. No teste de validação descrito adiante, o erro máximo da temperatura foi de 0,076 °C com os horários em UTC e de 15,4 °C com o fuso de Cuiabá.

## Uso em artigo

O Open-Meteo pode ser fonte de dados de artigo. Ele tem DOI próprio no Zenodo ([10.5281/zenodo.7970649](https://doi.org/10.5281/zenodo.7970649)). O cuidado está em outro ponto: por padrão, a API não entrega o ERA5 bruto. Sem `models`, ela escolhe o modelo sozinha (ver a seção sobre dados históricos), e sem `elevation=nan` ajusta a temperatura à altitude.

Normalmente se citam três itens:

1. O dado: ERA5 (Hersbach et al., 2020, *Quarterly Journal of the Royal Meteorological Society*) ou ERA5-Land (Muñoz-Sabater et al., 2021, *Earth System Science Data*), mais o DOI do dataset no CDS. As referências completas, com DOI, estão no fim do documento.
2. A ferramenta de acesso: Open-Meteo (Zippenfenig, 2024, Zenodo). O DOI 10.5281/zenodo.7970649 resolve hoje para a versão 1.4.0, de 31/12/2024; vale registrar a versão vigente na data do download.
3. O processamento: ponto de grade usado, conversões de unidade e correções aplicadas.

A citação do Open-Meteo também é uma exigência da licença: os dados saem sob CC BY 4.0, que obriga a atribuição. O ERA5 segue a licença do Copernicus, que também pede que a fonte seja citada.

### Correção de altitude

A API ajusta a temperatura do ERA5 à altitude do ponto, usando o DEM de 90 m. O parâmetro `elevation` controla esse ajuste. Teste para 01/01/2010, 00h UTC, ponto de grade -15,5; -56,0:

| Parâmetro | Elevação usada | Temperatura |
| --- | --- | --- |
| padrão | 182 m (DEM de 90 m) | 25,9 °C |
| `&elevation=nan` | 246 m | 25,5 °C |
| `&elevation=600` | 600 m | 23,2 °C |

A diferença de 0,4 °C para 64 m é compatível com um gradiente de cerca de 0,65 °C a cada 100 m. Com `elevation=nan` a correção é desligada. Os 246 m devem corresponder à orografia da célula do ERA5, mas isso não foi confirmado no código.

Consequências práticas:

- Para usar o ERA5 propriamente dito, baixe com `&elevation=nan`.
- Se você usar a correção de propósito, para aproximar o valor do ponto real, descreva o dado na metodologia como ERA5 com ajuste de altitude do Open-Meteo.
- Mesmo com `elevation=nan`, os valores não batem 1:1 com o CDS. A API arredonda a temperatura para 0,1 °C, e o formato `.om` comprime os dados com perda de precisão. Comparações precisam de tolerância, por exemplo |diferença| ≤ 0,1 °C.

## ERA5 no Google Earth Engine

O Earth Engine tem cópias horárias do ERA5 e do ERA5-Land vindas do CDS. Por isso o DOI citado continua sendo o do ERA5 ou do ERA5-Land no CDS.

| Coleção | Período | Resolução |
| --- | --- | --- |
| [`ECMWF/ERA5/HOURLY`](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_HOURLY) | 1940 a 08/12/2026 | 0,25° (\~28 km) |
| [`ECMWF/ERA5_LAND/HOURLY`](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_HOURLY) | 1950 até cerca de 3 meses atrás | 0,1° (\~11 km) |

Cuidados no uso:

- Exige conta no Earth Engine ligada a um projeto do Google Cloud. O uso não comercial é gratuito. Os passos estão na seção sobre contas, mais adiante.
- Para extrair um ponto, use `getRegion` ou `reduceRegion` sobre a `ImageCollection`, passando a projeção nativa da coleção (`crs` e `crsTransform`) em vez de `scale` em metros. Com `scale`, o Earth Engine reamostra numa grade deslocada meia célula e pode pegar a célula vizinha sem avisar; no teste, isso aconteceu num ponto a 0,05° do centro da célula.
- Há limite de memória e de elementos por chamada: 20 anos × 8.760 h × 5 variáveis somam cerca de 876 mil valores. No teste, um ano inteiro de 5 variáveis já estourou a memória, e foi preciso pedir um mês por vez; o ano saiu em cerca de 20 segundos. Para séries longas, a alternativa é exportar para o Google Drive.
- As variáveis seguem o mesmo padrão ECMWF do CDS, descrito na seção sobre tempo de download, e precisam ser convertidas antes de comparar com o Open-Meteo. A radiação horária em J/m² vira W/m² dividida por 3.600.
- No ERA5-Land, `total_precipitation` e `surface_solar_radiation_downwards` vêm acumuladas desde 00 UTC: o valor das 01 UTC é a primeira hora (de 00 a 01 UTC), e o das 00 UTC é o total das 24 horas do dia anterior. Os valores horários estão nas bandas com sufixo `_hourly`. No ERA5 as mesmas bandas já são horárias.

## Contas no Earth Engine e no CDS

O Open-Meteo não pede cadastro, mas a validação pede conta em pelo menos um dos serviços abaixo. A primeira configuração é onde mais se perde tempo. O guia só traz script para o Earth Engine; a configuração do CDS fica para quem preferir validar ou baixar grades por lá.

Earth Engine:

1. Criar ou escolher um projeto no Google Cloud e registrá-lo para uso não comercial em [code.earthengine.google.com/register](https://code.earthengine.google.com/register). A [página de acesso](https://developers.google.com/earth-engine/guides/access) descreve as opções.
2. Instalar o cliente: `pip install earthengine-api`.
3. Autenticar uma vez: `earthengine authenticate`. O comando abre o navegador e grava a credencial no computador.
4. No código, iniciar com `ee.Initialize(project="id-do-projeto")`.

CDS:

1. Criar conta em [cds.climate.copernicus.eu](https://cds.climate.copernicus.eu).
2. Copiar o token pessoal mostrado na página [CDSAPI setup](https://cds.climate.copernicus.eu/how-to-api) para o arquivo `~/.cdsapirc`, com duas linhas: `url: https://cds.climate.copernicus.eu/api` e `key: <token>`.
3. Instalar o cliente: `pip install "cdsapi>=0.7.7"`.
4. Aceitar os termos de uso de cada dataset na própria página dele, no fim do formulário de download. Sem isso o pedido pela API é recusado.

## Fluxo sugerido para o grupo

Para um estudo com séries de poucos pontos, este fluxo junta a velocidade do Open-Meteo com a rastreabilidade do ERA5:

1. Baixar a série pelo Open-Meteo com `&models=era5` (ou, só para temperatura e umidade, `era5_land`) e `&elevation=nan`, e rodar as análises sobre ela. Anotar a célula da grade que vem nos metadados.
2. Validar uma amostra, não a série toda. Um ou dois anos do mesmo ponto de grade, extraídos do Earth Engine ou do CDS, bastam. Depois converter as unidades e calcular a diferença por variável, com os dois lados em UTC. O script da seção seguinte faz isso pelo Earth Engine.
3. Se as diferenças ficarem dentro do arredondamento, registrar na metodologia o erro máximo encontrado.
4. Citar o ERA5 ou ERA5-Land como fonte do dado e o Open-Meteo como meio de acesso.

Para grades espaciais inteiras ou centenas de pontos ou mais, a leitura direta do bucket `s3://openmeteo`, o Earth Engine ou o CDS tendem a ser mais adequados que a API.

## Script de validação no Earth Engine

O script compara um ano do ERA5 ou do ERA5-Land baixado pelo Open-Meteo com a coleção `ECMWF/ERA5/HOURLY` ou `ECMWF/ERA5_LAND/HOURLY` do Earth Engine, na mesma célula e em UTC. Escolha a reanálise na variável `REANALISE`. Ele pede o vento ao Open-Meteo em m/s (`wind_speed_unit=ms`), converte as unidades do ECMWF para a mesma base, confere se o pixel do Earth Engine é a célula usada pelo Open-Meteo e imprime, por variável, o viés, o erro absoluto máximo e a correlação. Foi executado em 19/12/2026 para Cuiabá, ano de 2010, com as duas reanálises; cada execução levou de 15 a 70 segundos.

Precisa de `pip install earthengine-api numpy pandas requests` e da conta configurada (seção sobre contas). Troque `PROJETO` pelo ID do seu projeto, ou defina a variável de ambiente `EE_PROJECT`.

```python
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
```

Resultado para Cuiabá, 8.760 horas de 2010. O ERA5 usou a célula -15,5; -56,0 e o ERA5-Land, a célula -15,6; -56,1, e o pixel do Earth Engine coincidiu com elas nas duas:

| Reanálise | Variável | Viés (Open-Meteo − Earth Engine) | Erro absoluto máximo | Correlação |
| --- | --- | --- | --- | --- |
| ERA5 | Temperatura a 2 m (°C) | 0,025 | 0,076 | 1,000 |
| ERA5 | Ponto de orvalho (°C) | 0,025 | 0,075 | 1,000 |
| ERA5 | Umidade relativa (%) | 0,002 | 0,756 | 1,000 |
| ERA5 | Precipitação (mm) | −0,006 | 0,099 | 0,999 |
| ERA5 | Vento a 10 m (m/s) | 0,000 | 0,073 | 1,000 |
| ERA5 | Radiação de onda curta (W/m²) | 0,000 | 0,505 | 1,000 |
| ERA5-Land | Temperatura a 2 m (°C) | 0,025 | 0,075 | 1,000 |
| ERA5-Land | Ponto de orvalho (°C) | 0,025 | 0,075 | 1,000 |
| ERA5-Land | Umidade relativa (%) | 0,003 | 0,742 | 1,000 |

Temperatura, ponto de orvalho, chuva e vento ficaram dentro de 0,1 da unidade, e a radiação dentro de 0,5 W/m², o que é compatível com o arredondamento e a compressão do Open-Meteo. A umidade relativa teve erro maior porque, no Earth Engine, ela foi calculada pela fórmula de Magnus, que deve diferir da usada pelo Open-Meteo. Os horários bateram sem deslocamento, inclusive na precipitação.

Repetindo o teste com `timezone=America/Cuiaba`, o erro absoluto máximo subiu para 15,4 °C na temperatura e 10,1 mm na precipitação. É o erro esperado de quem esquece de alinhar os fusos.

## Exemplo: NDVI e chuva no Parque Mãe Bonifácia

O exemplo junta a série de NDVI do Sentinel-2 em 2024, montada no [notebook 02\_series\_temporais\_e\_exportacao](https://github.com/ML-and-Enviromental-Physics-UFMT/sensoriamento-remoto/blob/main/conteudo/google-earth-engine/notebooks/02_series_temporais_e_exportacao.ipynb) do repositório [sensoriamento-remoto](https://github.com/ML-and-Enviromental-Physics-UFMT/sensoriamento-remoto) do grupo, com a chuva diária do ERA5 baixada pelo Open-Meteo. O ponto é o mesmo do notebook: um buffer de 100 m no interior do Parque Mãe Bonifácia, em Cuiabá (-15,57505; -56,11032). Para cada passagem do satélite, o script soma a chuva dos 30 dias anteriores, sem contar o dia da passagem.

O NDVI (índice de vegetação por diferença normalizada) segue a preparação do notebook. Ele usa o tile `21LWC`, que é a quadrícula de cerca de 110 km do Sentinel-2 que cobre Cuiabá, e a máscara da banda `SCL`, a classificação de cena do Sen2Cor. A média é tirada no buffer com `crs="EPSG:32721"` (UTM zona 21 Sul) e `scale=10`. O script reforça a máscara `SCL` com o s2cloudless. Ele liga cada cena à sua probabilidade de nuvem (`COPERNICUS/S2_CLOUD_PROBABILITY`) e descarta os pixels acima de 40%, como no [tutorial do s2cloudless do Google](https://developers.google.com/earth-engine/tutorials/community/sentinel-2-s2cloudless). O tutorial também projeta as sombras das nuvens. O script pula essa etapa e deixa as sombras com a classe 3 da `SCL`. Só entram as passagens com pelo menos 70% dos pixels do buffer válidos. A chuva vem de `daily=precipitation_sum` com `models=era5`. O script precisa dos mesmos pacotes e da mesma conta do script de validação e lê a variável `EE_PROJECT` do mesmo jeito.

```python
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
```

O script rodou em 20/12/2026 e levou cerca de 9 segundos. Ele achou 74 passagens no tile `21LWC` em 2024, das quais 33 com cobertura de pelo menos 70%. A chuva veio da célula do ERA5 em -15,5; -56,0. A série cobre um único ano.

| Período | NDVI médio no buffer | Chuva nos 30 dias anteriores (mm) |
| --- | --- | --- |
| 16/01 a 10/05 (13 passagens) | 0,83 a 0,89 | 92,2 a 272,2 |
| 30/05 a 29/07 (11 passagens) | 0,80 a 0,86 | 0,0 a 3,6 |
| 03/08 a 02/09 (4 passagens) | 0,56 a 0,70 | 0,0 a 0,4 |
| 02/10 e 22/10 (2 passagens) | 0,72 a 0,74 | 0,2 a 45,1 |
| 11/12 e 16/12 (2 passagens) | 0,81 a 0,83 | 110,4 a 128,9 |

A tabela deixa de fora a queda isolada de 24/06 (0,63), que continua na série e é discutida abaixo. A correlação de Spearman entre NDVI e chuva acumulada foi de 0,75 (n = 33). O Spearman compara os postos dos valores, então mede se as duas séries sobem e descem juntas sem exigir relação linear. O padrão é compatível com a resposta da vegetação à estação seca: o NDVI cai depois de dois meses praticamente sem chuva e começa a se recuperar entre setembro e o início de outubro, ainda sem chuva, e volta acima de 0,80 em dezembro, após a retomada das chuvas.

Ressalvas:

1. Escala. O NDVI cobre um buffer de 100 m, e a chuva vem de uma célula de cerca de 28 km. O exemplo mostra o ciclo sazonal da região, não a chuva que caiu no parque.
2. Fuso. Aqui `timezone=America/Cuiaba` está correto, ao contrário da validação hora a hora (seção Fuso horário). A soma diária precisa seguir o dia local; em GMT, cada soma diária iria das 20 h às 20 h no horário de Cuiabá.
3. Nuvens que a `SCL` não pega. Só com a máscara `SCL`, entram 41 passagens, e três têm NDVI bem abaixo das vizinhas. A conferência de 20/12/2026 usou o recorte RGB, a nebulosidade do ERA5 às 14 UTC, a banda `AOT` (espessura óptica de aerossol) do Sentinel-2 e os focos de calor do FIRMS (Fire Information for Resource Management System, da NASA).
   - 15/04 (NDVI 0,52). O recorte mostra nuvens sobre o parque. A `SCL` pôs 74% do buffer na classe 5, área não vegetada, em vez de nuvem. O s2cloudless deu 59% em média no buffer e remove a passagem.
   - 08/08 (NDVI 0,32). O recorte mostra um véu esbranquiçado sobre o parque e uma massa branca a leste, e o ERA5 marca 28% de nuvens médias. A `SCL` pôs 100% do buffer na classe 5. O s2cloudless deu 72% e remove a passagem. A causa mais provável é nuvem. O FIRMS somou 321 pixels-dia com foco num raio de 100 km entre 06/08 e 08/08, mas esse número não separa a data das vizinhas: 18/08, sem nuvem, teve 469. O CAMS também não mostra pico de aerossol em 08/08: 0,21, contra 0,22 em 18/08. A `AOT` ficou em 0,24, valor moderado.
   - 24/06 (NDVI 0,63). A `SCL` marcou tudo como vegetação e o s2cloudless deu 9,5%, então a passagem continua na série. O recorte mostra nuvens finas e fragmentadas, e o azul (B2) ficou 2 a 3 vezes acima das passagens vizinhas. A `AOT` foi baixa (0,09), o que torna fumaça pouco provável; a causa mais provável é nuvem fina.
   - Mascarar a classe 5 não resolve. Em cinco passagens sem nuvem visível entre 23/08 e 22/09, essa classe cobriu de 66% a 100% do buffer. Já 03/08 e 18/08, com NDVI de 0,70 e AOT de 0,10 a 0,14, ficaram quase inteiras na classe 4. Os dados não separam o efeito da vegetação mais seca do efeito do aerossol alto: nos dois casos, a `SCL` pode levar a passagem para área não vegetada.
4. Passagens sem nuvem visível removidas. O s2cloudless também tirou seis passagens da seca sem nuvem visível sobre o parque no recorte RGB: 23/08, 07/09, 12/09, 17/09, 22/09 e 07/10. O ERA5 dá 0% de nuvem em quatro delas, 59% em 07/09 e 19% em 07/10. Em 07/10, a `SCL` também marcou 6% do buffer como cirro (classe 10). A `AOT` do Sentinel-2 foi de 0,33 a 1,16 nessas datas, contra 0,06 a 0,15 em seis passagens limpas de abril a agosto. O CAMS (Copernicus Atmosphere Monitoring Service) dá 0,41 a 1,33 de espessura óptica a 550 nm nas mesmas datas, contra 0,14 a 0,22 em cinco datas de abril a meados de agosto. A `AOT` e a banda usada do CAMS medem o aerossol total e não identificam a composição. Os dois confirmam carga alta de aerossol, e o FIRMS somou de 204 a 3.434 pixels-dia com foco num raio de 100 km nessas datas. O quadro é compatível com fumaça das queimadas confundida com nuvem. Em 17/09, 22/09 e 07/10, o azul (B2) ficou perto de zero, o que pode indicar correção atmosférica exagerada do Sen2Cor; isso pode inflar o NDVI dessas passagens. Os limiares de 50% e 60% ainda removem 12/09, 17/09 e 22/09, e o de 70% devolve a nuvem de 15/04: nenhum limiar separa as duas situações nesta série.
5. Correlação. A maior parte da mudança vem da nuvem de 15/04. Só com a `SCL`, o Spearman é 0,63 (n = 41). Sem 15/04, sobe para cerca de 0,74 (n = 40); sem 15/04 e 08/08, fica em cerca de 0,73 (n = 39). Esses dois valores foram recalculados a partir da tabela impressa com duas casas decimais, e os empates criados pelo arredondamento podem deslocá-los em cerca de 0,01. Com o s2cloudless, que tira essas duas e as seis passagens do item 4, chega a 0,75 (n = 33). As seis passagens removidas têm NDVI de 0,66 a 0,80 com chuva quase nula, e removê-las em conjunto altera pouco o resultado. A janela de 30 dias foi uma escolha arbitrária, e outras janelas dão outros valores. Os valores são descritivos: não houve teste de significância nem tratamento da autocorrelação temporal, e um único ano não permite separar o padrão sazonal da variação entre anos. Numa análise real, registre a máscara usada e confira as cenas removidas, sobretudo na época de queimadas.

## Fontes

- [open-meteo/open-meteo: README e docs/getting-started.md](https://github.com/open-meteo/open-meteo)
- [ForecastapiController.swift](https://github.com/open-meteo/open-meteo/blob/main/Sources/App/Controllers/ForecastapiController.swift) e [DomainRegistry.swift](https://github.com/open-meteo/open-meteo/blob/main/Sources/App/Helper/DomainRegistry.swift)
- [open-meteo/open-data: README do bucket no AWS](https://github.com/open-meteo/open-data)
- [Documentação da API Open-Meteo](https://open-meteo.com/en/docs)
- [Open-Meteo no Zenodo (DOI 10.5281/zenodo.7970649)](https://doi.org/10.5281/zenodo.7970649)
- [ERA5 hourly time-series data on single levels (CDS)](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries)
- [ECMWF/ERA5/HOURLY no Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_HOURLY) e [ECMWF/ERA5\_LAND/HOURLY](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_LAND_HOURLY)
- [Acesso ao Earth Engine (Google)](https://developers.google.com/earth-engine/guides/access)
- [CDSAPI setup (Copernicus)](https://cds.climate.copernicus.eu/how-to-api)
- [Termos de uso do Open-Meteo](https://open-meteo.com/en/terms)
- [WRF do SMN no AWS Open Data](https://registry.opendata.aws/smn-ar-wrf-dataset/)
- [Notebook 02\_series\_temporais\_e\_exportacao (repositório sensoriamento-remoto)](https://github.com/ML-and-Enviromental-Physics-UFMT/sensoriamento-remoto/blob/main/conteudo/google-earth-engine/notebooks/02_series_temporais_e_exportacao.ipynb)
- [COPERNICUS/S2\_SR\_HARMONIZED no Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_SR_HARMONIZED). O exemplo do Parque Mãe Bonifácia contém dados modificados do Copernicus Sentinel de 2024.
- [COPERNICUS/S2\_CLOUD\_PROBABILITY (s2cloudless) no Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S2_CLOUD_PROBABILITY)
- [FIRMS (focos de calor da NASA) no Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/FIRMS)
- [ECMWF/CAMS/NRT no Earth Engine](https://developers.google.com/earth-engine/datasets/catalog/ECMWF_CAMS_NRT)

Os tempos de download e o teste de correção de altitude foram medidos com `curl` em 18/12/2026. O script de validação e o exemplo em Python foram executados em 19/12/2026. Os tempos de espera do CDS vêm só da documentação.

## Referências

COPERNICUS CLIMATE CHANGE SERVICE (C3S). **ERA5 hourly data on single levels from 1940 to present**. Copernicus Climate Change Service (C3S) Climate Data Store (CDS), 2018. DOI: [10.24381/cds.adbb2d47](https://doi.org/10.24381/cds.adbb2d47).

COPERNICUS CLIMATE CHANGE SERVICE (C3S). **ERA5-Land hourly data from 1950 to present**. Copernicus Climate Change Service (C3S) Climate Data Store (CDS), 2019. DOI: [10.24381/cds.e2161bac](https://doi.org/10.24381/cds.e2161bac).

COPERNICUS CLIMATE CHANGE SERVICE (C3S). **ERA5 hourly time-series data on single levels from 1940 to present**. Copernicus Climate Change Service (C3S) Climate Data Store (CDS), 2025. DOI: [10.24381/1cf1ad76](https://doi.org/10.24381/1cf1ad76).

HERSBACH, H. et al. The ERA5 global reanalysis. **Quarterly Journal of the Royal Meteorological Society**, v. 146, n. 730, p. 1999-2049, 2020. DOI: [10.1002/qj.3803](https://doi.org/10.1002/qj.3803).

MUÑOZ-SABATER, J. et al. ERA5-Land: a state-of-the-art global reanalysis dataset for land applications. **Earth System Science Data**, v. 13, n. 9, p. 4349-4383, 2021. DOI: [10.5194/essd-13-4349-2021](https://doi.org/10.5194/essd-13-4349-2021).

ZIPPENFENIG, P. **Open-Meteo.com Weather API**. Versão 1.4.0. Zenodo, 2024. DOI: [10.5281/zenodo.7970649](https://doi.org/10.5281/zenodo.7970649).

Os dados dos artigos foram conferidos no Crossref e os dos datasets nos metadados DataCite de cada DOI, em 18/12/2026. A página de cada dataset no CDS traz uma citação recomendada que pode listar autores ou ano diferentes dos metadados; se a revista exigir, use a forma do CDS.

## Licença

O texto do guia está sob a licença [Creative Commons Atribuição 4.0 Internacional (CC BY 4.0)](LICENSE-CC-BY-4.0). Os scripts e os trechos de código do guia estão sob a [licença MIT](LICENSE). Os scripts também estão na pasta [`scripts/`](scripts/) deste repositório. As licenças não cobrem os dados baixados pelos scripts: o Open-Meteo, o ERA5, o Sentinel-2, o FIRMS e o CAMS seguem os termos de cada provedor, listados nas Fontes.
