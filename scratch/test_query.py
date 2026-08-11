from memento.query import QueryService

meetings = QueryService().list_meetings()
service = QueryService()

for meeting in meetings:
    print(meeting)


meeting = service.get_meeting(
    "meeting_2026-08-07_17-25-09"
)

print(meeting)

meeting = service.get_meeting(
    "does-not-exist"
)

print(meeting)

results = service.search("deployment")

for result in results:
    print(result)

for task in service.open_tasks():
    print(task)