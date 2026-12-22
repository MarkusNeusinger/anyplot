"""The letter that the example subject of a new implementation starts with.

The runs that generate a plot type's libraries cannot see each other, and with the same prompt most of them
choose the same example. A letter of its own for each library keeps the subjects apart without a list of topics
in every spec: `impl-generate.yml` hands it to a first implementation as a prompt variable.
"""

from __future__ import annotations

import zlib

from core.constants import SUPPORTED_LIBRARIES


# Without J, K, Q, U, X, Y and Z: too few everyday subjects start with them.
LETTERS = "ABCDEFGHILMNOPRSTVW"


def example_letter(spec_id: str, library: str) -> str:
    """The library's letter for this spec: different for every library, and the same again on a retry.

    The spec id moves the start of the alphabet, so a library does not keep one letter across the catalogue.
    """
    start = zlib.crc32(spec_id.encode())
    return LETTERS[(start + sorted(SUPPORTED_LIBRARIES).index(library)) % len(LETTERS)]
