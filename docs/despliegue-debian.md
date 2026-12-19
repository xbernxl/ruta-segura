# Despliegue en tu servidor Debian (`xbernxxl` + Tailscale HTTPS)

Configurado a la medida de tu servidor Debian (puerto `8084`, 3 contenedores ligeros sin tocar tus apps en `8080`–`8083` ni lo que tengas en el puerto `443` de Tailscale).

## 1. Subir el proyecto desde tu PC al servidor Debian
*(Excluyendo `node_modules` y `dist` para que la copia tarde solo segundos)*:
```bash
rsync -avz --exclude node_modules --exclude dist --exclude .venv --exclude __pycache__ \
  /home/lino/Proyectos/ruta-segura/ xbernxxl@192.168.80.44:~/ruta-segura/
```

## 2. Entrar al servidor y levantar los contenedores
```bash
ssh xbernxxl@192.168.80.44
cd ~/ruta-segura
docker compose -f docker-compose.prod.yml up -d --build
```

## 3. Cargar las 26 zonas críticas de Bogotá en PostGIS
```bash
docker compose -f docker-compose.prod.yml exec backend python -m app.scripts.seed_historical
```

## 4. Publicar con HTTPS oficial en Tailscale (puerto 8443)
Para no pisar lo que ya sirves en el puerto `443` de Tailscale:
```bash
sudo tailscale serve --bg --https=8443 http://127.0.0.1:8084
```
Verifica la URL generada con:
```bash
tailscale serve status
```

## 5. Probar en tu teléfono con GPS real
1. Abre la app de **Tailscale** en tu teléfono y conéctate a tu tailnet.
2. Abre en Chrome/Safari la URL que mostró `tailscale serve status` (ejemplo: `https://xbernxxl.<tu-tailnet>.ts.net:8443`).
3. Acepta el permiso de ubicación GPS y, si quieres, toca el menú → **Agregar a pantalla de inicio** para tenerla como app instalada.
