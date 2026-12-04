import unittest
from datetime import datetime, timezone

from rdflib import Literal, RDF, RDFS, XSD

from semantic.service.queries import rows
from semantic.service.reasoner import expand
from semantic.service.vocabulary import ROOT, S, graph


class ReasonerIntegrationTests(unittest.TestCase):
    def test_required_hermit_inferences_reach_sparql(self):
        ontology = graph().parse(ROOT / "semantic" / "sonora.owl", format="xml")
        data = graph()
        concert = S.test_concert
        artist = S.test_artist
        venue = S.test_venue
        ticket = S.test_ticket
        client = S.test_client
        purchase = S.test_purchase
        user = S.test_user

        data.add((concert, RDF.type, S.Concierto))
        data.add((concert, S.id, Literal("test-concert")))
        data.add((concert, S.nombre, Literal("Test Concert")))
        data.add((concert, S.fecha, Literal("2027-04-15", datatype=XSD.date)))
        data.add((concert, S.hora, Literal("20:00:00", datatype=XSD.time)))
        data.add((concert, S.inicio, Literal("2027-04-16T02:00:00Z", datatype=XSD.dateTime)))
        data.add((concert, S.proximamente, Literal(True, datatype=XSD.boolean)))
        data.add((concert, S.esInterpretadoPor, artist))
        data.add((artist, S.nombre, Literal("Test Artist")))
        data.add((concert, S.seRealizaEn, venue))
        data.add((venue, S.nombre, Literal("Test Venue")))
        data.add((concert, S.tieneBoleto, ticket))
        data.add((ticket, S.id, Literal("test-ticket")))
        data.add((ticket, S.tipo, Literal("General")))
        data.add((ticket, S.precio, Literal("100.00", datatype=XSD.decimal)))
        data.add((ticket, S.disponibles, Literal(10, datatype=XSD.integer)))
        data.add((client, RDF.type, S.Cliente))
        data.add((purchase, RDF.type, S.Compra))
        data.add((purchase, S.realizadaPor, user))
        data.add((purchase, S.fechaCompra, Literal("2026-12-03T12:00:00Z", datatype=XSD.dateTime)))

        _, inferred, delta, _ = expand(ontology, data)

        self.assertLessEqual(set(ontology), set(inferred))
        for triple in (
            (S.fecha, RDFS.range, XSD.date),
            (S.hora, RDFS.range, XSD.time),
            (S.inicio, RDFS.range, XSD.dateTime),
            (concert, S.fecha, Literal("2027-04-15", datatype=XSD.date)),
            (concert, S.hora, Literal("20:00:00", datatype=XSD.time)),
            (concert, S.inicio, Literal("2027-04-16T02:00:00Z", datatype=XSD.dateTime)),
        ):
            with self.subTest(preserved_triple=triple):
                self.assertIn(triple, inferred)

        expected = (
            (concert, RDF.type, S.Evento),
            (concert, RDF.type, S.ConciertoAnunciado),
            (concert, S.tieneParticipante, artist),
            (ticket, S.perteneceAConcierto, concert),
            (client, RDF.type, S.Usuario),
            (client, RDF.type, S.Persona),
            (user, S.realizaCompra, purchase),
        )
        for triple in expected:
            with self.subTest(triple=triple):
                self.assertIn(triple, inferred)
                self.assertIn(triple, delta)

        concerts = rows(
            inferred,
            "conciertos",
            now=Literal(datetime.now(timezone.utc), datatype=XSD.dateTime),
            sort=Literal("nombre"),
            state=Literal("anunciados"),
        )
        self.assertEqual([str(row["id"]) for row in concerts], ["test-concert"])
        tickets = rows(inferred, "boletos", concert=concert)
        self.assertEqual([str(row["id"]) for row in tickets], ["test-ticket"])


if __name__ == "__main__":
    unittest.main()
