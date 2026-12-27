from contextlib import asynccontextmanager
import json
import logging

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app.api.v1.endpoints import user, posts, comments
from app.pubsub.async_kafka_producer import AsyncKafkaProducer
from app.core.async_elasticsearch_client import AsyncElasticsearchClient
from app.core.config import settings
from app.core.log_filters import MaskVerificationTokenFilter


logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
# Set explicitly, so LOG_LEVEL=DEBUG does not log every SQL statement and row.
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
logging.getLogger("aiosqlite").setLevel(logging.INFO)
logging.getLogger("uvicorn.access").addFilter(MaskVerificationTokenFilter())


@asynccontextmanager
async def lifespan(fast_api: FastAPI):
    await AsyncKafkaProducer.init()
    await AsyncElasticsearchClient.init()
    await AsyncElasticsearchClient.warm_index("posts")
    yield
    await AsyncElasticsearchClient.close()
    await AsyncKafkaProducer.stop()


app = FastAPI(lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """The default 422 response, with rejected NaN and infinite numbers shown as strings.

    JSON cannot represent them, so the default handler fails on such input.
    """
    errors = json.loads(json.dumps(jsonable_encoder(exc.errors())), parse_constant=str)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": errors}
    )


app.include_router(user.router, prefix="/api/v1/users", tags=["user"])
app.include_router(posts.router, prefix="/api/v1/posts", tags=["posts"])
app.include_router(comments.router, prefix="/api/v1/comments", tags=["comments"])
