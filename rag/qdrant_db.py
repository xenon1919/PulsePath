from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.models import Distance, PointStruct, VectorParams

from config import COLLECTION_NAME, QDRANT_API_KEY, QDRANT_URL
from rag.embed import get_embedding


DEFAULT_DOCUMENTS = [
    "Sleep at least 7-8 hours daily",
    "Drink 3-4 liters of water",
    "Exercise regularly improves heart health",
    "Balanced diet includes proteins, carbs, fats",
]


@lru_cache(maxsize=1)
def get_client() -> QdrantClient:
    if not QDRANT_URL or not QDRANT_API_KEY:
        raise RuntimeError(
            "QDRANT_URL and QDRANT_API_KEY must be set to use Qdrant Cloud."
        )

    return QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)


def _wrap_qdrant_error(exc: Exception) -> RuntimeError:
    message = str(exc)
    if "403" in message or "forbidden" in message.lower():
        return RuntimeError(
            "Qdrant Cloud rejected the API key or the key does not have access to this cluster/collection. "
            "Use a Database API key with database access for this cluster, and keep the endpoint as "
            f"{QDRANT_URL or '<your-qdrant-url>'}."
        )

    return RuntimeError(f"Unable to connect to Qdrant Cloud: {exc}")


def setup_collection():
    try:
        client = get_client()

        if not client.collection_exists(COLLECTION_NAME):
            client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )
    except UnexpectedResponse as exc:
        raise _wrap_qdrant_error(exc) from exc

    return client


def insert_data(docs=None):
    client = setup_collection()
    existing_count = client.count(collection_name=COLLECTION_NAME, exact=True).count

    if existing_count > 0:
        return existing_count

    docs = docs or DEFAULT_DOCUMENTS

    points = []
    for index, doc in enumerate(docs):
        points.append(
            PointStruct(
                id=index + 1,
                vector=get_embedding(doc),
                payload={"text": doc},
            )
        )

    client.upsert(collection_name=COLLECTION_NAME, points=points)
    return len(points)


def search(query, limit=3):
    client = setup_collection()
    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=get_embedding(query),
        limit=limit,
    ).points
    return [result.payload["text"] for result in results if result.payload]