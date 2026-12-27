"""The state that flows through the graph. Each node reads it and returns only what it changes."""
import operator
from typing import Annotated, TypedDict


class State(TypedDict, total=False):
    question: str                             # the user's latest message
    history: Annotated[list, operator.add]    # earlier messages; new ones are appended
    profile: dict                             # what we know about the user so far
    intent: str                               # "eligibility", "documents" or "other"
    scheme_id: str                            # scheme named in the question, if any
    reply: str                                # direct reply for small talk
    eligibility: dict                         # result of the eligibility engine
    rag: dict                                 # result of the document Q&A chain
    answer: str                               # the final reply to show the user
    sources: list                             # citations for the answer