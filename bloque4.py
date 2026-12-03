import requests
import pandas as pd
import matplotlib.pyplot as plt
from getpass import getpass

# APARTADO 3. DISTRIBUCIÓN DE NACIMIENTOS

# Introduzco el token sin escribirlo por seuridad 
token = getpass('Introduce tu API Token: ')
headers = {'X-Auth-Token': token}
base = 'https://api.football-data.org/v4/competitions/'


#---------------------------------------------------------------
#1. Obtención de selecciones y jugadores del Mundial 2026
#---------------------------------------------------------------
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


#---------------------------------------------------------------
#2. Exploración inicial y validación de la calidad de los datos
#---------------------------------------------------------------

# Antes de analizar, compruebo la calidad y cobertura de los datos.
print(df.head())
df.info()
print('Valores ausentes:\n', df.isna().sum())
print('Duplicados exactos:', df.duplicated().sum())
df = df.drop_duplicates().copy()
print('Jugadores por selección:\n', df['seleccion'].value_counts().to_string())
if df['seleccion'].nunique() != 48:
    print('AVISO: No están representadas las 48 selecciones.')
# Aunque haya 48 selecciones, debo comprobar que squad coincide con las
# convocatorias oficiales. La API puede incluir otras convocatorias de la temporada.
print('AVISO: Resultados provisionales hasta contrastar las convocatorias oficiales.')

# No borro IDs repetidos con información diferente sin revisarlos antes.
if df['id'].duplicated().any() or df['id'].isna().any():
    print(df[df['id'].duplicated(keep=False) | df['id'].isna()])
    raise ValueError('Revisar identificadores repetidos o ausentes antes de continuar.')


#---------------------------------------------------------------
#3.Tratamiento de las fechas de nacimiento
#---------------------------------------------------------------

# Convierto las fechas para poder extraer el mes. No invento fechas ausentes,
# porque imputarlas alteraría justo la distribución que quiero estudiar.
df['fecha_nacimiento'] = pd.to_datetime(df['fecha_nacimiento'], errors='coerce')
print('Fechas ausentes o inválidas:', df['fecha_nacimiento'].isna().sum())
print('Ausentes por selección:\n', df['fecha_nacimiento'].isna().groupby(df['seleccion']).sum())
# Reviso fechas extremas antes de aceptar los resultados; no elimino por edad sin comprobar.
print('Fecha mínima:', df['fecha_nacimiento'].min())
print('Fecha máxima:', df['fecha_nacimiento'].max())
df_nac = df.dropna(subset=['fecha_nacimiento']).copy()
if df_nac.empty:
    raise ValueError('No hay fechas válidas para analizar.')
df_nac['mes'] = df_nac['fecha_nacimiento'].dt.month



#---------------------------------------------------------------
#4. Cálculo y representación de la distribución mensual de nacimientos
#---------------------------------------------------------------

# Convierto las fechas para poder extraer el mes. No invento fechas ausentes,
# porque imputarlas alteraría precisamente la distribución que quiero estudiar.
df['fecha_nacimiento'] = pd.to_datetime(df['fecha_nacimiento'], errors='coerce')
print('Fechas ausentes o inválidas:', df['fecha_nacimiento'].isna().sum())
print('Ausentes por selección:\n', df['fecha_nacimiento'].isna().groupby(df['seleccion']).sum())
# Reviso fechas extremas antes de aceptar los resultados; no elimino por edad sin comprobar.
print('Fecha mínima:', df['fecha_nacimiento'].min())
print('Fecha máxima:', df['fecha_nacimiento'].max())
df_nac = df.dropna(subset=['fecha_nacimiento']).copy()
if df_nac.empty:
    raise ValueError('No hay fechas válidas para analizar.')
df_nac['mes'] = df_nac['fecha_nacimiento'].dt.month