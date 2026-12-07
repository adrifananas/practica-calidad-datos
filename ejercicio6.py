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
