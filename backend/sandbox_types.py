from pydantic import BaseModel
from typing import Optional, List

class ExecutionRequest(BaseModel):
    code: str
    language: str = "python"
    timeout: int = 30
    memory_limit: str = "512m"
    cpu_limit: float = 0.5
    network_enabled: bool = False
    allowed_packages: List[str] = []

    def get_python_command(self) -> str:
        # Always use the Windows Python launcher
        return "py"

class ExecutionResult(BaseModel):
    success: bool
    output: str = ""
    error: str = ""
    execution_time: float = 0.0
    memory_used: Optional[str] = None
    exit_code: int = 0
    sandbox_type: str = ""
    execution_id: str = ""
