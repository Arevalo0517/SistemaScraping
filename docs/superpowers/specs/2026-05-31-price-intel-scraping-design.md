# PriceIntel — Sistema de Scraping de Precios para Ropa Deportiva

**Fecha:** 2026-05-31  
**Estado:** Aprobado  
**Proyecto:** SistemaScraping

---

## Resumen Ejecutivo

Sistema de price intelligence para ropa deportiva y tenis que monitorea precios de múltiples tiendas (Nike, Adidas, Alo Yoga, Lululemon, On Cloud, New Balance, Under Armour, etc.), almacena historial de precios, detecta bajadas y cupones, y envía alertas automáticas por Telegram. Incluye dashboard web para visualización y gestión de watchlist.

**Objetivo de negocio:** Identificar los mejores precios para compra de ropa deportiva original con fines de reventa.

---

## Contexto y Motivación

El usuario necesita comprar ropa deportiva original al precio más bajo posible para revender con margen. El proceso manual de revisar múltiples sitios es ineficiente. Un sistema automatizado permite:

- Detectar bajadas de precio en tiempo real
- Capturar cupones y promociones antes de que expiren
- Tener historial para saber si un precio realmente es bueno (mínimo histórico)
- Actuar rápido cuando aparece una oportunidad

---

## Arquitectura

### Stack tecnológico

| Capa | Tecnología | Razón |
|------|-----------|-------|
| Backend API | FastAPI (Python) | Async, fácil de extender, buena DX |
| Dashboard | Next.js (React) | UI dinámica con gráficas |
| Base de datos | PostgreSQL 16 | Historial de precios requiere queries complejas |
| Scheduler | APScheduler | Sin Redis/Celery overhead innecesario |
| Scraping simple | requests + BeautifulSoup | Sitios sin JS pesado |
| Scraping anti-bot | Playwright | Sitios con Cloudflare/Akamai |
| Proxies | Decodo (residenciales) | Nike, Adidas, Lululemon bloquean IPs de datacenter |
| Alertas | python-telegram-bot | Confiable, sin costo adicional |
| Deploy | Docker Compose + Nginx | Un comando, reproducible |

### Componentes del sistema

```
┌─────────────────────────────────────────────────────────┐
│                    FUENTES DE DATOS                      │
│  Nike · Adidas · Alo · Lululemon · On Cloud · NB · UA   │
│  RetailMeNot · Honey (cupones)  · + más sitios          │
└────────────────────┬────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────────┐
│                  SCRAPER ENGINE                          │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────┐ │
│  │ Módulos por  │ │ APScheduler  │ │  Anti-bot:      │ │
│  │ tienda (.py) │ │ (intervalos  │ │  Playwright +   │ │
│  │ plug-in arch │ │  por sitio)  │ │  Decodo proxies │ │
│  └──────────────┘ └──────────────┘ └─────────────────┘ │
└────────────────────┬────────────────────────────────────┘
                     ↓
┌───────────────────────────┐  ┌──────────────────────────┐
│      FASTAPI BACKEND      │  │       POSTGRESQL          │
│  - REST API               │  │  - stores                 │
│  - Motor de alertas       │  │  - products               │
│  - Watchlist manager      │  │  - price_history          │
│  - Historial de precios   │  │  - watchlist              │
└────────────┬──────────────┘  │  - coupons                │
             │                 │  - alerts_log             │
             ↓                 └──────────────────────────┘
┌────────────────────────────────────────────────────────┐
│                      OUTPUTS                            │
│  ┌─────────────────┐  ┌─────────────────────────────┐  │
│  │  NEXT.JS DASH   │  │      TELEGRAM BOT           │  │
│  │  - Precios act. │  │  - Alerta bajada precio     │  │
│  │  - Gráf. histor │  │  - Alerta nuevo cupón       │  │
│  │  - Watchlist UI │  │  - Alerta mínimo histórico  │  │
│  │  - Cupones      │  │  - Comandos /watchlist etc  │  │
│  └─────────────────┘  └─────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
```

---

## Modelo de Datos

### Tabla: `stores`
Configuración de cada tienda scrapeada.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | UUID PK | Identificador |
| name | TEXT | Nombre (Nike, Adidas…) |
| base_url | TEXT | URL base de la tienda |
| scraper_module | TEXT | Ruta de módulo Python, e.g. `scrapers.nike`. El scheduler lo carga vía `importlib.import_module()`. |
| use_proxy | BOOLEAN | Si requiere proxy Decodo |
| scrape_interval_min | INT | Intervalo en minutos para scraping de categorías. Los productos en watchlist siempre se scrapean cada 60 min independientemente de este valor. |
| active | BOOLEAN | Si está habilitado |

### Tabla: `products`
Cada producto rastreado con su precio actual.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | UUID PK | Identificador |
| store_id | UUID FK | Referencia a stores |
| name | TEXT | Nombre del producto |
| url | TEXT | URL del producto |
| sku | TEXT | SKU único de la tienda. **Constraint único:** `UNIQUE(store_id, sku)`. Scrapers usan `INSERT ... ON CONFLICT (store_id, sku) DO UPDATE` para evitar duplicados. |
| category | TEXT | Categoría (tenis, ropa, etc.) |
| image_url | TEXT | URL de imagen |
| current_price | NUMERIC | Precio actual |
| original_price | NUMERIC | Precio original (sin descuento) |
| currency | TEXT | Moneda (USD, etc.) |
| in_stock | BOOLEAN | Disponibilidad actual |
| last_scraped_at | TIMESTAMP | Último scrape exitoso |

### Tabla: `price_history`
Registro inmutable de cada cambio de precio. Alimenta las gráficas.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | UUID PK | Identificador |
| product_id | UUID FK | Referencia a products |
| price | NUMERIC | Precio en ese momento |
| original_price | NUMERIC | Precio original en ese momento |
| discount_pct | NUMERIC | % de descuento calculado |
| in_stock | BOOLEAN | Disponibilidad en ese momento |
| scraped_at | TIMESTAMP | Momento del registro |

**Índice:** `(product_id, scraped_at DESC)` para queries de historial.

**Estrategia de escritura:** Se inserta una fila solo cuando `price` o `in_stock` difiere del registro más reciente para ese producto. Esto evita duplicados y controla el crecimiento de la tabla.

**Retención de datos:** Un job nocturno de APScheduler elimina filas con `scraped_at < NOW() - INTERVAL '90 days'`. Esto mantiene la tabla en un tamaño manejable en el VPS.

### Tabla: `watchlist`
Productos que el usuario monitorea activamente con umbrales de alerta.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | UUID PK | Identificador |
| product_id | UUID FK | Referencia a products |
| target_price | NUMERIC | Precio objetivo (alerta si precio cae a este valor o menos) |
| alert_on_drop_pct | NUMERIC | % de bajada desde el último precio para activar alerta |
| alert_on_historic_low | BOOLEAN | Alertar si es mínimo histórico |
| active | BOOLEAN | Si está activo |
| created_at | TIMESTAMP | Fecha de creación |

**Constraint:** `UNIQUE(product_id)` — herramienta de un solo usuario, un watchlist entry por producto.

**Lógica de alerta:** `target_price` y `alert_on_drop_pct` son condiciones independientes. Cualquiera de las dos activa una alerta. Ambas pueden estar activas simultáneamente.

### Tabla: `coupons`
Cupones y códigos de descuento encontrados.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | UUID PK | Identificador |
| store_id | UUID FK | Referencia a stores |
| code | TEXT | Código del cupón |
| description | TEXT | Descripción del descuento |
| discount_type | TEXT | `percent` o `fixed` |
| discount_value | NUMERIC | Valor del descuento |
| min_order | NUMERIC | Monto mínimo de compra |
| expires_at | TIMESTAMP | Fecha de expiración |
| verified | BOOLEAN | Si fue verificado manualmente. En v1 se actualiza vía SQL directo; no hay UI para esto. |
| found_at | TIMESTAMP | Cuándo fue encontrado |

### Tabla: `alerts_log`
Historial de todas las alertas enviadas.

| Campo | Tipo | Descripción |
|-------|------|-------------|
| id | UUID PK | Identificador |
| type | TEXT | `price_drop`, `coupon`, `historic_low` |
| product_id | UUID FK | Referencia a products. NULL cuando `type = 'coupon'` sin producto específico. Requerido cuando `type = 'price_drop'` o `'historic_low'`. |
| coupon_id | UUID FK | Referencia a coupons. NULL cuando `type != 'coupon'`. |
| message | TEXT | Texto del mensaje enviado |
| sent_via | TEXT | Canal (telegram) |
| sent_at | TIMESTAMP | Cuándo se envió |

---

## Sistema de Scrapers

### Arquitectura de plugins

Cada tienda tiene un archivo Python en `scrapers/`. Todos heredan de `BaseScraper`. Los jobs de APScheduler corren en un `ThreadPoolExecutor` con `max_workers=3` para no bloquear el event loop de FastAPI (requerido porque Playwright usa subprocesos síncronos).

**RetailMeNot y fuentes solo de cupones:** Implementan únicamente `scrape_coupons()`. Los métodos `scrape_product()` y `scrape_category()` retornan lista vacía. Su row en `stores` existe solo para asociar cupones; nunca tendrá productos referenciándola.

```python
# scrapers/base.py
class BaseScraper:
    store_name: str
    use_playwright: bool = False
    use_proxy: bool = False

    def scrape_category(self, url: str) -> list[Product]: ...
    def scrape_product(self, url: str) -> Product: ...
    def scrape_coupons(self) -> list[Coupon]: ...
```

### Scrapers incluidos (v1)

| Archivo | Tienda | Playwright | Proxy |
|---------|--------|-----------|-------|
| scrapers/nike.py | Nike | ✓ | ✓ Decodo |
| scrapers/adidas.py | Adidas | ✓ | ✓ Decodo |
| scrapers/lululemon.py | Lululemon | ✓ | ✓ Decodo |
| scrapers/alo_yoga.py | Alo Yoga | ✗ | ✗ |
| scrapers/on_cloud.py | On Cloud | ✗ | ✗ |
| scrapers/new_balance.py | New Balance | ✗ | ✗ |
| scrapers/under_armour.py | Under Armour | ✗ | ✗ |
| scrapers/retailmenot.py | RetailMeNot (cupones) | ✗ | ✗ |

### Intervalos de scraping

| Tipo | Intervalo | Justificación |
|------|-----------|--------------|
| Productos en watchlist | cada 1 hora | Alta prioridad, detectar bajadas rápido |
| Categorías generales | cada 4 horas | Balance entre frescura y carga |
| Cupones | cada 6 horas | Cambian menos frecuentemente |

### Estrategia anti-bot

1. **User-agent rotation** — pool de 20+ user-agents reales
2. **Delays aleatorios** — entre 2-8 segundos entre requests
3. **Retry con exponential backoff** — 3 intentos antes de marcar error
4. **Proxies residenciales Decodo** — solo para sitios con Akamai/Cloudflare
5. **Playwright stealth mode** — deshabilitar señales de automatización

---

## Dashboard (Next.js)

### Autenticación

El dashboard es de uso personal y no tiene sistema de cuentas. Se protege con **HTTP Basic Auth en Nginx** (usuario/contraseña definidos en `.env`). Nginx rechaza requests sin credenciales antes de llegar al Next.js server.

### Routing de Nginx

| Origen | Destino interno | Notas |
|--------|----------------|-------|
| `/*` | `localhost:3000` (Next.js) | Dashboard principal |
| `/api/*` | `localhost:8000` (FastAPI) | Proxy de API |
| TLS | Certbot / Let's Encrypt | Certificado automático con dominio propio |

### Páginas

| Ruta | Contenido |
|------|-----------|
| `/` | Stats globales + tabla de bajadas recientes del día |
| `/watchlist` | Lista de productos monitoreados, gestión (agregar/quitar) |
| `/products` | Browse de todos los productos con filtros por tienda/categoría |
| `/products/[id]` | Detalle con gráfica histórica de precio |
| `/coupons` | Cupones activos ordenados por % de descuento |
| `/alerts` | Historial de alertas enviadas |

### Componentes clave

- **PriceHistoryChart** — gráfica de línea (últimos 7/30/90 días) usando Recharts
- **ProductCard** — precio actual, original, %, badge MÍNIMO HISTÓRICO cuando aplica
- **WatchlistForm** — agregar producto por URL, configurar umbral de alerta
- **CouponCard** — código con botón de copiar, fecha de expiración, descuento

---

## Telegram Bot

### Tipos de alerta

**Bajada de precio:**
```
📉 Nike Air Max 270 bajó 26%
💰 Antes: $120 → Ahora: $89
🏆 Mínimo histórico
🔗 Ver en Nike →
```

**Nuevo cupón:**
```
🏷️ Nuevo cupón de Nike detectado
Código: NIKE20
20% off en todo · hasta 3 jun
🔗 Usar cupón →
```

### Comandos

| Comando | Acción |
|---------|--------|
| `/watchlist` | Muestra productos en watchlist |
| `/add [url]` | Agrega producto a watchlist |
| `/remove [id]` | Quita producto de watchlist |
| `/coupons` | Lista cupones activos |
| `/status` | Estado de los scrapers (último run, errores) |

---

## Deploy

### Estructura de servicios (Docker Compose)

```yaml
services:
  db:        # PostgreSQL 16
  api:       # FastAPI + APScheduler (scraper worker integrado)
  dashboard: # Next.js
  nginx:     # Reverse proxy (puerto 80/443)
```

### Pasos de deploy en VPS

1. Provisionar VPS (Hetzner CX22 ~$4/mes o DigitalOcean ~$6/mes)
2. Instalar Docker + Docker Compose
3. `git clone` del repositorio
4. Copiar `.env.example` → `.env` y llenar credenciales:
   - `DATABASE_URL`
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `DECODO_API_KEY` (opcional)
5. `docker compose up -d`
6. `docker compose exec api python -m scripts.seed_stores` (carga las tiendas iniciales)

### Variables de entorno requeridas

```
DATABASE_URL=postgresql://user:pass@db:5432/priceintel
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
DECODO_PROXY_URL=...        # opcional
DECODO_USERNAME=...         # opcional
DECODO_PASSWORD=...         # opcional
```

---

## Estructura de directorios

```
SistemaScraping/
├── docker-compose.yml
├── .env.example
├── services/
│   ├── api/                    # FastAPI backend
│   │   ├── main.py
│   │   ├── models/
│   │   ├── routes/
│   │   ├── scheduler.py        # APScheduler jobs
│   │   └── alert_engine.py     # Lógica de detección de bajadas
│   ├── dashboard/              # Next.js
│   │   ├── app/
│   │   └── components/
│   └── scraper/                # Scraper engine
│       ├── base.py
│       ├── scrapers/
│       │   ├── nike.py
│       │   ├── adidas.py
│       │   ├── alo_yoga.py
│       │   ├── lululemon.py
│       │   ├── on_cloud.py
│       │   ├── new_balance.py
│       │   ├── under_armour.py
│       │   └── retailmenot.py
│       └── proxy.py            # Decodo proxy manager
├── infra/
│   ├── nginx.conf
│   └── schema.sql
└── scripts/
    └── seed_stores.py
```

---

## Estimación de costos mensuales

| Concepto | Costo |
|----------|-------|
| VPS Hetzner CX22 | ~$4 |
| Decodo proxies (uso moderado) | ~$3-5 |
| **Total** | **~$7-9/mes** |

---

## Criterios de éxito (MVP)

- [ ] Scraper corre para al menos 4 tiendas sin errores durante 48h
- [ ] Precio histórico se guarda correctamente en PostgreSQL
- [ ] Alerta de Telegram llega en <5 min tras detectar bajada
- [ ] Dashboard muestra precios actuales y gráfica de los últimos 7 días
- [ ] Cupones de al menos 2 fuentes se detectan y muestran
- [ ] Deploy completo en VPS con `docker compose up -d`

---

## Decisiones de diseño y trade-offs

**APScheduler vs Redis+Celery:** Se eligió APScheduler por simplicidad. Para esta escala (8-10 sitios, sin carga concurrente masiva) no se justifica el overhead de Redis. Si en el futuro se agregan decenas de sitios, se puede migrar a Celery sin cambiar la interfaz de scrapers.

**Scrapers en el mismo contenedor que la API:** Los jobs de APScheduler corren en el proceso FastAPI. Esto simplifica el deploy (menos contenedores). Si el scraping se vuelve intensivo, se puede extraer a un contenedor worker separado.

**PostgreSQL sobre SQLite:** Se eligió PostgreSQL porque el historial de precios puede crecer a millones de filas y necesita índices compuestos eficientes. SQLite no escala bien para queries de rango de fechas con muchos productos.

**Decodo opcional:** Los proxies son configurables por scraper. Los sitios sin anti-bot fuerte no los usan, manteniendo el costo bajo.
