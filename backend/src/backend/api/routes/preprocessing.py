# app/api/routes/preprocessing.py
"""Preprocessing routes: create, run and inspect preprocessing jobs and uploads."""

import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile

from backend.api.models import StartPreprocessingRequest
from backend.api.routes.datasets import get_dataset_controller
from backend.controllers.preprocessing_controller import PreprocessingController
from backend.core.engines.datasets.store import DatasetError, DatasetTooLargeError
from backend.core.engines.ml.modalities.text.preprocessing_config import PreprocessingConfig
from backend.dependencies.controller import get_preprocessing_controller

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/preprocessing", tags=["preprocessing"])



@router.post("/add", response_model=dict[str, Any])
async def create_preprocessing_job(
    request: StartPreprocessingRequest,
    controller: PreprocessingController = Depends(get_preprocessing_controller)
) -> dict[str, Any]:
    """Create a preprocessing job"""
    try:
        # Create the job
        result = await controller.add_job(
            config=request.config,
            user_id="system", 
            tags=request.tags,
            auto_execute=request.auto_execute,
        )
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Failed to create preprocessing job: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/execute/{job_id}", response_model=dict[str, Any])
async def execute_preprocessing_job(
    job_id: str,
    controller: PreprocessingController = Depends(get_preprocessing_controller)
) -> dict[str, Any]:
    """Execute an existing preprocessing job"""
    try:
        result = await controller.execute_job(job_id)
        
        if result.get("error"):
            raise HTTPException(status_code=404, detail=result["error"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to execute preprocessing job: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/upload", response_model=dict[str, Any])
async def upload_and_preprocess(
    file: UploadFile = File(...),
    config: str = Form(...),
    auto_execute: bool = Form(True),
    controller: PreprocessingController = Depends(get_preprocessing_controller)
) -> dict[str, Any]:
    """Upload a file and start preprocessing"""
    try:
        # Parse config
        config_dict = json.loads(config)
        config_obj = PreprocessingConfig(**config_dict)
        
        # Streamed to disk under the size limit, like /datasets/upload (ISS-0026)
        file_path = (await get_dataset_controller().upload(file))["path"]

        # Create job
        result = await controller.add_job(
            input_path=file_path,
            config=config_obj,
            user_id="system",
            tags=["uploaded"],
            auto_execute=False,  # started below, so the execution id can be returned
        )
        
        # Auto-execute if requested
        if auto_execute and result.get("job_id"):
            job_id = result["job_id"]
            execution_result = await controller.execute_job(job_id)
            result["execution_id"] = execution_result.get("execution_id")
            result["execution_status"] = "started"
        
        return result
        
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON config: {e}") from e
    except DatasetTooLargeError as e:
        raise HTTPException(status_code=413, detail=str(e)) from e
    except DatasetError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Failed to upload and preprocess: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/status/{job_id}", response_model=dict[str, Any])
async def get_preprocessing_status(
    job_id: str,
    controller: PreprocessingController = Depends(get_preprocessing_controller)
) -> dict[str, Any]:
    """Get preprocessing job status"""
    status = await controller.get_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found")
    return status


@router.get("/jobs", response_model=dict[str, Any])
async def list_preprocessing_jobs(
    status: str | None = Query(None, description="Filter by job status"),
    user_id: str | None = Query(None, description="Filter by user ID"),
    limit: int = Query(50, ge=1, le=100, description="Number of jobs to return"),
    offset: int = Query(0, ge=0, description="Number of jobs to skip"),
    controller: PreprocessingController = Depends(get_preprocessing_controller)
) -> dict[str, Any]:
    """List all preprocessing jobs with pagination and filters"""
    result = await controller.list_jobs(
        status=status,
        user_id=user_id,
        limit=limit,
        offset=offset
    )
    return result


@router.delete("/jobs/{job_id}", response_model=dict[str, Any])
async def cancel_preprocessing_job(
    job_id: str,
    controller: PreprocessingController = Depends(get_preprocessing_controller)
) -> dict[str, Any]:
    """Cancel a preprocessing job"""
    cancelled = await controller.cancel_job(job_id)
    if cancelled:
        return {"message": "Job cancelled successfully", "job_id": job_id}
    raise HTTPException(status_code=400, detail="Job cannot be cancelled or not found")


@router.get("/statistics", response_model=dict[str, Any])
async def get_preprocessing_statistics(
    user_id: str | None = Query(None, description="Filter by user ID"),
    controller: PreprocessingController = Depends(get_preprocessing_controller)
) -> dict[str, Any]:
    """Get preprocessing statistics"""
    try:
        stats = await controller.get_statistics(user_id=user_id)
        return stats
    except Exception as e:
        logger.error(f"Failed to get preprocessing statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/metrics/{job_id}", response_model=dict[str, Any])
async def get_preprocessing_metrics(
    job_id: str,
    controller: PreprocessingController = Depends(get_preprocessing_controller)
) -> dict[str, Any]:
    """Get detailed preprocessing metrics"""
    status = await controller.get_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if status.get("status") != "completed":
        raise HTTPException(status_code=400, detail="Job not completed yet")
    
    metrics: dict[str, Any] = status.get("metrics", {})
    return metrics


@router.get("/supported-formats", response_model=dict[str, Any])
async def get_supported_formats() -> dict[str, Any]:
    """Get supported input/output formats"""
    return {
        "input_formats": ["csv", "json", "parquet", "txt", "html", "pdf", "docx"],
        "output_formats": ["parquet", "csv", "json", "avro"],
        "max_file_size_mb": 1024,
        "supported_languages": ["en", "zh", "es", "fr", "de", "ja", "ko"]
    }