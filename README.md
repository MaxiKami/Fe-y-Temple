# Fe & Temple — Shorts automáticos (100 % gratis)

Cada día, GitHub genera y publica solo tus Shorts de 35–58 segundos:

1. Toma el siguiente versículo NVI del banco (`data/versiculos.json`) con su gancho y su reflexión.
2. Lo narra con voz neural colombiana (Microsoft Edge TTS, gratis): **Gonzalo** (hombre) o **Salomé** (mujer).
3. Pone un fondo de naturaleza vertical de Pexels (gratis), tu logo, subtítulos animados y música suave.
4. Lo sube a YouTube con título, descripción, hashtags y el aviso de derechos de la NVI.
5. Lo anota en `data/historial.json` para no repetir.

No pagas nada: GitHub Actions, Pexels, Edge TTS y la API de YouTube son gratuitos.

---

## Configuración (una sola vez, unos 30–40 minutos)

### 1. Sube el proyecto a GitHub
1. Crea una cuenta en https://github.com (gratis).
2. Crea un repositorio nuevo. Puede ser **público**: así los minutos de Actions son ilimitados. Las claves van en "Secrets" y nunca se ven.
3. Sube todos los archivos de esta carpeta (botón "Add file → Upload files").

### 2. Clave gratis de Pexels (fondos de video)
1. Regístrate en https://www.pexels.com/api/ y copia tu API key.
2. En GitHub, ve a tu repositorio → **Settings → Secrets and variables → Actions → New repository secret**:
   - Nombre: `PEXELS_API_KEY`
   - Valor: tu clave

### 3. Conectar tu canal de YouTube
1. Entra a https://console.cloud.google.com con la cuenta de Google del canal y crea un proyecto (por ejemplo "Fe y Temple").
2. En **APIs y servicios → Biblioteca**, busca **YouTube Data API v3** y pulsa **Habilitar**.
3. En **Pantalla de consentimiento OAuth** elige "Externo", completa el nombre y tu correo, y en "Usuarios de prueba" agrega el correo del canal. Luego pulsa **Publicar aplicación** para pasarla a producción; si queda en "prueba", el permiso vence cada 7 días.
4. En **Credenciales → Crear credenciales → ID de cliente de OAuth**, tipo **App de escritorio**. Descarga el JSON y renómbralo `client_secret.json`.
5. En tu computadora, con Python instalado, en esta carpeta:
   ```
   pip install google-auth-oauthlib
   python autorizar_youtube.py
   ```
   Se abre el navegador. Entra con la cuenta del canal y acepta (si Google avisa "app no verificada", pulsa *Configuración avanzada → Ir a…*).
6. Copia los 3 valores que imprime como secretos en GitHub: `YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN`.

> ⚠️ **Importante:** YouTube deja en **privado** los videos subidos por API desde proyectos nuevos hasta que se aprueba una auditoría gratuita.
> Pídela en https://support.google.com/youtube/contact/yt_api_form ("YouTube API Services – Audit and Quota Extension"); suele tardar de unos días a unas semanas.
> Mientras tanto los videos se suben como privados: puedes hacerlos públicos con un clic en YouTube Studio.

### 4. Primera prueba
En GitHub: pestaña **Actions → Publicar Shorts → Run workflow**.
- Con `subir = false` solo genera el video. Lo descargas en la sección "Artifacts" de esa ejecución para revisarlo.
- Con `subir = true` lo publica.

A partir de ahí se publica solo, según los horarios de `.github/workflows/publicar.yml`.

---

## Personalizar

| Qué | Dónde |
|---|---|
| Voz (`es-CO-GonzaloNeural` o `es-CO-SalomeNeural`), velocidad y tono | `config.json` |
| Horarios y cantidad de Shorts al día | `.github/workflows/publicar.yml` (líneas `cron`) |
| Versículos, ganchos, reflexiones y títulos | `data/versiculos.json` (se publican en ese orden) |
| Frases de cierre, hashtags y temas de fondo | `config.json` |
| Música propia | `assets/musica/` (ver LEEME.txt) |
| Logo | `assets/logo.png` (blanco con fondo transparente) |

Probar en tu computadora (necesitas ffmpeg): `pip install -r requirements.txt` y luego `python generar.py`.

## Sobre la NVI
Biblica permite citar hasta 500 versículos de la NVI sin permiso escrito, con el aviso de derechos incluido.
El sistema lo pone automáticamente en cada descripción. Para un uso mayor, o si el canal crece mucho,
conviene escribir a Biblica (https://www.biblica.com/permissions/).
**Revisa los textos del banco contra tu Biblia NVI** (o bible.com, versión NVI) antes de publicarlos.
