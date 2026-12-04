# Evaluación en Protégé

La TBox `semantic/sonora.owl` está serializada como RDF/XML con declaraciones OWL, RDF y RDFS. Ese formato semántico no equivale al almacenamiento jerárquico XML anterior: la persistencia de los datos operativos sigue siendo Turtle.

## Procedimiento reproducible

1. Inicia Sonora, entra con un administrador y abre `/semantica.html`.
2. Descarga **Ontología OWL con individuos**. Se genera desde la TBox y la ABox académica sanitizada. También puedes abrir directamente `semantic/sonora.owl` para revisar solamente el esquema.
3. En Protégé, utiliza **File → Open** y selecciona el archivo `.owl`.
4. En **Classes**, revisa `Evento → Concierto → ConciertoAnunciado` y `Persona → Usuario → Cliente/Administrador`.
5. En **Object properties**, inspecciona `tieneBoleto`, `perteneceAConcierto`, `esInterpretadoPor`, `tieneParticipante` y `realizaCompra`. Revisa dominio, rango, inversas y subpropiedades.
6. En **Data properties**, revisa `precio` como decimal, `disponibles` como entero y `proximamente` como booleano. Las propiedades de perfil se describen en la TBox, sin valores privados en el archivo exportado.
7. En **Individuals**, selecciona un concierto, un boleto y una cuenta anonimizada de la exportación académica. El archivo TBox solo no contiene individuos de aplicación.
8. Selecciona un razonador compatible, por ejemplo **HermiT**, y ejecuta **Start reasoner**. Inspecciona los tipos inferidos y las relaciones inversas. HermiT es una herramienta de evaluación externa; la aplicación continúa utilizando owlrl OWL 2 RL + RDFS.
9. Comprueba que un `Concierto` aparece también como `Evento`, que una cuenta `Cliente` aparece como `Usuario` y `Persona`, que el boleto obtiene `perteneceAConcierto`, y que un concierto con `proximamente true` se clasifica como `ConciertoAnunciado`.
10. En una copia de evaluación, cambia el booleano del anuncio a falso, sincroniza el razonador y comprueba que desaparece la clasificación anunciada. No modifiques el archivo operativo privado para esta prueba.

## Estado de validación

Las comprobaciones automatizadas cargan RDF/XML con RDFLib, verifican clases, propiedades, dominios, rangos y restricciones, y demuestran inferencias con owlrl. **No se ha realizado una validación visual en Protégé en este entorno.** El procedimiento anterior queda pendiente de ejecución en una instalación de escritorio de Protégé. No se afirma una evaluación visual o una ejecución de HermiT que no se haya realizado.

OWL-RL es un perfil basado en reglas de OWL 2 y no cubre toda la expresividad ni todas las tareas de OWL 2 DL. La ontología evita restricciones ajenas al perfil utilizado. Las validaciones de compra e inventario siguen siendo reglas operativas de mundo cerrado y no deben confundirse con consistencia bajo mundo abierto.
