"""Tokenization jobs, plus direct encode/decode with a stored tokenizer."""

import logging
from typing import Any

from backend.common.enums import NodeType
from backend.common.job_models import JobFactory
from backend.config.config_provider import TokenizationConfig
from backend.controllers.base_controller import BaseController
from backend.core.pipeline.engine.orchestrator import PipelineOrchestrator

logger = logging.getLogger(__name__)

# How much of the input/output the encode and decode responses echo back.
_TEXT_PREVIEW_CHARS = 100
_TOKEN_PREVIEW_COUNT = 50


def load_trained_tokenizer(tokenizer_path: str) -> tuple[Any, str]:
    """A tokenizer the tokenization stage saved (``tokenizer.json``, ``core/engines/ml/modalities/text/tokenizer.py``) and its model type.

    Only a local folder under the readable roots is accepted (ISS-0027): never a Hub name, which would download."""
    import os

    from transformers import PreTrainedTokenizerFast

    from backend.core.pipeline.engine.artifact_resolver import allowed_input_roots

    # Always confined to the readable roots, whatever INPUT_PATH_CHECK says: this route reads files a request names.
    folder = os.path.realpath(os.path.expanduser(tokenizer_path))
    roots = [str(root).rstrip(os.sep) for root in allowed_input_roots()]
    tokenizer = None
    for root in roots:
        if folder.startswith(root + os.sep):
            if not os.path.isfile(os.path.join(folder, "tokenizer.json")):
                raise ValueError(f"{tokenizer_path} is not a trained tokenizer folder (no tokenizer.json)")
            tokenizer = PreTrainedTokenizerFast.from_pretrained(folder, local_files_only=True)
            break
    if tokenizer is None:
        raise ValueError(
            f"'tokenizer_path' points to {tokenizer_path}, outside the folders steps may read ({', '.join(roots)})"
        )
    model_type = type(tokenizer.backend_tokenizer.model).__name__.lower()
    return tokenizer, {"unigram": "sentencepiece"}.get(model_type, model_type)


class TokenizationController(BaseController):
    """Controller for tokenization operations"""
    JOB_TYPE = "tokenization"

    def __init__(self, orchestrator: PipelineOrchestrator) -> None:
        super().__init__(orchestrator)
    
    async def add_job(
        self,
        *,
        config: TokenizationConfig,
        user_id: str | None = None,
        tags: list[str] | None = None,
        auto_execute: bool = True,
        **kwargs: Any
    ) -> dict[str, Any]:
        """
        Train a tokenizer
        
        Args:
            tokenizer_type: Type of tokenizer (bpe, wordpiece, sentencepiece)
            dataset_path: Path to training dataset
            vocab_size: Vocabulary size
            config: Additional configuration
            user_id: User ID
            tags: Optional tags for categorization
        
        Returns:
            Job information
        """
        try:
            # Create job using factory
            job = JobFactory.create_tokenization_job(
                tokenization_config=config,
                **kwargs
            )
            metadata = JobFactory.create_job_metadata(
                name=f"Train {config.tokenizer_type} tokenizer", 
                node_type=NodeType.TOKENIZATION,
                job=job,
                description=f"Training {config.tokenizer_type} tokenizer on dataset {config.dataset_path} with vocab size {config.vocab_size}",
                config={},
                tags=tags or []
            )
            
            # Register job with orchestrator
            return await self.register(job, metadata, auto_execute=auto_execute, message="Tokenizer training job created successfully")
            
        except Exception as e:
            logger.error(f"Failed to start tokenization job: {e}")
            raise
    
  
    async def encode_text(
        self,
        tokenizer_path: str,
        text: str,
        max_length: int | None = None
    ) -> dict[str, Any]:
        """
        Encode text using a trained tokenizer
        
        Args:
            tokenizer_path: Path to tokenizer
            text: Text to encode
            max_length: Maximum sequence length
        
        Returns:
            Encoded tokens
        """
        try:
            tokenizer, tokenizer_type = load_trained_tokenizer(tokenizer_path)
            tokens = tokenizer.encode(text, truncation=bool(max_length), max_length=max_length or None)
            
            return {
                "tokens": tokens,
                "num_tokens": len(tokens),
                "text": text[:_TEXT_PREVIEW_CHARS] + "..." if len(text) > _TEXT_PREVIEW_CHARS else text,
                "tokenizer_type": tokenizer_type
            }
        except Exception as e:
            logger.error(f"Encoding failed: {e}")
            raise ValueError(f"Failed to encode text: {e}") from e
    
    async def decode_tokens(
        self,
        tokenizer_path: str,
        token_ids: list[int]
    ) -> dict[str, Any]:
        """
        Decode token IDs to text
        
        Args:
            tokenizer_path: Path to tokenizer
            token_ids: List of token IDs
        
        Returns:
            Decoded text
        """
        try:
            tokenizer, tokenizer_type = load_trained_tokenizer(tokenizer_path)
            text = tokenizer.decode(token_ids)
            
            return {
                "text": text,
                "token_ids": token_ids[:_TOKEN_PREVIEW_COUNT] if len(token_ids) > _TOKEN_PREVIEW_COUNT else token_ids,
                "num_tokens": len(token_ids),
                "tokenizer_type": tokenizer_type
            }
        except Exception as e:
            logger.error(f"Decoding failed: {e}")
            raise ValueError(f"Failed to decode tokens: {e}") from e
