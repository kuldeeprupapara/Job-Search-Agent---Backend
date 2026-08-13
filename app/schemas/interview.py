from pydantic import BaseModel, Field


class MockInterviewMessage(BaseModel):
    role: str = Field(pattern="^(assistant|user)$")
    content: str


class MockInterviewTurnRequest(BaseModel):
    history: list[MockInterviewMessage] = Field(default_factory=list)
    turn_index: int = Field(ge=0)