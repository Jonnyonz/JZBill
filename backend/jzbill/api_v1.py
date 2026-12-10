"""API de integracion (/api/v1): otra aplicacion de la suite (JZCafe, Tracker360) le pide comprobantes a JZBill.

Sin sesion ni CSRF: cada pedido lleva `Authorization: Bearer jzb_...`. De la clave solo se guarda el hash; se
muestra una vez al crearla (Configuracion, Integraciones). El alcance es de la clave, no del pedido: una razon
social, un modo y un punto de venta. La aplicacion manda lineas libres (descripcion, cantidad y precio final): no
usa el catalogo de JZBill, asi que lo que factura no se informa a Tracker360 (cada aplicacion lleva su stock).

Idempotencia: cada pedido de emision lleva una `referencia` propia de la aplicacion. Repetirlo (corte de red,
reintento) devuelve el comprobante ya emitido con HTTP 200 en vez de pedir otro CAE (ver comprobantes.emitir_comprobante).

Las claves las administra un administrador desde la pantalla: /api/claves-api (sesion y CSRF, como el resto)."""

import hashlib
import secrets
import unicodedata
from decimal import Decimal
from typing import List, Literal, Optional
from urllib.parse import quote

import asyncpg
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from jzbill import caja, config
from jzbill.arca import parametros
from jzbill.auth import _reservar_intento, client_ip, registrar
from jzbill.comprobantes import (LETRAS_SOPORTADAS, ComprobanteNuevo, CondicionVenta, Linea, Receptor, _items, _normal,
                                 detalle_comprobante, emitir_comprobante, es_credito, es_nota)
from jzbill.cuit import formatear_cuit
from jzbill.db import get_conn
from jzbill.impresion import comprobante_pdf, datos_impresion, nombre_archivo
from jzbill.permisos import require_admin, uuid_o_404

router = APIRouter(prefix="/api/v1", tags=["API v1"])
router_claves = APIRouter(prefix="/api/claves-api", tags=["API v1"])

PREFIJO = "jzb_"


def _hash(clave: str) -> str:
    return hashlib.sha256(clave.encode("utf-8")).hexdigest()


# --- Autenticacion de la aplicacion ---
async def require_clave(request: Request, authorization: Optional[str] = Header(None),
                        conn: asyncpg.Connection = Depends(get_conn)) -> dict:
    """Clave vigente de una razon social y un punto de venta activos. Devuelve el contexto de trabajo de la clave,
    con la misma forma que el de una sesion (contexto.contexto_requerido), para reusar la emision tal cual."""
    clave = authorization[7:].strip() if authorization and authorization.lower().startswith("bearer ") else ""
    fila = None
    if clave.startswith(PREFIJO):
        fila = await conn.fetchrow("""
            UPDATE claves_api k SET ultimo_uso = now() FROM razones_sociales rs, puntos_venta pv
            WHERE k.clave_hash = $1 AND k.revocada_en IS NULL
              AND rs.id = k.razon_social_id AND rs.activa AND pv.id = k.punto_venta_id AND pv.activo
            RETURNING k.id, k.nombre, k.razon_social_id, k.modo, k.punto_venta_id, pv.numero, rs.cuit, rs.nombre_legal
        """, _hash(clave))
    if fila is None:
        ip = client_ip(request)
        # ponytail: solo se limitan los intentos fallidos por IP; sin tope de pedidos por clave valida (la emision
        # ya va de a una por punto de venta). Agregarlo si una aplicacion llega a abusar.
        await _reservar_intento(conn, f"api|{ip}"[:255], config.MAX_LOGIN_ATTEMPTS_IP)
        await registrar(conn, None, "api", "API_CLAVE_INVALIDA", "Pedido a /api/v1 con clave inválida o revocada.", ip)
        raise HTTPException(401, "Clave de API inválida.", headers={"WWW-Authenticate": "Bearer"})
    return {"razon_social_id": str(fila["razon_social_id"]), "cuit": formatear_cuit(fila["cuit"]),
            "nombre_legal": fila["nombre_legal"], "modo": fila["modo"], "sucursal_id": None,
            "punto_venta_id": str(fila["punto_venta_id"]), "punto_venta_numero": fila["numero"],
            "clave_api_id": fila["id"], "aplicacion": fila["nombre"],
            # Sin usuario de la pagina: en la auditoria y en el comprobante queda el nombre de la clave.
            "usuario": {"id": None, "usuario": f"api:{fila['nombre']}", "nombre": fila["nombre"], "rol": "cajero"}}


class LineaV1(BaseModel):
    descripcion: str = Field(min_length=1, max_length=250)
    cantidad: Decimal = Field(gt=0, max_digits=15, decimal_places=3)
    precio_unitario: Decimal = Field(ge=0, max_digits=15, decimal_places=2)   # final, por unidad


class ComprobanteV1(BaseModel):
    referencia: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9._:/-]+$")
    tipo: Literal["factura", "nota_credito"] = "factura"
    receptor: Optional[Receptor] = None           # sin receptor: consumidor final
    lineas: List[LineaV1] = Field(min_length=1, max_length=100)
    condicion_venta: CondicionVenta = "Contado"
    asociado_referencia: Optional[str] = Field(default=None, max_length=100)   # nota de credito: la factura que corrige
    pagos: List[caja.Pago] = Field(default_factory=list, max_length=10)
    caja_id: Optional[str] = Field(default=None, max_length=40)


async def _formularios(conn: asyncpg.Connection, ctx: dict, tipo: str) -> list:
    """Formularios electronicos del punto de venta de la clave que JZBill sabe emitir, del tipo pedido."""
    filas = await conn.fetch("""
        SELECT id, nombre FROM formularios
        WHERE punto_venta_id = $1 AND activo AND electronico AND letra::text = ANY($2::text[])
    """, uuid_o_404(ctx["punto_venta_id"]), list(LETRAS_SOPORTADAS))
    return [f for f in filas if (es_credito(f["nombre"]) if tipo == "nota_credito" else not es_nota(f["nombre"]))]


async def _consumidor_final(conn: asyncpg.Connection, modo: str) -> Optional[int]:
    """Codigo de 'Consumidor Final' en los parametros vigentes de ARCA (son datos, no una constante)."""
    vigentes = await parametros.vigentes(conn, modo)
    item = next((i for i in _items(vigentes, "CondicionIvaReceptor") if _normal(i["descripcion"]) == "consumidor final"), None)
    return int(item["codigo"]) if item else None


async def _propio(conn: asyncpg.Connection, ctx: dict, comprobante_id=None, referencia: Optional[str] = None) -> asyncpg.Record:
    """Comprobante de la razon social, el modo y el punto de venta de la clave; si no, 404."""
    c = await conn.fetchrow("""
        SELECT c.* FROM comprobantes c JOIN formularios f ON f.id = c.formulario_id
        WHERE c.razon_social_id = $1 AND c.modo = $2 AND f.punto_venta_id = $3
          AND ($4::uuid IS NULL OR c.id = $4) AND ($5::text IS NULL OR c.referencia_externa = $5)
        ORDER BY c.creado_en LIMIT 1
    """, uuid_o_404(ctx["razon_social_id"]), ctx["modo"], uuid_o_404(ctx["punto_venta_id"]), comprobante_id, referencia)
    if c is None:
        raise HTTPException(404, "No encontrado.")
    return c


@router.get("/me")
async def quien_soy(ctx: dict = Depends(require_clave), conn: asyncpg.Connection = Depends(get_conn)):
    """Con que trabaja la clave y si ya puede facturar. `listo` es false si falta el formulario de factura en el
    punto de venta o los parametros fiscales de ARCA (se resuelve en las pantallas de JZBill)."""
    medios = await conn.fetch("SELECT * FROM medios_pago WHERE razon_social_id = $1 AND activo ORDER BY orden, nombre",
                              uuid_o_404(ctx["razon_social_id"]))
    return {"aplicacion": ctx["aplicacion"], "cuit": ctx["cuit"], "nombre_legal": ctx["nombre_legal"], "modo": ctx["modo"],
            "punto_venta": ctx["punto_venta_numero"],
            "listo": len(await _formularios(conn, ctx, "factura")) == 1 and await _consumidor_final(conn, ctx["modo"]) is not None,
            "medios_pago": [caja._medio_salida(m) for m in medios],
            "cajas": [caja._caja_salida(c) for c in await caja._cajas(conn, ctx)]}


@router.post("/comprobantes", status_code=201)
async def emitir(data: ComprobanteV1, request: Request, response: Response, ctx: dict = Depends(require_clave),
                 conn: asyncpg.Connection = Depends(get_conn)):
    """Emite una factura (o la nota de credito de una factura ya emitida por esta via). 201 si se emitio, 200 si la
    referencia ya tenia comprobante (se devuelve ese)."""
    formularios = await _formularios(conn, ctx, data.tipo)
    if len(formularios) != 1:
        raise HTTPException(409, "El punto de venta de esta clave tiene que tener un único formulario electrónico activo "
                                 "de ese tipo. Revisalo en JZBill, Razones sociales.")
    receptor = data.receptor
    if receptor is None:
        codigo = await _consumidor_final(conn, ctx["modo"])
        if codigo is None:
            raise HTTPException(409, "Faltan los parámetros fiscales de ARCA de este modo: actualizalos en JZBill.")
        receptor = Receptor(doc_tipo=99, condicion_iva=codigo)
    asociado_id = None
    if data.tipo == "nota_credito":
        if not data.asociado_referencia:
            raise HTTPException(400, "Para una nota de crédito hace falta la referencia de la factura que corrige.")
        asociado_id = str((await _propio(conn, ctx, referencia=data.asociado_referencia))["id"])
    nuevo = ComprobanteNuevo(formulario_id=str(formularios[0]["id"]), receptor=receptor,
                             lineas=[Linea(**l.model_dump()) for l in data.lineas], condicion_venta=data.condicion_venta,
                             asociado_id=asociado_id, pagos=data.pagos, caja_id=data.caja_id)
    salida = await emitir_comprobante(conn, ctx, nuevo, client_ip(request), referencia=data.referencia,
                                      clave_api_id=ctx["clave_api_id"])
    if salida.pop("repetido", False):
        response.status_code = 200
    return salida


@router.get("/comprobantes")
async def por_referencia(referencia: str = Query(min_length=1, max_length=100), ctx: dict = Depends(require_clave),
                         conn: asyncpg.Connection = Depends(get_conn)):
    """El comprobante de una referencia (para saber si un pedido que no respondio llego a emitirse). 404 si no hay."""
    return await detalle_comprobante(conn, (await _propio(conn, ctx, referencia=referencia))["id"])


@router.get("/comprobantes/{comprobante_id}")
async def ver(comprobante_id: str, ctx: dict = Depends(require_clave), conn: asyncpg.Connection = Depends(get_conn)):
    return await detalle_comprobante(conn, (await _propio(conn, ctx, uuid_o_404(comprobante_id)))["id"])


@router.get("/comprobantes/{comprobante_id}/pdf")
async def pdf(comprobante_id: str, ctx: dict = Depends(require_clave), conn: asyncpg.Connection = Depends(get_conn)):
    c = await _propio(conn, ctx, uuid_o_404(comprobante_id))
    d = await datos_impresion(conn, c)
    nombre = nombre_archivo(c, d["numero"])
    ascii_ = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().replace('"', "")
    return Response(comprobante_pdf(d), media_type="application/pdf",
                    headers={"Content-Disposition": f"inline; filename=\"{ascii_}\"; filename*=UTF-8''{quote(nombre)}"})


# --- Claves (pantalla Integraciones, solo administrador) ---
class ClaveNueva(BaseModel):
    nombre: str = Field(min_length=1, max_length=80)
    razon_social_id: str = Field(max_length=40)
    modo: Literal["empresa", "prueba"]
    punto_venta_id: str = Field(max_length=40)


@router_claves.get("")
async def listar_claves(admin: dict = Depends(require_admin), conn: asyncpg.Connection = Depends(get_conn)):
    filas = await conn.fetch("""
        SELECT k.*, rs.cuit, rs.nombre_legal, pv.numero FROM claves_api k
        JOIN razones_sociales rs ON rs.id = k.razon_social_id JOIN puntos_venta pv ON pv.id = k.punto_venta_id
        ORDER BY k.revocada_en NULLS FIRST, k.creada_en
    """)
    return [{"id": str(k["id"]), "nombre": k["nombre"], "pista": k["pista"], "cuit": formatear_cuit(k["cuit"]),
             "nombre_legal": k["nombre_legal"], "modo": k["modo"], "punto_venta": k["numero"],
             "creada_en": k["creada_en"].isoformat(), "ultimo_uso": k["ultimo_uso"].isoformat() if k["ultimo_uso"] else None,
             "revocada_en": k["revocada_en"].isoformat() if k["revocada_en"] else None} for k in filas]


@router_claves.post("", status_code=201)
async def crear_clave(data: ClaveNueva, request: Request, admin: dict = Depends(require_admin),
                      conn: asyncpg.Connection = Depends(get_conn)):
    """La clave completa se devuelve solo aca, una vez."""
    pv = await conn.fetchrow("""
        SELECT pv.id, pv.numero, rs.id AS rs_id, rs.cuit FROM puntos_venta pv JOIN razones_sociales rs ON rs.id = pv.razon_social_id
        WHERE pv.id = $1 AND rs.id = $2 AND pv.activo AND rs.activa
    """, uuid_o_404(data.punto_venta_id), uuid_o_404(data.razon_social_id))
    if pv is None:
        raise HTTPException(404, "No encontrado.")
    clave = PREFIJO + secrets.token_urlsafe(32)
    async with conn.transaction():
        clave_id = await conn.fetchval("""
            INSERT INTO claves_api (nombre, clave_hash, pista, razon_social_id, modo, punto_venta_id, creada_por)
            VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING id
        """, data.nombre.strip(), _hash(clave), clave[:8], pv["rs_id"], data.modo, pv["id"], admin["id"])
        await registrar(conn, admin["id"], admin["usuario"], "API_CLAVE_CREADA",
                        f"Clave '{data.nombre.strip()}' para {formatear_cuit(pv['cuit'])}, modo {data.modo}, punto de venta "
                        f"{pv['numero']:05d}.", client_ip(request), pv["rs_id"])
    return {"id": str(clave_id), "clave": clave}


@router_claves.delete("/{clave_id}")
async def revocar_clave(clave_id: str, request: Request, admin: dict = Depends(require_admin),
                        conn: asyncpg.Connection = Depends(get_conn)):
    async with conn.transaction():
        k = await conn.fetchrow("UPDATE claves_api SET revocada_en = now() WHERE id = $1 AND revocada_en IS NULL "
                                "RETURNING nombre, razon_social_id", uuid_o_404(clave_id))
        if k is None:
            raise HTTPException(404, "No encontrado.")
        await registrar(conn, admin["id"], admin["usuario"], "API_CLAVE_REVOCADA", f"Clave '{k['nombre']}' revocada.",
                        client_ip(request), k["razon_social_id"])
    return {"mensaje": "Clave revocada."}
