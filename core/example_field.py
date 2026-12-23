"""The field of life that the example data of a new implementation comes from.

The runs that generate a plot type's libraries cannot see each other, and with the same prompt most of them
choose the same example. A field of its own for each library keeps the subjects apart without a list of topics
in every spec: `impl-generate.yml` hands it to a first implementation as a prompt variable.
"""

from __future__ import annotations

import zlib

from core.constants import SUPPORTED_LIBRARIES


# More fields than libraries, so that a spec does not always use the same set.
FIELDS = (
    "farming and food",
    "health and medicine",
    "energy and climate",
    "transport and logistics",
    "arts, music and media",
    "computing and software",
    "nature and wildlife",
    "education and research",
    "sport and leisure",
    "manufacturing and engineering",
    "construction and housing",
    "travel and tourism",
    "retail and trade",
    "city life and public services",
    "physics and astronomy",
    "archaeology and museums",
    "weather and oceans",
    "home and hobbies",
)


def example_field(spec_id: str, library: str) -> str:
    """The library's field for this spec: different for every library, and the same again on a retry.

    The spec id moves the start of the list, so a library does not keep one field across the catalogue.
    """
    start = zlib.crc32(spec_id.encode())
    return FIELDS[(start + sorted(SUPPORTED_LIBRARIES).index(library)) % len(FIELDS)]
