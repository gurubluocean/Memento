from pathlib import Path

from memento.chunking import TranscriptChunker
from memento.models import Transcript, TranscriptSegment
from memento.summarizer import SummarizerService


segments = [
    TranscriptSegment(
        start=0,
        end=30,
        text="""
        Today we discussed the upcoming product release.

        The team decided that version 1.0 will be released next Friday.
        Ravi will prepare the deployment checklist before the release.
        Alice will coordinate customer approval and validation.

        The main risk is delayed customer feedback.
        We need to monitor system performance after deployment.
        """,
    )
]


transcript = Transcript(
    recording_path=Path("data/recordings/test.wav"),
    language="en",
    duration_seconds=30,
    segments=segments,
    text=" ".join(segment.text for segment in segments),
)


chunker = TranscriptChunker()

chunks = chunker.chunk(transcript)

print(f"Chunks created: {len(chunks)}")

summarizer = SummarizerService()

summary = summarizer.summarize(chunks[0])

print(summary)
print(type(summary))