from rich.markdown import Markdown
from rich.table import Table

from memento.renderer.progress import console


def render_report(markdown: str) -> None:
    console.print()
    console.rule("[bold cyan]Meeting Report[/bold cyan]")
    console.print()

    sections = _parse_sections(markdown)

    for title, content in sections:
        console.print(f"[bold cyan]# {title}[/bold cyan]")
        console.print()

        if title == "Action Items":
            _render_action_items(content)
        else:
            console.print(Markdown(content))

        console.print()


def _parse_sections(markdown: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []

    current_title: str | None = None
    current_lines: list[str] = []

    for line in markdown.splitlines():
        if line.startswith("# ") and not line.startswith("## "):
            if current_title is not None:
                sections.append(
                    (
                        current_title,
                        "\n".join(current_lines).strip(),
                    )
                )

            current_title = line[2:].strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_title is not None:
        sections.append(
            (
                current_title,
                "\n".join(current_lines).strip(),
            )
        )

    return sections


def _render_action_items(content: str) -> None:
    lines = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    table_lines = [
        line
        for line in lines
        if line.startswith("|")
    ]

    if len(table_lines) < 2:
        console.print(Markdown(content))
        return

    rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in table_lines
    ]

    headers = rows[0]

    if not headers:
        console.print(Markdown(content))
        return

    table = Table(
        show_header=True,
        header_style="bold",
    )

    for header in headers:
        table.add_column(
            header,
            overflow="fold",
            no_wrap=False,
        )

    for row in rows[2:]:
        if len(row) != len(headers):
            continue

        table.add_row(*row)

    if table.row_count == 0:
        console.print(Markdown(content))
        return

    console.print(table)