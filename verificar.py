#!/usr/bin/env python3
"""Comprueba que los secretos de YouTube funcionan. Solo lee datos; no publica nada.
Si algo falla en el canal, corre «Verificar conexión con YouTube» en la pestaña Actions (Run workflow)."""
import sys

import youtube

try:
    c = youtube.canal()
    print(f"✅ Conexión OK con el canal «{c['nombre']}»: {c['suscriptores']} suscriptores, {c['videos']} videos.")
except Exception as e:
    print(f"❌ No se pudo leer el canal: {type(e).__name__}: {str(e)[:300]}")
    sys.exit(1)

try:
    r = youtube.cliente().playlists().list(part="snippet", mine=True, maxResults=50).execute()
    print(f"✅ Permiso para listas y comentarios OK ({len(r.get('items', []))} listas en el canal).")
except Exception as e:
    print(f"❌ Falta el permiso youtube.force-ssl: {type(e).__name__}: {str(e)[:300]}")
    sys.exit(1)
