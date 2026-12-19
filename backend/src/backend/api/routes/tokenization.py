# app/api/routes/tokenization.py
"""Tokenization routes: tokenizer jobs, encoding and decoding."""

import logging
import os
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from backend.api.models import (
    DecodeRequest,
    EncodeRequest,
    ExecutionStatusResponse,
    JobCreationResponse,
    JobStatusResponse,
    ListJobsResponse,
    ListResourcesResponse,
    StatisticsResponse,
    TrainTokenizerRequest,
)
from backend.controllers.tokenization_controller import TokenizationController
from backend.core.tenancy.identity.auth import current_project
from backend.dependencies.controller import get_tokenization_controller

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tokenization", tags=["tokenization"])


@router.post("/add", response_model=JobCreationResponse)
async def create_tokenizer_job(
    request: TrainTokenizerRequest,
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> JobCreationResponse:
    """Create a tokenizer training job"""
    try:
        # Create the job
        result = await controller.add_job(
            config=request.config,
            user_id="system",  # In real implementation, get from auth context
            tags=request.tags,
            auto_execute=request.auto_execute
        )
        
        return JobCreationResponse(**result)
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Failed to create tokenizer job: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/execute/{job_id}", response_model=ExecutionStatusResponse)
async def execute_tokenizer_job(
    job_id: str,
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> ExecutionStatusResponse:
    """Execute an existing tokenizer training job"""
    try:
        result = await controller.execute_job(job_id)
        
        if result.get("error"):
            raise HTTPException(status_code=404, detail=result["error"])
        
        return ExecutionStatusResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to execute tokenizer job: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


async def _require_tokenizer_in_project(tokenizer_path: str, http_request: Request) -> None:
    """A tokenizer another project's run produced may not be read from this one (ISS-0046)."""
    from backend.dependencies.controller import get_orchestrator

    owners = await get_orchestrator().path_projects(os.path.normpath(os.path.abspath(tokenizer_path)))
    if owners and current_project(http_request) not in owners:
        raise HTTPException(status_code=400, detail=f"{tokenizer_path} is an output of another project's run")


@router.post("/encode", response_model=dict[str, Any])
async def encode_text(
    request: EncodeRequest,
    http_request: Request,
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> dict[str, Any]:
    """Encode text using a trained tokenizer"""
    await _require_tokenizer_in_project(request.tokenizer_path, http_request)
    try:
        result = await controller.encode_text(
            tokenizer_path=request.tokenizer_path,
            text=request.text,
            max_length=request.max_length
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Encoding failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/decode", response_model=dict[str, Any])
async def decode_tokens(
    request: DecodeRequest,
    http_request: Request,
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> dict[str, Any]:
    """Decode token IDs to text"""
    await _require_tokenizer_in_project(request.tokenizer_path, http_request)
    try:
        result = await controller.decode_tokens(
            tokenizer_path=request.tokenizer_path,
            token_ids=request.token_ids
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        logger.error(f"Decoding failed: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_tokenization_status(
    job_id: str,
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> JobStatusResponse:
    """Get tokenization job status"""
    status = await controller.get_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatusResponse(**status)


@router.get("/jobs", response_model=ListJobsResponse)
async def list_tokenization_jobs(
    status: str | None = Query(None, description="Filter by job status"),
    tokenizer_type: str | None = Query(None, description="Filter by tokenizer type"),
    user_id: str | None = Query(None, description="Filter by user ID"),
    limit: int = Query(50, ge=1, le=100, description="Number of jobs to return"),
    offset: int = Query(0, ge=0, description="Number of jobs to skip"),
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> ListJobsResponse:
    """List all tokenization jobs with pagination and filters"""
    result = await controller.list_jobs(
        status=status,
        tokenizer_type=tokenizer_type,
        user_id=user_id,
        limit=limit,
        offset=offset
    )
    return ListJobsResponse(**result)


@router.delete("/jobs/{job_id}", response_model=JobStatusResponse)
async def cancel_tokenization_job(
    job_id: str,
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> JobStatusResponse:
    """Cancel a tokenization job"""
    cancelled = await controller.cancel_job(job_id)
    if cancelled:
        return JobStatusResponse(**cancelled)
    raise HTTPException(status_code=400, detail="Job cannot be cancelled or not found")


@router.get("/statistics", response_model=StatisticsResponse)
async def get_tokenization_statistics(
    user_id: str | None = Query(None, description="Filter by user ID"),
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> StatisticsResponse:
    """Get tokenization statistics"""
    try:
        stats = await controller.get_statistics(user_id=user_id)
        return StatisticsResponse(**stats)
    except Exception as e:
        logger.error(f"Failed to get tokenization statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/types", response_model=ListResourcesResponse)
async def get_tokenizer_types(
    controller: TokenizationController = Depends(get_tokenization_controller)
) -> ListResourcesResponse:
    """Get available tokenizer types"""

    return ListResourcesResponse(
        items=[
            {"name": "BertWordPieceTokenizer", "description": "BERT WordPiece tokenizer"},
            {"name": "GPT2BPETokenizer", "description": "GPT-2 Byte-Pair Encoding tokenizer"},
            {"name": "SentencePieceTokenizer", "description": "SentencePiece tokenizer"},
            {"name": "ByteLevelBPETokenizer", "description": "Byte-level BPE tokenizer"},
            {"name": "UnigramTokenizer", "description": "Unigram tokenizer based on SentencePiece"},
            {"name": "WordLevelTokenizer", "description": "Word-level tokenizer"},
            {"name": "CharacterTokenizer", "description": "Character-level tokenizer"},
            {"name": "MosesTokenizer", "description": "Moses tokenizer for NLP preprocessing"},
            {"name": "CustomTokenizer", "description": "Custom tokenizer defined by user"}
        ],
        user_id=None,
        status="success",
        message="Available tokenizer types retrieved successfully",
        error=None,
        tags=[]
    )