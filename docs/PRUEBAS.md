# Pruebas ejecutadas y evidencias

Validación final realizada el **2 de diciembre de 2026**, zona America/Mexico_City. El resumen automático usa UTC: `2026-12-03T04:14:11.491Z`.

## Entorno comprobado

Windows, PowerShell, Node.js 18.20.8, Python 3.11.15, Temurin Java/JDK 17.0.17+10, RDFLib 7.1.4, Owlready2 0.48, lxml 5.4.0 y pyparsing 3.2.3. HermiT informa versión **1.3.8.1099** en el manifiesto del JAR incluido en Owlready2. Chrome instalado se utilizó mediante Playwright Core 1.56.1. Cytoscape 3.30.4 se sirve localmente.

## Comandos y resultado final

```powershell
$env:NODE_OPTIONS = '--preserve-symlinks --preserve-symlinks-main'
npm test
npm run semantic:check
npm run semantic:reason
.\.venv\Scripts\python.exe scripts/query-evidence.py
npm audit --offline
```

Las opciones NODE_OPTIONS permitieron ejecutar Node en el entorno restringido que bloqueaba `realpath` de un directorio padre. No son un requisito habitual de la aplicación en PowerShell local.

| Grupo de npm test | Resultado | Pruebas reportadas | Omitidas | Duración |
|---|---|---:|---:|---:|
| Integración operativa Node/HTTP | PASS | 8 | 0 | 39.495 s |
| Ontología, HermiT y SPARQL Python | PASS | 9 | 0 | 10.762 s |
| Interfaz Chrome | PASS | 1 | 0 | 26.165 s |

Las ocho comprobaciones Node incluyen la agrupación principal y sus seis subpruebas, además del caso de regeneración concurrente. Las 24 consultas se evalúan dentro de una prueba Python con subcasos y resultados esperados, no como 24 procesos separados. El código de salida de los tres grupos y de `npm test` fue 0. Los logs y el resumen JSON se regeneran en `.runtime/test-operational.log`, `test-semantic.log`, `test-browser.log` y `test-summary.json`; no se versionan.

`semantic:check` comprobó Java y las cuatro versiones Python y ejecutó **OWLAPI OWL2DLProfile**: `checked: true`, `valid: true`, `violations: []`. No se infiere cumplimiento del perfil simplemente porque un parser haya aceptado RDF/XML. Se usa el verificador formal incluido en OWLAPI dentro del JAR de HermiT, con un pequeño programa Java compilado y almacenado en caché local.

`npm audit` en línea y la comprobación final desde la caché reportaron **0 vulnerabilidades**. Se actualizaron fast-xml-parser y dependencias transitivas manteniendo Express 4; `qs` queda fijado mediante overrides y lockfile.

## Datos reales del proyecto

La última generación comprobada contiene:

| Métrica | Resultado |
|---|---:|
| Clases | 20 |
| Individuos nombrados | 18 |
| Propiedades de objeto | 13 |
| Propiedades de datos | 9 |
| Tripletas explícitas, incluyendo TBox | 491 |
| Nuevas tripletas materializadas | 63 |
| Tripletas del grafo completo | 554 |
| Inferencias de interés sobre individuos | 47 |
| Subsunciones nombradas nuevas | 16 |
| Clases insatisfacibles del dominio | 0 |

HermiT ejecutó Java realmente y declaró la ontología consistente. En la ejecución registrada a `2026-12-03T04:13:47.384961+00:00` la llamada de razonamiento duró **2.562279 s**; la duración varía por ejecución y no es un valor precalculado. El reporte local y la salida Java quedan en la carpeta de generación. La huella SHA-256 del XML comprobado es `00106a41e6c1657fb5b6ddadc1274a8688d18bae3d16e9f0e983463cedbf9f45`.

Resultados semánticos reales: tres BoletoVIP, tres BoletoGeneral, seis BoletoDisponible, cero BoletoAgotado, tres BoletoEconomico, tres ConciertoConVIP, tres ConciertoConDisponibilidad, dos ConciertoAccesible, tres ArtistaConConciertos, una CompraVIP y un CompradorVIP. Se obtienen también relaciones inversas y pertenencia a Evento/Persona.

PC11, sin modificar la consulta: **0 filas en explícito, 3 en inferencias y 3 en completo**. Los resultados de las 24 preguntas, incluidas filas, agregados, ASK y CONSTRUCT, están registrados en [CONSULTAS_SPARQL.md](CONSULTAS_SPARQL.md). PC14 recupera dos boletos vendidos de YEM y cero en los otros conciertos; PC15 usa los seis precios de oferta actuales.

## Cobertura operativa

- Creación, modificación y eliminación de conciertos; conservación de UUID.
- Registro y edición de compra, conservación de su fecha y cambio de oferta.
- Cancelación con restauración exacta de existencias; no hay segundo descuento de ventas históricas.
- Rechazo de inventario insuficiente, fechas inexistentes, precios negativos, tipos duplicados, referencias inexistentes, correo inválido, imagen no local e identificadores impuestos desde el cliente.
- Edición de un concierto con existencias remanentes inferiores a ventas históricas: se acepta cuando sus datos son válidos.
- Rechazo de eliminación de un concierto con ventas.
- Dos compras simultáneas y dos instancias de Database sobre el mismo XML: solo una compra puede consumir la oferta disponible.
- Nueva instancia del almacenamiento: conserva compras e inventario guardados; cada escritura se valida contra XSD.
- Catálogo conserva instrucciones de procesamiento XSLT; lxml ejecuta la transformación original y verifica el número de tarjetas.

La migración se contrastó además con `data/backups/database-original.xml`: **tres conciertos, una compra, UUID y todos los valores canónicos idénticos**. Solo cambia el orden, la representación estructural y la eliminación de campos redundantes respaldados. Las existencias se conservan tal como estaban.

## Cobertura ontológica y semántica

- Carga RDF/XML, existencia de todas las clases y propiedades y perfil OWL 2 DL formal.
- Consistencia HermiT y ausencia de clases insatisfacibles no deseadas.
- Clasificación por jerarquía, nominales General/VIP, equivalencias y facetas de datatypes.
- Relaciones inversas y cadena BoletoVIP → CompraVIP → CompradorVIP.
- Ausencia de clases definidas en los hechos iniciales y separación disjunta de tripletas explícitas/inferidas.
- Ausencia de nombre real, correo y teléfono del comprador en grafos; fecha de concierto sin zona horaria inventada.
- Mismo artista con mayúsculas/espacios distintos: una identidad normalizada.
- Caso temporal Concierto ∩ Compra: HermiT detecta inconsistencia.
- Cardinalidad y mundo abierto: faltan rellenos explícitos, pero la ontología puede seguir consistente; dos nombres pueden designar la misma persona; `differentFrom` hace inconsistente asignar ambas a una propiedad funcional.
- Dos valores incompatibles en una propiedad de datos funcional: inconsistencia real.
- Regeneraciones simultáneas de dos procesos: una ejecución obtiene el bloqueo y la otra falla expresamente; no se mezclan artefactos.

La prueba de actualización crea un concierto temporal con dos existencias General. HermiT lo clasifica con disponibilidad; al comprar ambas, pasa a BoletoAgotado y desaparece ConciertoConDisponibilidad de la nueva materialización. Editar la compra restaura la diferencia. Cancelarla restaura ambas existencias y la clasificación disponible, retirando BoletoAgotado. Las lecturas semánticas desactualizadas se rechazan con 503.

## SPARQL y seguridad

Las 24 preguntas tienen resultados controlados en `tests/fixture.xml`. Se comprueban cantidades, promedio, distribución de ventas, categorías y respuestas ASK/CONSTRUCT. Las pruebas comparan la misma consulta sobre los tres grafos.

Se rechazan INSERT, DELETE, SERVICE directo/anidado, FROM/FROM NAMED y funciones de extensión. Un literal que contiene la palabra SERVICE sí es válido, demostrando que la decisión no depende de una búsqueda de palabras. Se comprueban tamaño máximo y truncamiento de una salida de 600 a 500 filas. Los procesos de consulta bloquean conexiones externas y tienen timeout. No se ofrece un directorio semántico estático general.

## Navegador

Chrome recorrió ontología, etiquetas y filtro de conciertos; comparación antes/después; ASK y CONSTRUCT; rechazo de UPDATE; filtros, zoom y selección del grafo; edición de concierto y regeneración automática. Guardó un nombre con un elemento img y manejador malicioso como **texto**, sin crear un elemento ejecutable ni activar código. No hubo errores JavaScript.

Se verificaron escritorio de 1440×1000 y móvil de 390×844. La anchura del documento no supera el viewport móvil, incluso con el nombre hostil largo. Las capturas de datos sintéticos están en `.runtime/evidence/explorer-desktop.png` y `explorer-mobile.png`, fuera de Git.

## Incidencias encontradas y corregidas

Durante el desarrollo fallaron comprobaciones por hora `HH:mm` no válida en XSD, diferencias de orden de archivos entre Windows/Node/Python en la huella, espera sobre un panel oculto en la prueba de navegador y desbordamiento de nombres largos en móvil. Se corrigieron normalización de hora, ordenación explícita común, espera por existencia del elemento y ajuste de texto/anchuras.

Hubo ejecuciones de navegador interrumpidas o excedidas de tiempo mientras el entorno estaba pausado y al compilar OWLAPI en cada regeneración. Se conserva el fallo como incidencia, no como prueba exitosa. El verificador se compila una vez y cada base se comprueba con la clase local; la ejecución final completa pasó sin omisiones. Una ejecución con un proceso Python terminado sin salida JSON se rechazó; ahora el error incluye código y señal, sin simular resultados.

La descarga inicial de Python/Java estuvo bloqueada por el sandbox de red y se completó con ejecución autorizada. No quedan dependencias necesarias faltantes en este entorno.

Al probar `npm run setup` en el contexto normal del usuario se detectó `ClassNotFoundException` por la herencia del ACL privado de una clase compilada en un directorio temporal de Windows. La copia al destino ahora hereda permisos del proyecto. Se repitió **npm run setup completo con código 0**, incluidas instalación Node, requisitos Python, verificación OWLAPI, XSD y HermiT. También se ejecutó **npm start** con los datos reales y la API respondió ready, consistente, perfil válido y PC11 con 0/3 filas en explícito/completo.

## Límites y verificación manual

- **Protégé gráfico no se abrió.** La inspección de Active Ontology, DL Query, jerarquía inferida y OntoGraf queda para el procedimiento manual de [GUIA_PROTEGE.md](GUIA_PROTEGE.md). Se verificaron automáticamente RDF/XML, OWLAPI y HermiT.
- No se pretende materializar todas las consecuencias OWL ni proporcionar justificaciones formales del razonador. La tabla identifica referencias al modelo.
- Se conserva el alcance local del CRUD original; no se agregó autenticación. Los datos operativos de contacto permanecen en XML/administración, y solo seudónimos pasan al módulo semántico.
- La normalización de artistas/recintos no resuelve homónimos ni alias; el comprador se identifica por correo normalizado con HMAC. No se inventa identidad legal ni precio histórico pagado.
- Java portable, entornos, logs, respaldos y generaciones se excluyen de Git. No había repositorio Git inicializado, por lo que no fue posible emitir un diff de Git ni crear un commit sin cambiar esa situación.
