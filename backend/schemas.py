from pydantic import BaseModel
from typing import List, Optional
from config import IGNORE_TOP_PX

class MaestroFlowRequest(BaseModel):
    name: str
    content: str

class MaestroFlowUpdateRequest(BaseModel):
    name: Optional[str] = None
    content: Optional[str] = None

class MonitorRequest(BaseModel):
    flow_id: int

class CompareRequest(BaseModel):
    package: str
    v1: str
    v2: str
    ignore_top: int = IGNORE_TOP_PX

class ChangeLabel(BaseModel):
    screen_number: int
    change_number: int
    change_text: str
    label: str

class SaveLabelsRequest(BaseModel):
    labels: List[ChangeLabel]