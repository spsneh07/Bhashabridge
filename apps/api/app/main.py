from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from .models import Assessment, Finding
from .providers import MockProvider
from .service import InvalidEvidence, MissingSource, assess
from .synthetic import OBSERVATIONS, PACKS
from .offline_demo import InvalidOfflineDemoQuery, build_offline_demo

from .routes import router, handle_problem, Problem, limit_body, store
from .storage import Postgres


@asynccontextmanager
async def lifespan(app):
    if isinstance(store, Postgres):
        store.start()
    try:
        yield
    finally:
        if isinstance(store, Postgres):
            store.close()


app = FastAPI(lifespan=lifespan, title="BhashaBridge — diagnostic API")
app.include_router(router)
app.add_exception_handler(Problem, handle_problem)
app.middleware("http")(limit_body)
provider = MockProvider(OBSERVATIONS)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "mode": provider.name}


@app.post("/diagnose")
def diagnose(request: Assessment) -> Finding:
    reference = PACKS.get(request.concept_id)
    if reference is None:
        raise HTTPException(422, "Unknown synthetic concept")
    try:
        return assess(request, reference, provider)
    except MissingSource:
        raise HTTPException(503, "Reference unavailable") from None
    except InvalidEvidence:
        raise HTTPException(502, "Evidence unavailable") from None


@app.get("/offline-demo")
def offline_demo(topic: str | None = None, lang: str | None = None):
    try:
        return build_offline_demo(topic=topic, lang=lang)
    except InvalidOfflineDemoQuery as exc:
        raise HTTPException(422, str(exc)) from None
