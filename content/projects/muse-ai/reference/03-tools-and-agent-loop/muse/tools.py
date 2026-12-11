"""
Muse's tools: plain Python functions the model may ask to run.

@tool turns a function into a LangChain tool. Its name, docstring and type hints
become the description and JSON schema the model reads, so write them for the model.
"""
from langchain_core.tools import tool

from muse.models import StudyTask


@tool
def add_study_task(title: str) -> str:
    """Add a task to the learner's study list. Use it when she asks you to remember or plan something to study."""
    task = StudyTask.objects.create(title=title)
    return f"Added task #{task.id}: {task.title}"


@tool
def list_study_tasks() -> str:
    """List the learner's open study tasks."""
    tasks = StudyTask.objects.filter(done=False).order_by("id")
    if not tasks:
        return "The study list is empty."
    return "\n".join(f"#{task.id} {task.title}" for task in tasks)


TOOLS = [add_study_task, list_study_tasks]
