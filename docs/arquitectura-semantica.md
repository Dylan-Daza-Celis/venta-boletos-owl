# Arquitectura semántica

## Objetivo y alcance

Migrar el almacenamiento y las consultas de Sonora a recursos RDF, conservando las funciones y el diseño existentes. Objetivos específicos: modelar conciertos y ventas con RDFS/OWL, consultar con SPARQL, obtener inferencias reales, preservar el inventario y demostrar los requisitos académicos sin revelar información privada.

Antes, Express leía `database.xml`, reconstruía colecciones JavaScript y aplicaba búsquedas, agregaciones y escritura XML sin exclusión mutua. Ahora Express conserva la API, las sesiones y las validaciones de perfil. Un repositorio Python ejecuta consultas RDFLib, modifica los hechos explícitos y publica un nuevo snapshot inferido después de validar y persistir.

## Componentes y consistencia

La TBox es `semantic/sonora.owl`. `scripts/build_ontology.py` produce tanto este archivo como `semantic/conciertos.rdf` desde un único modelo; una prueba comprueba isomorfismo RDF entre ambos. La ABox privada es `data/knowledge.ttl`. La unión es el grafo explícito operativo. El cierre y la diferencia del cierre se mantienen separados en memoria.

`GraphStore.transact` mantiene un RLock durante la construcción de una copia candidata, la operación, la comprobación de integridad, el cierre OWL/RDFS, la generación de las proyecciones y la escritura `fsync` + `os.replace`. El snapshot se publica en una sola asignación después del reemplazo. Un fallo deja intacto el estado anterior. El bloqueo de archivo del sistema operativo impide iniciar un segundo proceso escritor; no depende de borrar archivos de bloqueo después de un fallo.

Las compras y la resta de existencias ocurren en la misma transacción. Editar una compra primero devuelve su cantidad anterior dentro de la copia candidata y después descuenta la nueva. Una operación rechazada no llega al disco. Cancelar devuelve inventario, incluso después de la fecha, conservando la cancelación explícita previa. Al eliminar o promover un usuario se eliminan sus compras y solo se devuelve inventario de eventos aún no finalizados. Las compras de eventos terminados no pueden editarse ni trasladarse a otros eventos.

`disponibles` significa existencias restantes. La capacidad derivada es `vendidos + disponibles`. Editar existencias no exige que estas superen lo vendido. No se eliminan ni renombran categorías con ventas; sus IRIs permanecen estables. Los ingresos se agregan en SPARQL con precios actuales.

## Consultas

Los archivos `.rq` intervienen en las rutas del catálogo, búsqueda, usuarios, credenciales, compras, referencias, ventas, ingresos, inventario y módulos académicos. Los parámetros llegan por `initBindings` como términos RDF. Las búsquedas normales operan sobre el snapshot inferido; las transacciones consultan la ABox candidata y los datos explícitos necesarios. JavaScript y Python transforman filas y realizan validaciones o aritmética transaccional, sin reconstruir las colecciones del XML.

En el frontend, los antiguos filtros de dominio `find/filter/reduce` se sustituyen por solicitudes al backend. Las operaciones que permanecen formatean nombres, cuentan filas de presentación o paginan resultados ya consultados; no deciden qué usuarios, compras o conciertos coinciden con una búsqueda.

## Seguridad

El servicio se inicia en loopback, con un solo trabajador y un token interno de al menos 24 caracteres. Su health check también exige el token. Los identificadores de actor solo los transmite Express tras validar una sesión. El repositorio verifica el rol explícito al ejecutar cada operación. Las sesiones vuelven a leer credenciales explícitas en cada petición para reflejar eliminaciones y cambios de rol.

Las proyecciones usan listas positivas. El RDF público incluye conciertos, artistas, recintos y categorías. El académico añade cuentas y compras anonimizadas, con HMAC de clave aleatoria por arranque: no preserva identificadores privados, nombres, usernames, contraseñas, correos, teléfonos, nacimientos ni fechas de compra. La TBox puede describir propiedades privadas sin exportar valores.

La consola está restringida a administradores y recibe exclusivamente el grafo académico. Se analiza el álgebra SPARQL para aceptar SELECT, ASK, CONSTRUCT y DESCRIBE, rechazando SERVICE, cláusulas de dataset y funciones externas. Las actualizaciones no pasan el analizador de consultas de lectura. La ejecución ocurre en un proceso terminable con límite de cinco segundos, y la respuesta se limita a 200 filas o tripletas.

## Razonamiento

Se utiliza `DeductiveClosure(RDFS_OWLRL_Semantics, rdfs_closure=True, axiomatic_triples=False, datatype_axioms=False)`. La semántica combinada ejecuta efectivamente las reglas RDFS y OWL 2 RL. Se expande una copia nueva al arrancar y después de cualquier cambio, de modo que las inferencias obsoletas desaparezcan al retirar sus premisas.

La autorización no depende de tipos inferidos. El supuesto de mundo abierto tampoco garantiza datos operativos completos: la aplicación verifica referencias, campos, fechas, roles, inventario y contradicciones de clases disjuntas. Las inferencias se muestran con diferencias calculadas entre ambos grafos, sin insertar resultados esperados en la ABox.

Referencias técnicas consultadas: [OWL-RL: DeductiveClosure](https://owl-rl.readthedocs.io/en/latest/stubs/owlrl.DeductiveClosure.html), [semántica combinada](https://owl-rl.readthedocs.io/en/latest/OWLRL.html), [SPARQL con RDFLib](https://rdflib.readthedocs.io/en/stable/intro_to_sparql/) y [ciclo de vida FastAPI](https://fastapi.tiangolo.com/advanced/events/).
