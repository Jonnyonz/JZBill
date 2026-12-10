-- API de integracion (/api/v1): otra aplicacion de la suite (JZCafe, Tracker360) le pide comprobantes a JZBill.
--
-- claves_api: una clave por aplicacion. De la clave solo se guarda el hash (SHA-256); se muestra una vez al crearla.
-- Cada clave queda atada a una razon social, un modo y un punto de venta: es su alcance, no se elige por pedido.
-- Conviene un punto de venta por aplicacion (ARCA numera por punto de venta).
-- comprobantes.referencia_externa: la referencia que manda la aplicacion (por ejemplo "cafe-pedido-123"). Unica por
-- razon social y modo: repetir el pedido devuelve el comprobante ya emitido en vez de pedir otro CAE.

CREATE TABLE claves_api (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre VARCHAR(80) NOT NULL,
    clave_hash CHAR(64) NOT NULL UNIQUE,
    pista VARCHAR(12) NOT NULL,                   -- primeros caracteres, para reconocerla en la lista
    razon_social_id UUID NOT NULL REFERENCES razones_sociales (id),
    modo VARCHAR(10) NOT NULL CHECK (modo IN ('empresa', 'prueba')),
    punto_venta_id UUID NOT NULL REFERENCES puntos_venta (id),
    creada_por UUID REFERENCES usuarios (id),
    creada_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    ultimo_uso TIMESTAMPTZ,
    revocada_en TIMESTAMPTZ
);

ALTER TABLE comprobantes
    ADD COLUMN referencia_externa VARCHAR(100),
    ADD COLUMN clave_api_id UUID REFERENCES claves_api (id);
CREATE UNIQUE INDEX comprobantes_referencia_externa_unica ON comprobantes (razon_social_id, modo, referencia_externa)
    WHERE referencia_externa IS NOT NULL;
