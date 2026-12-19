# Tokenization Module

This module holds the tokenization stage's configuration model. Training and loading tokenizers happen in `core/engines/ml/modalities/text/tokenizer.py` (Hugging Face `tokenizers`).

## Key Files

- `config.py`: Tokenizer configuration, vocabulary size, paths, special tokens, and SentencePiece options. The stage catalog reads its fields, defaults and limits.

## Flow

1. The tokenization handler receives a `TokenizationConfig`.
2. `core/engines/ml/modalities/text/tokenizer.py` trains a byte-level BPE, WordPiece or Unigram (SentencePiece-style) tokenizer from the configured dataset (`SUPPORTED`).
3. The tokenizer is saved as `tokenizer.json` with its config in the step's output folder.
4. The encode and decode routes load it with `load_trained_tokenizer` (`controllers/tokenization_controller.py`).

## Extension Points

Add a tokenizer type to `SUPPORTED` in `core/engines/ml/modalities/text/tokenizer.py`; the stage catalog picks it up.

## Notes

Tokenizer artifacts are training dependencies. Record the tokenizer path and vocabulary configuration with model training metadata for reproducibility.
