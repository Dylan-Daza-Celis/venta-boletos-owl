import java.io.File;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.model.OWLOntology;
import org.semanticweb.owlapi.profiles.OWL2DLProfile;
import org.semanticweb.owlapi.profiles.OWLProfileReport;
import org.semanticweb.owlapi.profiles.OWLProfileViolation;

class ProfileCheck {
  public static void main(String[] args) throws Exception {
    OWLOntology ontology = OWLManager.createOWLOntologyManager().loadOntologyFromOntologyDocument(new File(args[0]));
    OWLProfileReport report = new OWL2DLProfile().checkOntology(ontology);
    System.out.println(report.isInProfile() ? "OWL2DL_OK" : "OWL2DL_INVALID");
    for (OWLProfileViolation violation : report.getViolations()) System.out.println(violation);
    if (!report.isInProfile()) System.exit(2);
  }
}
