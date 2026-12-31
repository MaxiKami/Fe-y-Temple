# Fe y Temple: canal automático

Este repositorio publica solo en el canal **Fe y Temple** de YouTube. Todo es gratis y corre en GitHub Actions.

| Qué | Cuándo (hora Colombia/Perú) | Archivo |
|---|---|---|
| 2 Shorts diarios (versículo NVI y reflexión) | 7:07 am y 6:07 pm | `.github/workflows/publicar.yml` → `generar.py` |
| 1 oración larga semanal («Oración para…», de 5 a 7 min, con miniatura y capítulos) | domingos 5:37 pm | `.github/workflows/oracion-semanal.yml` → `largo.py` |
| 1 oración para dormir semanal (unos 30 min: oración, versículos con calma y música) | miércoles 8:37 pm | `.github/workflows/dormir.yml` → `dormir.py` |
| Reporte de estadísticas (llega por correo como *issue*) | lunes 8:23 am | `.github/workflows/reporte.yml` → `reporte.py` |

Cada video se sube con su título, descripción, hashtags y aviso NVI. Además se agrega a su lista de reproducción y lleva un comentario del canal que invita a participar.

## Contenido
- `versiculos.json`: banco de reflexiones para los Shorts. Se usan en orden.
- `oraciones.json`: banco de oraciones largas. Se usan en orden.
- `dormir.json`: banco de oraciones para dormir. Se usan en orden.
- `validar.py`: revisa que el contenido nuevo tenga buen formato y que nada se repita.
- `historial.json` y `historial_largos.json`: lo que ya se publicó, para no repetir.
- `config.json`: voz (Marcelo), velocidad, hashtags, listas de reproducción, comentarios y cierres.

## Probar sin publicar
Ve a **Actions**, elige el flujo y pulsa **Run workflow** con `subir = false`. El video queda descargable en la ejecución, en *Artifacts*.

## Secretos (Settings → Secrets → Actions)
`YT_CLIENT_ID`, `YT_CLIENT_SECRET` y `YT_REFRESH_TOKEN`. Para listas, comentarios, miniaturas y reporte, el token debe tener los permisos
`https://www.googleapis.com/auth/youtube.upload` y `https://www.googleapis.com/auth/youtube.force-ssl`.
Si solo tiene el primero, los videos se publican igual y lo demás se omite con un aviso.

Texto bíblico: Santa Biblia, Nueva Versión Internacional® NVI® © 1999, 2015, 2022 por Biblica, Inc.® Usado con permiso.

## Respuestas automáticas a comentarios
`responder.py` (2 veces al día) responde solo los comentarios simples: «amén», «gracias», «hermoso» y nombres para orar (en las oraciones largas), con frases variadas y un máximo de 15 por vez.
Las preguntas, los textos largos y los temas delicados (enfermedad, duelo, crisis) **no** se responden con plantilla: quedan para responderlos en persona.
Para ver qué respondería sin publicar nada: **Actions → Responder comentarios → Run workflow** con `prueba = true`.
