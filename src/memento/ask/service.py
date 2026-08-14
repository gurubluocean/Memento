from __future__ import annotations

import json

from memento.ollama import OllamaClient
from memento.query import QueryService
from memento.utils import PromptLoader
from memento.utils.animation import animated_status


MAX_SEARCH_QUERIES = 5
MAX_CONTEXT_CHARS = 20_000
MAX_MEETINGS_FOR_BROAD_ASK = 20
MAX_RESULTS_PER_QUERY = 20

_ALLOWED_CATEGORIES = frozenset(
    {
        "decisions",
        "action_items",
        "summaries",
        "search",
    }
)


class AskService:
    """Answer natural-language questions using meeting data."""

    def __init__(
        self,
        query: QueryService | None = None,
        ollama: OllamaClient | None = None,
        prompts: PromptLoader | None = None,
    ) -> None:
        self.query = query or QueryService()
        self.ollama = ollama or OllamaClient()
        self.prompts = prompts or PromptLoader()

    def ask(self, question: str) -> str:
        """Answer a question using persisted meeting information."""
        question = question.strip()

        if not question:
            raise ValueError("Question cannot be empty.")

        with animated_status("Thinking..."):
            retrieval_plan = self._build_retrieval_plan(question)

        category = retrieval_plan["category"]
        queries = retrieval_plan["queries"]

        from rich.console import Console

        console = Console()

        console.print(
            f"[green]✓[/green] Retrieval plan ready "
            f"[dim]({category})[/dim]"
        )

        with animated_status("Looking through meetings..."):
            results = self._retrieve(
                category=category,
                queries=queries,
            )

        if not results:
            console.print(
                "[yellow]✗[/yellow] "
                "No relevant meeting information found."
            )
            return (
                "I couldn't find any relevant information "
                "in your meetings."
            )

        context = self._build_context(results)

        if not context:
            console.print(
                "[yellow]✗[/yellow] "
                "No usable meeting context found."
            )
            return (
                "I couldn't find any relevant information "
                "in your meetings."
            )

        console.print(
            f"[green]✓[/green] Found "
            f"{len(results)} relevant record(s)"
        )

        with animated_status("Thinking about the answer..."):
            answer = self._generate_answer(
                question=question,
                context=context,
            )

        if not answer:
            console.print(
                "[yellow]✗[/yellow] "
                "No answer generated."
            )
            return (
                "I couldn't generate an answer from the "
                "available meeting information."
            )

        console.print(
            "[green]✓[/green] Answer generated"
        )

        return answer

    def _retrieve(
        self,
        category: str,
        queries: list[str],
    ) -> list[dict]:
        """
        Retrieve evidence for the question.

        Specific queries use the existing Ask search path.

        Broad questions with no search queries fall back to
        retrieving persisted information from each meeting so
        that one meeting cannot accidentally dominate the answer.
        """
        if queries:
            return self._search_with_queries(
                category=category,
                queries=queries,
            )

        return self._retrieve_across_meetings(
            category=category,
        )

    def _search_with_queries(
        self,
        category: str,
        queries: list[str],
    ) -> list[dict]:
        """Run the existing search path for explicit queries."""
        results: list[dict] = []

        for query in queries[:MAX_SEARCH_QUERIES]:
            query_results = self.query.search_for_ask(
                category=category,
                queries=[query],
            )

            if not query_results:
                continue

            results.extend(query_results)

        return self._deduplicate_results(results)

    def _retrieve_across_meetings(
        self,
        category: str,
    ) -> list[dict]:
        """
        Retrieve persisted meeting information when the question
        has no specific textual search query.
        """
        meetings = self.query.list_meetings(
            limit=MAX_MEETINGS_FOR_BROAD_ASK,
        )

        if not meetings:
            return []

        results: list[dict] = []

        for meeting in meetings:
            meeting_id = self._meeting_id(meeting)

            if not meeting_id:
                continue

            meeting_data = self.query.get_meeting(
                meeting_id,
            )

            if not meeting_data:
                continue

            results.extend(
                self._meeting_records(
                    meeting_data=meeting_data,
                    category=category,
                )
            )

        return self._deduplicate_results(results)

    @staticmethod
    def _meeting_id(
        meeting: dict,
    ) -> str:
        """Extract a meeting ID from a meeting record."""
        return str(
            meeting.get("meeting_id")
            or meeting.get("id")
            or ""
        ).strip()

    def _meeting_records(
        self,
        meeting_data: dict,
        category: str,
    ) -> list[dict]:
        """Convert persisted meeting data into Ask context records."""
        meeting_id = self._meeting_id(meeting_data)

        if not meeting_id:
            return []

        records: list[dict] = []

        if category in {"summaries", "search"}:
            for row in meeting_data.get(
                "summaries",
                [],
            ):
                summary = str(
                    row.get("summary") or ""
                ).strip()

                context = str(
                    row.get("context") or ""
                ).strip()

                content = "\n".join(
                    part
                    for part in (
                        summary,
                        context,
                    )
                    if part
                )

                if not content:
                    continue

                records.append(
                    {
                        "meeting_id": meeting_id,
                        "source": "summary",
                        "content": content,
                        "chunk_index": row.get(
                            "chunk_index"
                        ),
                    }
                )

        if category == "decisions":
            for row in meeting_data.get(
                "decisions",
                [],
            ):
                content = self._record_content(row)

                if not content:
                    continue

                records.append(
                    {
                        "meeting_id": meeting_id,
                        "source": "decision",
                        "content": content,
                        "chunk_index": row.get(
                            "chunk_index"
                        ),
                    }
                )

        if category == "action_items":
            for row in meeting_data.get(
                "action_items",
                [],
            ):
                content = self._record_content(row)

                if not content:
                    continue

                records.append(
                    {
                        "meeting_id": meeting_id,
                        "source": "action_item",
                        "content": content,
                        "chunk_index": row.get(
                            "chunk_index"
                        ),
                    }
                )

        return records

    @staticmethod
    def _record_content(
        row: dict,
    ) -> str:
        """Convert a persisted structured record to readable context."""
        if not isinstance(row, dict):
            return ""

        preferred_fields = (
            "content",
            "text",
            "description",
            "decision",
            "action",
            "title",
            "summary",
        )

        parts: list[str] = []

        for field in preferred_fields:
            value = row.get(field)

            if value is None:
                continue

            value = str(value).strip()

            if value and value not in parts:
                parts.append(value)

        if parts:
            return "\n".join(parts)

        return json.dumps(
            row,
            ensure_ascii=False,
            default=str,
        )

    def _build_retrieval_plan(
        self,
        question: str,
    ) -> dict[str, object]:
        """Ask the LLM how meeting data should be retrieved."""
        prompt = self.prompts.load(
            "ask_search"
        ).strip()

        prompt = prompt.replace(
            "{question}",
            question,
        )

        response = self.ollama.generate(
            prompt
        ).strip()

        plan = self._parse_retrieval_response(
            response
        )

        category = plan.get("category")

        if category not in _ALLOWED_CATEGORIES:
            raise RuntimeError(
                "LLM returned an invalid retrieval category: "
                f"{category!r}"
            )

        queries = plan.get(
            "queries",
            [],
        )

        if not isinstance(
            queries,
            list,
        ):
            raise RuntimeError(
                "LLM retrieval response contains an invalid "
                "'queries' value."
            )

        cleaned_queries: list[str] = []

        for query in queries:
            if not isinstance(
                query,
                str,
            ):
                continue

            query = query.strip()

            if not query:
                continue

            if query in cleaned_queries:
                continue

            cleaned_queries.append(query)

            if (
                len(cleaned_queries)
                >= MAX_SEARCH_QUERIES
            ):
                break

        return {
            "category": category,
            "queries": cleaned_queries,
        }

    @staticmethod
    def _parse_retrieval_response(
        response: str,
    ) -> dict[str, object]:
        """Parse the retrieval model's JSON response."""
        if not response:
            raise RuntimeError(
                "LLM returned an empty retrieval response."
            )

        candidate = response.strip()

        if candidate.startswith("```"):
            lines = candidate.splitlines()

            if len(lines) >= 3:
                lines = lines[1:]

                if (
                    lines
                    and lines[-1].strip()
                    == "```"
                ):
                    lines = lines[:-1]

                candidate = "\n".join(
                    lines
                ).strip()

        try:
            result = json.loads(
                candidate
            )
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "LLM returned invalid retrieval JSON."
            ) from exc

        if not isinstance(
            result,
            dict,
        ):
            raise RuntimeError(
                "LLM retrieval response must be a JSON object."
            )

        return result

    def _generate_answer(
        self,
        question: str,
        context: str,
    ) -> str:
        """Generate the grounded answer from retrieved context."""
        prompt = self.prompts.load(
            "ask"
        ).strip()

        prompt = prompt.replace(
            "{question}",
            question,
        )

        prompt = prompt.replace(
            "{context}",
            context,
        )

        return self.ollama.generate(
            prompt
        ).strip()

    @staticmethod
    def _result_key(
        result: dict,
    ) -> tuple:
        """Build a stable key for result deduplication."""
        return (
            str(
                result.get("meeting_id")
                or ""
            ),
            str(
                result.get("source")
                or ""
            ),
            str(
                result.get("chunk_index")
                if result.get("chunk_index")
                is not None
                else ""
            ),
            str(
                result.get("content")
                or ""
            ),
        )

    def _deduplicate_results(
        self,
        results: list[dict],
    ) -> list[dict]:
        """Remove duplicate retrieval records."""
        unique: list[dict] = []
        seen: set[tuple] = set()

        for result in results:
            key = self._result_key(
                result
            )

            if key in seen:
                continue

            seen.add(key)
            unique.append(result)

        return unique

    def _build_context(
        self,
        results: list[dict],
    ) -> str:
        """Build a bounded context payload for the answer LLM."""
        context_parts: list[str] = []
        context_length = 0

        for result in results:
            content = str(
                result.get("content") or ""
            ).strip()

            if not content:
                continue

            meeting_id = str(
                result.get("meeting_id") or ""
            ).strip()

            source = str(
                result.get("source") or ""
            ).strip()

            chunk_index = result.get(
                "chunk_index"
            )

            if chunk_index is not None:
                reference = (
                    f"{meeting_id}, "
                    f"chunk {chunk_index}"
                )
            else:
                reference = meeting_id

            entry = (
                f"[{reference} | {source}]\n"
                f"{content}"
            )

            remaining = (
                MAX_CONTEXT_CHARS
                - context_length
            )

            if remaining <= 0:
                break

            if len(entry) > remaining:
                entry = entry[:remaining]

            context_parts.append(entry)
            context_length += len(entry)

        return "\n\n".join(
            context_parts
        )