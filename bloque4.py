import requests
import pandas as pd
import matplotlib.pyplot as plt
from getpass import getpass

token = getpass("Introduce tu API Token: ") #nosotros escrbimos aquí nuestra token que nos ha proporcionado la platafomra

url = "https://api.football-data.org/v4/competitions/WC/teams"

headers = {"X-Auth-Token": token}
params = {"season": 2026}

r = requests.get(url, headers=headers, params=params)

print(r.status_code)

r.raise_for_status()

datos = r.json()


#3. Explorar la estructura de los datos
'''
Antes de empezar a extraer información, tenemos que ver qué nos ha devuelto la API.
'''

# Consultar las claves principales
print(datos.keys())

# Comprobar el número de selecciones
print("Número de selecciones:", len(datos["teams"]))

# Examinar las claves del primer equipo
print(datos["teams"][0].keys())

# Examinar los jugadores del primer equipo
datos["teams"][0]["squad"]

'''
Antes de transformar los datos, se realiza una exploración de la estructura del JSON para identificar dónde se almacena la información necesaria y comprobar que la respuesta contiene los campos esperados.
'''

#4. Extracción de los jugadores y creación del DataFrame

jugadores = []
equipos_sin_plantilla = []

# Recorrer todas las selecciones
for equipo in datos["teams"]:

    plantilla = equipo.get("squad") or []

    if not plantilla:
        equipos_sin_plantilla.append(equipo["name"])

    # Recorrer todos los jugadores de cada selección
    for jugador in plantilla:

        jugadores.append({
            "id": jugador.get("id"),
            "nombre": jugador.get("name"),
            "seleccion": equipo["name"],
            "fecha_nacimiento": jugador.get("dateOfBirth"),
            "posicion": jugador.get("position")
        })

# Crear el DataFrame
df = pd.DataFrame(jugadores)

print("Equipos sin plantilla:", equipos_sin_plantilla)

if df.empty:
    raise ValueError("La API no ha devuelto jugadores.")

df.head()

'''
Trnasofmramos json en una estructura tabular para que cada fila represente un jugador y cada columna una variable.
Usamos .get() para acceder a los atributos del jugador, ya que permite obtener None cuando una clave no existe, 
en vez de interrumpir el programa.
También, se registran también los equipos que no tienen plantilla para no perder información

'''

