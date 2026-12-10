import json
import time
from pathlib import Path
import pandas as pd
import requests

BASE = Path(__file__).resolve().parent
URL = 'https://nominatim.openstreetmap.org/search'
URL_OSM = 'https://api.openstreetmap.org/api/0.6'
HEADERS = {'User-Agent': 'Practica-IMAT-Mundial2026/1.0 (proyecto academico ICAI)'}


def coordenadas_osm(sesion, tipo, osm_id):
    # Consultamos la API v0.6 que viene en el enunciado
    if tipo == 'node':
        url = f'{URL_OSM}/node/{osm_id}.json'
    else:
        url = f'{URL_OSM}/{tipo}/{osm_id}/full.json'

    r = sesion.get(url, timeout=30)
    time.sleep(1.2)
    r.raise_for_status()
    datos = r.json()

    # Si el estadio es un nodo ya tenemos sus coordenadas.
    # Si es un way o relation, sacamos un centro aproximado de sus nodos.
    nodos = pd.DataFrame([e for e in datos['elements'] if e['type'] == 'node'])
    if nodos.empty:
        raise ValueError('No se encontraron nodos para este estadio')
    latitud = (nodos['lat'].min() + nodos['lat'].max()) / 2
    longitud = (nodos['lon'].min() + nodos['lon'].max()) / 2
    return latitud, longitud, url


def extraer_coordenadas():
    # Primero leemos el Excel y creamos una sesión como en clase
    estadios = pd.read_excel(BASE / 'estadios.xlsx')
    sesion = requests.Session()
    sesion.headers.update(HEADERS)
    archivo_cache = BASE / 'cache_osm.json'
    cache = json.loads(archivo_cache.read_text(encoding='utf-8')) if archivo_cache.exists() else {}
    filas = []

    # Recorremos los estadios uno por uno para sacar sus coordenadas
    for _, estadio in estadios.iterrows():
        consulta = f"{estadio['estadio']}, {estadio['ciudad']}"
        clave = consulta + ', ' + estadio['codigo_pais']
        params = {'q': consulta, 'format': 'jsonv2', 'limit': 5,
                  'countrycodes': estadio['codigo_pais'], 'addressdetails': 1}
        try:
            if clave not in cache:
                r = sesion.get(URL, params=params, timeout=20)
                time.sleep(1.2)  # Dejamos pasar un segundo para no saturar la API
                r.raise_for_status()
                cache[clave] = r.json()
                archivo_cache.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding='utf-8')
            datos = cache[clave]
            # Nos quedamos con los resultados que realmente son estadios
            candidatos = [d for d in datos if d.get('type') == 'stadium' or d.get('addresstype') == 'stadium']
            if not candidatos:
                print(f'Revisar manualmente: {consulta}')
                continue
            dato = candidatos[0]
            # Nominatim solo nos sirve para encontrar el ID, no para sacar las coordenadas
            clave_osm = f"v0.6/{dato['osm_type']}/{dato['osm_id']}"
            if clave_osm not in cache:
                cache[clave_osm] = coordenadas_osm(sesion, dato['osm_type'], dato['osm_id'])
                archivo_cache.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding='utf-8')
            latitud, longitud, url_osm = cache[clave_osm]
            filas.append({**estadio.to_dict(), 'latitud': latitud,
                          'longitud': longitud, 'resultado_osm': dato['display_name'], 'url_api': url_osm,
                          'osm_id': dato['osm_id'], 'osm_type': dato['osm_type']})
            print(consulta, latitud, longitud)
        except requests.RequestException as e:
            print(f'Error en {consulta}: {e}')
            if e.response is None or e.response.status_code in (403, 429, 503):
                break  # Si nos bloquean o falla la conexión no seguimos haciendo peticiones

    # Pasamos la lista de diccionarios a un DataFrame y checamos los datos
    if not filas:
        print('No se pudieron obtener coordenadas.')
        return
    resultado = pd.DataFrame(filas)
    assert resultado['latitud'].between(18, 55).all()
    assert resultado['longitud'].between(-130, -65).all()
    assert not resultado['estadio'].duplicated().any()
    resultado.to_excel(BASE / 'estadios_coordenadas.xlsx', index=False)
    print(f'Estadios encontrados: {len(resultado)} de {len(estadios)}. Revisar resultado_osm antes de usar.')


if __name__ == '__main__':
    extraer_coordenadas()

#Ejercicio 7
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

BASE = Path(__file__).resolve().parent
URL_PARTIDOS = 'https://raw.githubusercontent.com/AbhishekAnalysis/FIFA-World-Cup-2026-PowerBI-Analytics/main/matches.csv'
st.set_page_config(page_title='Mundial 2026', layout='wide')
st.title('Estadios del Mundial 2026')

# Cargamos los datos una sola vez para no descargarlos cada que cambiamos de ronda
@st.cache_data
def cargar_partidos():
    archivo = BASE / 'partidos.csv'
    df = pd.read_csv(archivo if archivo.exists() else URL_PARTIDOS,encoding="latin-1")
    df.to_csv(archivo, index=False)
    return df

archivo = BASE / 'estadios_coordenadas.xlsx'
if not archivo.exists():
    st.error('Primero ejecuta ejercicio6.py para obtener las coordenadas.')
    st.stop()
estadios = pd.read_excel(archivo)
try:
    partidos = cargar_partidos()
except Exception as e:
    st.error(f'No se pudieron cargar los partidos: {e}')
    st.stop()

# Limpiamos los nombres para poder juntar las dos tablas
def limpiar(texto):
    import unicodedata
    texto = unicodedata.normalize('NFKD', str(texto)).encode('ascii', 'ignore').decode()
    return ''.join(c for c in texto.lower() if c.isalnum())

catalogo = pd.read_excel(BASE / 'estadios.xlsx')
alias = {}
for _, fila in catalogo.iterrows():
    for nombre in [fila['estadio'], fila['nombre_fifa'], *str(fila['alias']).split('|')]:
        alias[limpiar(nombre)] = fila['estadio']
partidos['estadio'] = partidos['venue'].map(lambda x: alias.get(limpiar(x)))
if partidos['estadio'].isna().any():
    st.error('Hay nombres de estadios que no coinciden. Agrégalos a la columna alias del Excel.')
    st.write(partidos.loc[partidos['estadio'].isna(), 'venue'].unique())
    st.stop()

# Sumamos los goles de ambos equipos y quitamos partidos sin marcador
for col in ['home_goal', 'away_goal']:
    partidos[col] = pd.to_numeric(partidos[col], errors='coerce')
partidos = partidos.dropna(subset=['home_goal', 'away_goal']).copy()
partidos['goles'] = partidos['home_goal'] + partidos['away_goal']
traduccion = {'groupstage':'Fase de Grupos', 'group':'Fase de Grupos', 'roundof32':'16avos',
              'roundof16':'Octavos', 'quarterfinals':'Cuartos', 'quarterfinal':'Cuartos',
              'semifinals':'Semifinales', 'semifinal':'Semifinales', 'thirdplace':'Tercer puesto',
              'thirdplaceplayoff':'Tercer puesto', 'final':'Final'}
partidos['ronda'] = partidos['round'].map(lambda x: traduccion.get(limpiar(x), str(x)))
orden = ['Fase de Grupos','16avos','Octavos','Cuartos','Semifinales','Tercer puesto','Final']
rondas = list(partidos['ronda'].unique())
rondas = [x for x in orden if x in rondas] + [x for x in rondas if x not in orden]
ronda = st.selectbox('Selecciona la ronda', ['Todas'] + rondas)
if ronda != 'Todas':
    partidos = partidos[partidos['ronda'] == ronda]

# Agrupamos por estadio para tener una fila por cada burbuja
resumen = partidos.groupby('estadio').agg(partidos=('goles', 'size'), goles=('goles', 'sum')).reset_index()
mapa = estadios.merge(resumen, on='estadio', how='left')
mapa[['partidos','goles']] = mapa[['partidos','goles']].fillna(0).astype(int)
# Nos quedamos solo con los estadios que tuvieron partidos en esta ronda
mapa = mapa[mapa['partidos'] > 0]
mapa['tamano'] = mapa['partidos']
if len(estadios) != 16:
    st.warning(f'Solo hay coordenadas de {len(estadios)} de los 16 estadios.')
a,b,c = st.columns(3)
a.metric('Partidos jugados', len(partidos))
b.metric('Goles marcados', int(partidos['goles'].sum()))
c.metric('Estadios activos', partidos['estadio'].nunique())
# Creamos el mapa, el tamaño depende de los partidos
# y el color depende de los goles marcados
fig = px.scatter_geo(
    mapa,
    lat='latitud',
    lon='longitud',
    size='tamano',
    color='goles',
    hover_name='estadio',
    hover_data={
        'ciudad': True,
        'partidos': True,
        'goles': True,
        'tamano': False,
        'latitud': False,
        'longitud': False
    },
    scope='north america',
    size_max=24,
    color_continuous_scale='YlOrRd',
    labels={
        'goles': 'Goles marcados',
        'partidos': 'Partidos jugados',
        'ciudad': 'Ciudad'
    }
)

# Le damos formato al mapa para distinguir mejor los países
fig.update_geos(
    projection_type='mercator',
    lataxis_range=[17, 53],
    lonaxis_range=[-130, -65],
    showcountries=True,
    countrycolor='gray',
    showland=True,
    landcolor='#F0F0F0',
    showocean=True,
    oceancolor='#DCEAF7',
    showlakes=True,
    lakecolor='#DCEAF7',
    showsubunits=True,
    subunitcolor='#CCCCCC'
)

# Agregamos un borde a las burbujas para que se distingan mejor
fig.update_traces(
    marker=dict(
        opacity=0.9,
        line=dict(width=1, color='white')
    )
)

# Ajustamos el tamaño del mapa
fig.update_layout(
    height=650,
    margin=dict(l=0, r=0, t=0, b=0)
)

# Mostramos el mapa
st.plotly_chart(fig, use_container_width=True)
st.caption('Tamaño de la burbuja: partidos jugados | Color: goles marcados')

# Ordenamos los estadios de mayor a menor cantidad de goles
tabla = mapa[['estadio', 'partidos', 'goles']]
tabla = tabla.sort_values('goles', ascending=False)

st.dataframe(tabla, hide_index=True)

# Indicamos de dónde sacamos los datos
st.caption('Coordenadas: © OpenStreetMap contributors — https://www.openstreetmap.org/copyright. Resultados: FIFA-World-Cup-2026-PowerBI-Analytics (GitHub, fuente secundaria).')