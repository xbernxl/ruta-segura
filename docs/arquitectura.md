# Arquitectura y Modelo de Riesgo

## 1. Separación de capas
- **Capa histórica (`historical_zones`)**: Agrega estadísticas oficiales por barrio/localidad, franja horaria (`madrugada`, `manana`, `tarde`, `noche`), modalidad y modo de transporte. Nunca almacena direcciones exactas de viviendas privadas.
- **Capa en vivo (`live_reports`)**: Reportes comunitarios efímeros (TTL por defecto: 90 minutos) que se publican en tiempo real por WebSocket.

## 2. Puntaje de confianza (`trust_score`)
Para evitar ruido o reportes falsos:
- **Proximidad GPS**: Se compara la ubicación real del usuario con el pin reportado. Reportes a > 300m arrancan con menor confianza o se rechazan.
- **Reputación del usuario**: Se pondera según su historial de reportes confirmados por otros usuarios.
- **Confirmación cruzada (Sí / No)**: Cada confirmación positiva refuerza `trust_score` y extiende levemente la vigencia; votos negativos la reducen hasta desactivar el pin.
- **Decaimiento temporal**: Con el paso de los minutos sin nuevas confirmaciones, el peso efectivo decrece hasta vencer.

## 3. Geofencing y alertas en segundo plano
- En el cliente (`frontend/src/services/geofence.js`), se monitorea la posición con `navigator.geolocation.watchPosition`.
- Al entrar en un radio de **150–200 metros** de un reporte activo con confianza suficiente o zona crítica según el modo de transporte elegido, se dispara:
  1. Banner de alerta en pantalla.
  2. Alerta de voz vía `window.speechSynthesis` (español).
  3. Vibración vía `navigator.vibrate`.

## 4. Privacidad y cumplimiento legal
- Las respuestas de la API **nunca** incluyen `reporter_id`, `device_hash` ni historial de usuarios.
- Las descripciones son cortas, opcionales y pensadas para contexto vial (ej. *"Semáforo sin luz, raponazo reportado"*), nunca acusaciones personales ni datos de terceros.
