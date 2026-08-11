from memento.chunking import TranscriptChunker
from memento.extraction import ExtractionService
from memento.metadata import MetadataWriter
from memento.models import MeetingResult, Recording
from memento.persistence import MeetingPersistenceService
from memento.renderer import console, progress, render_report
from memento.reporting import ReportWriter
from memento.summarizer import SummarizerService
from memento.synthesizer import SynthesizerService
from memento.transcription import Transcriber, TranscriptWriter
from memento.persistence import MeetingPersistenceService, SchemaManager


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
        with progress("Transcribing audio..."):
            transcript = self.transcriber.transcribe(recording)

        console.print("[green]✓ Transcription complete[/green]")

        with progress("Saving transcript..."):
            transcript_path = self.writer.save(transcript)

        console.print("[green]✓ Transcript saved[/green]")
        console.print(f"  {transcript_path}")

        with progress("Preparing conversation..."):
            chunks = self.chunker.chunk(transcript)

        console.print(
            f"[green]✓ Conversation split into {len(chunks)} chunk(s)[/green]"
        )

        meeting_id = recording.file_path.parent.name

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

        console.print("[green]✓ Meeting initialized[/green]")

        chunk_summaries = []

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
            f"({len(chunk_summaries)}/{len(chunks)})[/green]"
        )

        extractions = []

        with progress("Extracting meeting details..."):
            for summary in chunk_summaries:
                extractions.append(
                    self.extractor.extract(
                        summary.model_dump_json(indent=2)
                    )
                )

        console.print("[green]✓ Meeting details extracted[/green]")

        with progress("Generating meeting report..."):
            report = self.synthesizer.synthesize(
                chunk_summaries,
                extractions,
            )

        console.print("[green]✓ Meeting report generated[/green]")

        result.chunk_summaries = chunk_summaries
        result.extractions = extractions
        result.markdown_report = report.markdown

        _, json_path = self.report_writer.write(result)
        result.json_report = json_path

        console.print("[green]✓ Report saved[/green]")

        self.persistence.update_report_paths(result)
        self.persistence.save(result)

        console.print("[green]✓ Meeting persisted[/green]")

        self.metadata_writer.write(result)

        console.print("[green]✓ Metadata saved[/green]")

        render_report(report.markdown)

        return result