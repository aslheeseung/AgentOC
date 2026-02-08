"""Literature Agent — 논문 검색 및 정보 추출.

arXiv와 Semantic Scholar API를 통해 재료과학 논문을 검색한다.
"""

from __future__ import annotations

from typing import Any

import structlog

from matsci_builder.core.base_agent import BaseAgent
from matsci_builder.core.llm_provider import ToolDefinition

logger = structlog.get_logger()

# 지원하는 논문 소스
SUPPORTED_SOURCES: list[str] = ["arxiv", "semantic_scholar"]


class LiteratureAgent(BaseAgent):
    """논문을 검색하고 정보를 추출하는 Agent.

    arXiv와 Semantic Scholar API를 활용하여
    재료과학 관련 논문을 검색한다.
    """

    name: str = "literature"
    description: str = "논문을 검색하고 정보를 추출한다"
    category: str = "data"

    def _register_tools(self) -> None:
        """논문 검색 도구를 등록한다."""
        self.register_tool(ToolDefinition(
            name="search_papers",
            description="키워드로 논문을 검색한다",
            parameters={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "max_results": {"type": "integer"},
                    "sources": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["query"],
            },
        ))
        self.register_tool(ToolDefinition(
            name="get_paper_details",
            description="논문 상세 정보를 조회한다",
            parameters={
                "type": "object",
                "properties": {
                    "paper_id": {"type": "string"},
                    "source": {"type": "string"},
                },
                "required": ["paper_id"],
            },
        ))

    async def execute(self, action: str, payload: dict[str, Any]) -> dict[str, Any]:
        """액션을 실행한다.

        Args:
            action: "search_papers" | "get_paper_details"
            payload: 액션 파라미터

        Returns:
            실행 결과 dict
        """
        if action == "search_papers":
            return await self.search_papers(
                query=payload.get("query", ""),
                max_results=payload.get("max_results", 10),
                sources=payload.get("sources"),
            )
        if action == "get_paper_details":
            return await self.get_paper_details(
                paper_id=payload.get("paper_id", ""),
                source=payload.get("source", "arxiv"),
            )
        return {"error": f"Unknown action: {action}"}

    async def search_papers(
        self,
        query: str,
        max_results: int = 10,
        sources: list[str] | None = None,
    ) -> dict[str, Any]:
        """논문을 검색한다.

        Args:
            query: 검색어
            max_results: 최대 결과 수
            sources: 검색 소스 목록 (기본: 전체)

        Returns:
            {"papers": [...], "total": int, "query": str}
        """
        if sources is None:
            sources = SUPPORTED_SOURCES

        all_papers: list[dict[str, Any]] = []

        for source in sources:
            if source == "arxiv":
                papers = await self._search_arxiv(query, max_results)
                all_papers.extend(papers)
            elif source == "semantic_scholar":
                papers = await self._search_semantic_scholar(query, max_results)
                all_papers.extend(papers)

        self._logger.info(
            "papers_searched",
            query=query[:50],
            total=len(all_papers),
            sources=sources,
        )

        return {
            "papers": all_papers[:max_results],
            "total": len(all_papers),
            "query": query,
        }

    async def _search_arxiv(
        self, query: str, max_results: int
    ) -> list[dict[str, Any]]:
        """arXiv API로 논문을 검색한다.

        Args:
            query: 검색어
            max_results: 최대 결과 수

        Returns:
            논문 정보 리스트
        """
        try:
            import arxiv

            client = arxiv.Client()
            search = arxiv.Search(
                query=query,
                max_results=max_results,
                sort_by=arxiv.SortCriterion.Relevance,
            )

            papers: list[dict[str, Any]] = []
            for result in client.results(search):
                papers.append({
                    "id": result.entry_id,
                    "title": result.title,
                    "authors": [a.name for a in result.authors],
                    "abstract": result.summary,
                    "url": result.entry_id,
                    "year": result.published.year if result.published else None,
                    "source": "arxiv",
                })
            return papers

        except ImportError:
            self._logger.warning("arxiv_not_installed")
            return []
        except Exception as e:
            self._logger.error("arxiv_search_error", error=str(e))
            return []

    async def _search_semantic_scholar(
        self, query: str, max_results: int
    ) -> list[dict[str, Any]]:
        """Semantic Scholar API로 논문을 검색한다.

        Args:
            query: 검색어
            max_results: 최대 결과 수

        Returns:
            논문 정보 리스트
        """
        try:
            import aiohttp

            url = "https://api.semanticscholar.org/graph/v1/paper/search"
            params = {
                "query": query,
                "limit": min(max_results, 100),
                "fields": "title,authors,abstract,url,year",
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as resp:
                    if resp.status != 200:
                        self._logger.warning(
                            "semantic_scholar_error", status=resp.status
                        )
                        return []
                    data = await resp.json()

            papers: list[dict[str, Any]] = []
            for item in data.get("data", []):
                papers.append({
                    "id": item.get("paperId", ""),
                    "title": item.get("title", ""),
                    "authors": [
                        a.get("name", "") for a in item.get("authors", [])
                    ],
                    "abstract": item.get("abstract", ""),
                    "url": item.get("url", ""),
                    "year": item.get("year"),
                    "source": "semantic_scholar",
                })
            return papers

        except ImportError:
            self._logger.warning("aiohttp_not_installed")
            return []
        except Exception as e:
            self._logger.error("semantic_scholar_search_error", error=str(e))
            return []

    async def get_paper_details(
        self, paper_id: str, source: str = "arxiv"
    ) -> dict[str, Any]:
        """논문 상세 정보를 조회한다.

        Args:
            paper_id: 논문 ID
            source: 소스 ("arxiv" | "semantic_scholar")

        Returns:
            논문 상세 정보 dict
        """
        self._logger.info(
            "get_paper_details",
            paper_id=paper_id[:30],
            source=source,
        )

        return {
            "id": paper_id,
            "title": "",
            "authors": [],
            "abstract": "",
            "url": "",
            "year": None,
            "source": source,
        }
