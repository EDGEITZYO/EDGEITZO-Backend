"""첫 검색 지연을 없애는 예열과 유지.

검색에 쓰는 무거운 자원은 전부 첫 사용 때 올라온다(지연 초기화). 그래서 서버가 뜬 뒤
첫 검색을 한 사람이 그 비용을 다 낸다 — BGE-m3-ko 모델 로드(수십 초), BM25 색인·문장
임베딩 캐시, Chroma·Neo4j 연결, Kiwi, LangGraph 컴파일.

- 예열: 서버 시작 직후 백그라운드 스레드에서 위 자원을 미리 올린다. 요청 처리는 막지 않는다.
  각 싱글턴은 락으로 보호돼 있어 예열 도중 들어온 요청과 겹쳐도 두 번 올리지 않는다.
- 유지: 운영 서버(4GB)는 메모리가 빠듯해 한동안 검색이 없으면 모델 일부가 스왑으로 밀려난다.
  주기적으로 짧은 문장 하나를 임베딩해 모델을 메모리에 붙잡아 둔다(1회 수십 ms).

LLM은 호출하지 않는다(비용). 어느 단계가 실패해도 로그만 남기고 다음 단계로 넘어간다 —
예열 실패가 서버 기동이나 실제 요청에 영향을 주면 안 된다.
"""
from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import Callable

from app.core.settings import settings

# 앱 로거는 INFO가 출력되지 않는 설정이라, 운영 로그(docker logs)에서 보이도록 uvicorn 로거를 쓴다.
logger = logging.getLogger("uvicorn.error")

_WARM_QUERY = "유전자 발현"


def _step(name: str, fn: Callable[[], object]) -> None:
    started = time.perf_counter()
    try:
        fn()
        logger.info("예열 %s 완료 (%.1fs)", name, time.perf_counter() - started)
    except Exception:
        logger.warning("예열 %s 실패 — 첫 요청에서 다시 시도됨", name, exc_info=True)


def _bge() -> None:
    from app.services.embedding_model import get_bge_model

    get_bge_model().encode(f"query: {_WARM_QUERY}", convert_to_numpy=True)


def _paper_search() -> None:
    from app.services.chroma_search_service import get_chroma_search_service

    get_chroma_search_service()._sync_search(_WARM_QUERY, 5, None, None, None, None)


def _keyword_embedding() -> None:
    from app.services.keywords.keyword_embedding_search import embedding_search

    embedding_search(_WARM_QUERY)


def _kiwi() -> None:
    from app.services.keywords.text_tokens import extract_nouns

    extract_nouns(_WARM_QUERY)


def _search_graph() -> None:
    from app.langgraph.search_graph import get_graph

    get_graph()


def _neo4j() -> None:
    from app.core.neo4j_client import get_neo4j_driver

    get_neo4j_driver().verify_connectivity()


def warm_up() -> None:
    """동기 함수. 백그라운드 스레드에서 부른다."""
    started = time.perf_counter()
    _step("BGE 모델", _bge)
    _step("논문 검색 색인", _paper_search)
    _step("키워드 임베딩 검색", _keyword_embedding)
    _step("Kiwi", _kiwi)
    _step("검색 그래프", _search_graph)
    _step("Neo4j 연결", _neo4j)
    logger.info("예열 전체 완료 (%.1fs)", time.perf_counter() - started)


def _keepalive_once() -> None:
    from app.services.embedding_model import get_bge_model

    get_bge_model().encode(f"query: {_WARM_QUERY}", convert_to_numpy=True)


async def _keepalive_loop(ready: threading.Event, interval: int) -> None:
    # 예열이 끝나기 전에는 돌지 않는다(모델 로드와 겹치지 않게).
    while not ready.is_set():
        await asyncio.sleep(5)
    while True:
        await asyncio.sleep(interval)
        try:
            await asyncio.to_thread(_keepalive_once)
        except Exception:
            logger.warning("예열 유지 실패", exc_info=True)


def start_warmup() -> asyncio.Task | None:
    """앱 startup에서 부른다. 예열 스레드를 띄우고, 유지 루프 태스크를 돌려준다(없으면 None)."""
    if not settings.warmup_enabled:
        return None
    ready = threading.Event()

    def _run() -> None:
        try:
            warm_up()
        finally:
            ready.set()

    # daemon: 예열 중에 프로세스가 내려가도 종료를 붙잡지 않는다.
    threading.Thread(target=_run, name="warmup", daemon=True).start()
    if settings.warmup_keepalive_seconds > 0:
        return asyncio.create_task(_keepalive_loop(ready, settings.warmup_keepalive_seconds))
    return None
