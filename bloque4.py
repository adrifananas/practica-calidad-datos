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

