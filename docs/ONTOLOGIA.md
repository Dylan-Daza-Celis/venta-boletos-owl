# Ontología SONORA

## Dominio, alcance y vocabulario

SONORA modela conciertos, sus artistas, recintos, ofertas General/VIP y compras. La ontología no modela asientos, pagos bancarios, capacidad original, identidades legales, géneros musicales ni accesibilidad física. No se inventan estos datos.

IRI de ontología: `http://sonora.local/conciertos`; vocabulario: `http://sonora.local/conciertos#`; versión: `2.0.0`, con `owl:versionIRI`. `semantic/sonora.owl` es RDF/XML; etiquetas y comentarios están en español. `model.py` permite reconstruir el modelo inicial, pero en ejecución se carga el archivo OWL y su umbral, no constantes de clasificación en JavaScript.

| Término | Definición |
|---|---|
| Evento | Suceso organizado |
| Concierto | Evento musical que ofrece al menos un boleto |
| Artista | Artista o agrupación del XML, sin asumir que el nombre prueba identidad real |
| Recinto | Lugar de realización del concierto |
| Persona | Superclase de compradores |
| Comprador | Persona seudonimizada vinculada a compras |
| Compra | Adquisición de una oferta por un comprador para un concierto |
| Boleto | Oferta por concierto y categoría, no una entrada física individual |
| TipoBoleto | Categoría; individuos General y VIP, explícitamente diferentes |
| BoletoGeneral / BoletoVIP | Ofertas clasificadas por su relación con General/VIP |
| BoletoDisponible / BoletoAgotado | Existencias positivas / cero |
| BoletoEconomico | Precio menor o igual a 1000 MXN |
| ConciertoConVIP | Ofrece alguna oferta VIP |
| ConciertoConDisponibilidad | Ofrece alguna oferta disponible |
| ConciertoAccesible | Ofrece una misma oferta económica y disponible |
| ArtistaConConciertos | Tiene participación en algún concierto |
| CompraVIP | Incluye alguna oferta VIP |
| CompradorVIP | Realiza alguna compra VIP |

Hay 20 clases: nueve base y once definidas. La ABox solo afirma las clases base; las definidas resultan de HermiT. `Concierto ⊑ Evento` y `Comprador ⊑ Persona` son explícitas. Las especializaciones se sitúan bajo sus clases base mediante las equivalencias, sin afirmar manualmente esa jerarquía ni la pertenencia de individuos.

```mermaid
classDiagram
Evento <|-- Concierto
Persona <|-- Comprador
Concierto <|-- ConciertoConVIP : inferido
Concierto <|-- ConciertoConDisponibilidad : inferido
Concierto <|-- ConciertoAccesible : inferido
Boleto <|-- BoletoGeneral : inferido
Boleto <|-- BoletoVIP : inferido
Boleto <|-- BoletoDisponible : inferido
Boleto <|-- BoletoAgotado : inferido
Boleto <|-- BoletoEconomico : inferido
Compra <|-- CompraVIP : inferido
Comprador <|-- CompradorVIP : inferido
Artista <|-- ArtistaConConciertos : inferido
Concierto --> Artista : tieneArtista
Concierto --> Recinto : seRealizaEn
Concierto --> Boleto : ofrece
Boleto --> TipoBoleto : tieneTipo
Compra --> Boleto : incluye
Compra --> Concierto : correspondeA
Compra --> Comprador : realizadaPor
```

## Propiedades de objeto

| Propiedad | Dominio | Rango | Inversa | Funcional |
|---|---|---|---|---|
| tieneArtista | Concierto | Artista | participaEn | No |
| participaEn | Artista | Concierto | tieneArtista | No |
| seRealizaEn | Concierto | Recinto | alberga | Sí |
| alberga | Recinto | Concierto | seRealizaEn | No |
| ofrece | Concierto | Boleto | perteneceAConcierto | No |
| perteneceAConcierto | Boleto | Concierto | ofrece | Sí |
| correspondeA | Compra | Concierto | tieneCompra | Sí |
| tieneCompra | Concierto | Compra | correspondeA | No |
| incluye | Compra | Boleto | estaIncluidoEn | Sí |
| estaIncluidoEn | Boleto | Compra | incluye | No |
| realizadaPor | Compra | Comprador | realizaCompra | Sí |
| realizaCompra | Comprador | Compra | realizadaPor | No |
| tieneTipo | Boleto | TipoBoleto | — | Sí |

Las seis parejas usan `owl:inverseOf`. En la transformación solo se afirman tieneArtista, seRealizaEn, ofrece, correspondeA, incluye, realizadaPor y tieneTipo. Las otras direcciones se extraen del mundo razonado. No hay propiedades simétricas o transitivas sin justificación.

## Propiedades de datos

Todas son funcionales en el dominio actual.

| Propiedad | Dominio | Rango |
|---|---|---|
| id | Evento ∪ Artista ∪ Recinto ∪ Persona ∪ Compra ∪ Boleto ∪ TipoBoleto | xsd:string |
| nombre | Evento ∪ Artista ∪ Recinto ∪ Persona ∪ TipoBoleto | xsd:string |
| descripcion | Concierto | xsd:string |
| imagen | Concierto | xsd:anyURI |
| fechaHoraEvento | Concierto | xsd:dateTime |
| precio | Boleto | xsd:decimal |
| disponibles | Boleto | xsd:nonNegativeInteger |
| cantidad | Compra | xsd:positiveInteger |
| fechaCompra | Compra | xsd:dateTime |

Los dominios compartidos se expresan con `owl:unionOf`, no varios dominios que provocarían intersección. Dominio/rango son axiomas de inferencia, no validadores de formularios. Fecha y hora se combinan sin añadir zona horaria; `22:00` se normaliza a `22:00:00` para XSD. Una fecha de compra que ya contiene `Z` la conserva. Precio usa decimal y el grafo explícito preserva los valores originales.

## Restricciones y axiomas

Compra: exactamente un correspondeA, realizadaPor e incluye. Boleto: exactamente un perteneceAConcierto, tieneTipo, precio y disponibles. Concierto: al menos un ofrece y `ofrece only Boleto`. Se usan restricciones OWL de cardinalidad no cualificada sobre propiedades con rango declarado. Todas las propiedades de objeto son simples, por lo que estas cardinalidades respetan las restricciones globales de OWL 2 DL.

Son disjuntas BoletoGeneral/BoletoVIP, BoletoDisponible/BoletoAgotado, Concierto/Compra, Concierto/Boleto y Persona/Boleto. VIP y Económico pueden coincidir: las dos ofertas de Los Guapos cuestan 67 MXN. El umbral económico es una elección académica centralizada en la faceta `xsd:maxInclusive` del axioma de BoletoEconomico en OWL. Accesible expresa solo precio y disponibilidad. Véase [AXIOMAS.md](AXIOMAS.md).

## Mapeo XML → OWL

| XML | Representación |
|---|---|
| concierto/@id | `s:concierto-<UUID>` y s:id |
| concierto/nombre, descripcion, imagen | Literales tipados |
| fecha + hora | fechaHoraEvento xsd:dateTime, sin zona ficticia |
| artista | Artista con nombre, conectado mediante tieneArtista |
| lugar | Recinto con nombre, conectado mediante seRealizaEn |
| boletos/boleto | `s:boleto-<UUID-concierto>-<tipo>`; ofrece, tieneTipo, precio y disponibles |
| compra/@id | `s:compra-<UUID>`; id, cantidad y fechaCompra |
| conciertoId | correspondeA al concierto existente |
| tipoBoleto | incluye a la oferta del concierto y tipo |
| correo | Solo como entrada privada del HMAC, nunca como literal ni hash sin clave |
| nombreComprador, telefono | Solo capa operativa; no se exportan |

Artistas y recintos usan NFKC, casefold y colapso de espacios, con SHA-256 de 128 bits en la IRI. Se conserva la primera grafía. No se eliminan acentos ni se agrupan alias; homónimos podrían fusionarse y variaciones no normalizadas podrían separarse. Resolver identidad real requeriría identificadores que el XML no proporciona. Las ofertas no dependen del precio ni del nombre visible. Comprador usa HMAC-SHA256 completo del correo normalizado con clave aleatoria local persistente. Cambiar correo cambia su identidad semántica; compartir correo fusiona compradores. Se documenta esta limitación en lugar de inventar un registro de personas.

`sonora.owl` separa conceptualmente TBox y ABox operativa. General/VIP son individuos del vocabulario incluidos en el modelo porque las definiciones usan `hasValue`; esto no mezcla los datos personales del XML en la TBox.

## Semántica y materialización

OWL aplica mundo abierto: ausencia de un hecho no prueba su negación. Una compra sin comprador explícito puede satisfacer una cardinalidad mediante un individuo no nombrado. No existe una suposición general de nombres únicos: dos IRIs pueden denotar el mismo individuo. Una propiedad funcional con dos compradores no provoca necesariamente inconsistencia; con `differentFrom` sí, como verifican las pruebas. General y VIP se declaran diferentes para evitar esa identificación.

Por ello XML/XSD y las reglas de negocio comprueban presencia, referencias, inventario y tipos sin duplicar. OWL comprueba consecuencias y coherencia lógica. Ninguna restricción OWL sustituye automáticamente a XSD o al control de existencias.

Después de `sync_reasoner(..., infer_property_values=True)` se extraen tipos nombrados con ancestros, relaciones de objeto de los accessors de Owlready2 (incluidas inversas) y subsunciones nombradas. Se sustraen los hechos explícitos y se conserva el grafo original por unión RDFLib. No se exportan todos los teoremas OWL, rellenos anónimos, igualdades, jerarquía de propiedades de datos ni explicaciones formales. El archivo de salida Java permite inspeccionar lo devuelto por HermiT; la relación inversa puede resolverse por el accessor de Owlready2 a partir de su axioma. Esto se declara explícitamente y se comprueba mediante SPARQL real.

Referencias consultadas: [OWL 2 Structural Specification](https://www.w3.org/TR/owl2-syntax/), [Owlready2: Reasoning](https://owlready2.readthedocs.io/en/latest/reasoning.html), [Cytoscape.js](https://js.cytoscape.org/). No había materiales académicos adicionales en el proyecto.
