from pydantic import BaseModel


class MeetingReport(BaseModel):
    markdown: str