import requests
import pandas as pd
import matplotlib.pyplot as plt
from getpass import getpass

# APARTADO 3. DISTRIBUCIÓN DE NACIMIENTOS
# Uso la API porque permite obtener datos estructurados sin descargar archivos.
# Introduzco el token sin escribirlo en el código para no publicarlo en GitHub.
token = getpass('Introduce tu API Token: ')
headers = {'X-Auth-Token': token}
base = 'https://api.football-data.org/v4/competitions/'

# Pido los equipos del Mundial 2026 y sus plantillas.
r = requests.get(base + 'WC/teams', headers=headers, params={'season': 2026}, timeout=30)
print('Código HTTP:', r.status_code)
r.raise_for_status()
datos = r.json()
print(datos.keys())
print('Equipos recibidos:', len(datos['teams']))

# Recorro las selecciones y sus jugadores. Cada fila representa un jugador.
# Guardo el ID porque es más fiable que el nombre para identificarlo.
jugadores = []
for equipo in datos['teams']:
    if not equipo.get('squad'):
        print('Selección sin plantilla:', equipo['name'])
    for jugador in equipo.get('squad') or []:
        jugadores.append({'id': jugador.get('id'),
                          'nombre': jugador.get('name'),
                          'seleccion': equipo['name'],
                          'fecha_nacimiento': jugador.get('dateOfBirth')})

df = pd.DataFrame(jugadores, columns=['id', 'nombre', 'seleccion', 'fecha_nacimiento'])
if df.empty:
    raise ValueError('No se han recibido jugadores. Revisar la respuesta de la API.')