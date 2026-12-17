
from pydantic import BaseModel, Field
from typing import Dict, Any, Literal, Optional

class DeploymentConfig(BaseModel):
    """Model deployment configuration model"""
    serving_framework: str = Field(default="docker", description="docker (FastAPI model server container)")
    replicas: int = Field(default=1, ge=1, le=8, description="Containers to run")
    host_port: Optional[int] = Field(default=None, ge=1024, le=65535, description="First host port (default: any free port)")
    memory_limit: str = Field(default="2g", description="Container memory limit")
    cpus: float = Field(default=2.0, gt=0, le=64, description="CPUs per container")
    bind_address: Literal["127.0.0.1", "0.0.0.0"] = Field(
        default="127.0.0.1", description="Host address the container port binds to: this machine only, or every interface"
    )
    require_api_key: bool = Field(
        default=False, description="Require an API key (X-API-Key or bearer) on every route but /health"
    )
    deployment_target: str = Field(default="local", description="Deployment target (local, aws, gcp, azure)")
    additional_params: Dict[str, Any] = Field(default_factory=dict, description="Additional parameters for model deployment")
    model_path: str = Field(default="")
    deployment_id: Optional[str] = Field(default=None)
    endpoint: Optional[str] = Field(default=None)
    status_info: Dict[str, Any] = Field(default_factory=dict)
    
