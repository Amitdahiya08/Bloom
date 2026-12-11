"""
Structured output: Muse returns a study plan as JSON that must match a schema.
The schema is a Pydantic model; the parser checks the model's reply against it.
"""
from __future__ import annotations

from langchain_core.exceptions import OutputParserException
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from muse.guardrails import check_input


class StudyWeek(BaseModel):
    week: int = Field(ge=1)
    focus: str = Field(min_length=1)
    tasks: list[str] = Field(min_length=1)


class StudyPlan(BaseModel):
    title: str = Field(min_length=1)
    weeks: list[StudyWeek] = Field(min_length=1, max_length=12)


class InvalidModelOutput(Exception):
    """The model's reply did not match the schema, even after a retry."""


PARSER = PydanticOutputParser(pydantic_object=StudyPlan)

PLAN_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", "You are Muse, a study coach. Reply with only JSON.\n{format_instructions}"),
        ("human", "Make a weekly study plan for this goal: {goal}"),
    ]
).partial(format_instructions=PARSER.get_format_instructions())


def make_study_plan(goal: str, *, model: BaseChatModel, retries: int = 1) -> StudyPlan:
    messages = PLAN_PROMPT.invoke({"goal": check_input(goal)}).to_messages()
    for _ in range(retries + 1):
        reply = model.invoke(messages)
        try:
            return PARSER.parse(str(reply.text))
        except OutputParserException as exc:
            messages += [reply, HumanMessage(f"That reply was not valid: {exc}. Reply again with only the JSON.")]
    raise InvalidModelOutput("The model did not return a valid study plan.")
