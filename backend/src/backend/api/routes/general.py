# app/api/routes/general.py

from datetime import datetime

from fastapi import WebSocket, WebSocketDisconnect, APIRouter, Depends, HTTPException
import logging
from typing import Any, Dict, Literal, Optional
from uuid import UUID


from backend.core.config import settings
from backend.dependencies.controller import get_general_controller
from backend.controllers.general_controller import GeneralController

logger = logging.getLogger(__name__)

router = APIRouter( tags=["General"])

from backend.api.websocket import manager 


# WebSocket endpoint for real-time updates
@router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str,
                             controller: GeneralController = Depends(get_general_controller)):
    """
    WebSocket endpoint for real-time job status updates
    """
    await manager.connect(websocket, client_id)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            # Process message based on type
            if data.startswith("subscribe:"):
                job_id = data.split(":")[1]
                await manager.subscribe_to_job(websocket, job_id)
                await manager.send_personal_message(
                    f"Subscribed to job {job_id}", 
                    websocket
                )
            
            elif data.startswith("subscribe-execution:"):
                execution_id = data.split(":")[1]
                await manager.subscribe_to_execution(websocket, execution_id)
                await manager.send_personal_message(
                    f"Subscribed to execution {execution_id}", 
                    websocket
                )
            
            elif data.startswith("unsubscribe:"):
                job_id = data.split(":")[1]
                await manager.unsubscribe_from_job(websocket, job_id)
                await manager.send_personal_message(
                    f"Unsubscribed from job {job_id}", 
                    websocket
                )
            
            elif data == "status":
                # Send current status of all jobs
                status = await controller.get_system_status()
                await manager.send_personal_message(
                    str(status), 
                    websocket
                )
            
            elif data == "ping":
                await websocket.send_text("pong")
    
    except WebSocketDisconnect:
        manager.disconnect(websocket, client_id)
        logger.info(f"Client {client_id} disconnected")


def _job_summary(job) -> Dict[str, Any]:
    """Compact, JSON-safe view of a job for the Active Jobs and History tabs."""
    data = job.model_dump(mode="json", exclude={"result", "metadata"})
    config = getattr(job, "config", None)
    topic = getattr(config, "topic", None) if config is not None else None
    job_type = data.get("job_type") or "job"
    name = job_type.replace("_", " ").capitalize() + (f": {topic}" if topic else "")
    result = job.result or {}
    from backend.core.pipeline_engine.control import controls, step_scope

    try:
        control = controls.node_state(*step_scope(job.execution_id, job.node_id, job.job_id))
    except Exception:
        control = None
    data.update({
        "control": control,
        "id": data["job_id"],
        "name": name,
        "type": job_type,
        "summary": {k: result[k] for k in ("count", "output_path", "total_characters", "elapsed_seconds") if k in result},
    })
    return data


@router.get("/jobs")
async def list_all_jobs(
    status: Optional[str] = None,
    limit: int = 100,
) -> Dict[str, Any]:
    """Every registered job of every type, newest first."""
    from backend.dependencies.controller import get_orchestrator

    listing = get_orchestrator().list_jobs(status=status, limit=limit)
    return {"total": listing["total"], "jobs": [_job_summary(j) for j in listing["jobs"]]}


# Root endpoint
@router.get("/")
async def root():
    """
    Root endpoint with API information
    """
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "description": "LLM Fine-tuning Platform",
        "docs_url": "/docs",
        "api_prefix": settings.API_V1_PREFIX,
        "websocket_url": "/ws/{client_id}",
        "endpoints": {
            "health": "/health",
            "system_info": "/system/info",
            "models": "/tasks/models/{category}",
            "datasets": "/task/datasets/{task_type}"
        }
    }

    
@router.get("/tasks/categories")
async def list_available_tasks(
        controller: GeneralController = Depends(get_general_controller)
):
    """
    List available finetuning tasks
    """
    try:
        tasks = controller.get_task_categories()
        return {"categories": tasks}
    except Exception as e:
        logger.error(f"Failed to list available tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks")
async def list_available_task_types_by_query(
        category: str,
        controller: GeneralController = Depends(get_general_controller)
):
    """
    List available task types by category using a query parameter.
    """
    try:
        tasks = controller.get_tasks_by_category(category)
        return {"tasks": tasks}
    except Exception as e:
        logger.error(f"Failed to list available tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
@router.get("/tasks/{category}")
async def list_available_task_types(
        category: str,
        controller: GeneralController = Depends(get_general_controller)
):
    """
    List available finetuning task types
    """
    try:
        tasks = controller.get_tasks_by_category(category)
        return {"tasks": tasks}
    except Exception as e:
        logger.error(f"Failed to list available tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Available datasets endpoint
@router.get("/task/datasets/{task_type}")
async def list_available_datasets(
        task_type: str,
        controller: GeneralController = Depends(get_general_controller)
):
    """
    List available datasets
    """
    try:
        datasets = controller.get_task_datasets(task_type)
        return {"datasets": datasets}
    except Exception as e:
        logger.error(f"Failed to list available datasets: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks/datasets/{task_type}")
async def list_available_datasets_alias(
        task_type: str,
        controller: GeneralController = Depends(get_general_controller)
):
    """
    List available datasets. Alias kept for the frontend API service.
    """
    return await list_available_datasets(task_type, controller)

# Available models endpoint
@router.get("/tasks/models/{category}")
async def list_available_models(
    category: str,
        controller: GeneralController = Depends(get_general_controller)
):
    """
    List all available pre-trained models
    """
    try:
        models = controller.get_task_models(category)
        return {
            "models": models
            }
    except Exception as e:
        logger.error(f"Failed to list available models: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    


# Health check endpoint
@router.get("/health")
async def health_check():
    """
    Health check endpoint for monitoring
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "environment": settings.ENVIRONMENT
    }


# System info endpoint
@router.get("/system/info")
async def system_info():
    """
    Get system information
    """
    import torch
    import psutil
    import platform
    
    return {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "cuda_available": torch.cuda.is_available(),
        "cuda_version": torch.version.cuda if torch.cuda.is_available() else None,
        "gpu_count": torch.cuda.device_count() if torch.cuda.is_available() else 0,
        "memory_total_gb": round(psutil.virtual_memory().total/(1024**3), 2),
        "memory_available_gb": round(psutil.virtual_memory().available/(1024**3), 2),
        "cpu_count": psutil.cpu_count(),
        "workers": settings.PIPELINE_WORKERS
    }


@router.get("/user/info")
async def user_info():
    """
    Get current user information.
    """
    return {
        "user_id": "system",
        "name": "System User",
        "roles": ["admin"],
        "timestamp": datetime.now().isoformat()
    }


@router.get("/system/status")
async def system_status(
        controller: GeneralController = Depends(get_general_controller)
):
    """
    Get live system status for dashboard monitoring.
    """
    return await controller.get_system_status()


@router.get("/system/metrics")
async def system_metrics():
    """
    Get CPU, memory, disk, and optional GPU metrics.
    """
    import psutil
    import torch

    metrics = {
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "cpu_count": psutil.cpu_count(),
        "memory": {
            "total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
            "available_gb": round(psutil.virtual_memory().available / (1024 ** 3), 2),
            "percent": psutil.virtual_memory().percent,
        },
        "disk": {
            "total_gb": round(psutil.disk_usage('/').total / (1024 ** 3), 2),
            "free_gb": round(psutil.disk_usage('/').free / (1024 ** 3), 2),
            "percent": psutil.disk_usage('/').percent,
        },
        "timestamp": datetime.now().isoformat(),
    }

    if torch.cuda.is_available():
        metrics["gpu"] = {
            "count": torch.cuda.device_count(),
            "devices": [
                {
                    "index": index,
                    "name": torch.cuda.get_device_name(index),
                    "memory_allocated_gb": round(torch.cuda.memory_allocated(index) / (1024 ** 3), 2),
                    "memory_reserved_gb": round(torch.cuda.memory_reserved(index) / (1024 ** 3), 2),
                }
                for index in range(torch.cuda.device_count())
            ],
        }
    else:
        metrics["gpu"] = {"count": 0, "devices": []}

    return metrics


@router.get("/system/resources")
async def system_resources():
    """
    Get available compute resources.
    """
    import psutil
    import torch

    return {
        "cpu": {
            "count": psutil.cpu_count(),
            "available_percent": max(0, 100 - psutil.cpu_percent(interval=0.1)),
        },
        "memory": {
            "available_gb": round(psutil.virtual_memory().available / (1024 ** 3), 2),
            "total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
        },
        "gpu": {
            "available": torch.cuda.is_available(),
            "count": torch.cuda.device_count() if torch.cuda.is_available() else 0,
        },
        "workers": settings.PIPELINE_WORKERS,
    }


@router.get("/system/resource-usage")
async def system_resource_usage():
    """
    Alias for current system metrics, kept for frontend compatibility.
    """
    return await system_metrics()


@router.get("/system/logs")
async def system_logs(tail: int = 100):
    """
    Return recent application log lines when a local log file exists.
    """
    from pathlib import Path

    from backend.core.config import settings as app_settings

    candidates = [
        app_settings.LOG_PATH / "app.log",
        app_settings.LOG_PATH / "platform.log",
    ]
    for path in candidates:
        if path.exists():
            lines = path.read_text(errors="replace").splitlines()
            return {
                "logs": lines[-tail:],
                "tail": tail,
                "source": str(path),
                "status": "success",
            }

    return {
        "logs": [],
        "tail": tail,
        "source": None,
        "status": "success",
        "message": "No local log file found",
    }


@router.post("/jobs/{job_id}/{action}")
async def control_job(job_id: UUID, action: Literal["pause", "resume", "stop"]) -> Dict[str, Any]:
    """Pause, resume or stop the step running a job."""
    from backend.dependencies.controller import get_orchestrator

    try:
        return await get_orchestrator().control_job(job_id, action)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc).strip("'\""))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
