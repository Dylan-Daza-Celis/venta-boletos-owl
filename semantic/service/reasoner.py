import os
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from time import perf_counter

import owlready2
from owlready2 import (
    OwlReadyInconsistentOntologyError,
    OwlReadyJavaError,
    World,
    sync_reasoner,
)

from .vocabulary import graph


@lru_cache(maxsize=1)
def configure_java():
    configured = os.getenv("SONORA_JAVA_EXE")
    java_home = os.getenv("JAVA_HOME")
    if configured:
        executable = Path(configured).expanduser()
    elif java_home:
        executable = Path(java_home).expanduser() / "bin" / (
            "java.exe" if os.name == "nt" else "java"
        )
    else:
        located = shutil.which("java")
        executable = Path(located) if located else None

    if executable is None or not executable.is_file():
        raise RuntimeError(
            "HermiT requiere Java 11 o superior. Instala un JDK LTS "
            "(recomendado: Java 17 o 21) y configura PATH, JAVA_HOME "
            "o SONORA_JAVA_EXE."
        )

    try:
        result = subprocess.run(
            [str(executable), "-version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"No se pudo comprobar Java en {executable}: {error}") from error

    version_output = (result.stdout + result.stderr).strip()
    if result.returncode:
        raise RuntimeError(
            f"Java no pudo ejecutarse desde {executable}: {version_output}"
        )

    match = re.search(r'"?(\d+)(?:\.(\d+))?', version_output)
    if not match:
        raise RuntimeError(f"No se pudo identificar la versión de Java: {version_output}")
    major = int(match.group(1))
    if major == 1 and match.group(2):
        major = int(match.group(2))
    if major < 11:
        raise RuntimeError(
            f"HermiT requiere Java 11 o superior; se encontró Java {major}."
        )

    owlready2.JAVA_EXE = str(executable)
    return executable, version_output.splitlines()[0]


def expand(ontology, data):
    explicit = graph()
    for source in (ontology, data):
        for triple in source:
            explicit.add(triple)

    configure_java()

    world = World()
    try:
        owl_graph = world.as_rdflib_graph()
        owl_graph.parse(
            data=explicit.serialize(format="xml", encoding="utf-8"),
            format="xml",
        )

        started = perf_counter()
        try:
            sync_reasoner(world, infer_property_values=True, debug=0)
        except OwlReadyInconsistentOntologyError as error:
            raise RuntimeError("HermiT detectó una ontología inconsistente.") from error
        except OwlReadyJavaError as error:
            raise RuntimeError(f"HermiT no pudo ejecutarse mediante Java: {error}") from error
        elapsed = round((perf_counter() - started) * 1000, 3)

        inferred = graph()
        inferred += owl_graph
        delta = inferred - explicit
        return explicit, inferred, delta, elapsed
    finally:
        world.close()


if __name__ == "__main__":
    if sys.argv[1:] != ["--check-java"]:
        raise SystemExit("Uso: python -m semantic.service.reasoner --check-java")
    try:
        executable, version = configure_java()
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1) from error
    print(f"Java disponible: {version} ({executable})")
