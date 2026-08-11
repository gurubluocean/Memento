import typer
from pathlib import Path

from memento.pipeline import MeetingProcessor
from memento.query import QueryService
from memento.recorder import Recorder
from memento.ollama import OllamaManager
from memento.renderer import (
    console,
    render_report,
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


@app.command()
def list() -> None:
    """List recorded meetings."""
    service = QueryService()
    meetings = service.list_meetings()

    if not meetings:
        console.print("[yellow]No meetings found.[/yellow]")
        return

    for meeting in meetings:
        console.print(
            f"{meeting['id']} "
            f"{meeting['created_at']} "
            f"{meeting['duration_seconds']:.1f}s"
        )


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

    console.print(f"[bold]Meeting:[/bold] {meeting['id']}")
    console.print(f"Created: {meeting['created_at']}")
    console.print(
        f"Duration: {meeting['duration_seconds']:.1f}s"
    )

    console.print("\n[bold]Summaries[/bold]")
    for summary in meeting["summaries"]:
        console.print(
            f"\nChunk {summary['chunk_index']}:"
        )
        console.print(summary["summary"])

    console.print("\n[bold]Decisions[/bold]")
    if meeting["decisions"]:
        for decision in meeting["decisions"]:
            console.print(
                f"- {decision['decision']}"
            )
    else:
        console.print("None")

    console.print("\n[bold]Action Items[/bold]")
    if meeting["action_items"]:
        for item in meeting["action_items"]:
            console.print(
                f"- {item['owner']}: "
                f"{item['task']} "
                f"[{item['status']}]"
            )
    else:
        console.print("None")


@app.command()
def search(
    query: str,
) -> None:
    """Search meeting summaries, decisions, and action items."""
    service = QueryService()
    results = service.search(query)

    if not results:
        console.print(
            f"[yellow]No results found for: {query}[/yellow]"
        )
        return

    for result in results:
        console.print(
            f"\n[bold]{result['meeting_id']}[/bold] "
            f"({result['source']})"
        )
        console.print(result["content"])


@app.command()
def tasks() -> None:
    """List open action items."""
    service = QueryService()
    tasks = service.open_tasks()

    if not tasks:
        console.print("[yellow]No open tasks.[/yellow]")
        return

    for task in tasks:
        owner = task["owner"] or "Unassigned"
        deadline = task["deadline"] or "No deadline"

        console.print(
            f"- [bold]{owner}[/bold]: "
            f"{task['task']} "
            f"(deadline: {deadline})"
        )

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

    try:
        report_markdown = Path(report_path).read_text(
            encoding="utf-8",
        )
    except OSError as exc:
        console.print(
            f"[red]Unable to read report: {exc}[/red]"
        )
        raise typer.Exit(code=1) from exc

    render_report(report_markdown)

def main() -> None:
    app()


if __name__ == "__main__":
    main()