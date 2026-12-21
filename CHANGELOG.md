# Notas de los parches

Cambios de JZBill, del más nuevo al más viejo.

## 0.15.0 - 2026-12-21

Verificación en dos pasos y captcha. Trae la migración 0016.

### Agregado
- **Verificación en dos pasos (optativa, por usuario).** Viene apagada. Cada usuario la activa en **Mi cuenta**:
  escanea el QR con una app de autenticación (Google Authenticator, Microsoft Authenticator, Authy...), confirma
  con un código y su contraseña, y recibe 8 códigos de recuperación de un solo uso. Activarla cierra las sesiones de
  los demás dispositivos; apagarla pide código y contraseña. Al ingresar, después de la contraseña se pide el código
  (o uno de recuperación); cada código sirve una sola vez. La clave de la app se guarda **cifrada** con la clave
  maestra (`SECRETS_KEY_FILE`), como los certificados; los códigos de recuperación, solo como resumen.
- **El administrador puede quitarla** desde Usuarios (casilla "Quitar la verificación en dos pasos") a quien perdió
  el celular y los códigos; se le cierran las sesiones. El listado marca con "2 pasos" quién la tiene.
- **Captcha tras dos fallos.** Desde el segundo ingreso fallido (de esa IP con ese usuario, o de la cuenta desde
  cualquier lugar) el servidor pide una prueba de trabajo que resuelve el navegador solo, sin terceros (formato
  ALTCHA, de jztech-core). Pedirla no gasta intentos; los límites y el bloqueo de 15 minutos siguen igual.
- Auditoría: `MFA_ACTIVADA`, `MFA_DESACTIVADA`, `MFA_FALLIDO`; el ingreso con código de recuperación queda anotado.
- Rutas nuevas: `GET /api/auth/captcha` y `POST /api/auth/login/mfa` (públicas, la segunda autorizada por un ticket
  firmado de 5 minutos), `GET /api/auth/mfa`, `POST /api/auth/mfa/iniciar|activar|desactivar`; `PUT /api/usuarios/{id}`
  acepta `quitar_mfa`. Contrato (`api-snapshot.json`) actualizado a propósito: solo operaciones nuevas.
- jztech-core 0.3.0. Sin dependencias nuevas (segno ya estaba).

## 0.14.0 - 2026-12-10

JZBill como módulo de facturación de otras aplicaciones de la Suite (primero JZCafe). Trae la migración 0015.

### Agregado
- **API de integración `/api/v1`**, separada de la API de las pantallas: otra aplicación pide facturas y notas
  de crédito con una clave (`Authorization: Bearer jzb_...`). `GET /api/v1/me` dice con qué trabaja la clave y si
  ya puede facturar; `POST /api/v1/comprobantes` emite; `GET /api/v1/comprobantes` (por `referencia`),
  `/{id}` y `/{id}/pdf` consultan. Sin receptor se factura a consumidor final. Las líneas van con descripción,
  cantidad y precio: no hace falta que el artículo exista en JZBill, y esas ventas no se informan a Tracker360.
- **Sin facturas duplicadas**: cada pedido lleva una `referencia` propia de la aplicación. Repetirlo (corte de
  red, reintento) devuelve el comprobante ya emitido; la misma referencia con otro importe se rechaza (409).
- **Claves de API** (Integraciones, tarjeta nueva; solo administrador): cada clave factura con una sola razón
  social, un modo y un punto de venta. Se guarda solo su hash, se muestra una única vez y se puede revocar.
  Crear, revocar y cada intento con una clave inválida quedan en la auditoría; los intentos fallidos se limitan
  por IP.
- **Imagen Docker publicada** en `ghcr.io/jonnyonz/jzbill` con cada tag. La usa JZCafe para sumar JZBill como un
  contenedor más de su instalación; `install-docker.sh` y la instalación nativa no cambian.

### Cambiado
- **La interfaz ya no depende de estar en la raíz del dominio**: las páginas usan direcciones relativas y las
  llamadas a la API parten de donde está servida la app. Así JZCafe la muestra adentro, en `/facturacion/`, con
  un enlace **Volver** a la aplicación. Instalada sola funciona igual que antes.
- El contrato (`api-snapshot.json`) suma las 8 operaciones nuevas; ninguna de las anteriores cambió.

## 0.13.0 - 2026-11-16

### Agregado
- **Política de Privacidad y Términos y Condiciones de Uso.** Dos páginas nuevas, `/static/privacy.html` y
  `/static/terms.html`, con Volver (también con Esc), enlazadas desde el pie del acceso y del panel. Son archivos
  estáticos: no agregan rutas ni cambian el contrato de la API. La política sigue la Ley 25.326 y dice lo que el
  sistema hace de verdad: qué datos guarda de usuarios, clientes y comprobantes, qué se le envía a ARCA al emitir y
  al consultar el padrón, qué lleva el correo y el QR, qué se le informa a Tracker360, qué se guarda cifrado y que
  los comprobantes y la auditoría no se borran. Los términos dejan claro que el emisor y responsable fiscal es la
  organización, qué valen el modo prueba y los documentos no electrónicos, y que JZBill no da asesoramiento
  impositivo.

## 0.12.2 - 2026-11-11

### Cambiado
- **jztech-core 0.1.5 → 0.2.0 y paleta de la suite.** `index.html` y `panel.html` enlazan `/jz/suite.css` (servida por la
  librería) antes de `app.css`: los tokens de JZBill pasan a ser alias de la paleta común de JZTech Suite, la misma de
  JZPass, Tracker360 y el Escáner Flex, en claro y en oscuro. En `app.css` quedan solo los tokens propios (fondos y
  textos de las etiquetas, hover de tablas, fondo de filtros) sobre los de la suite. Cambios visibles: fondos y grises
  algo más fríos, tarjetas sin sombra, enlaces sin subrayado. La ruta nueva es pública (CSS sin datos) y figura en
  `RUTAS_PUBLICAS` y en el test de denegar por defecto. Trae además los arreglos del core 0.1.6 (argon2-cffi hasta 25.x)
  y 0.1.7 (deny-by-default recorre los routers incluidos con FastAPI 0.141+).

## 0.12.1 - 2026-10-31

### Cambiado
- Barra lateral más corta (pedido de Jonny): Razones sociales, Sucursales, Usuarios, Integraciones y Auditoría
  quedan dentro de un desplegable Configuración (solo administrador), que se abre solo cuando la pantalla activa
  está adentro. La pantalla de conexión con Tracker360, correo y cola de ventas pasa a llamarse Integraciones
  (misma dirección `#configuracion`).

## 0.12.0 - 2026-10-30

### Cambiado
- Interfaz calcada de JZPass (pedido de Jonny): la página de acceso con el logo JZ y el nombre arriba de la
  tarjeta, campos con texto de ayuda y botón ancho; el panel con el logo JZ en la barra lateral y en la barra del
  celular; mismas medidas de botones, campos, etiquetas, tablas (marco redondeado, encabezado sin mayúsculas),
  tarjetas, pestañas y filtros; pie "Powered by JZ Tech Solutions" con la marca de agua y la versión instalada.
- Inicio es ahora un panel central: una tarjeta por módulo disponible para el usuario (con el icono del menú y una
  línea de descripción) que lleva a cada pantalla, debajo de los datos de la razón social del contexto.

## 0.11.0 - 2026-10-30

### Agregado
- El comprobante en PDF: va adjunto en el correo (`Factura C 00001-00000001.pdf`) y se puede ver o guardar con el
  botón PDF del comprobante emitido y de la lista de Comprobantes (`GET /comprobantes/{id}/pdf`, mismos permisos
  que la impresión). Es la misma representación impresa de la RG 1415 que el HTML: emisor, letra con código,
  número, fecha, CUIT, ingresos brutos e inicio de actividades, receptor, detalle con corte de página y
  encabezado repetido, total, QR oficial de ARCA con C.A.E. y vencimiento, leyenda de homologación en modo prueba.
- Generado con la biblioteca estándar (`pdf.py`: Helvetica, texto en WinAnsi, QR dibujado como rectángulos,
  contenido comprimido con zlib). Sin dependencias nuevas: queda cerrado el pendiente de "biblioteca de PDF".

### Cambiado
- La impresión HTML y el correo toman los datos del mismo lugar (`impresion.datos_impresion`); el resultado no cambia.

## 0.10.0 - 2026-10-30

Fase 9: actualizador, instalador y cierre del plan.

### Agregado
- `jz-bill-actualizar` para la instalación nativa (lo deja `install-native.sh` en `/usr/local/sbin`): descarga la
  versión publicada en GitHub Releases y verifica su hash, la arma en su propia carpeta con su venv (si falla no se
  cambió nada), pide confirmación, respalda la base en `/var/backups/jzbill/`, cambia de versión, corre las
  migraciones al arrancar y verifica `/api/health`; si la versión nueva no responde vuelve sola a la anterior y, si
  el esquema cambió, restaura el respaldo. `--buscar`, `--version`, `--archivo` (sin internet), `--desde` (repo
  clonado) y `--volver`. Nunca corre solo.
- `tools/empaquetar.sh`: arma el paquete y su `.sha256` para publicar una versión.
- README: secciones Actualizar y Operación (respaldos, certificado de ARCA vencido o revocado, certificado HTTPS,
  modos prueba y empresa).

### Cambiado
- `install-docker.sh` respalda la base en `/etc/jzbill-docker/backups/` antes de cambiar de versión (guarda los
  últimos 10) y explica cómo volver atrás.
- Revisión de seguridad de cierre: todas las rutas exigen sesión salvo las públicas declaradas, autorización por rol
  y razón social en cada endpoint, sin HTML construido con datos, sin SQL concatenado, secretos cifrados y
  enmascarados; `pip-audit` sin vulnerabilidades conocidas.

## 0.9.0 - 2026-10-30

Fase 8: integración con Tracker360 (stock y ventas por la API de canales).

### Agregado
- Foto de stock de Tracker360: cada 15 minutos (`TRACKER_STOCK_MINUTOS`) y a pedido desde Configuración, JZBill lee
  el stock de todos los artículos por la API de canales y marca los artículos cuyo SKU no existe en Tracker. Artículos
  muestra la columna Stock; Facturar muestra el stock junto a cada artículo del buscador y en la línea, en rojo si la
  cantidad supera lo leído. Solo avisa: nunca frena la venta. Cada venta descuenta la foto local y cada nota de
  crédito la devuelve hasta la próxima lectura.
- Cola de ventas a Tracker360: cada comprobante de modo empresa con artículos entra en Tracker como pedido del canal
  (referencia `JZB <cuit> <comprobante> <pv>-<número>`, comprador, entrega en mostrador, líneas por SKU); una nota de
  crédito asociada lo cancela parcialmente. La cola se procesa en orden cada 30 segundos (`TRACKER_COLA_SEGUNDOS`) y a
  pedido. Con Tracker caído la factura se emite igual y la cola se vacía en orden cuando vuelve; un rechazo de Tracker
  (SKU inexistente, pedido ya despachado) deja ese item con error y la cola sigue: el administrador lo reintenta o lo
  descarta desde Configuración, tarjeta "Tracker360: stock y cola de ventas". Lo de modo prueba nunca se informa.

### Cambiado
- Contrato de la API: 115 operaciones (5 nuevas bajo `/api/integraciones/tracker`: cola, procesar, reintentar,
  descartar, stock); los artículos devuelven `stock`, `stock_leido_en` y `en_tracker`.
- Migración 0014 (stock_foto, cola_tracker, `articulos.en_tracker`, fechas de lectura en tracker_conexion).
- `.env.example`: `TRACKER_COLA_SEGUNDOS` y `TRACKER_STOCK_MINUTOS` (opcionales).

## 0.8.0 - 2026-10-30

Fase 7: reportes, rentabilidad y correo.

### Agregado
- Reportes: pantalla Reportes en la barra lateral (la ven todos los roles), por razón social y modo del contexto,
  por período (mes en curso por defecto, hasta un año) y punto de venta, con descarga CSV (separador ";", coma
  decimal, BOM, y protección contra inyección de fórmulas). Ventas: totales por moneda (facturado, notas de
  crédito, neto) y por tipo de comprobante, condición de venta, punto de venta y día. Libro de IVA ventas:
  comprobantes electrónicos con neto, no gravado, exento, IVA, tributos y total, notas de crédito en negativo.
  Rentabilidad: margen bruto por artículo, categoría, punto de venta o día, con el costo actual del artículo (las
  líneas sin artículo o en otra moneda quedan sin costo). Cierres de caja: planillas del período con totales por
  medio de pago, arqueo y diferencias, más el acumulado por medio de pago y por categoría. Los reportes de modo
  empresa nunca incluyen lo de prueba.
- Correo: servidor SMTP por razón social en Configuración (solo administrador): STARTTLS o SSL, usuario, clave
  cifrada con la clave maestra y nunca mostrada, remitente, prueba de envío y envío automático. Envío de
  comprobantes por correo a pedido desde Facturar y Comprobantes (administrador, supervisor y cajero) y automático
  al emitir cuando el comprobante lleva un cliente con correo. El mensaje lleva los datos de la representación
  impresa en HTML con el QR de ARCA incrustado y una versión en texto; cada envío queda registrado en el
  comprobante y en la auditoría, y un fallo nunca frena la emisión.

### Cambiado
- Contrato de la API: 110 operaciones (13 nuevas: `/api/reportes/*`, `/api/correo`, `/api/correo/prueba`,
  `POST /api/comprobantes/{id}/enviar`); el detalle del comprobante devuelve `envios`.
- Migración 0013 (correo_config, comprobante_envios, índice de comprobantes por fecha).

### Pendiente
- PDF adjunto en el correo: a la espera de aprobar una biblioteca de PDF. Percepciones por jurisdicción: con los
  tributos y el padrón ARBA, al final.

## 0.7.0 - 2026-10-30

Fase 6: caja.

### Agregado
- Caja: pantalla Caja en la barra lateral (ven todos; abren, operan y cierran administrador, supervisor y cajero;
  configuran administrador y supervisor). Cada razón social tiene sus cajas (local, tesorería o dueño, opcionalmente
  atadas a una sucursal), sus medios de pago (efectivo, transferencia, tarjetas, cheque y otro, configurables) y
  sus categorías de caja (configurables; se cargan predeterminadas). Cada caja lleva una planilla por día y modo, una
  sola abierta a la vez: apertura con fondo inicial, movimientos manuales siempre con categoría y medio de pago,
  retiro a otra caja (salida acá y entrada espejo en la caja de destino, las dos en una misma transacción y
  enlazadas) y cierre con arqueo por medio de pago y moneda (esperado según la planilla, contado y diferencia).
  Reabrir una planilla cerrada: administrador o supervisor. Totales por medio de pago y por categoría. Lo del modo
  prueba nunca se suma a la caja real.
- Cobro al facturar: en Facturar, bloque Cobro con la caja abierta y el total repartido por medio de pago (el
  primer renglón toma el resto). El servidor exige una planilla abierta en el modo del contexto y que la suma sea
  igual al total; cada parte queda como movimiento ligado al comprobante, una nota de crédito genera la salida.
  Sin caja abierta, o en cuenta corriente, el comprobante se emite sin movimiento de caja. El impreso y el detalle
  del comprobante muestran la forma de pago.

### Cambiado
- Contrato de la API: 97 operaciones (17 nuevas bajo `/api/caja`); `POST /api/comprobantes` acepta `pagos` y
  `caja_id` opcionales y el detalle devuelve `pagos`.
- Migración 0012 (medios_pago, caja_categorias, cajas, caja_planillas, caja_movimientos, caja_arqueos).

## 0.6.0 - 2026-10-30

Fase 5: artículos, precios, acciones masivas, Tracker360 y ofertas.

### Agregado
- Ofertas (Fase 5, cierre): pantalla Ofertas en la barra lateral (ven todos; crean y modifican administrador y
  supervisor). Una oferta descuenta un porcentaje o un monto fijo por unidad sobre el precio de lista, a todos los
  artículos, a una categoría o a una lista de artículos; con vigencia desde y hasta (opcional) y opcional por medio de
  pago (la condición de venta del comprobante). Al facturar, el sistema propone la mejor oferta vigente en cada
  línea con artículo; el cajero la ve bajo la descripción y puede quitarla. Al emitir, el servidor vuelve a validar y
  calcular la oferta, y la línea guarda el precio de lista, el descuento y el detalle (también en el impreso): lo
  emitido no cambia aunque la oferta cambie o se desactive. Sin "unidad gratis" ni combinaciones; si aplican varias,
  gana la de mayor descuento. Un monto fijo está en pesos: en otra moneda solo aplican los porcentajes.
- Artículos (Fase 5, primera parte): pantalla Artículos con SKU único en todo el sistema, descripción, categoría,
  alícuota de IVA de ARCA, costo de referencia (no participa del comprobante) y precios de venta finales (con IVA)
  con vigencia e historial; buscador por SKU o descripción. Cargan y modifican administrador y supervisor.
- Conexión con Tracker360 (tarjeta en Artículos, solo administrador): URL y clave del canal (`tch_...`, guardada
  cifrada), prueba de conexión y estado. Importar desde Tracker360: trae el catálogo (Tracker 1.5.0 o posterior),
  muestra la vista previa (nuevos, cambios y omitidos) y al confirmar crea los artículos nuevos sin precio con la
  alícuota elegida y actualiza descripción, categoría y activo de los existentes. Un artículo manual con el mismo
  SKU pasa a ser de Tracker360. En los de Tracker360, SKU, descripción y categoría no se editan en Bill; costo, IVA
  y precios sí.
- El SKU sigue las reglas de Tracker360: hasta 100 caracteres y con espacios adentro (se normalizan a uno). Antes
  los artículos con espacios en el SKU quedaban afuera de la importación.
- Precios y costos por CSV (Artículos, administrador y supervisor): archivo con columnas sku y precio o costo
  (opcionales vigencia_desde y moneda), vista previa con el valor actual y el nuevo por SKU, SKU no encontrados
  aparte (nunca crea artículos) y filas con error señaladas; con errores no se aplica nada. Hasta 2 MB y 20.000
  filas; separador ; o , y decimales con coma o punto.
- Facturar con artículos: buscador por SKU o descripción en el detalle; al elegir uno se agrega la línea con su
  descripción y el precio vigente en la moneda del comprobante (editables). La línea guarda el artículo y el SKU.
  Las líneas libres siguen igual. Enter en el buscador agrega el artículo cuyo SKU coincide (sirve con lector de
  código de barras); con un solo resultado, agrega ese.
- Pantalla Configuración (solo administrador): la conexión con Tracker360 se mudó ahí desde Artículos.
- Modificaciones masivas (Artículos, administrador y supervisor): subir o bajar precios y/o costos por porcentaje o
  monto fijo, a todos los artículos activos o a una categoría, con vista previa y confirmación. Los artículos sin
  precio se informan y no se tocan; si alguno quedara por debajo de cero no se aplica nada.
- Artículos: el alta y la edición se abren en una ventana flotante sobre la lista (Esc, Cancelar o la X la cierran),
  en vez de al final de la página.
- Clientes compartidos entre razones sociales y grupos económicos; alta rápida con los datos de la constancia de
  inscripción de ARCA (lupa en Clientes y "Crear cliente nuevo" al facturar); el comprobante guarda el cliente.
- Pie "Powered By JZTech Solutions" con logo en el ingreso y en el panel.

### Corregido
- Consumidor final (documento tipo 99) siempre va a ARCA con número 0, aunque se haya tipeado un número: antes
  ARCA rechazaba el comprobante con el error 10015.
- Conexión con ARCA en producción: se evitan las suites DHE (clave de 1024 bits) que OpenSSL 3 rechaza.
- La tarjeta de Conexión con ARCA arranca en el modo del avatar.

## 2026-10-08 - 0.5.0

### Agregado
- Facturación (Fase 3): pantalla Facturar con tipo de comprobante, concepto, moneda, condiciones de venta,
  receptor (consumidor final o cargado a mano) y líneas con descripción libre; listado de Comprobantes.
- Formularios por punto de venta (electrónicos con tipo, nombre y letra tomados de ARCA, o no electrónicos con
  numeración propia) y contadores separados por modo, sincronizables con el último número autorizado en ARCA.
- Emisión de comprobantes C con CAE: numeración con bloqueo (varias cajas a la vez sin repetir ni saltear), el
  rechazo de ARCA libera el número, se frena si la numeración de ARCA no coincide, y si se pierde la respuesta se
  consulta a ARCA antes de decidir. Notas de crédito y débito enlazadas a su factura. Moneda extranjera con la
  cotización de ARCA. Condición del receptor validada contra la letra con los datos de ARCA.
- Comprobante impreso en una hoja A4 (imprimir o guardar como PDF) según la RG 1415 Anexo II: emisor con leyenda
  de su condición, ingresos brutos e inicio de actividades, letra con su código, receptor ("A CONSUMIDOR FINAL"),
  condiciones de venta, C.A.E. y vencimiento, y QR de ARCA de 50 x 50 mm. En modo prueba, leyenda discreta de
  homologación sin validez fiscal.
- Razón social: ingresos brutos e inicio de actividades. El comprobante guarda una copia de los datos del emisor al
  emitir (lo impreso no cambia si cambian después).
- Dependencia nueva: segno (QR), aprobada.

### Cambiado
- Interfaz con el sistema visual de JZTech Suite (Tracker360 y JZPass): barra lateral de íconos, tarjetas,
  tablas, etiquetas, tema claro u oscuro con botón, Salir en la barra lateral y menú tipo cajón en celular.
- Los comprobantes emitidos no se modifican ni se borran: lo impide la base de datos.

### Corregido
- Las fechas de calendario (por ejemplo la de un comprobante) ya no se muestran un día antes.
- Un contexto elegido antes de que existiera el punto de venta se completa solo cuando aparece uno.
- La condición frente al IVA del receptor admite las clases juntas que manda ARCA (por ejemplo "B/C").

### Pendiente
- Comprobantes A y B (IVA discriminado, Transparencia Fiscal, leyenda de la Ley 27.618): necesitan un emisor
  responsable inscripto para probarlos.

## 2026-10-08 - 0.4.0

### Agregado
- Conexión con ARCA (WSAA y WSFEv1) con cliente propio, sin dependencias nuevas: firma CMS del pedido de acceso,
  ticket guardado cifrado y reutilizado, reintentos según las reglas de ARCA (espera ante errores temporales,
  detenido ante rechazos hasta corregirlos).
- Pedido de certificado (CSR) generado en el servidor: la clave privada queda cifrada y nunca sale. Carga del
  certificado que devuelve ARCA contra el pedido, y descarte de pedidos sin usar.
- Tarjeta "Conexión con ARCA" por razón social y modo: estado de los servidores, prueba de conexión, desbloqueo y
  actualización de los parámetros fiscales.
- Parámetros fiscales leídos de ARCA (tipos de comprobante, IVA, monedas, documentos, tributos, opcionales,
  condición frente al IVA del receptor) y guardados como datos con versión, que no se modifican.
- Pedido de CAE (`FECAESolicitar`), consulta de comprobantes (`FECompConsultar`) y cotización de moneda.
  Herramienta de prueba solo para homologación: `python -m jzbill.arca.prueba_cae`. Probado contra ARCA
  homologación con CAE aprobado para factura C, nota de crédito C, nota de débito C y factura C en dólares.
- Instalación alternativa con Docker (`install-docker.sh`, `compose.yml`, `Dockerfile`): app y PostgreSQL. La
  app corre sin privilegios y con sistema de archivos de solo lectura, la base en una red sin salida a internet,
  y la imagen lleva solo el código (lista blanca en `.dockerignore`).

### Cambiado
- Sin Caddy: la app sirve HTTPS directamente en el puerto 9443 (nativa y Docker). Si no hay certificado, el
  instalador genera uno autofirmado para la IP o el nombre; se puede reemplazar por uno propio. Las
  instalaciones anteriores quedan con su bloque de Caddy sin uso: borrarlo a mano del Caddyfile.
- Las páginas y archivos de la interfaz se revalidan siempre en el navegador: después de una actualización ya no
  queda el JavaScript viejo en caché.

### Corregido
- Las tarjetas de la ficha de la razón social ya no se duplican al tocar dos botones seguidos.

### Pendiente
- Comprobantes A y B: necesitan un emisor responsable inscripto para probarlos en homologación.
- Instalación nativa sin Caddy: falta probarla en un servidor (la de Docker está probada).

## 2026-10-05 - 0.3.0

### Agregado
- Sucursales: locales físicos donde pueden facturar varias razones sociales, cada una con su punto de venta
  predeterminado (un punto de venta está en un solo local). Pantalla de administración.
- Sucursales asignadas a cada usuario, con una predeterminada.
- Color por razón social, en orden de paleta (primero rojo, azul y amarillo; después verde, naranja y violeta),
  editable por el administrador.

### Cambiado
- Al entrar, cada usuario queda solo en su primera razón social (preferentemente una que facture en su
  sucursal predeterminada), en modo empresa si lo tiene, con su sucursal y el punto de venta de esa sucursal.
  Ya no hay que elegir a mano; se cambia desde el avatar.
- La barra superior toma el color de la razón social elegida; en modo prueba se ve a rayas. Se quitó el aviso
  de texto del modo prueba.

## 2026-10-05 - 0.2.0

### Agregado
- Razones sociales (CUIT validado con dígito verificador y fijo después del alta, condición frente al IVA,
  domicilio, régimen especial de ARBA) y sus puntos de venta.
- Roles globales (administrador, supervisor, cajero, solo lectura) y accesos por usuario a razones sociales,
  modo (empresa o prueba) y, opcionalmente, puntos de venta. Una razón social sin acceso responde igual que
  una que no existe, también pedida por ID. Siempre queda al menos un administrador activo; resetear la
  contraseña o desactivar a un usuario cierra sus sesiones.
- Selector "división empresa" bajo el avatar: razón social y modo por sesión, revalidado en cada pedido. El
  modo prueba se distingue por el color de la barra superior.
- Certificados de ARCA por razón social y modo, cifrados en reposo con AES-256-GCM (dependencia
  `cryptography`) y una clave maestra fuera de la base que genera el instalador. La API nunca los devuelve.
- Auditoría por razón social, inmutable en la base, con pantalla de consulta.
- Pantallas de administración de razones sociales, puntos de venta, certificados, usuarios y accesos.

## 2026-10-05 - 0.1.0

### Agregado
- Esqueleto del repo: licencia AGPLv3, DCO, `.env.example`, dependencias con versión exacta y lockfile
  con hashes (solo wheels).
- Base segura sobre jztech-core 0.1.5: sesiones opacas en base, Argon2id, CSRF atado a la sesión,
  cabeceras de seguridad con CSP estricta, IP real solo desde proxies de confianza, migraciones
  versionadas, logs JSON y errores genéricos hacia el cliente.
- Alta del primer administrador con token de instalación, login con límite de intentos (por IP + usuario
  y por IP), cierre de sesión, cambio de contraseña (cierra las sesiones de los demás dispositivos) y
  cierre de todas las sesiones. Auditoría de cada acción.
- Test que recorre todas las rutas y verifica que exigen sesión salvo las públicas marcadas.
- Instalador nativo (esqueleto) para Debian 12/13 y Ubuntu 24.04 con systemd y Caddy.
- `backend/tools/api_snapshot.py` y `backend/api-snapshot.json`.

### Cambiado
- Instalador nativo probado en Debian 13 junto a Tracker360 nativo: acceso por IP (HTTPS en el 8443 con la
  CA local de Caddy) o por dominio, puerto HTTPS configurable, el Caddyfile compartido nunca se pisa ni queda
  roto, HSTS y sin cabecera `Server`, y solo el rol `jzbill` puede conectarse a `jzbill_db`.
- El proyecto se llama JZBill (antes JZFactura): paquete `jzbill`, servicio `jzbill`, base `jzbill_db`,
  carpetas `/opt/jzbill` y `/etc/jzbill`, variables `JZB_*` y `JZBILL_ENV_FILE`.
