import math
import re
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.generative_ai.client import embed_texts, generate_text
from app.generative_ai.document_extraction import (
    chunk_text,
    extract_text,
    validate_document_file,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]
STORAGE_DOCUMENTS_DIR = PROJECT_ROOT / "storage" / "documents"

_STOPWORDS_FR_EN = {
    "le", "la", "les", "de", "des", "du", "un", "une", "et", "ou", "en", "dans",
    "pour", "par", "sur", "avec", "sans", "que", "qui", "quoi", "dont", "est",
    "sont", "être", "avoir", "plus", "moins", "très", "comme", "mais", "donc",
    "ce", "cet", "cette", "ces", "son", "sa", "ses", "leur", "leurs", "nous",
    "vous", "ils", "elles", "aux", "au", "à", "ne", "pas", "se", "si", "y",
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "has", "have", "been", "not", "but", "into", "about", "your", "their",
}


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-zA-ZÀ-ÿ0-9]{2,}", text.lower())
    return [w for w in words if w not in _STOPWORDS_FR_EN]


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _lexical_score(query_tokens: list[str], chunk_text_value: str) -> float:
    if not query_tokens:
        return 0.0
    chunk_tokens = _tokenize(chunk_text_value)
    if not chunk_tokens:
        return 0.0

    chunk_counts: dict[str, int] = {}
    for token in chunk_tokens:
        chunk_counts[token] = chunk_counts.get(token, 0) + 1

    score = 0.0
    unique_matches = 0
    for token in set(query_tokens):
        freq = chunk_counts.get(token, 0)
        if freq > 0:
            unique_matches += 1
            score += 1.0 + math.log(1.0 + freq)

    # Slight boost when multiple distinct query terms appear together
    coverage = unique_matches / max(len(set(query_tokens)), 1)
    return score * (1.0 + coverage)


def _sanitize_filename(filename: str) -> str:
    base_name = Path(filename or "document.txt").name
    cleaned = re.sub(r"[^a-zA-Z0-9À-ÿ._ -]", "_", base_name).strip()
    return cleaned or "document.txt"


def ingest_document(
    db: Session,
    organization_id: UUID,
    uploaded_by_user_id: UUID | None,
    filename: str,
    file_bytes: bytes,
) -> Document:
    """
    Sauvegarde le fichier, extrait le texte, découpe en chunks,
    calcule les embeddings (avec fallback lexical si indisponible)
    et enregistre le document et ses chunks en base.
    """
    file_type = validate_document_file(filename, file_bytes)
    safe_filename = _sanitize_filename(filename)

    extracted_text = extract_text(file_bytes, file_type)
    chunks = chunk_text(extracted_text, chunk_size=1200, overlap=200)

    if not chunks:
        raise ValueError("Aucun segment exploitable n'a été extrait du document.")

    org_dir = STORAGE_DOCUMENTS_DIR / str(organization_id)
    org_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid4()}_{safe_filename}"
    stored_path = org_dir / stored_filename
    stored_path.write_bytes(file_bytes)

    embeddings = embed_texts(chunks)

    try:
        document = Document(
            organization_id=organization_id,
            uploaded_by_user_id=uploaded_by_user_id,
            filename=safe_filename,
            stored_path=str(stored_path),
            file_type=file_type,
            file_size=len(file_bytes),
            char_count=len(extracted_text),
            chunk_count=len(chunks),
            status="ready",
        )
        db.add(document)
        db.flush()

        for index, content in enumerate(chunks):
            emb = embeddings[index] if index < len(embeddings) else None
            db_chunk = DocumentChunk(
                document_id=document.id,
                organization_id=organization_id,
                chunk_index=index,
                content=content,
                embedding=emb,
                token_estimate=max(1, len(content) // 4),
            )
            db.add(db_chunk)

        db.commit()
        db.refresh(document)
        return document

    except Exception:
        db.rollback()
        if stored_path.exists():
            try:
                stored_path.unlink()
            except OSError:
                pass
        raise


def get_organization_documents(db: Session, organization_id: UUID) -> list[Document]:
    return (
        db.query(Document)
        .filter(Document.organization_id == organization_id)
        .order_by(Document.created_at.desc())
        .all()
    )


def get_document(
    db: Session,
    document_id: UUID,
    organization_id: UUID,
) -> Document | None:
    return (
        db.query(Document)
        .filter(
            Document.id == document_id,
            Document.organization_id == organization_id,
        )
        .first()
    )


def delete_document(db: Session, document: Document) -> None:
    stored_path = Path(document.stored_path) if document.stored_path else None
    db.delete(document)
    db.commit()

    if stored_path and stored_path.exists():
        try:
            stored_path.unlink()
        except OSError:
            pass


def retrieve_relevant_chunks(
    db: Session,
    document_id: UUID,
    query: str,
    top_k: int = 6,
) -> list[tuple[DocumentChunk, float]]:
    """
    Retourne les top_k segments les plus pertinents pour une requête.
    Utilise la similarité cosinus sur les embeddings Gemini si disponibles,
    sinon bascule automatiquement sur le scoring lexical.
    """
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )

    if not chunks:
        return []

    if len(chunks) <= top_k:
        return [(chunk, 1.0) for chunk in chunks]

    has_embeddings = all(bool(chunk.embedding) for chunk in chunks)
    query_embedding: list[float] | None = None

    if has_embeddings:
        emb_result = embed_texts([query])
        query_embedding = emb_result[0] if emb_result else None

    scored: list[tuple[DocumentChunk, float]] = []

    if query_embedding:
        for chunk in chunks:
            sim = _cosine_similarity(query_embedding, chunk.embedding)
            scored.append((chunk, round(sim, 4)))
    else:
        query_tokens = _tokenize(query)
        for chunk in chunks:
            score = _lexical_score(query_tokens, chunk.content)
            scored.append((chunk, round(score, 4)))

    scored.sort(key=lambda item: item[1], reverse=True)
    selected = scored[:top_k]

    # If all lexical scores are 0, fall back to the first chunks for coverage
    if selected and all(score == 0.0 for _, score in selected):
        return [(chunk, 0.0) for chunk in chunks[:top_k]]

    return selected


def build_rag_context(
    scored_chunks: list[tuple[DocumentChunk, float]],
    max_chars: int = 12000,
) -> str:
    if not scored_chunks:
        return ""

    # Preserve document reading order for better LLM comprehension
    ordered = sorted(scored_chunks, key=lambda item: item[0].chunk_index)
    parts: list[str] = []
    total_chars = 0

    for chunk, _ in ordered:
        block = f"[Extrait #{chunk.chunk_index + 1}]\n{chunk.content.strip()}"
        if total_chars + len(block) > max_chars and parts:
            break
        parts.append(block)
        total_chars += len(block) + 2

    return "\n\n---\n\n".join(parts)


def get_document_overview_text(
    db: Session,
    document_id: UUID,
    max_chars: int = 18000,
) -> str:
    """
    Construit un aperçu couvrant l'ensemble du document (échantillonnage régulier)
    afin que le plan de formation reflète tout le fichier et pas seulement le début.
    """
    chunks = (
        db.query(DocumentChunk)
        .filter(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .all()
    )

    if not chunks:
        return ""

    total_len = sum(len(c.content) for c in chunks)
    if total_len <= max_chars:
        return "\n\n---\n\n".join(
            f"[Extrait #{c.chunk_index + 1}]\n{c.content.strip()}" for c in chunks
        )

    avg_chunk_len = max(total_len // len(chunks), 1)
    max_chunks = max(4, max_chars // (avg_chunk_len + 30))
    step = len(chunks) / max_chunks

    selected_indices: list[int] = []
    for i in range(max_chunks):
        idx = min(int(i * step), len(chunks) - 1)
        if idx not in selected_indices:
            selected_indices.append(idx)

    parts: list[str] = []
    used = 0
    for idx in selected_indices:
        chunk = chunks[idx]
        block = f"[Extrait #{chunk.chunk_index + 1}]\n{chunk.content.strip()}"
        if used + len(block) > max_chars and parts:
            break
        parts.append(block)
        used += len(block) + 2

    return "\n\n---\n\n".join(parts)


def answer_question_with_rag(
    db: Session,
    document: Document,
    question: str,
    top_k: int = 5,
) -> dict:
    scored_chunks = retrieve_relevant_chunks(
        db=db,
        document_id=document.id,
        query=question,
        top_k=top_k,
    )

    context = build_rag_context(scored_chunks, max_chars=12000)

    prompt = f"""
Tu es un assistant pédagogique expert. Réponds à la question en français en te basant UNIQUEMENT sur les extraits du document source ci-dessous.

DOCUMENT SOURCE : {document.filename}

EXTRAITS PERTINENTS :
{context}

QUESTION :
{question}

CONSIGNES :
- Réponds de manière claire, structurée et précise.
- Cite les numéros d'extraits utilisés (ex: Extrait #2).
- Si l'information n'est pas présente dans les extraits, indique-le clairement sans inventer.
"""

    answer = generate_text(prompt)

    sources = [
        {
            "chunk_index": chunk.chunk_index,
            "score": score,
            "excerpt": chunk.content[:350].strip() + ("..." if len(chunk.content) > 350 else ""),
        }
        for chunk, score in scored_chunks
    ]

    return {
        "document_id": document.id,
        "filename": document.filename,
        "question": question,
        "answer": answer,
        "sources": sources,
    }
