"""Construcción reproducible de la TBox. El archivo sonora.owl es el modelo en ejecución."""
from pathlib import Path
from rdflib import Graph, Namespace, URIRef, BNode, Literal
from rdflib.namespace import RDF, RDFS, OWL, XSD, DCTERMS
from rdflib.collection import Collection

S = Namespace('http://sonora.local/conciertos#')
ONTOLOGY = URIRef('http://sonora.local/conciertos')
CLASSES = {
    'Evento': 'Suceso organizado.', 'Concierto': 'Evento musical con una o más ofertas de boleto.',
    'Artista': 'Artista o agrupación identificada por su nombre normalizado.',
    'Recinto': 'Lugar de un concierto.', 'Persona': 'Persona del dominio.',
    'Comprador': 'Persona seudonimizada que realiza compras.', 'Compra': 'Registro de adquisición de una oferta.',
    'Boleto': 'Oferta por concierto y tipo; no representa cada entrada física.',
    'TipoBoleto': 'Categoría de una oferta de boleto.',
    'BoletoGeneral': 'Oferta cuyo tipo es General.', 'BoletoVIP': 'Oferta cuyo tipo es VIP.',
    'BoletoDisponible': 'Oferta con al menos una existencia restante.',
    'BoletoAgotado': 'Oferta con cero existencias restantes.',
    'BoletoEconomico': 'Oferta con precio de hasta 1000 MXN, criterio académico.',
    'ConciertoConVIP': 'Concierto que ofrece al menos un boleto VIP.',
    'ConciertoConDisponibilidad': 'Concierto con al menos una oferta disponible.',
    'ConciertoAccesible': 'Accesible exclusivamente por precio y disponibilidad; no accesibilidad física.',
    'ArtistaConConciertos': 'Artista que participa en algún concierto.',
    'CompraVIP': 'Compra que incluye una oferta VIP.',
    'CompradorVIP': 'Comprador que realiza al menos una compra VIP.'}
OBJECTS = {
    'tieneArtista': ('Concierto', 'Artista', 'participaEn'),
    'participaEn': ('Artista', 'Concierto', None),
    'seRealizaEn': ('Concierto', 'Recinto', 'alberga'), 'alberga': ('Recinto', 'Concierto', None),
    'ofrece': ('Concierto', 'Boleto', 'perteneceAConcierto'),
    'perteneceAConcierto': ('Boleto', 'Concierto', None),
    'correspondeA': ('Compra', 'Concierto', 'tieneCompra'), 'tieneCompra': ('Concierto', 'Compra', None),
    'incluye': ('Compra', 'Boleto', 'estaIncluidoEn'), 'estaIncluidoEn': ('Boleto', 'Compra', None),
    'realizadaPor': ('Compra', 'Comprador', 'realizaCompra'), 'realizaCompra': ('Comprador', 'Compra', None),
    'tieneTipo': ('Boleto', 'TipoBoleto', None)}
DATA = {
    'id': (['Evento', 'Artista', 'Recinto', 'Persona', 'Compra', 'Boleto', 'TipoBoleto'], XSD.string),
    'nombre': (['Evento', 'Artista', 'Recinto', 'Persona', 'TipoBoleto'], XSD.string),
    'descripcion': (['Concierto'], XSD.string), 'imagen': (['Concierto'], XSD.anyURI),
    'fechaHoraEvento': (['Concierto'], XSD.dateTime), 'precio': (['Boleto'], XSD.decimal),
    'disponibles': (['Boleto'], XSD.nonNegativeInteger), 'cantidad': (['Compra'], XSD.positiveInteger),
    'fechaCompra': (['Compra'], XSD.dateTime)}
DEFINED = list(CLASSES)[9:]

def create_model(destination: Path):
    g = Graph(); g.bind('s', S); g.bind('owl', OWL); g.bind('rdfs', RDFS)
    g.add((ONTOLOGY, RDF.type, OWL.Ontology))
    g.add((ONTOLOGY, OWL.versionIRI, URIRef(str(ONTOLOGY) + '/2.0.0')))
    g.add((ONTOLOGY, OWL.versionInfo, Literal('2.0.0')))
    g.add((ONTOLOGY, RDFS.label, Literal('SONORA: conciertos y compras', lang='es')))
    g.add((ONTOLOGY, RDFS.comment, Literal('Modelo OWL 2 DL. XML es la fuente operativa. Sin datos de contacto.', lang='es')))
    def seq(values):
        head = BNode(); Collection(g, head, values); return head
    def combination(predicate, values):
        node = BNode(); g.add((node, RDF.type, OWL.Class)); g.add((node, predicate, seq(values))); return node
    def restriction(prop, kind, value):
        node = BNode(); g.add((node, RDF.type, OWL.Restriction)); g.add((node, OWL.onProperty, S[prop]))
        g.add((node, kind, value)); return node
    def datatype(base, facet, value):
        node = BNode(); part = BNode(); g.add((node, RDF.type, RDFS.Datatype)); g.add((node, OWL.onDatatype, base))
        g.add((part, facet, value)); g.add((node, OWL.withRestrictions, seq([part]))); return node
    def define(name, parent, condition):
        g.add((S[name], OWL.equivalentClass, combination(OWL.intersectionOf, [S[parent], condition])))
    for name, comment in CLASSES.items():
        g.add((S[name], RDF.type, OWL.Class)); g.add((S[name], RDFS.label, Literal(name, lang='es')))
        g.add((S[name], RDFS.comment, Literal(comment, lang='es')))
    for child, parent in [('Concierto', 'Evento'), ('Comprador', 'Persona')]:
        g.add((S[child], RDFS.subClassOf, S[parent]))
    for name, (domain, ran, inverse) in OBJECTS.items():
        g.add((S[name], RDF.type, OWL.ObjectProperty)); g.add((S[name], RDFS.domain, S[domain])); g.add((S[name], RDFS.range, S[ran]))
        g.add((S[name], RDFS.label, Literal(name, lang='es')))
        g.add((S[name], RDFS.comment, Literal(f'Relaciona {domain} con {ran}.', lang='es')))
        if inverse: g.add((S[name], OWL.inverseOf, S[inverse]))
        if name in ['tieneTipo', 'realizadaPor', 'correspondeA', 'incluye', 'perteneceAConcierto', 'seRealizaEn']:
            g.add((S[name], RDF.type, OWL.FunctionalProperty))
    for name, (domains, ran) in DATA.items():
        domain = S[domains[0]] if len(domains) == 1 else combination(OWL.unionOf, [S[x] for x in domains])
        g.add((S[name], RDF.type, OWL.DatatypeProperty)); g.add((S[name], RDF.type, OWL.FunctionalProperty))
        g.add((S[name], RDFS.domain, domain)); g.add((S[name], RDFS.range, ran))
        g.add((S[name], RDFS.label, Literal(name, lang='es')))
        g.add((S[name], RDFS.comment, Literal(f'Valor único de {name}; rango {str(ran).split("#")[-1]}.', lang='es')))
    for name in ['General', 'VIP']:
        g.add((S[name], RDF.type, OWL.NamedIndividual)); g.add((S[name], RDF.type, S.TipoBoleto))
        g.add((S[name], S.nombre, Literal(name, datatype=XSD.string)))
    g.add((S.General, OWL.differentFrom, S.VIP))
    define('BoletoVIP', 'Boleto', restriction('tieneTipo', OWL.hasValue, S.VIP))
    define('BoletoGeneral', 'Boleto', restriction('tieneTipo', OWL.hasValue, S.General))
    define('BoletoDisponible', 'Boleto', restriction('disponibles', OWL.someValuesFrom, datatype(XSD.integer, XSD.minInclusive, Literal(1, datatype=XSD.integer))))
    define('BoletoAgotado', 'Boleto', restriction('disponibles', OWL.hasValue, Literal(0, datatype=XSD.integer)))
    define('BoletoEconomico', 'Boleto', restriction('precio', OWL.someValuesFrom, datatype(XSD.decimal, XSD.maxInclusive, Literal('1000', datatype=XSD.decimal))))
    for name, prop, target in [('ConciertoConVIP', 'ofrece', 'BoletoVIP'), ('ConciertoConDisponibilidad', 'ofrece', 'BoletoDisponible'),
            ('ArtistaConConciertos', 'participaEn', 'Concierto'), ('CompraVIP', 'incluye', 'BoletoVIP'), ('CompradorVIP', 'realizaCompra', 'CompraVIP')]:
        parent = 'Concierto' if name.startswith('Concierto') else {'ArtistaConConciertos': 'Artista', 'CompraVIP': 'Compra', 'CompradorVIP': 'Comprador'}[name]
        define(name, parent, restriction(prop, OWL.someValuesFrom, S[target]))
    define('ConciertoAccesible', 'Concierto', restriction('ofrece', OWL.someValuesFrom, combination(OWL.intersectionOf, [S.BoletoEconomico, S.BoletoDisponible])))
    for cls, prop in [('Compra', 'correspondeA'), ('Compra', 'realizadaPor'), ('Compra', 'incluye'), ('Boleto', 'perteneceAConcierto'),
            ('Boleto', 'tieneTipo'), ('Boleto', 'precio'), ('Boleto', 'disponibles')]:
        g.add((S[cls], RDFS.subClassOf, restriction(prop, OWL.cardinality, Literal(1, datatype=XSD.nonNegativeInteger))))
    g.add((S.Concierto, RDFS.subClassOf, restriction('ofrece', OWL.minCardinality, Literal(1, datatype=XSD.nonNegativeInteger))))
    g.add((S.Concierto, RDFS.subClassOf, restriction('ofrece', OWL.allValuesFrom, S.Boleto)))
    for a, b in [('BoletoGeneral', 'BoletoVIP'), ('BoletoDisponible', 'BoletoAgotado'), ('Concierto', 'Compra'), ('Concierto', 'Boleto'), ('Persona', 'Boleto')]:
        g.add((S[a], OWL.disjointWith, S[b]))
    g.serialize(destination, format='xml')
    return g

if __name__ == '__main__':
    create_model(Path(__file__).resolve().parents[1] / 'sonora.owl')
