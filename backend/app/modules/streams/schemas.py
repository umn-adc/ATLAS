
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

MAX_TOPIC_LENGTH = 200


class ClientMessage(BaseModel):
    """A control message a browser sends to change what it receives."""
    
    topic: str = Field(min_length=1, max_length=MAX_TOPIC_LENGTH)
 

class AckMessage(BaseModel):
    """Confirms a subscribe/unsubscribe was applied."""
    
    ack: bool # positive or negative acknowledgement
    description: str | None = None 


class DataMessage(BaseModel):
    """One piece of data published to a topic."""
    
    topic: str = Field(min_length=1, max_length=MAX_TOPIC_LENGTH)
    seq: int
    ts: datetime
    payload: dict[str, Any]
    


class ErrorMessage(BaseModel):
    """Sent when a client message can't be handled. The socket stays open."""
    
    description: str