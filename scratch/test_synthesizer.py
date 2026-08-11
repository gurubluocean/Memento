from memento.models import (
    ActionItem,
    ChunkSummary,
    Decision,
    ExtractionResult,
)
from memento.synthesizer import SynthesizerService


summary = ChunkSummary(
    chunk_index=0,
    summary=(
        "The team discussed the upcoming product release. "
        "Version 1.0 will be released next Friday."
    ),
    key_points=[
        "Version 1.0 release planned next Friday",
    ],
    decisions=[
        "Version 1.0 will be released next Friday",
    ],
    action_items=[
        "Ravi will prepare the deployment checklist",
    ],
    open_questions=[],
    context="Product release discussion",
)


extraction = ExtractionResult(
    decisions=[
        Decision(
            decision="Version 1.0 will be released next Friday"
        )
    ],
    action_items=[
        ActionItem(
            owner="Ravi",
            task="prepare the deployment checklist",
            deadline=""
        )
    ],
)


service = SynthesizerService()

report = service.synthesize(
    [summary],
    [extraction],
)

print(report)
print(type(report))