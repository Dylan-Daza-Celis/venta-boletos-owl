# Entrega de la implementación SONORA

## 1. Resultado

La aplicación existente conserva su CRUD, comparación de precios, imágenes y catálogo XML/XSLT. Se añadió una ontología OWL 2 DL, un motor Python con HermiT real, consultas RDFLib y un explorador semántico conectado a los datos. Se conservaron los tres conciertos y la compra original, con UUID y valores canónicos iguales al respaldo.

## 2. Archivos creados y modificados

Modificados: `server.js`, `package.json`, `package-lock.json`, `data/database.xml`, `schema/database.xsd`, `public/index.html` y `semantic/conciertos.rdf`. El servidor se conserva como Express y se separan servicios para mantener las operaciones originales. El XSLT y las cinco imágenes originales permanecen.

Creados:

- `semantic/sonora.owl`: modelo formal RDF/XML.
- `semantic/engine/model.py`, `build_graph.py`, `reasoner.py`, `query.py`, `main.py`, `profile_check.py` y `ProfileCheck.java`: modelo reproducible, transformación, razonador, perfil formal y ejecución SPARQL.
- `semantic/queries/catalog.json` y `PC01.rq`–`PC24.rq`: preguntas y consultas ejecutables.
- `services/database.js`, `python.js`, `semantic.service.js` y `routes/semantic.routes.js`: integridad XML, procesos y API.
- `public/app.js`, `semantic.js` y `semantic.css`: renderizado seguro, integración de la interfaz y grafo Cytoscape.
- `tests/fixture.xml`, `operational.test.js`, `test_semantic.py` y `browser.test.js`: pruebas con datos temporales.
- `scripts/setup.js`, `semantic.js`, `test.js`, `install-java.ps1` y `query-evidence.py`: instalación, ejecución, prueba y evidencias reproducibles.
- `requirements.txt`, `.gitignore`, `README.md` y documentación de ontología, metodología, axiomas, consultas, Protégé y pruebas.
- Generaciones locales en `semantic/generated/`: explícito, inferido, completo, OWL poblado, inferencias JSON, reporte y salida HermiT. Se excluyen de Git.

Retirado: `public/images/conciertos.rdf`, duplicado del RDF anterior. Antes de la migración se guardaron el XML, RDF, frontend y servidor originales en `data/backups/`. Los respaldos no se publican ni versionan. No se inicializó Git: el directorio original no era un repositorio y no se sobrescribieron cambios de un índice o commit.

## 3. Decisiones arquitectónicas

XML sigue siendo la fuente operativa y OWL el modelo formal. La normalización ordena XML conforme al XSD y elimina campos redundantes en favor de la estructura boletos, sin recalcular ni descontar compras históricas. Las transacciones serializadas, el bloqueo entre procesos, validación XSD, fsync y reemplazo atómico protegen las existencias.

Cada regeneración crea un World limpio y un snapshot completo; un puntero atómico lo publica cuando termina. La API verifica la huella de datos/modelo/código y rechaza grafos obsoletos. Las lecturas no vuelven a ejecutar HermiT. El razonador se invalida con cada escritura, ofrece ejecución manual y no cambia silenciosamente de motor al fallar.

Los compradores se representan con HMAC y una clave local persistente. No se exportan nombres reales ni contacto. Las consultas públicas son de lectura, se analizan sintácticamente y se ejecutan sin acceso externo, con límites de tiempo, tamaño y concurrencia.

## 4. Clases y propiedades

20 clases: Evento, Concierto, Artista, Recinto, Persona, Comprador, Compra, Boleto, TipoBoleto, BoletoGeneral, BoletoVIP, BoletoDisponible, BoletoAgotado, BoletoEconomico, ConciertoConVIP, ConciertoConDisponibilidad, ConciertoAccesible, ArtistaConConciertos, CompradorVIP y CompraVIP.

13 propiedades de objeto: tieneArtista, participaEn, seRealizaEn, alberga, ofrece, perteneceAConcierto, correspondeA, tieneCompra, incluye, estaIncluidoEn, realizadaPor, realizaCompra y tieneTipo.

9 propiedades de datos: id, nombre, descripcion, imagen, fechaHoraEvento, precio, disponibles, cantidad y fechaCompra. Dominios, rangos, inversas, funcionalidad, mapeo y taxonomía se documentan en [ONTOLOGIA.md](ONTOLOGIA.md).

## 5. Axiomas

Once equivalencias formalizan categorías de boletos, conciertos, artistas, compras y compradores; se incluyen jerarquías, seis pares de inversas, propiedades funcionales, cardinalidades exactas/mínimas, universal ofrece only Boleto, cinco pares disjuntos y General distinto de VIP. [AXIOMAS.md](AXIOMAS.md) describe cada uno en lenguaje natural, Manchester y lógica descriptiva/primer orden, con ejemplos del proyecto. La TBox conserva el único criterio económico de ≤1000 MXN.

## 6. Inferencias reales

HermiT 1.3.8.1099 comprueba consistencia y no encuentra clases insatisfacibles. OWLAPI confirma perfil OWL 2 DL sin infracciones. Los datos reales producen 491 tripletas explícitas, 63 nuevas y 554 en total; 47 nuevas se refieren a individuos y 16 a jerarquía nombrada.

La misma PC11 devuelve cero conciertos en el grafo explícito y tres en el completo. YEM y Los Guapos se clasifican como ConciertoAccesible. Tres ofertas son económicas; las seis tienen existencias. La compra VIP original y su comprador se clasifican a través de la cadena de axiomas. No se afirman esas clases durante la transformación.

## 7. Pruebas

`npm test` ejecuta los grupos operativos, semánticos y de navegador. Se verifican las 24 preguntas con datos controlados, inconsistencias, mundo abierto, cardinalidad con individuos diferentes, agotamiento/restauración sin inferencias obsoletas y concurrencia. Chrome verifica escritorio y móvil, consultas, grafo, regeneración y texto hostil sin ejecución de código. [PRUEBAS.md](PRUEBAS.md) contiene resultados y límites reales; `.runtime/test-summary.json` registra la última ejecución.

El instalador completo `npm run setup` se ejecutó satisfactoriamente después de corregir la herencia de permisos del bytecode OWLAPI en Windows. `npm start` arrancó el servidor real y la API con los datos originales; la comprobación HTTP obtuvo estado ready, consistencia y perfil válidos, y PC11 devolvió 0/3 en explícito/completo.

## 8. Instalación y ejecución

```powershell
# Solo si falta Java; instala JDK portable local con SHA-256 verificado:
powershell -ExecutionPolicy Bypass -File scripts/install-java.ps1
npm run setup
npm run semantic:check
npm run semantic:build
npm run semantic:reason
npm test
npm start
```

Abrir http://localhost:3000. No se requieren Docker, bases de datos externas ni Protégé abierto. Para instalaciones Python/Java particulares, consultar las variables y alternativas de [README.md](../README.md).

## 9. Protégé

Abrir `semantic/generated/knowledge-base.owl`, examinar clases/propiedades/individuos, seleccionar HermiT e iniciar razonamiento. Consultar BoletoVIP, BoletoDisponible, BoletoEconomico, ConciertoConVIP, ConciertoConDisponibilidad, ConciertoAccesible, CompraVIP y CompradorVIP en DL Query. Los pasos de inspección, evidencias y complementos opcionales están en [GUIA_PROTEGE.md](GUIA_PROTEGE.md).

## 10. Límites reales

La revisión gráfica de Protégé queda pendiente de ejecución manual; RDF/XML, OWLAPI y HermiT se verificaron automáticamente. La materialización es finita y no equivale a todas las consecuencias OWL ni a una justificación formal. Se conserva el alcance local sin autenticación del proyecto original. No se inventan precio histórico pagado, identidad legal, aforo original ni accesibilidad física. La normalización por nombres y correo tiene las limitaciones documentadas.
