# Verificación manual en Protégé

La aplicación ejecuta HermiT por su cuenta. Protégé solo se requiere para inspección académica manual. No se instaló ni se abrió gráficamente durante la implementación.

1. Ejecutar `npm run semantic:reason`. Comprobar estado consistente y `unsatisfiableClasses: []`.
2. Abrir Protégé Desktop y elegir **File → Open**, seleccionando `semantic/generated/knowledge-base.owl`. También puede descargarse OWL con individuos desde el explorador. Es un archivo autocontenido sin imports remotos y contiene los hechos explícitos, no las clases definidas ya afirmadas.
3. En **Active Ontology**, comprobar IRI `http://sonora.local/conciertos`, versión 2.0.0, etiquetas y comentario. La URI de vocabulario termina en `#`.
4. En **Entities → Classes**, examinar **Class Hierarchy** declarada. Deben verse Concierto bajo Evento y Comprador bajo Persona. Inspeccionar las equivalencias de BoletoVIP, BoletoEconomico y ConciertoAccesible.
5. En **Object Properties**, revisar dominio, rango, característica Functional e inversas. En **Data Properties**, revisar tipos numéricos, fechaHoraEvento y dominios unión de id/nombre.
6. En **Individuals**, revisar los conciertos y compras con UUID, las ofertas por concierto/tipo y compradores con seudónimo. No deben aparecer correo, teléfono o nombre real de comprador. General y VIP deben constar como diferentes.
7. Elegir **Reasoner → HermiT** y **Start reasoner**. Los nombres exactos de menús pueden variar según la instalación. Si HermiT no está instalado como complemento, instalarlo con el gestor de complementos de Protégé antes de esta verificación manual.
8. Inspeccionar **Class Hierarchy Inferred**: las clases especializadas deben quedar bajo sus clases base. Consultar los individuos inferidos de ConciertoConVIP y BoletoDisponible.
9. Activar la pestaña **DL Query** desde la configuración de pestañas si no aparece. Ejecutar las expresiones siguientes marcando **Instances**. Revisar que las tres primeras preguntas difieren de simplemente leer tipos explícitos:

```text
BoletoVIP
BoletoDisponible
BoletoEconomico
ConciertoConVIP
ConciertoConDisponibilidad
ConciertoAccesible
CompraVIP
CompradorVIP
Concierto and ofrece some (BoletoEconomico and BoletoDisponible)
```

10. Comprobar que no existe aviso de inconsistencia y que ninguna clase del dominio queda bajo `owl:Nothing`. No introducir los casos contradictorios de pruebas en el archivo principal.
11. Si está instalado **OntoGraf**, activar su pestaña, seleccionar Concierto y expandir relaciones e individuos. Este complemento es opcional; la aplicación proporciona su propio grafo Cytoscape conectado a RDF.
12. Si está instalado un complemento SPARQL compatible, cargar una consulta de `semantic/queries/`. Algunos complementos consultan solo afirmaciones y no materializan las clasificaciones del razonador. Para una comparación reproducible usar el explorador SONORA con los grafos explícito y completo; no interpretar una limitación del complemento como fallo de HermiT.

## Evidencias de presentación

Capturar Active Ontology con IRI/versión; equivalencia de ConciertoAccesible; Object Properties con inverseOf; individuo VIP antes de clasificar; jerarquía inferida; DL Query de CompraVIP y CompradorVIP; reporte de consistencia; y comparación PC11 en SONORA. Mostrar la misma consulta antes/después y los conteos reales.

No confundir `knowledge-base.owl` (afirmado) con `full.ttl` (afirmado + materialización). Abrir solo `sonora.owl` muestra el modelo y General/VIP, sin los conciertos del XML. Las capturas de Protégé siguen pendientes de realización manual.
