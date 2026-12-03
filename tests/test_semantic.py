import json
import sys
import tempfile
import unittest
from pathlib import Path
from rdflib import Graph, Literal
from rdflib.namespace import RDF, OWL, XSD
from lxml import etree

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'semantic/engine'))
from model import S, CLASSES, OBJECTS, DATA, DEFINED
from build_graph import build, concert_iri, ticket_iri, identity_key, load_xml
from reasoner import run_reasoner
from query import execute, safe_query
from profile_check import check_profile

class SemanticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='sonora-semantic-')
        cls.dir=Path(cls.temp.name); cls.key=identity_key(cls.dir/'key')
        cls.asserted=build(ROOT/'tests/fixture.xml',ROOT/'schema/database.xsd',ROOT/'semantic/sonora.owl',cls.key)
        cls.kb=cls.dir/'kb.owl';cls.asserted.serialize(cls.kb,format='xml')
        cls.inferred,cls.duration,cls.unsat=run_reasoner(cls.asserted,cls.kb)
        cls.full=cls.asserted+cls.inferred
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def test_model_and_privacy(self):
        self.assertEqual(set(self.asserted.subjects(RDF.type,OWL.ObjectProperty)),{S[x] for x in OBJECTS})
        self.assertEqual(set(self.asserted.subjects(RDF.type,OWL.DatatypeProperty)),{S[x] for x in DATA})
        for name in CLASSES:self.assertIn((S[name],RDF.type,OWL.Class),self.asserted)
        for name in DEFINED:self.assertFalse(list(self.asserted.subjects(RDF.type,S[name])))
        raw=self.full.serialize(format='turtle')
        for private in ['privada@example.test','5555555555','Persona privada']:self.assertNotIn(private,raw)
        self.assertIn('2026-12-11T22:00:00',raw)
        self.assertNotIn('2026-12-11T22:00:00Z',raw)
        self.assertEqual(len(set(self.asserted.subjects(RDF.type,S.Artista))),1)
    def test_owl2_dl_profile(self):
        report=check_profile(self.kb)
        if not report['checked']:self.skipTest(report['message'])
        self.assertTrue(report['valid'],report['violations'])
    def test_real_reasoning_hierarchy_inverse_and_chain(self):
        c=concert_iri('11111111-1111-4111-8111-111111111111')
        self.assertGreater(self.duration,0);self.assertEqual(self.unsat,[])
        for name in ['Evento','ConciertoConVIP','ConciertoConDisponibilidad','ConciertoAccesible']:self.assertIn((c,RDF.type,S[name]),self.inferred)
        t=ticket_iri('11111111-1111-4111-8111-111111111111','General')
        for name in ['BoletoGeneral','BoletoDisponible','BoletoEconomico']:self.assertIn((t,RDF.type,S[name]),self.inferred)
        self.assertIn((t,S.perteneceAConcierto,c),self.inferred)
        for name in ['ArtistaConConciertos','CompraVIP','CompradorVIP']:self.assertTrue(list(self.inferred.subjects(RDF.type,S[name])))
        self.assertFalse(set(self.asserted)&set(self.inferred))
    def test_all_competency_results(self):
        expected=[2,2,2,2,3,1,2,2,1,1,1,1,1,2,1,2,1,1,2,2,1,1,1,2]
        for i,count in enumerate(expected,1):
            with self.subTest(query=i):
                result=execute(self.full,(ROOT/f'semantic/queries/PC{i:02}.rq').read_text(encoding='utf8'))
                self.assertEqual(result['count'],count)
                if i==14:self.assertEqual(sorted(int(row['vendidos']['value']) for row in result['rows']),[0,1])
                if i==15:self.assertAlmostEqual(float(result['rows'][0]['promedio']['value']),3500/3)
                if i==19:self.assertEqual(sorted(int(row['ofertas']['value']) for row in result['rows']),[1,2])
                if i==23:self.assertTrue(result['boolean'])
        text=(ROOT/'semantic/queries/PC11.rq').read_text()
        self.assertEqual(execute(self.asserted,text)['count'],0);self.assertEqual(execute(self.full,text)['count'],1)
        self.assertEqual(execute(self.inferred,text)['count'],1)
    def test_query_security_and_limits(self):
        forbidden=['INSERT DATA { <urn:a> <urn:b> <urn:c> }','DELETE WHERE { ?s ?p ?o }',
            'SELECT * WHERE { SERVICE <https://example.test/> { ?s ?p ?o } }',
            'SELECT * FROM <file:///secret> WHERE { ?s ?p ?o }',
            'SELECT * FROM NAMED <https://example.test> WHERE { GRAPH ?g { ?s ?p ?o } }',
            'SELECT * WHERE { { SELECT * WHERE { SERVICE SILENT <urn:x> { ?s ?p ?o } } } }',
            'SELECT (<urn:custom>(?x) AS ?v) WHERE { ?x ?p ?o }']
        for q in forbidden:
            with self.subTest(query=q):
                with self.assertRaises(Exception):safe_query(q)
        safe_query('SELECT ?x WHERE { BIND("SERVICE FROM INSERT" AS ?x) }')
        with self.assertRaises(ValueError):safe_query(' '*16001)
        many=Graph()
        for i in range(600):many.add((S[f't{i}'],S.nombre,Literal(str(i))))
        result=execute(many,'SELECT * WHERE { ?s ?p ?o }');self.assertEqual(result['count'],500);self.assertTrue(result['truncated'])
    def classify(self, graph, name):
        kb=self.dir/(name+'.owl');graph.serialize(kb,format='xml');return run_reasoner(graph,kb)
    def test_disjoint_inconsistency(self):
        import owlready2
        bad=Graph()+self.asserted
        bad.add((S.contradiction,RDF.type,OWL.NamedIndividual));bad.add((S.contradiction,RDF.type,S.Concierto));bad.add((S.contradiction,RDF.type,S.Compra))
        with self.assertRaises(owlready2.OwlReadyInconsistentOntologyError):self.classify(bad,'disjoint')
    def test_cardinality_open_world_and_different_names(self):
        import owlready2
        base=Graph().parse(ROOT/'semantic/sonora.owl',format='xml')
        for individual,cls in [(S.purchase,S.Compra),(S.buyerA,S.Comprador),(S.buyerB,S.Comprador)]:
            base.add((individual,RDF.type,OWL.NamedIndividual));base.add((individual,RDF.type,cls))
        # Sin hechos de relleno: no es inconsistente bajo mundo abierto.
        self.classify(base,'open-world')
        base.add((S.purchase,S.realizadaPor,S.buyerA));base.add((S.purchase,S.realizadaPor,S.buyerB))
        self.classify(base,'no-unique-name-assumption')
        base.add((S.buyerA,OWL.differentFrom,S.buyerB))
        with self.assertRaises(owlready2.OwlReadyInconsistentOntologyError):self.classify(base,'cardinality-different')
    def test_functional_data_conflict(self):
        import owlready2
        graph=Graph()+self.asserted;t=ticket_iri('11111111-1111-4111-8111-111111111111','General')
        graph.add((t,S.disponibles,Literal(0,datatype=XSD.nonNegativeInteger)))
        with self.assertRaises(owlready2.OwlReadyInconsistentOntologyError):self.classify(graph,'data-conflict')
    def test_xsd_and_xslt(self):
        root=load_xml(ROOT/'data/database.xml',ROOT/'schema/database.xsd')
        result=etree.XSLT(etree.parse(str(ROOT/'views/database.xsl')))(root)
        self.assertEqual(len(result.xpath('//article[contains(@class,"concert")]')),len(root.findall('./conciertos/concierto')))
        invalid=self.dir/'invalid.xml';invalid.write_text('<eventos><conciertos/><compras><compra/></compras></eventos>')
        with self.assertRaises(etree.DocumentInvalid):load_xml(invalid,ROOT/'schema/database.xsd')

if __name__=='__main__':unittest.main(verbosity=2)
