import hashlib
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from typing import Optional

from fastapi import APIRouter, HTTPException
import httpx

from app.models import AskRequest, AskResponse, SourceSnippet
from app.services.cache import QueryCache
from app.services.ollama_client import OllamaClient
from app.services.retriever import CityRetriever

router = APIRouter(prefix="/v1", tags=["bangalorebyte"])
llm_executor = ThreadPoolExecutor(max_workers=4)

retriever = CityRetriever()
cache = QueryCache()


def _is_vague_or_greeting(question: str, locality: Optional[str]) -> bool:
    q = (question or "").strip().lower()
    greetings = {
        "hello",
        "hi",
        "hey",
        "thanks",
        "thank",
        "ok",
        "okay",
        "good morning",
        "good afternoon",
        "good evening",
    }

    if any(q == g or q.startswith(g + " ") for g in greetings):
        return True

    words = [w for w in q.split() if w]
    if len(words) < 4 and not (locality and locality.strip()):
        locality_keywords = {
            "bangalore",
            "blr",
            "koramangala",
            "hsr",
            "whitefield",
            "jayanagar",
            "indiranagar",
            "silk",
            "board",
            "hebbal",
            "jakkur",
        }
        if not any(kw in q for kw in locality_keywords):
            return True

    return False


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/sources/status")
def sources_status(locality: Optional[str] = None) -> dict[str, dict[str, object]]:
    return retriever.get_sources_status(locality=locality)


def _query_key(question: str, locality: Optional[str]) -> str:
    raw = f"{question.strip().lower()}|{(locality or '').strip().lower()}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"qa:{digest}"


@router.post("/ask", response_model=AskResponse)
def ask_city_question(payload: AskRequest) -> AskResponse:
    key = _query_key(payload.question, payload.locality)
    cached = cache.get(key)
    if cached:
        return AskResponse(**cached, used_cache=True)
    
    if _is_vague_or_greeting(payload.question, payload.locality):
        generation_started = time.perf_counter()
        try:
            llm_client = OllamaClient()
            
            prompt_question = (
                f"You are BangaloreByte. The user said: '{payload.question}'. Reply warmly, tell them what you can help with — traffic, food, events, weather, neighbourhoods in Bangalore."
            )
            future = llm_executor.submit(
                llm_client.answer_question, prompt_question, [], payload.locality
            )
            answer = future.result(timeout=llm_client.timeout_seconds + 2)
        except FutureTimeoutError as exc:
            raise HTTPException(
                status_code=504,
                detail="Ollama call timed out. Request reached model step but no response arrived.",
            ) from exc
        except httpx.ConnectError as exc:
            raise HTTPException(
                status_code=503,
                detail="Cannot connect to Ollama. Ensure `ollama serve` is running on localhost:11434.",
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise HTTPException(
                status_code=502,
                detail=f"Ollama returned an error: {exc.response.text}",
            ) from exc
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=502,
                detail=f"Ollama request failed: {exc}",
            ) from exc
        generation_ms = int((time.perf_counter() - generation_started) * 1000)

        response = AskResponse(
            answer=answer,
            sources=[],
            locality_matched=False,
            llm_attempted=True,
            llm_model=llm_client.model,
            generation_ms=generation_ms,
        )

        cache.set(key, response.model_dump())
        return response

    snippets, locality_matched = retriever.fetch_context(payload.question, payload.locality)
    if not snippets:
        raise HTTPException(status_code=404, detail="No Bangalore context found for this query.")

    generation_started = time.perf_counter()
    try:
        llm_client = OllamaClient()
        future = llm_executor.submit(
            llm_client.answer_question, payload.question, snippets, payload.locality
        )
        answer = future.result(timeout=llm_client.timeout_seconds + 2)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except FutureTimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="Ollama call timed out. Request reached model step but no response arrived.",
        ) from exc
    except httpx.ConnectError as exc:
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to Ollama. Ensure `ollama serve` is running on localhost:11434.",
        ) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Ollama returned an error: {exc.response.text}",
        ) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=502,
            detail=f"Ollama request failed: {exc}",
        ) from exc
    generation_ms = int((time.perf_counter() - generation_started) * 1000)

    response = AskResponse(
        answer=answer,
        sources=[SourceSnippet(**snippet.model_dump()) for snippet in snippets],
        locality_matched=locality_matched,
        llm_attempted=True,
        llm_model=llm_client.model,
        generation_ms=generation_ms,
    )

    cache.set(key, response.model_dump())
    return response
