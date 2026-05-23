from pydantic import BaseModel


class ReportRead(BaseModel):
    markdown_body: str
