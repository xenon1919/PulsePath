import os
import certifi
from urllib.parse import urlparse, urlunparse

if os.environ.get("SSL_CERT_FILE") and not os.path.exists(os.environ["SSL_CERT_FILE"]):
    os.environ["SSL_CERT_FILE"] = certifi.where()

from dotenv import load_dotenv


load_dotenv()
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")


def _normalize_qdrant_url(raw_url: str) -> str:
	raw_url = raw_url.strip()
	if not raw_url:
		return ""

	parsed = urlparse(raw_url)
	if parsed.port is not None:
		return raw_url

	if parsed.scheme and parsed.hostname:
		netloc = f"{parsed.hostname}:6333"
		if parsed.username:
			auth = parsed.username
			if parsed.password:
				auth = f"{auth}:{parsed.password}"
			netloc = f"{auth}@{netloc}"
		return urlunparse(parsed._replace(netloc=netloc))

	return raw_url


GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
CREWAI_MODEL = "gemini-3.1-pro-preview"
CREWAI_TIMEOUT_SECONDS = int(os.getenv("CREWAI_TIMEOUT_SECONDS", "35"))
QDRANT_URL = _normalize_qdrant_url(os.getenv("QDRANT_URL", ""))
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "").strip()
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION_NAME", "health_docs")