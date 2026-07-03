def chunk_patch(patch: str, max_chars: int) -> list[str]:
    """Split a patch into chunks that fit within the model context limit."""
    if len(patch) <= max_chars:
        return [patch]

    chunks: list[str] = []
    lines = patch.splitlines(keepends=True)
    current: list[str] = []
    current_len = 0

    for line in lines:
        line_len = len(line)
        if current_len + line_len > max_chars and current:
            chunks.append("".join(current))
            current = [line]
            current_len = line_len
        else:
            current.append(line)
            current_len += line_len

    if current:
        chunks.append("".join(current))

    return chunks
