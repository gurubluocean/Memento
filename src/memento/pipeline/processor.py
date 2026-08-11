import time

from memento.chunking import TranscriptChunker
from memento.extraction import ExtractionService
from memento.metadata import MetadataWriter
from memento.models import MeetingResult, Recording
from memento.renderer import console, progress, render_report
from memento.reporting import ReportWriter
from memento.summarizer import SummarizerService
from memento.synthesizer import SynthesizerService
from memento.transcription import Transcriber, TranscriptWriter
from memento.persistence import MeetingPersistenceService, SchemaManager
from memento.utils.formatting import format_duration


class MeetingProcessor:
    def __init__(self) -> None:
        self.transcriber = Transcriber()
        self.writer = TranscriptWriter()
        self.chunker = TranscriptChunker()

        self.summarizer = SummarizerService()
        self.extractor = ExtractionService()
        self.synthesizer = SynthesizerService()

        self.report_writer = ReportWriter()
        self.metadata_writer = MetadataWriter()
        SchemaManager().create()
        self.persistence = MeetingPersistenceService()

    def process(
        self,
        recording: Recording,
    ) -> MeetingResult:
        total_start = time.perf_counter()

        start = time.perf_counter()

        with progress("Transcribing audio..."):
            transcript = self.transcriber.transcribe(recording)

        console.print(
            "[green]✓ Transcription complete[/green] "
            f"({format_duration(time.perf_counter() - start)})"
        )

        start = time.perf_counter()

        with progress("Saving transcript..."):
            transcript_path = self.writer.save(transcript)

        console.print(
            "[green]✓ Transcript saved[/green] "
            f"({format_duration(time.perf_counter() - start)})"
        )
        console.print(f"  {transcript_path}")

        start = time.perf_counter()

        with progress("Preparing conversation..."):
            chunks = self.chunker.chunk(transcript)

        console.print(
            f"[green]✓ Conversation split into {len(chunks)} chunk(s)[/green] "
            f"({format_duration(time.perf_counter() - start)})"
        )

        meeting_id = recording.file_path.parent.name

        start = time.perf_counter()

        result = MeetingResult(
            recording=recording,
            transcript=transcript,
            transcript_path=transcript_path,
            chunks=chunks,
            chunk_summaries=[],
            extractions=[],
            markdown_report="",
        )

        self.persistence.create_meeting(result)

        console.print(
            "[green]✓ Meeting initialized[/green] "
            f"({format_duration(time.perf_counter() - start)})"
        )

        try:
            chunk_summaries = []

            start = time.perf_counter()

            with progress("Summarizing conversation..."):
                for chunk in chunks:
                    summary = self.summarizer.summarize(chunk)
                    chunk_summaries.append(summary)

                    self.persistence.save_summary(
                        meeting_id,
                        summary,
                    )

            console.print(
                f"[green]✓ Conversation summarized "
                f"({len(chunk_summaries)}/{len(chunks)})[/green] "
                f"({format_duration(time.perf_counter() - start)})"
            )

            extractions = []

            start = time.perf_counter()

            with progress("Extracting meeting details..."):
                for summary in chunk_summaries:
                    extractions.append(
                        self.extractor.extract(
                            summary.model_dump_json(indent=2)
                        )
                    )

            console.print(
                "[green]✓ Meeting details extracted[/green] "
                f"({format_duration(time.perf_counter() - start)})"
            )

            start = time.perf_counter()

            with progress("Generating meeting report..."):
                report = self.synthesizer.synthesize(
                    chunk_summaries,
                    extractions,
                )

            console.print(
                "[green]✓ Meeting report generated[/green] "
                f"({format_duration(time.perf_counter() - start)})"
            )

            result.chunk_summaries = chunk_summaries
            result.extractions = extractions
            result.markdown_report = report.markdown

            start = time.perf_counter()

            _, json_path = self.report_writer.write(result)
            result.json_report = json_path

            console.print(
                "[green]✓ Report saved[/green] "
                f"({format_duration(time.perf_counter() - start)})"
            )

            start = time.perf_counter()

            self.persistence.update_report_paths(result)
            self.persistence.save(result)

            self.persistence.update_status(
                meeting_id,
                "COMPLETED",
            )

            console.print(
                "[green]✓ Meeting persisted[/green] "
                f"({format_duration(time.perf_counter() - start)})"
            )

            start = time.perf_counter()

            self.metadata_writer.write(result)

            console.print(
                "[green]✓ Metadata saved[/green] "
                f"({format_duration(time.perf_counter() - start)})"
            )

            total_duration = format_duration(
                time.perf_counter() - total_start
            )

            console.print(
                f"[green]✓ Total processing time: "
                f"{total_duration}[/green]"
            )

            render_report(report.markdown)

            return result

        except Exception:
            self.persistence.update_status(
                meeting_id,
                "FAILED",
            )
            raise