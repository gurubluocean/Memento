from pathlib import Path

import typer
from rich.panel import Panel
from rich.table import Table

from memento.pipeline import MeetingProcessor
from memento.query import QueryService
from memento.recorder import Recorder
from memento.ollama import OllamaManager
from memento.renderer import (
    console,
    render_report,
)
from memento.utils import format_duration

from memento.doctor import DoctorService
from memento.ask import AskService
from memento.reporting import ReportRecoveryService
from memento.reporting.reprocessing import (
    MeetingReprocessingService,
)

app = typer.Typer(
    help="Memento - Your private AI memory for conversations.",
)


@app.callback(invoke_without_command=True)
def callback(
    ctx: typer.Context,
) -> None:
    if ctx.invoked_subcommand is not None:
        return

    ollama = OllamaManager()
    ollama.ensure_ready()

    try:
        recorder = Recorder()
        recording = recorder.record()

        processor = MeetingProcessor()
        processor.process(recording)
    finally:
        ollama.shutdown()


@app.command(name="list")
def list_meetings(
    limit: int = typer.Option(
        20,
        "--limit",
        "-n",
        min=1,
        help="Maximum number of meetings to display.",
    ),
    search: str | None = typer.Option(
        None,
        "--search",
        "-s",
        help="Filter meetings by ID.",
    ),
) -> None:
    """List recorded meetings."""
    service = QueryService()
    meetings = service.list_meetings(
        limit=limit,
        search=search,
    )

    if not meetings:
        console.print("[yellow]No meetings found.[/yellow]")
        return

    table = Table(title="Meeting History")
    table.add_column("#", justify="right", style="dim")
    table.add_column("Created")
    table.add_column("Meeting ID", overflow="fold")
    table.add_column("Duration", justify="right")
    table.add_column("Chunks", justify="right")
    table.add_column("Language")
    table.add_column("Status")

    for index, meeting in enumerate(meetings, start=1):
        language = meeting["language"] or "-"
        table.add_row(
            str(index),
            meeting["created_at"],
            meeting["id"],
            format_duration(meeting["duration_seconds"]),
            str(meeting["chunk_count"]),
            language,
            meeting["status"],
        )

    console.print(table)


@app.command()
def show(
    meeting_id: str,
) -> None:
    """Show a meeting and its extracted details."""
    service = QueryService()
    meeting = service.get_meeting(meeting_id)

    if meeting is None:
        console.print(
            f"[yellow]Meeting not found: {meeting_id}[/yellow]"
        )
        raise typer.Exit(code=1)

    # ── Meeting metadata ──────────────────────────────────────────────

    metadata = Table.grid(padding=(0, 2))
    metadata.add_column(style="bold")
    metadata.add_column()

    metadata.add_row("Meeting ID", meeting["id"])
    metadata.add_row("Created", meeting["created_at"])
    metadata.add_row(
        "Duration",
        format_duration(meeting["duration_seconds"]),
    )
    metadata.add_row(
        "Language",
        meeting["language"] or "-",
    )
    metadata.add_row(
        "Status",
        meeting["status"],
    )
    metadata.add_row(
        "Persisted chunks",
        str(meeting["chunk_count"]),
    )

    report_path = meeting.get("report_path")

    if report_path:
        report_file = Path(report_path)
        report_status = (
            "[green]Available[/green]"
            if report_file.is_file()
            else "[yellow]Missing[/yellow]"
        )
    else:
        report_status = "[dim]Not available[/dim]"

    metadata.add_row(
        "Report",
        report_status,
    )

    console.print(
        Panel(
            metadata,
            title="Meeting",
            border_style="cyan",
        )
    )

    # ── Chunk summaries ───────────────────────────────────────────────

    console.print()
    console.print(
        f"[bold]Chunk Summaries ({meeting['chunk_count']})[/bold]"
    )

    if meeting["summaries"]:
        for summary in meeting["summaries"]:
            chunk_index = summary["chunk_index"]
            context = summary.get("context")

            title = f"Chunk {chunk_index}"

            if context:
                title += f" — {context}"

            console.print()
            console.print(
                Panel(
                    summary["summary"] or "[dim]No summary[/dim]",
                    title=title,
                    border_style="blue",
                )
            )
    else:
        console.print("[dim]No chunk summaries.[/dim]")

    # ── Decisions ─────────────────────────────────────────────────────

    console.print()
    console.print(
        f"[bold]Decisions ({len(meeting['decisions'])})[/bold]"
    )

    if meeting["decisions"]:
        for index, decision in enumerate(
            meeting["decisions"],
            start=1,
        ):
            console.print(
                f"  [bold]{index}.[/bold] "
                f"{decision['decision']}"
            )
    else:
        console.print("[dim]None[/dim]")

    # ── Action items ─────────────────────────────────────────────────

    console.print()
    console.print(
        f"[bold]Action Items ({len(meeting['action_items'])})[/bold]"
    )

    if meeting["action_items"]:
        table = Table()
        table.add_column("#", justify="right", style="dim")
        table.add_column("Status")
        table.add_column("Owner")
        table.add_column("Task", overflow="fold")
        table.add_column("Deadline")

        for index, item in enumerate(
            meeting["action_items"],
            start=1,
        ):
            status = (item["status"] or "UNKNOWN").upper()

            table.add_row(
                str(index),
                status,
                item["owner"] or "Unassigned",
                item["task"] or "-",
                item["deadline"] or "No deadline",
            )

        console.print(table)
    else:
        console.print("[dim]None[/dim]")

    # ── Report ────────────────────────────────────────────────────────

    if report_path:
        console.print()
        console.print(
            f"[dim]Full report:[/dim] {report_path}"
        )


@app.command()
def search(
    query: str,
) -> None:
    """Search meeting summaries, decisions, and action items."""
    query = query.strip()

    if not query:
        console.print(
            "[yellow]Search query cannot be empty.[/yellow]"
        )
        raise typer.Exit(code=1)

    service = QueryService()
    results = service.search(query)

    if not results:
        console.print(
            f"[yellow]No results found for: {query}[/yellow]"
        )
        return

    table = Table(title=f"Search: {query}")

    table.add_column("Meeting", overflow="fold")
    table.add_column("Date")
    table.add_column("Source")
    table.add_column("Chunk", justify="right")
    table.add_column("Match", overflow="fold")

    for result in results:
        chunk_index = result["chunk_index"]

        table.add_row(
            result["meeting_id"],
            result["created_at"],
            result["source"],
            (
                "-"
                if chunk_index is None
                else str(chunk_index)
            ),
            result["content"] or "-",
        )

    console.print(table)


@app.command()
def tasks(
    status: str | None = typer.Option(
        None,
        "--status",
        help="Filter by task status.",
    ),
    owner: str | None = typer.Option(
        None,
        "--owner",
        help="Filter by owner.",
    ),
) -> None:
    """List action items."""
    service = QueryService()
    tasks = service.list_tasks(
        status=status,
        owner=owner,
    )

    if not tasks:
        console.print("[yellow]No matching tasks.[/yellow]")
        return

    table = Table(title="Action Items")
    table.add_column("#", justify="right", style="dim")
    table.add_column("Status")
    table.add_column("Owner")
    table.add_column("Task", overflow="fold")
    table.add_column("Deadline")
    table.add_column("Meeting", overflow="fold")

    for index, task in enumerate(tasks, start=1):
        status = (task["status"] or "UNKNOWN").upper()
        table.add_row(
            str(index),
            status,
            task["owner"] or "Unassigned",
            task["task"],
            task["deadline"] or "No deadline",
            task["meeting_id"],
        )

    console.print(table)


@app.command()
def report(
    meeting_id: str | None = typer.Argument(
        default=None,
    ),
    latest: bool = typer.Option(
        False,
        "--latest",
        help="Display the latest meeting report.",
    ),
) -> None:
    """Display the generated report for a meeting."""

    service = QueryService()

    if latest:
        meeting = service.latest_meeting()
    else:
        if meeting_id is None:
            console.print(
                "[yellow]Provide a meeting ID or use --latest.[/yellow]"
            )
            raise typer.Exit(code=1)

        meeting = service.get_meeting(meeting_id)

    if latest and meeting_id is not None:
        console.print(
            "[yellow]Use either a meeting ID or --latest, not both.[/yellow]"
        )
        raise typer.Exit(code=1)

    if meeting is None:
        console.print(
            "[yellow]Meeting not found.[/yellow]"
        )
        raise typer.Exit(code=1)

    report_path = meeting.get("report_path")

    if not report_path:
        console.print(
            "[yellow]No report is available for this meeting.[/yellow]"
        )
        raise typer.Exit(code=1)

    report_file = Path(report_path)

    if not report_file.is_file():
        console.print(
            "[yellow]The meeting has a report path, "
            f"but the file does not exist:[/yellow]\n"
            f"  {report_file}"
        )
        raise typer.Exit(code=1)

    try:
        report_markdown = report_file.read_text(
            encoding="utf-8",
        )
    except OSError as exc:
        console.print(
            f"[red]Unable to read report: {exc}[/red]"
        )
        raise typer.Exit(code=1) from exc

    if not report_markdown.strip():
        console.print("[yellow]The report file is empty.[/yellow]")
        raise typer.Exit(code=1)

    render_report(report_markdown)


@app.command("regenerate-report")
def regenerate_report(
    meeting_id: str = typer.Argument(
        ...,
        help="Meeting ID to regenerate the report for.",
    ),
    force: bool = typer.Option(
        False,
        "--force",
        help="Regenerate an existing report.",
    ),
) -> None:
    """Generate a missing report or regenerate an existing report."""
    meeting_id = meeting_id.strip()

    if not meeting_id:
        console.print("[red]✗ Meeting ID cannot be empty.[/red]")
        raise typer.Exit(code=1)

    recovery = ReportRecoveryService()

    try:
        report_path = recovery.recover(
            meeting_id,
            force=force,
        )

    except FileExistsError:
        console.print(
            "[yellow]⚠ Report already exists. " "Use --force to regenerate it.[/yellow]"
        )
        raise typer.Exit(code=1)

    except FileNotFoundError as exc:
        console.print(f"[red]✗ {exc}[/red]")
        raise typer.Exit(code=1) from exc

    except RuntimeError as exc:
        console.print(f"[red]✗ Report regeneration failed: " f"{exc}[/red]")
        raise typer.Exit(code=1) from exc

    except OSError as exc:
        console.print(f"[red]✗ Unable to access meeting data: " f"{exc}[/red]")
        raise typer.Exit(code=1) from exc

    try:
        report_markdown = report_path.read_text(
            encoding="utf-8",
        )
    except OSError as exc:
        console.print(f"[red]✗ Unable to read generated report: " f"{exc}[/red]")
        raise typer.Exit(code=1) from exc

    if not report_markdown.strip():
        console.print("[red]✗ Generated report is empty.[/red]")
        raise typer.Exit(code=1)

    console.print("\n[green]✓ Report regenerated[/green]\n")

    render_report(report_markdown)


@app.command("reprocess-meeting")
def reprocess_meeting(
    meeting_id: str = typer.Argument(
        ...,
        help="Meeting ID to reprocess from its original recording.",
    ),
) -> None:
    """Re-transcribe and fully reprocess an existing meeting."""

    meeting_id = meeting_id.strip()

    if not meeting_id:
        console.print("[red]✗ Meeting ID cannot be empty.[/red]")
        raise typer.Exit(code=1)

    service = MeetingReprocessingService()

    try:
        service.reprocess(meeting_id)

    except FileNotFoundError as exc:
        console.print(f"[red]✗ {exc}[/red]")
        raise typer.Exit(code=1) from exc

    except RuntimeError as exc:
        console.print(f"[red]✗ Reprocessing failed: {exc}[/red]")
        raise typer.Exit(code=1) from exc

    except OSError as exc:
        console.print(f"[red]✗ Unable to access meeting data: {exc}[/red]")
        raise typer.Exit(code=1) from exc

    console.print("\n[green]✓ Meeting reprocessed successfully[/green]\n")


@app.command()
def doctor() -> None:
    """Check Memento's runtime dependencies and storage."""

    checks = DoctorService().run()

    for check in checks:
        if check.ok:
            console.print(
                f"[green]✓ {check.name}[/green] {check.detail}"
            )
        else:
            console.print(
                f"[red]✗ {check.name}[/red] {check.detail}"
            )

    if not all(check.ok for check in checks):
        raise typer.Exit(code=1)


@app.command()
def warmup() -> None:
    """Prepare Ollama and the configured model."""

    manager = OllamaManager()

    try:
        manager.ensure_ready()

        console.print(
            f"[green]✓ Ollama ready "
            f"({manager.model})[/green]"
        )
    except Exception as exc:
        console.print(
            f"[red]✗ Ollama warmup failed: {exc}[/red]"
        )
        raise typer.Exit(code=1) from exc
    finally:
        manager.shutdown()


@app.command()
def ask(question: str) -> None:
    """Ask a natural-language question about recorded meetings."""

    try:
        answer = AskService().ask(question)
    except ValueError as exc:
        console.print(f"[red]✗ {exc}[/red]")
        raise typer.Exit(code=1) from exc
    except Exception as exc:
        console.print(f"[red]✗ Failed to answer question: {exc}[/red]")
        raise typer.Exit(code=1) from exc

    console.print(answer)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
