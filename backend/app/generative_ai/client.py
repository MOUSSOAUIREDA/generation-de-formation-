import time

from google import genai
from app.core.config import settings


client = genai.Client(
    api_key=settings.GEMINI_API_KEY
)


FALLBACK_MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
]


def _is_transient_gemini_error(exc: Exception) -> bool:
    error_text = str(exc).upper()
    transient_codes = ("429", "500", "502", "503", "504")
    return (
        any(code in error_text for code in transient_codes)
        or "UNAVAILABLE" in error_text
        or "TOO MANY REQUESTS" in error_text
        or "RESOURCE_EXHAUSTED" in error_text
    )


def generate_text(prompt: str) -> str:
    models_to_try = [settings.GEMINI_MODEL] + [
        m for m in FALLBACK_MODELS if m != settings.GEMINI_MODEL
    ]
    retry_delays = [2, 5, 10]
    last_exc: Exception | None = None

    for model_name in models_to_try:
        for attempt in range(1, len(retry_delays) + 2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={
                        "temperature": 0.5,
                        "max_output_tokens": 8192,
                    },
                )

                content = response.text

                if not content or not content.strip():
                    raise ValueError(
                        "Gemini a retourne une reponse vide."
                    )

                return content.strip()

            except Exception as exc:
                last_exc = exc
                if not _is_transient_gemini_error(exc):
                    raise RuntimeError(
                        f"Erreur pendant la generation avec Gemini : {exc}"
                    ) from exc

                if attempt <= len(retry_delays):
                    wait_seconds = retry_delays[attempt - 1]
                    print(
                        f"Gemini ({model_name}) temporairement indisponible "
                        f"(tentative {attempt}/{len(retry_delays) + 1}). "
                        f"Nouvel essai dans {wait_seconds} secondes..."
                    )
                    time.sleep(wait_seconds)
                    continue

                print(
                    f"Basculement vers un modèle Gemini de secours après saturation de {model_name}..."
                )
                break

    raise RuntimeError(
        f"Erreur pendant la generation avec Gemini : {last_exc}"
    ) from last_exc


def embed_texts(texts: list[str]) -> list[list[float] | None]:
    """
    Génère les vecteurs d'embedding avec Gemini par lots.
    En cas d'indisponibilité ou de quota dépassé sur le modèle d'embedding,
    retourne des None afin que le RAG bascule proprement sur le scoring lexical.
    """
    if not texts:
        return []

    embeddings: list[list[float] | None] = []
    batch_size = 32

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        try:
            response = client.models.embed_content(
                model=settings.GEMINI_EMBEDDING_MODEL,
                contents=batch,
            )
            batch_embeddings = getattr(response, "embeddings", None) or []
            if len(batch_embeddings) != len(batch):
                embeddings.extend([None] * len(batch))
            else:
                for emb in batch_embeddings:
                    values = getattr(emb, "values", None)
                    embeddings.append(list(values) if values else None)
        except Exception as exc:
            print(
                f"Embedding Gemini indisponible (fallback lexical actif) : {exc}"
            )
            embeddings.extend([None] * len(batch))

    return embeddings

