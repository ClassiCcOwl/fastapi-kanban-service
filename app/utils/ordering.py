from typing import List, Optional

from fractional_indexing import generate_key_between


def get_next_position(existing_positions: List[str]) -> str:
    """
    Return a position string that is lexicographically greater than all existing.

    Examples:
        [] -> "a0"
        ["a0"] -> "a1"
        ["a0", "a1"] -> "a2"
        ["a0", "a1", "a2"] -> "a3"
        ["a9"] -> "aA"
        ["aZ"] -> "b0"
    """
    if not existing_positions:
        return generate_key_between(None, None)  # First item, returns "a0"

    # Get the max position and generate after it
    max_pos = max(existing_positions)
    return generate_key_between(max_pos, None)


def get_position_between(prev: Optional[str], next_pos: Optional[str]) -> str:
    """
    Return a position string between prev and next.

    Examples:
        None, None -> "a0"
        "a0", None -> "a1"
        None, "a2" -> "a1"
        "a0", "a2" -> "a1"
        "a0V", "a1" -> "a0Vn"  # Inserts in between
    """
    return generate_key_between(prev, next_pos)
