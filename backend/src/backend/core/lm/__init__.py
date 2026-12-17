"""
Text language-model toolkit behind the pipeline stages:

    corpus      load / write documents (json, jsonl, parquet, csv, txt, dirs)
    preprocess  clean, filter, dedupe, chunk, split train/validation
    tokenizer   train a Hugging Face fast tokenizer (BPE / WordPiece / Unigram)
    trainer     train or fine-tune (LoRA / full) a causal or masked LM on CPU
    evaluate    perplexity + sample generations
    optimize    int8 dynamic quantization, pruning, half precision
    serving     Docker image + container that serves a model over HTTP

Everything here is synchronous and CPU-friendly; handlers run it in a thread.
"""
