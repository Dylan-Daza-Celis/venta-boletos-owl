# Axiomas OWL de SONORA

Notación: `≡` equivalencia, `⊓` intersección, `∃r.C` existencia, `∀r.C` universal, `{a}` nominal y `⊑` subsunción. Los números de axioma son referencias de esta documentación; no se presentan como explicaciones calculadas por HermiT. Las clases definidas no se afirman en la ABox.

## A1 · Boleto VIP

Una oferta es VIP si es Boleto y tiene tipo VIP.

```text
BoletoVIP EquivalentTo: Boleto and (tieneTipo value VIP)
BoletoVIP ≡ Boleto ⊓ ∃tieneTipo.{VIP}
```

Resultado: la oferta VIP de YEM se clasifica como BoletoVIP; el precio 3000 no interviene.

## A2 · Boleto general

```text
BoletoGeneral EquivalentTo: Boleto and (tieneTipo value General)
BoletoGeneral ≡ Boleto ⊓ ∃tieneTipo.{General}
```

Resultado: la oferta General de YEM pertenece a BoletoGeneral, a partir del nominal General.

## A3 · Boleto disponible

Una oferta tiene alguna disponibilidad entera mayor o igual a uno.

```text
BoletoDisponible EquivalentTo: Boleto and (disponibles some xsd:integer[>= 1])
BoletoDisponible ≡ Boleto ⊓ ∃disponibles.integer[≥1]
```

Resultado: General de YEM con 5 y VIP con 1 están disponibles. HermiT comprueba la faceta sobre literales numéricos, no un filtro SPARQL que construya la clasificación.

## A4 · Boleto agotado

```text
BoletoAgotado EquivalentTo: Boleto and (disponibles value 0)
BoletoAgotado ≡ Boleto ⊓ ∃disponibles.{0}
```

Resultado: el conjunto original no tiene ofertas agotadas. Las pruebas llevan una oferta temporal a 0 y verifican esta clasificación.

## A5 · Boleto económico

```text
BoletoEconomico EquivalentTo: Boleto and (precio some xsd:decimal[<= 1000])
BoletoEconomico ≡ Boleto ⊓ ∃precio.decimal[≤1000]
```

Resultado: General de YEM, a 1000, y ambas ofertas de Los Guapos, a 67, son económicas. 1000 MXN es el umbral académico del modelo, no una afirmación universal sobre asequibilidad. Se cambia en la faceta OWL, no en filtros del navegador.

## A6 · Concierto con VIP

```text
ConciertoConVIP EquivalentTo: Concierto and (ofrece some BoletoVIP)
ConciertoConVIP ≡ Concierto ⊓ ∃ofrece.BoletoVIP
```

Resultado: los tres conciertos originales se clasifican; la misma PC11 devuelve cero sobre el explícito y tres sobre el razonado.

## A7 · Concierto con disponibilidad

```text
ConciertoConDisponibilidad EquivalentTo: Concierto and (ofrece some BoletoDisponible)
ConciertoConDisponibilidad ≡ Concierto ⊓ ∃ofrece.BoletoDisponible
```

Resultado: los tres conciertos tienen al menos una oferta disponible. Al agotar todas las ofertas de un concierto temporal deja de aparecer esta clasificación en la nueva materialización. No aparecer no equivale a inferir su complemento bajo mundo abierto.

## A8 · Concierto accesible

```text
ConciertoAccesible EquivalentTo: Concierto and (ofrece some (BoletoEconomico and BoletoDisponible))
ConciertoAccesible ≡ Concierto ⊓ ∃ofrece.(BoletoEconomico ⊓ BoletoDisponible)
```

Resultado: YEM y Los Guapos. La conjunción exige **la misma oferta** económica y disponible; una oferta barata agotada y otra cara disponible no bastan. No describe accesibilidad física.

## A9 · Artista con conciertos

```text
ArtistaConConciertos EquivalentTo: Artista and (participaEn some Concierto)
ArtistaConConciertos ≡ Artista ⊓ ∃participaEn.Concierto
```

Resultado: morat, Nieto de Capulina y Mateo Yo Guapo. La transformación afirma tieneArtista; el axioma inverso proporciona participaEn.

## A10 · Compra VIP

```text
CompraVIP EquivalentTo: Compra and (incluye some BoletoVIP)
CompraVIP ≡ Compra ⊓ ∃incluye.BoletoVIP
```

Resultado: la compra original que incluye la oferta VIP de YEM se clasifica sin afirmar CompraVIP manualmente.

## A11 · Comprador VIP

```text
CompradorVIP EquivalentTo: Comprador and (realizaCompra some CompraVIP)
CompradorVIP ≡ Comprador ⊓ ∃realizaCompra.CompraVIP
```

Resultado: el comprador seudonimizado de esa compra es CompradorVIP. Se encadenan tipo de oferta → BoletoVIP → CompraVIP → CompradorVIP, utilizando la inversa de realizadaPor.

## A12 · Cardinalidades

```text
Compra SubClassOf: correspondeA exactly 1, realizadaPor exactly 1, incluye exactly 1
Boleto SubClassOf: perteneceAConcierto exactly 1, tieneTipo exactly 1, precio exactly 1, disponibles exactly 1
Concierto SubClassOf: ofrece min 1
```

Formalmente, `Compra ⊑ (=1 correspondeA.⊤) ⊓ (=1 realizadaPor.⊤) ⊓ (=1 incluye.⊤)`; análogamente para Boleto. En restricciones de datos se entiende la cardinalidad sobre valores del datatype. `Concierto ⊑ (≥1 ofrece.⊤)`. En RDF se usan `owl:Restriction`, `owl:onProperty`, `owl:cardinality` y `owl:minCardinality`, con cardinalidades `xsd:nonNegativeInteger`. Los rangos se declaran aparte.

Resultado: dos realizadasPor pueden denotar una misma persona; si los objetos son explícitamente diferentes hay inconsistencia. No encontrar un comprador explícito no viola por sí solo OWL: el test de mundo abierto verifica un relleno no nombrado posible. La capa operativa exige datos completos antes de guardarlos.

## A13 · Universal

```text
Concierto SubClassOf: ofrece only Boleto
Concierto ⊑ ∀ofrece.Boleto
```

Cada objeto relacionado por ofrece debe ser Boleto. Se expresa con `owl:allValuesFrom`. Junto con el existencial mínimo, un concierto debe ofrecer al menos algo del tipo indicado. El universal aislado sería vacuamente verdadero sin relaciones ofrece.

## A14 · Inversas

```text
tieneArtista InverseOf participaEn
seRealizaEn InverseOf alberga
ofrece InverseOf perteneceAConcierto
correspondeA InverseOf tieneCompra
incluye InverseOf estaIncluidoEn
realizadaPor InverseOf realizaCompra
```

Para cada pareja `r,s`: `∀x∀y (r(x,y) ↔ s(y,x))`. Ejemplo: `tieneArtista(YEM,morat)` implica `participaEn(morat,YEM)`. Las inversas no se escriben durante el mapeo XML. Las consultas PC16 y PC22 verifican su presencia materializada.

## A15 · Funcionalidad

Son funcionales tieneTipo, realizadaPor, correspondeA, incluye, perteneceAConcierto y seRealizaEn. Para cada `r`: `∀x∀y∀z (r(x,y) ∧ r(x,z) → y=z)`. Todas las propiedades de datos son funcionales en el modelo actual. Dos valores distintos de disponibles son inconsistentes; el test añade temporalmente 0 a una oferta que ya tiene 2.

## A16 · Disjunción y diferencia

```text
DisjointClasses: BoletoGeneral, BoletoVIP
DisjointClasses: BoletoDisponible, BoletoAgotado
DisjointClasses: Concierto, Compra
DisjointClasses: Concierto, Boleto
DisjointClasses: Persona, Boleto
DifferentIndividuals: General, VIP
```

Para cada pareja de clases `C,D`: `C ⊓ D ⊑ ⊥`; para los tipos `General ≠ VIP`. Un individuo temporal simultáneamente Concierto y Compra hace la ontología inconsistente. La ontología principal nunca recibe ese caso de prueba. BoletoVIP y BoletoEconomico se permiten simultáneamente.

## A17 · Jerarquía y dominios/rangos

```text
Concierto SubClassOf Evento
Comprador SubClassOf Persona
```

`Concierto ⊑ Evento`, `Comprador ⊑ Persona`. Dominio de una propiedad `r` en C: `∃r.⊤ ⊑ C`; rango D: `⊤ ⊑ ∀r.D`. Los dominios compuestos de id/nombre usan una unión OWL explícita. El resultado esperado incluye `YEM rdf:type Evento` y comprador `rdf:type Persona` en el grafo de nuevas inferencias.
