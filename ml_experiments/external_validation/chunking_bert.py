"""Fixed-setting word chunking for BERT external validation."""

from typing import List


def chunk_words(text: str, chunk_size: int = 200, overlap: int = 40) -> List[str]:
    """Split text into word chunks of `chunk_size` with `overlap` words."""
    words = str(text).split()
    if not words:
        return [""]
    if len(words) <= chunk_size:
        return [" ".join(words)]
    stride = chunk_size - overlap
    if stride <= 0:
        raise ValueError("chunk_size must be greater than overlap")
    chunks: List[str] = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start += stride
    return chunks
