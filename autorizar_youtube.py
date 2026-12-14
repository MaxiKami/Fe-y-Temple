#!/usr/bin/env python3
"""Ejecuta esto UNA sola vez en tu computadora para conectar el canal.

1. Descarga el archivo de credenciales OAuth (tipo "App de escritorio") de Google Cloud
   y guárdalo junto a este script con el nombre client_secret.json
2. pip install google-auth-oauthlib
3. python autorizar_youtube.py
4. Se abre el navegador: entra con la cuenta de Google del canal Fe y Temple y acepta.
5. Copia los 3 valores que aparecen y pégalos como secretos en GitHub.
"""
import json

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
info = json.load(open("client_secret.json"))
datos = info.get("installed") or info.get("web")

print("\n=== Copia estos 3 valores en GitHub → Settings → Secrets and variables → Actions ===\n")
print("YT_CLIENT_ID     =", datos["client_id"])
print("YT_CLIENT_SECRET =", datos["client_secret"])
print("YT_REFRESH_TOKEN =", creds.refresh_token)
print("\nNo compartas estos valores con nadie.")
