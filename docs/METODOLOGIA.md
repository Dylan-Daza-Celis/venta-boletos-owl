# Metodología de ingeniería ontológica

## Escenario motivador y especificación

Una persona compara conciertos y zonas, y compra boletos. El almacenamiento XML permite administrar registros, pero no explicita que una oferta VIP hace que un concierto sea ConciertoConVIP ni que una compra de esa oferta clasifica al comprador como CompradorVIP. El objetivo es demostrar esas consecuencias mediante axiomas OWL y un razonador verificable, manteniendo la administración original.

Dominio: eventos musicales y compras locales. Alcance: artistas, recintos, ofertas General/VIP, disponibilidad restante, precios actuales y compradores seudónimos. Usuarios previstos: administración local y evaluación académica. El criterio económico es ≤1000 MXN. No hay inferencias sobre calidad artística, accesibilidad física o identidad legal.

Las preguntas de competencia PC01–PC18 cubren existencia, participantes, recintos, ofertas, categorías definidas, disponibilidad, precio económico, conciertos clasificados, ventas, promedio, relaciones inversas y cadena CompraVIP/CompradorVIP. PC19–PC24 amplían estadísticas y operadores SPARQL. Sus textos, consultas y resultados están en [CONSULTAS_SPARQL.md](CONSULTAS_SPARQL.md).

## Conceptualización

Se elaboraron glosario, taxonomía, relaciones y atributos a partir del XML y formularios existentes. La decisión principal es que Boleto representa una oferta por concierto/tipo. Esto evita inventar un individuo por entrada vendida o confundir existencias con aforo. Se separan compras, compradores y conciertos, y se documentan las limitaciones de identidad por nombres/correo.

Las tablas y el diagrama de [ONTOLOGIA.md](ONTOLOGIA.md) actúan como representación conceptual intermedia. No se incluyeron entidades sin evidencia en los datos originales.

## Formalización

Se eligió OWL 2 DL para expresar conjunción, existenciales, universales, hasValue, restricciones de datatypes, cardinalidad, disjunción de clases e inversas. Las preguntas motivan once clases definidas. [AXIOMAS.md](AXIOMAS.md) enlaza descripción, Manchester, lógica descriptiva y ejemplo observable. La formalización respeta mundo abierto y ausencia de nombres únicos; los requisitos de completitud e inventario se mantienen en la capa operativa.

## Implementación

El modelo se almacena en RDF/XML autocontenido con IRI estable y anotaciones españolas. Python/RDFLib construye la ABox desde XML validado por XSD. Owlready2 carga cada generación en un World nuevo y ejecuta el Java de HermiT. Se materializa un conjunto finito de resultados nombrados, sin reglas que sustituyan las clasificaciones OWL. Express expone únicamente snapshots vigentes y consultas de lectura locales.

Se conservan imágenes, formularios, UUID, catálogo XML/XSLT y valores válidos. La migración hace respaldo antes de ordenar los elementos y eliminar campos redundantes, sin descontar compras históricas.

## Evaluación

La evaluación usa criterios observables: perfil OWLAPI cuando hay JDK, consistencia HermiT, ausencia de clases insatisfacibles, inferencias de jerarquía e inversas, clases definidas por datatypes y cadena de compras. Se ejecutan todas las preguntas contra un conjunto controlado con cantidades esperadas. Se compara la misma consulta sobre explícito y completo. Las pruebas negativas comprueban disjunción, funcionalidad y cardinalidad con individuos diferentes.

Las pruebas operativas y de actualización semántica usan archivos temporales. Se verifica que agotar una oferta retire la clasificación de disponibilidad, y que cancelar restaure inventario y clasificación al regenerar desde cero. La evaluación del navegador prueba SELECT/ASK/CONSTRUCT, filtros, grafo, respuesta móvil e inserción segura de datos. Los resultados ejecutados se registran en [PRUEBAS.md](PRUEBAS.md).

## Mantenimiento

Cada escritura exitosa invalida el conocimiento. Una cola evita regeneraciones simultáneas; una escritura durante el razonamiento solicita una nueva generación. SHA-256 identifica XML, modelo, XSD, clave y código. Un bloqueo del sistema protege también las ejecuciones CLI y el commit del puntero es atómico. No se sirven resultados obsoletos como actuales.

Cambiar el criterio económico exige editar la faceta OWL, ejecutar el razonador y revisar PC10/PC13 y pruebas. No hay un segundo umbral en JavaScript. Cambiar la forma del XML exige revisar XSD, migración y mapeo ABox; cambiar las clases exige revisar consultas y evaluación. Deben conservarse la clave local y respaldos fuera de Git.

## Relación con las metodologías académicas

Se utilizan **elementos de METHONTOLOGY**: especificación de propósito y alcance, adquisición a partir del sistema existente, conceptualización con tablas/glosario, formalización, implementación, verificación y mantenimiento. Se aplica trazabilidad entre término, axioma, consulta y prueba. No se afirma ejecutar todos los procesos organizativos de una metodología completa.

De **Grüninger y Fox** se toman el escenario motivador, preguntas de competencia expresadas inicialmente en lenguaje natural, formalización en un vocabulario lógico y evaluación de las respuestas. Las preguntas no se responden con datos precalculados: las consultas ejecutables actúan como criterios de competencia sobre los grafos generados.

No se encontraron apuntes, presentaciones, PDF ni bibliografía de la asignatura en el directorio original. Las denominaciones metodológicas proceden de la solicitud; no se inventan citas, ediciones ni páginas bibliográficas no consultadas. Las referencias técnicas efectivamente consultadas están enlazadas en ONTOLOGIA.md.
