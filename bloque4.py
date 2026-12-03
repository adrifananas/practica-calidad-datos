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

