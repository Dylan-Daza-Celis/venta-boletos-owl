import io
import os
import secrets
import zipfile
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field
from .graph_store import GraphStore
from .repository import Repository, require_actor
from .academic import Academic, question_list, execute_isolated
from .queries import QUERY_DIR
from .validation import DomainError


class ConsoleRequest(BaseModel):
    query: str = Field(min_length=1, max_length=16000)
    inferred: bool = True


def create_app(provided_store=None, token=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.token = token or os.getenv("SEMANTIC_TOKEN")
        if not app.state.token or len(app.state.token) < 24:
            raise RuntimeError("SEMANTIC_TOKEN debe contener al menos 24 caracteres.")
        app.state.store = provided_store or GraphStore()
        app.state.repository = Repository(app.state.store)
        app.state.academic = Academic(app.state.store)
        try:
            yield
        finally:
            if provided_store is None:
                app.state.store.close()

    app = FastAPI(title="Sonora · servicio interno", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    def internal(request: Request):
        supplied = request.headers.get("x-sonora-token", "")
        if not secrets.compare_digest(supplied, request.app.state.token):
            raise DomainError("Acceso interno no autorizado.", 401)

    def actor(request: Request):
        return request.headers.get("x-sonora-actor", "")

    def admin(request: Request):
        require_actor(app.state.store.snapshot.data, actor(request), "admin")

    @app.exception_handler(DomainError)
    async def domain_error(request, error):
        return JSONResponse({"error": str(error)}, status_code=error.status)

    @app.get("/health", dependencies=[Depends(internal)])
    def health():
        return {"status": "ready", "storage": "RDF/Turtle", "reasoner": "OWL 2 RL + RDFS",
                "instance": os.getenv("SEMANTIC_INSTANCE", "manual")}

    @app.post("/shutdown", dependencies=[Depends(internal)])
    def shutdown():
        callback = getattr(app.state, "shutdown", None)
        if callback:
            callback()
        return {"status": "stopping"}

    @app.get("/credentials", dependencies=[Depends(internal)])
    def credentials(request: Request):
        return app.state.repository.credentials(request.query_params.get("id"), request.query_params.get("username"))

    @app.get("/users", dependencies=[Depends(internal)])
    def users(request: Request):
        # Lectura de perfil: un actor solo puede leer su propio recurso.
        params = dict(request.query_params)
        requester = require_actor(app.state.store.snapshot.data, actor(request))
        if requester["rol"] != "admin":
            params = {"id": requester["id"]}
        if params.get("paginado") == "1":
            return app.state.repository.paginated_users(params)
        result = app.state.repository.users(params)
        for row in result:
            row.pop("usuario", None)
        return result

    @app.post("/users", dependencies=[Depends(internal)])
    def create_user(request: Request, payload: dict):
        return app.state.repository.save_user(payload, actor(request))

    @app.put("/users/{identifier}", dependencies=[Depends(internal)])
    def update_user(identifier: str, request: Request, payload: dict):
        return app.state.repository.save_user(payload, actor(request), identifier)

    @app.delete("/users/{identifier}", dependencies=[Depends(internal)])
    def delete_user(identifier: str, request: Request):
        app.state.repository.delete("usuario", identifier, actor(request))
        return Response(status_code=204)

    @app.get("/conciertos", dependencies=[Depends(internal)])
    def concerts(request: Request):
        return app.state.repository.concerts(dict(request.query_params))

    @app.get("/conciertos/{identifier}", dependencies=[Depends(internal)])
    def concert(identifier: str):
        return app.state.repository.concert(identifier)

    @app.post("/conciertos", dependencies=[Depends(internal)])
    def create_concert(request: Request, payload: dict):
        return app.state.repository.save_concert(payload, actor(request))

    @app.put("/conciertos/{identifier}", dependencies=[Depends(internal)])
    def update_concert(identifier: str, request: Request, payload: dict):
        return app.state.repository.save_concert(payload, actor(request), identifier)

    @app.delete("/conciertos/{identifier}", dependencies=[Depends(internal)])
    def delete_concert(identifier: str, request: Request):
        app.state.repository.delete("concierto", identifier, actor(request))
        return Response(status_code=204)

    @app.get("/compras", dependencies=[Depends(internal)])
    def purchases(request: Request):
        return app.state.repository.purchases(actor(request), dict(request.query_params))

    @app.post("/compras", dependencies=[Depends(internal)])
    def create_purchase(request: Request, payload: dict):
        return app.state.repository.save_purchase(payload, actor(request))

    @app.put("/compras/{identifier}", dependencies=[Depends(internal)])
    def update_purchase(identifier: str, request: Request, payload: dict):
        return app.state.repository.save_purchase(payload, actor(request), identifier)

    @app.delete("/compras/{identifier}", dependencies=[Depends(internal)])
    def delete_purchase(identifier: str, request: Request):
        app.state.repository.delete("compra", identifier, actor(request))
        return Response(status_code=204)

    @app.get("/reports/{identifier}", dependencies=[Depends(internal)])
    def report(identifier: str, request: Request):
        return app.state.repository.report(identifier, actor(request))

    @app.get("/academic/summary", dependencies=[Depends(internal), Depends(admin)])
    def summary():
        return app.state.academic.summary()

    @app.get("/academic/explorer", dependencies=[Depends(internal), Depends(admin)])
    def explorer():
        return app.state.academic.explorer()

    @app.get("/academic/questions", dependencies=[Depends(internal), Depends(admin)])
    def questions():
        return question_list()

    @app.get("/academic/questions/{identifier}", dependencies=[Depends(internal), Depends(admin)])
    def question(identifier: str, request: Request):
        return app.state.academic.question(identifier, dict(request.query_params), request.query_params.get("inferred") != "false")

    @app.get("/academic/demo/{identifier}", dependencies=[Depends(internal), Depends(admin)])
    def demonstration(identifier: str):
        return app.state.academic.demonstration(identifier)

    @app.post("/academic/query", dependencies=[Depends(internal), Depends(admin)])
    def console(payload: ConsoleRequest):
        snap = app.state.store.snapshot
        return execute_isolated(snap.academic_inferred if payload.inferred else snap.academic_explicit, payload.query)

    @app.get("/academic/export/{kind}", dependencies=[Depends(internal), Depends(admin)])
    def export(kind: str):
        snap = app.state.store.snapshot
        if kind == "queries.zip":
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
                for path in sorted(QUERY_DIR.rglob("*.rq")):
                    archive.write(path, str(path.relative_to(QUERY_DIR)))
            return Response(buffer.getvalue(), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="consultas-sonora.zip"'})
        choices = {"owl": (snap.academic_explicit, "xml", "application/rdf+xml", "sonora-academica.owl"),
                   "rdfs": (app.state.store.ontology, "xml", "application/rdf+xml", "conciertos.rdf"),
                   "public.ttl": (snap.public, "turtle", "text/turtle", "sonora-publica.ttl"),
                   "inferred.ttl": (snap.academic_inferred, "turtle", "text/turtle", "sonora-inferida.ttl")}
        if kind not in choices:
            raise DomainError("Exportación desconocida.", 404)
        g, fmt, content_type, filename = choices[kind]
        return Response(g.serialize(format=fmt), media_type=content_type,
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    return app


app = create_app()
