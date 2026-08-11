from memento.models import Transcript, TranscriptChunk


class TranscriptChunker:
    def __init__(self, target_duration: int = 600) -> None:
        self.target_duration = target_duration

    def chunk(self, transcript: Transcript) -> list[TranscriptChunk]:
        chunks: list[TranscriptChunk] = []

        current = []
        start = None
        end = None

        for segment in transcript.segments:
            if start is None:
                start = segment.start

            current.append(segment.text)
            end = segment.end

            if (end - start) >= self.target_duration:
                chunks.append(
                    TranscriptChunk(
                        index=len(chunks),
                        start=start,
                        end=end,
                        text="\n".join(current),
                    )
                )

                current = []
                start = None
                end = None

        if current:
            chunks.append(
                TranscriptChunk(
                    index=len(chunks),
                    start=start or 0,
                    end=end or 0,
                    text="\n".join(current),
                )
            )

        return chunks