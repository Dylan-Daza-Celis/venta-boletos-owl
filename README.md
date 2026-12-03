# SONORA · de XML a OWL

Aplicación local de conciertos, comparación de ofertas y compras. Express conserva XML como almacenamiento operativo; Python transforma una instantánea validada en RDF y ejecuta **HermiT real mediante Owlready2**. RDFLib evalúa SPARQL 1.1 sobre hechos explícitos, nuevas inferencias o su unión. No requiere Protégé abierto ni servicios externos.

## Instalar y ejecutar en Windows / PowerShell

Requisitos comprobados: Node.js 18.20.8 con npm, Python 3.11.15 y Java 17.0.17. Las dependencias están fijadas en `package-lock.json` y `requirements.txt`. Un JRE permite razonar; un JDK 17 permite además ejecutar el verificador formal de perfil OWL 2 DL de OWLAPI.

Desde este directorio:

```powershell
# Si Java no está instalado: descarga verificada, portable y local al proyecto.
powershell -ExecutionPolicy Bypass -File scripts/install-java.ps1
npm run setup
npm start
```

Abrir **http://localhost:3000**. `setup` ejecuta `npm ci`, crea `.venv`, instala las versiones Python fijadas, verifica Java, normaliza conservadoramente el XML con respaldo y genera la base razonada. No se modifican PATH ni la configuración global de Java. El script portable fija Temurin 17.0.17+10 y comprueba el SHA-256 publicado por Adoptium.

Instalación manual equivalente:

```powershell
npm ci
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Opcionales si utilizas instalaciones diferentes:
# $env:SONORA_PYTHON = 'C:\ruta\python.exe'
# $env:JAVA_HOME = 'C:\ruta\jdk-17'
# $env:JAVA_EXE = 'C:\ruta\jdk-17\bin\java.exe'
npm run semantic:check
node -e "new (require('./services/database').Database)().initialize().catch(e=>{console.error(e);process.exit(1)})"
npm run semantic:build
npm run semantic:reason
npm test
npm start
```

`semantic:build` produce una base explícita inspeccionable; el estado permanece pendiente hasta ejecutar `semantic:reason`. `npm start` reutiliza una generación vigente e inicializa el razonamiento si falta o está desactualizada. Se puede usar `PORT` para cambiar el puerto. El servidor escucha en `127.0.0.1`.

## Uso

Los formularios conservan creación, modificación y cancelación de conciertos y compras, selección de imágenes y comparación de precios. Las existencias son **remanentes**, no capacidad original. Cancelar una compra restaura su cantidad. Una oferta con ventas no puede eliminarse. Los importes mostrados en compras usan el precio actual de la oferta; el XML original no contenía precio histórico pagado y no se inventa.

En **Explorador semántico**:

1. Ontología: clases, jerarquías declaradas/inferidas, equivalencias, restricciones, propiedades e individuos; descargas permitidas.
2. Razonador: consistencia, estadísticas reales, duración y versión de datos; ejecución manual.
3. Inferencias: clasificaciones, relaciones inversas y jerarquía; comparación antes/después.
4. Consultas: 24 preguntas, editor, tres grafos, resultados SELECT/ASK/CONSTRUCT y comparación con la misma consulta.
5. Grafo: zoom, desplazamiento, filtros y selección de nodos con detalles. Cytoscape se sirve localmente.

Las etiquetas y filtros en conciertos proceden de las clasificaciones materializadas. Durante un cambio se retiran los resultados y etiquetas anteriores; las lecturas semánticas responden 503 hasta disponer de una generación vigente.

## Arquitectura y archivos

```text
XML + XSD ──> ABox + sonora.owl (TBox) ──> HermiT / Owlready2
     ↑                                         ↓
CRUD Express <── servicios ── RDFLib <── grafos materializados
     ↓                                         ↓
catálogo XSLT                        explorador + SPARQL
```

`services/database.js` serializa las mutaciones con cola, bloqueo entre procesos, validación de reglas operativas y XSD, fsync y reemplazo atómico. `services/semantic.service.js` coordina invalidación y regeneración. `semantic/engine/` contiene modelo reproducible, transformación, razonador, perfil OWLAPI y consultas. `semantic/queries/` contiene cada consulta ejecutable.

`semantic/generated/runs/<generación>/` contiene una ejecución autocontenida. `current.json` se reemplaza al final y es el único puntero de lectura de la API. La huella SHA-256 cubre XML, OWL, XSD, requisitos, clave de identidad y código del motor. Las regeneraciones parten siempre de XML y TBox. Los espejos de la raíz de `generated/` facilitan el uso manual; la API lee la carpeta de generación para evitar mezclar ejecuciones.

| Archivo | Significado |
|---|---|
| `semantic/sonora.owl` | TBox RDF/XML versionada; incluye únicamente los tipos General y VIP como individuos del vocabulario |
| `asserted.ttl` | TBox y ABox explícitas, sin pertenencias a clases definidas |
| `knowledge-base.owl` | Exactamente el grafo explícito, en RDF/XML autocontenido para Protégé |
| `inferred.ttl` | Solo nuevas consecuencias nombradas materializadas después de HermiT |
| `full.ttl` | Unión de explícito e inferido; conserva todos los hechos originales |
| `inferences.json` | Consecuencias relevantes para la interfaz, con tipo y referencia al modelo |
| `reasoning-report.json` | Motor, versiones, fecha UTC, tiempo real, conteos, perfil, consistencia, errores y huella |
| `hermit-output.txt` | Salida original del proceso Java para comprobación local |
| `semantic/conciertos.rdf` | Espejo RDF/XML generado del grafo explícito; sustituye el RDF esquemático anterior |

Los grafos contienen UUID de conciertos/compras y compradores seudonimizados por HMAC-SHA256. **No se exportan nombre real de comprador, correo ni teléfono.** La clave aleatoria local `data/.identity-key` debe conservarse para mantener la identidad entre ejecuciones; no se versiona. Tampoco se versionan respaldos, grafos generados, Java, `.venv`, cachés ni `node_modules`. El RDF duplicado en imágenes fue retirado; el RDF anterior quedó respaldado. No hay un servidor estático general del directorio `semantic`.

## API

Las rutas operativas `/api/conciertos`, `/api/compras` y `/api/imagenes` conservan su uso. El catálogo está en `/catalogo`, con `/views/database.xsl`.

| Método | Ruta | Respuesta |
|---|---|---|
| GET | `/api/semantic/status` | Estado actual, vigencia y error; reporte solo si vigente |
| GET | `/api/semantic/stats` | Reporte real de la generación vigente |
| GET | `/api/semantic/classes`, `/properties`, `/individuals` | Información extraída de OWL/RDF |
| GET | `/api/semantic/inferences`, `/graph`, `/concertTags` | Materialización y proyecciones para la interfaz |
| GET | `/api/semantic/queries` | Preguntas y SPARQL |
| POST | `/api/semantic/query` | `{ "query": "SELECT ...", "graph": "full" }`; grafos: `asserted`, `inferred`, `full` |
| POST | `/api/semantic/reason` | 202; proceso asíncrono cuyo estado se consulta en `/status` |
| GET | `/api/semantic/download/:archivo` | Solo OWL base, OWL poblado y grafos públicos permitidos |

Los errores son `{ "error": "mensaje", "code": "código" }`. Python usa `{ "error": { "code": "...", "message": "..." } }` en su CLI. No se invoca shell con SPARQL. El árbol sintáctico acepta SELECT/ASK/CONSTRUCT y bloquea UPDATE, SERVICE incluso anidado, FROM/FROM NAMED y funciones de extensión. El proceso de consultas además bloquea sockets: 16 KB por consulta, 500 filas/tripletas, dos consultas simultáneas y 10 s. HermiT tiene límite propio de 90 s; el proceso completo, 120 s. Un timeout o fallo no produce resultados simulados.

## Pruebas y documentación

```powershell
npm test
npm run semantic:check
npm audit
```

`npm test` ejecuta integración HTTP/inventario, pruebas OWL/SPARQL con Java y pruebas de navegador con un Chromium instalado. Para otra ruta: `$env:SONORA_BROWSER = 'C:\ruta\chrome.exe'`. Si no hay navegador, esa prueba se registra como omitida. Ninguna prueba altera permanentemente los datos del proyecto.

Consulta [ONTOLOGIA](docs/ONTOLOGIA.md), [METODOLOGIA](docs/METODOLOGIA.md), [AXIOMAS](docs/AXIOMAS.md), [CONSULTAS_SPARQL](docs/CONSULTAS_SPARQL.md), [GUIA_PROTEGE](docs/GUIA_PROTEGE.md) y [PRUEBAS](docs/PRUEBAS.md).

## Solución de problemas

- Python no disponible: ejecutar `npm run setup` o establecer `SONORA_PYTHON` con un ejecutable válido. `SONORA_BOOTSTRAP_PYTHON` selecciona el Python que crea `.venv`.
- Java no disponible: instalar Java 17 o ejecutar `scripts/install-java.ps1`; configurar `JAVA_HOME` o `JAVA_EXE`. No se cambia silenciosamente a otro razonador.
- OWLAPI no comprobado: usar JDK 17, que contiene el compilador para el verificador de perfil; un JRE sigue permitiendo HermiT.
- XML inválido: el error indica el elemento y la línea. Conservar el respaldo; no intentar corregir inventarios volviendo a descontar compras históricas.
- Motor pendiente o grafo desactualizado: ejecutar el botón o `npm run semantic:reason`; consultar `/api/semantic/status`. Revisar `latest-error.json` y el reporte local si falló.
- Bloqueo XML abandonado: se recupera automáticamente cuando el PID propietario ya no existe. Cerrar el otro servidor si sigue activo. El bloqueo del motor lo libera el sistema al terminar el proceso.
- `EPERM lstat` en un entorno restringido de ejecución: se verificó con `$env:NODE_OPTIONS = '--preserve-symlinks --preserve-symlinks-main'`. No se necesita normalmente en PowerShell local.

La aplicación conserva el alcance operativo local original: compras y catálogo incluyen datos personales para su administración. No se agregó autenticación ni publicación remota. Protégé no se instala ni se abre automáticamente.
