# Matcell - Sistema de Facturacion para Servicio Tecnico

Aplicacion web MVC profesional para locales de servicio tecnico, con flujo completo de inventario, ordenes de reparacion, facturacion, cobros, reportes y control de roles.

## Caracteristicas

- Dashboard ejecutivo con KPIs operativos y financieros.
- Inventario con productos, stock minimo y movimientos de entrada/salida.
- Ordenes de servicio con trazabilidad de estados.
- Registro de IMEI, codigo interno del equipo y ubicacion fisica dentro del taller.
- Codigo de seguimiento para cliente y portal de estado en tiempo real.
- Envio de WhatsApp con plantillas automaticas por estado del equipo.
- Etiquetas imprimibles para repuestos con codigo y ubicacion de bodega.
- Facturacion con IVA, detalle de items y descuento automatico de stock.
- Impresion de factura en formato directo de mostrador.
- Cobros con pagos parciales, saldo y estado de cartera.
- Apertura y cierre de caja con arqueo, diferencia y movimientos manuales.
- Reportes exportables en CSV y factura descargable en PDF.
- Gestion de usuarios con roles (`admin`, `cajero`, `tecnico`).
- Bitacora de auditoria por acciones criticas.

## Arquitectura

- `app/models.py`: entidades y reglas de dominio.
- `app/controllers/`: controladores por modulo (MVC).
- `app/templates/`: vistas Jinja2 usando AdminLTE.
- `app/static/`: JS/CSS propios.
- `config.py`: configuraciones por entorno.

## Instalacion local (SQLite)

1. Instalar dependencias:

```bash
python -m pip install -r requirements.txt
```

2. Crear variables de entorno:

```bash
copy .env.example .env
```

3. Ejecutar:

```bash
python run.py
```

4. Abrir `http://127.0.0.1:5000`.

## Credenciales iniciales

- `admin@local.com` / `Admin123*`
- `cajero@local.com` / `Cajero123*`
- `tecnico@local.com` / `Tecnico123*`

## Produccion con Docker + PostgreSQL

1. Copiar variables:

```bash
copy .env.example .env
```

2. Ajustar `DATABASE_URL` en `.env` a PostgreSQL, por ejemplo:

```env
DATABASE_URL=postgresql+psycopg2://st_user:st_password@db:5432/st_billing
FLASK_ENV=production
SESSION_COOKIE_SECURE=true
```

3. Levantar infraestructura:

```bash
docker compose up -d --build
```

4. Aplicacion disponible en `http://localhost:5000`.

## Backups y restauracion

- Backup:

```powershell
./scripts/backup_db.ps1
```

- Restauracion:

```powershell
./scripts/restore_db.ps1 -BackupFile .\backup_YYYYMMDD_HHMMSS.sql
```

## Reportes disponibles

- Ventas: `GET /reportes/ventas.csv`
- Inventario critico: `GET /reportes/inventario_critico.csv`
- PDF de factura: `GET /reportes/factura/<id>/pdf`
- Impresion de factura: `GET /facturas/<id>/imprimir`
- Ficha de recepcion de equipo: `GET /servicios/<id>/imprimir`
- Seguimiento cliente: `GET /seguimiento/`
- Caja: `GET /caja/`

## Recomendaciones de despliegue

- Cambiar `SECRET_KEY` en produccion.
- Usar HTTPS en proxy inverso (Nginx/Traefik).
- Programar backup diario con Task Scheduler.
- Restringir acceso al puerto de base de datos.
