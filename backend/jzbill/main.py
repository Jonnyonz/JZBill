from jztech_core.logging_setup import configure_logging, install_generic_error_handler

configure_logging()

import asyncio
from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from jztech_core.security_headers import SecurityHeadersMiddleware
from jztech_core.ui import montar_ui

from jzbill import (__version__, api_v1, arca_api, articulos, auditoria, auth, caja, certificados, clientes, tracker, comprobantes, contexto, correo,
                    db, formularios, impresion, ofertas, razones_sociales, reportes, sucursales, tracker_cola, usuarios)

logger = logging.getLogger(__name__)

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"

# CSP estricta desde el primer dia: sin JavaScript ni estilos inline (todo en archivos de frontend/).
CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "img-src 'self' data:",
    "connect-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])

# Rutas publicas a proposito (sin sesion). Toda otra ruta exige require_usuario: lo verifica
# el test de deny-by-default (fuera del repo publico). Las paginas HTML son publicas pero no traen datos: los piden a la API.
RUTAS_PUBLICAS = [
    "/",
    "/panel",
    "/jz/suite.css",   # hoja de estilos comun de la suite (jztech-core), sin datos
    "/api/health",
    "/api/auth/setup/status",
    "/api/auth/setup/admin",
    "/api/auth/login",
    "/api/auth/login/mfa",   # segundo paso: lo autoriza el ticket firmado que da /login, no una sesion
    "/api/auth/captcha",     # desafio del captcha (sin datos)
    "/jz/seguridad.js",      # script del captcha (jztech-core), sin datos
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.iniciar()
    logger.info(f"JZBill {__version__} iniciado.")
    # Tracker360 (Fase 8): cola de ventas y foto de stock en segundo plano.
    tarea_tracker = asyncio.create_task(tracker_cola.bucle())
    yield
    tarea_tracker.cancel()
    try:
        await tarea_tracker
    except asyncio.CancelledError:
        pass
    await db.cerrar()


# Sin documentacion interactiva publica: el mapa de la API no se expone.
app = FastAPI(title="JZBill", version=__version__, lifespan=lifespan,
              docs_url=None, redoc_url=None, openapi_url=None)
install_generic_error_handler(app, "jzbill", field="detail")
app.add_middleware(SecurityHeadersMiddleware, csp=CSP, permissions_policy="geolocation=(), microphone=(), camera=()")


@app.middleware("http")
async def revalidar_paginas(request, call_next):
    """Paginas y archivos de frontend/: el navegador revalida siempre (ETag, 304 si no cambio). Sin esto guarda
    el JS viejo despues de una actualizacion."""
    response = await call_next(request)
    if not request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response

app.include_router(auth.router)
app.include_router(contexto.router)
app.include_router(razones_sociales.router)
app.include_router(certificados.router)
app.include_router(arca_api.router)
app.include_router(arca_api.router_parametros)
app.include_router(sucursales.router)
app.include_router(usuarios.router)
app.include_router(auditoria.router)
app.include_router(formularios.router)
app.include_router(comprobantes.router_facturacion)
app.include_router(comprobantes.router)
app.include_router(impresion.router)
app.include_router(clientes.router)
app.include_router(clientes.router_grupos)
app.include_router(clientes.router_padron)
app.include_router(articulos.router)
app.include_router(ofertas.router)
app.include_router(caja.router)
app.include_router(reportes.router)
app.include_router(correo.router)
app.include_router(correo.router_envios)
app.include_router(tracker.router)
app.include_router(tracker.router_importacion)
app.include_router(tracker_cola.router)
# API de integracion para otras aplicaciones de la suite: clave Bearer (api_v1.require_clave), sin sesion.
app.include_router(api_v1.router)
app.include_router(api_v1.router_claves)
# Sistema visual comun de la suite: GET /jz/suite.css (paleta clara/oscura, reset, botones, badges) desde jztech-core.
montar_ui(app)


@app.get("/api/health")
async def health(conn=Depends(db.get_conn)):
    """Para el chequeo del instalador y del actualizador: la app responde y la base tambien."""
    version_esquema = await conn.fetchval("SELECT COALESCE(MAX(version), 0) FROM schema_version")
    return {"status": "ok", "version": __version__, "schema_version": version_esquema}


@app.get("/")
async def pagina_inicio():
    return FileResponse(FRONTEND / "index.html")


@app.get("/panel")
async def pagina_panel():
    return FileResponse(FRONTEND / "panel.html")


app.mount("/static", StaticFiles(directory=FRONTEND / "static"), name="static")
