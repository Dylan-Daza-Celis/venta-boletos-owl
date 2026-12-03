"""XML validado -> ABox seudonimizada y TBox sin clasificaciones artificiales."""
import hashlib
import hmac
import unicodedata
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote
from lxml import etree
from rdflib import Graph, Literal
from rdflib.namespace import RDF, OWL, XSD
from model import S

def normalize(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())

def load_xml(source, schema):
    parser = etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False)
    raw = Path(source).read_bytes()
    if b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
        raise ValueError('No se admiten DTD ni entidades XML.')
    root = etree.fromstring(raw, parser)
    etree.XMLSchema(etree.parse(str(schema), parser)).assertValid(root)
    ids = set(); concerts = {}
    for c in root.findall('./conciertos/concierto'):
        cid = c.get('id')
        if cid in ids: raise ValueError('UUID duplicado.')
        ids.add(cid); types = [t.findtext('tipo') for t in c.findall('./boletos/boleto')]
        if len(types) != len(set(types)): raise ValueError('Tipo de boleto duplicado.')
        concerts[cid] = types
    for p in root.findall('./compras/compra'):
        if p.get('id') in ids: raise ValueError('UUID duplicado.')
        ids.add(p.get('id'))
        if p.findtext('tipoBoleto') not in concerts.get(p.findtext('conciertoId'), []):
            raise ValueError('Compra con referencia inexistente.')
    return root

def identity_key(path):
    import os
    path = Path(path)
    try:
        with path.open('xb') as f: f.write(os.urandom(32))
    except FileExistsError: pass
    key = path.read_bytes()
    if len(key) < 32: raise ValueError('Clave de seudonimización inválida.')
    return key

def concert_iri(cid): return S['concierto-' + quote(cid, safe='')]
def ticket_iri(cid, kind): return S['boleto-' + quote(cid, safe='') + '-' + quote(kind, safe='')]

def build(source, schema, ontology, key):
    root = load_xml(source, schema)
    g = Graph().parse(str(ontology), format='xml'); g.bind('s', S)
    def person_id(prefix, value): return S[prefix + hashlib.sha256(normalize(value).encode()).hexdigest()[:32]]
    def individual(iri, cls):
        g.add((iri, RDF.type, OWL.NamedIndividual)); g.add((iri, RDF.type, S[cls]))
    def value(iri, prop, text, dtype=XSD.string):
        if text is not None: g.add((iri, S[prop], Literal(text, datatype=dtype, normalize=False)))
    for c in root.findall('./conciertos/concierto'):
        cid = c.get('id'); concert = concert_iri(cid); individual(concert, 'Concierto')
        value(concert, 'id', cid)
        for prop in ['nombre', 'descripcion', 'imagen']:
            value(concert, prop, c.findtext(prop), XSD.anyURI if prop == 'imagen' else XSD.string)
        hour = c.findtext('hora')
        if len(hour) == 5: hour += ':00'
        value(concert, 'fechaHoraEvento', c.findtext('fecha') + 'T' + hour, XSD.dateTime)
        for field, cls, prop, prefix in [('artista', 'Artista', 'tieneArtista', 'artista-'), ('lugar', 'Recinto', 'seRealizaEn', 'recinto-')]:
            name = c.findtext(field); entity = person_id(prefix, name); individual(entity, cls)
            # La primera grafía se conserva; una normalización no decide identidad real.
            if not list(g.objects(entity, S.nombre)): value(entity, 'nombre', name)
            g.add((concert, S[prop], entity))
        for t in c.findall('./boletos/boleto'):
            ticket = ticket_iri(cid, t.findtext('tipo')); individual(ticket, 'Boleto')
            g.add((concert, S.ofrece, ticket)); g.add((ticket, S.tieneTipo, S[t.findtext('tipo')]))
            value(ticket, 'precio', str(Decimal(t.findtext('precio'))), XSD.decimal)
            value(ticket, 'disponibles', t.findtext('disponibles'), XSD.nonNegativeInteger)
    for p in root.findall('./compras/compra'):
        pid = p.get('id'); purchase = S['compra-' + quote(pid, safe='')]; individual(purchase, 'Compra')
        pseudonym = hmac.new(key, normalize(p.findtext('correo')).encode(), hashlib.sha256).hexdigest()
        buyer = S['comprador-' + pseudonym]; individual(buyer, 'Comprador')
        value(buyer, 'nombre', 'Comprador ' + pseudonym[:12]); value(purchase, 'id', pid)
        value(purchase, 'cantidad', p.findtext('cantidad'), XSD.positiveInteger)
        value(purchase, 'fechaCompra', p.findtext('fechaCompra'), XSD.dateTime)
        cid = p.findtext('conciertoId')
        g.add((purchase, S.correspondeA, concert_iri(cid)))
        g.add((purchase, S.incluye, ticket_iri(cid, p.findtext('tipoBoleto'))))
        g.add((purchase, S.realizadaPor, buyer))
    return g
