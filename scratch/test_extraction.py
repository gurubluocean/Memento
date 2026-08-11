from memento.extraction import ExtractionService
from memento.models import ChunkSummary


summary = ChunkSummary(
    chunk_index=0,
    summary=(
        "The team decided version 1.0 will be released next Friday. "
        "Ravi will prepare the deployment checklist."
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


service = ExtractionService()

result = service.extract(summary.summary)

print(result)
print(type(result))