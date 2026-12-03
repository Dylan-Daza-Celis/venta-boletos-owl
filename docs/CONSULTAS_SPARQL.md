# Preguntas de competencia y resultados SPARQL

Las consultas siguientes se ejecutaron con RDFLib sobre los datos reales, sin reformularlas entre grafos. Los conteos corresponden a resultados SELECT, a tripletas CONSTRUCT y a una respuesta booleana en ASK. Un agregado puede producir una fila aunque sus datos de entrada estén vacíos.

Ejecución del razonador: `2026-12-03T04:13:47.384961+00:00`. HermiT `1.3.8.1099`. Datos SHA-256: `00106a41e6c1657fb5b6ddadc1274a8688d18bae3d16e9f0e983463cedbf9f45`.

El grafo explícito contiene TBox y ABox; el inferido contiene únicamente nuevas consecuencias, por lo que no incluye automáticamente nombres, precios u otros literales explícitos. El completo une ambos. Las clases definidas no se afirman en la transformación.

| Pregunta | Explícito | Inferencias | Completo |
|---|---:|---:|---:|
| PC01 | 3 | 0 | 3 |
| PC02 | 3 | 0 | 3 |
| PC03 | 3 | 0 | 3 |
| PC04 | 2 | 0 | 2 |
| PC05 | 6 | 0 | 6 |
| PC06 | 0 | 3 | 3 |
| PC07 | 0 | 3 | 3 |
| PC08 | 0 | 6 | 6 |
| PC09 | 0 | 0 | 0 |
| PC10 | 0 | 3 | 3 |
| PC11 | 0 | 3 | 3 |
| PC12 | 0 | 3 | 3 |
| PC13 | 0 | 2 | 2 |
| PC14 | 3 | 1 | 3 |
| PC15 | 1 | 1 | 1 |
| PC16 | 0 | 3 | 3 |
| PC17 | 0 | 1 | 1 |
| PC18 | 0 | 1 | 1 |
| PC19 | 3 | 0 | 3 |
| PC20 | 5 | 0 | 5 |
| PC21 | 2 | 0 | 2 |
| PC22 | 0 | 0 | 1 |
| PC23 | false | true | true |
| PC24 | 0 | 3 | 3 |

## Interpretación de los datos originales

Hay tres conciertos y seis ofertas. Los tres conciertos tienen VIP y disponibilidad; YEM y Los Guapos satisfacen ConciertoAccesible. Tres ofertas son económicas: General de YEM (1000 MXN) y ambas de Los Guapos (67 MXN). No hay ofertas agotadas. La compra original suma dos entradas VIP de YEM; su compra y comprador se clasifican mediante los axiomas encadenados. No se ha vuelto a descontar esa compra durante la migración.

PC04 fija GNP como ejemplo de parámetro: se puede editar el literal de recinto en el editor. PC14 usa OPTIONAL y COALESCE para conservar conciertos con cero ventas registradas. Los importes son precios actuales de ofertas, no ingresos históricos. PC21 expresa ausencia en este snapshot mediante MINUS, no negación lógica bajo mundo abierto.

## Consultas ejecutables

### PC01. ¿Qué conciertos existen?

Archivo: `semantic/queries/PC01.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?concierto ?nombre WHERE { ?concierto a s:Concierto ; s:nombre ?nombre . } ORDER BY ?nombre
```

| concierto | nombre |
|---|---|
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 | CAPUAVENTURES |
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 | Los Guapos |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 | YEM |

### PC02. ¿Qué artistas participan en cada concierto?

Archivo: `semantic/queries/PC02.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT ?concierto ?artista ?nombreArtista WHERE { ?concierto a s:Concierto ; s:tieneArtista ?artista . ?artista s:nombre ?nombreArtista . } ORDER BY ?nombreArtista
```

| concierto | artista | nombreArtista |
|---|---|---|
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 | s:artista-5a7c452c0f5ec632d298282214a82005 | Mateo Yo Guapo |
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 | s:artista-ab9fc407122a1bf26d8c9ece9676796d | Nieto de Capulina |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 | s:artista-5e1dfa0a3f6f6e2a0ae89c52a97f4ced | morat |

### PC03. ¿En qué recintos se realizan los conciertos?

Archivo: `semantic/queries/PC03.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT ?concierto ?recinto ?nombreRecinto WHERE { ?concierto a s:Concierto ; s:seRealizaEn ?recinto . ?recinto s:nombre ?nombreRecinto . }
```

| concierto | recinto | nombreRecinto |
|---|---|---|
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 | s:recinto-e67be79550661604d9b9c646911c80d7 | CU |
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 | s:recinto-8639406e93a85ddde34f6507c6216a10 | GNP |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 | s:recinto-8639406e93a85ddde34f6507c6216a10 | GNP |

### PC04. ¿Qué conciertos se realizan en GNP? (recinto editable)

Archivo: `semantic/queries/PC04.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT ?concierto ?nombre WHERE { ?concierto s:nombre ?nombre ; s:seRealizaEn ?recinto . ?recinto s:nombre ?lugar . FILTER(LCASE(?lugar) = LCASE("GNP")) } ORDER BY ?nombre
```

| concierto | nombre |
|---|---|
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 | Los Guapos |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 | YEM |

### PC05. ¿Qué boletos corresponden a cada concierto?

Archivo: `semantic/queries/PC05.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT ?concierto ?boleto ?tipo ?precio WHERE { ?concierto s:ofrece ?boleto . ?boleto s:tieneTipo ?tipo ; s:precio ?precio . } ORDER BY ?concierto ?tipo
```

| concierto | boleto | tipo | precio |
|---|---|---|---|
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 | s:boleto-7e89e73e-e995-45be-be55-226001dd3288-General | s:General | 6700.0 |
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 | s:boleto-7e89e73e-e995-45be-be55-226001dd3288-VIP | s:VIP | 6700.0 |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 | s:boleto-878e6df8-b27b-4beb-8390-0bc056b32087-General | s:General | 1000.0 |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 | s:boleto-878e6df8-b27b-4beb-8390-0bc056b32087-VIP | s:VIP | 3000.0 |
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 | s:boleto-d937bc11-6db2-4377-8363-759eed44ded3-General | s:General | 67.0 |
Primeras cinco filas de 6.

### PC06. ¿Qué boletos son VIP?

Archivo: `semantic/queries/PC06.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?boleto WHERE { ?boleto a s:BoletoVIP . }
```

| boleto |
|---|
| s:boleto-7e89e73e-e995-45be-be55-226001dd3288-VIP |
| s:boleto-d937bc11-6db2-4377-8363-759eed44ded3-VIP |
| s:boleto-878e6df8-b27b-4beb-8390-0bc056b32087-VIP |

### PC07. ¿Qué boletos son generales?

Archivo: `semantic/queries/PC07.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?boleto WHERE { ?boleto a s:BoletoGeneral . }
```

| boleto |
|---|
| s:boleto-7e89e73e-e995-45be-be55-226001dd3288-General |
| s:boleto-878e6df8-b27b-4beb-8390-0bc056b32087-General |
| s:boleto-d937bc11-6db2-4377-8363-759eed44ded3-General |

### PC08. ¿Qué boletos están disponibles?

Archivo: `semantic/queries/PC08.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?boleto WHERE { ?boleto a s:BoletoDisponible . }
```

| boleto |
|---|
| s:boleto-7e89e73e-e995-45be-be55-226001dd3288-General |
| s:boleto-7e89e73e-e995-45be-be55-226001dd3288-VIP |
| s:boleto-878e6df8-b27b-4beb-8390-0bc056b32087-General |
| s:boleto-d937bc11-6db2-4377-8363-759eed44ded3-General |
| s:boleto-d937bc11-6db2-4377-8363-759eed44ded3-VIP |
Primeras cinco filas de 6.

### PC09. ¿Qué boletos están agotados?

Archivo: `semantic/queries/PC09.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?boleto WHERE { ?boleto a s:BoletoAgotado . }
```

Resultado real: ninguna fila.

### PC10. ¿Qué boletos son económicos?

Archivo: `semantic/queries/PC10.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?boleto WHERE { ?boleto a s:BoletoEconomico . }
```

| boleto |
|---|
| s:boleto-878e6df8-b27b-4beb-8390-0bc056b32087-General |
| s:boleto-d937bc11-6db2-4377-8363-759eed44ded3-General |
| s:boleto-d937bc11-6db2-4377-8363-759eed44ded3-VIP |

### PC11. ¿Qué conciertos ofrecen boletos VIP?

Archivo: `semantic/queries/PC11.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?concierto WHERE { ?concierto a s:ConciertoConVIP . }
```

| concierto |
|---|
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 |
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 |

### PC12. ¿Qué conciertos tienen disponibilidad?

Archivo: `semantic/queries/PC12.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?concierto WHERE { ?concierto a s:ConciertoConDisponibilidad . }
```

| concierto |
|---|
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 |
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 |

### PC13. ¿Qué conciertos tienen boletos económicos disponibles?

Archivo: `semantic/queries/PC13.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?concierto WHERE { ?concierto a s:ConciertoAccesible . }
```

| concierto |
|---|
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 |

### PC14. ¿Cuántos boletos se han vendido por concierto?

Archivo: `semantic/queries/PC14.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT ?concierto (COALESCE(SUM(?cantidad),0) AS ?vendidos) WHERE {
  ?concierto a s:Concierto . OPTIONAL { ?compra s:correspondeA ?concierto ; s:cantidad ?cantidad . }
} GROUP BY ?concierto ORDER BY DESC(?vendidos)
```

| concierto | vendidos |
|---|---|
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 | 2 |
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 | 0 |
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 | 0 |

### PC15. ¿Cuál es el precio promedio de los boletos?

Archivo: `semantic/queries/PC15.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT (AVG(?precio) AS ?promedio) WHERE { ?boleto a s:Boleto ; s:precio ?precio . }
```

| promedio |
|---|
| 2922.333333333333333333333333 |

### PC16. ¿Qué artistas tienen conciertos mediante relaciones inversas?

Archivo: `semantic/queries/PC16.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?artista ?concierto WHERE { ?artista a s:ArtistaConConciertos ; s:participaEn ?concierto . }
```

| artista | concierto |
|---|---|
| s:artista-5a7c452c0f5ec632d298282214a82005 | s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 |
| s:artista-5e1dfa0a3f6f6e2a0ae89c52a97f4ced | s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 |
| s:artista-ab9fc407122a1bf26d8c9ece9676796d | s:concierto-7e89e73e-e995-45be-be55-226001dd3288 |

### PC17. ¿Qué compras son CompraVIP?

Archivo: `semantic/queries/PC17.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?compra WHERE { ?compra a s:CompraVIP . }
```

| compra |
|---|
| s:compra-718a6176-0d53-476a-aa7e-5d251b9010e0 |

### PC18. ¿Qué compradores son CompradorVIP?

Archivo: `semantic/queries/PC18.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?comprador WHERE { ?comprador a s:CompradorVIP . }
```

| comprador |
|---|
| s:comprador-df40dec6cfa500538265e78663363f5ec66c5052a4ba31f4b6319cd381175e56 |

### PC19. Estadísticas de ofertas por concierto

Archivo: `semantic/queries/PC19.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT ?concierto (COUNT(DISTINCT ?boleto) AS ?ofertas) (MIN(?precio) AS ?minimo) (MAX(?precio) AS ?maximo)
WHERE { ?concierto s:ofrece ?boleto . ?boleto s:precio ?precio . }
GROUP BY ?concierto HAVING(COUNT(?boleto) >= 1) ORDER BY ?minimo LIMIT 50
```

| concierto | ofertas | minimo | maximo |
|---|---|---|---|
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 | 2 | 67.0 | 67.0 |
| s:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 | 2 | 1000.0 | 3000.0 |
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 | 2 | 6700.0 | 6700.0 |

### PC20. Directorio de artistas y recintos (UNION)

Archivo: `semantic/queries/PC20.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?entidad ?nombre ?categoria WHERE {
  { ?entidad a s:Artista . BIND("Artista" AS ?categoria) } UNION { ?entidad a s:Recinto . BIND("Recinto" AS ?categoria) }
  ?entidad s:nombre ?nombre .
} ORDER BY ?categoria ?nombre
```

| entidad | nombre | categoria |
|---|---|---|
| s:artista-5a7c452c0f5ec632d298282214a82005 | Mateo Yo Guapo | Artista |
| s:artista-ab9fc407122a1bf26d8c9ece9676796d | Nieto de Capulina | Artista |
| s:artista-5e1dfa0a3f6f6e2a0ae89c52a97f4ced | morat | Artista |
| s:recinto-e67be79550661604d9b9c646911c80d7 | CU | Recinto |
| s:recinto-8639406e93a85ddde34f6507c6216a10 | GNP | Recinto |

### PC21. Conciertos sin compras registradas (MINUS)

Archivo: `semantic/queries/PC21.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT ?concierto WHERE { ?concierto a s:Concierto . MINUS { ?compra s:correspondeA ?concierto . } }
```

| concierto |
|---|
| s:concierto-7e89e73e-e995-45be-be55-226001dd3288 |
| s:concierto-d937bc11-6db2-4377-8363-759eed44ded3 |

### PC22. Compradores y artistas (rutas y subconsulta)

Archivo: `semantic/queries/PC22.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
SELECT DISTINCT ?comprador ?artista WHERE {
  { SELECT DISTINCT ?comprador WHERE { ?comprador a s:Comprador . } LIMIT 100 }
  ?comprador s:realizaCompra/s:correspondeA/s:tieneArtista ?artista .
}
```

| comprador | artista |
|---|---|
| s:comprador-df40dec6cfa500538265e78663363f5ec66c5052a4ba31f4b6319cd381175e56 | s:artista-5e1dfa0a3f6f6e2a0ae89c52a97f4ced |

### PC23. ¿Existe algún concierto accesible? (ASK)

Archivo: `semantic/queries/PC23.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
ASK WHERE { ?concierto a s:ConciertoAccesible . }
```

Resultado real: `true`.

### PC24. Vista artista–concierto (CONSTRUCT)

Archivo: `semantic/queries/PC24.rq`. Grafo principal: completo razonado.

```sparql
PREFIX s: <http://sonora.local/conciertos#>
CONSTRUCT { ?artista s:participaEn ?concierto . } WHERE { ?artista s:participaEn ?concierto . }
```

Resultado real: 3 tripletas.

```turtle
@prefix ns1: <http://sonora.local/conciertos#> .

ns1:artista-5a7c452c0f5ec632d298282214a82005 ns1:participaEn ns1:concierto-d937bc11-6db2-4377-8363-759eed44ded3 .

ns1:artista-5e1dfa0a3f6f6e2a0ae89c52a97f4ced ns1:participaEn ns1:concierto-878e6df8-b27b-4beb-8390-0bc056b32087 .

ns1:artista-ab9fc407122a1bf26d8c9ece9676796d ns1:participaEn ns1:concierto-7e89e73e-e995-45be-be55-226001dd3288 .
```

## Cobertura de SPARQL 1.1

| Construcción | Ejemplo |
|---|---|
| SELECT, DISTINCT, WHERE, ORDER BY | PC01 |
| FILTER | PC04 |
| OPTIONAL, SUM, GROUP BY | PC14 |
| AVG | PC15 |
| COUNT, MIN, MAX, HAVING, LIMIT | PC19 |
| UNION, BIND | PC20 |
| MINUS | PC21 |
| Rutas de propiedades y subconsulta | PC22 |
| ASK | PC23 |
| CONSTRUCT | PC24 |

La prueba automatizada evalúa las 24 consultas con resultados esperados sobre `tests/fixture.xml`; no se limita a comprobar que la sintaxis sea válida. PC11 también se ejecuta sobre los tres grafos y muestra 0/1/1 en ese conjunto controlado. La API limita salidas y bloquea operaciones de actualización, federación y cargas externas mediante el árbol sintáctico y aislamiento de red.

Para regenerar esta evidencia después de cambiar datos: `npm run semantic:reason`, seguido de `.\.venv\Scripts\python.exe scripts/query-evidence.py`.
