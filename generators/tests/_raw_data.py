"""Skip markers for tests that require the large raw source datasets.

Those files are distributed via the GitHub release (tag datasets-v1), not the
repository, so tests depending on them must skip when the data is absent.
"""

from pathlib import Path

import pytest

from generators.engines import RAW_DIR


def raw_data_available() -> bool:
    """True when the Volve production workbook is present under datasets/raw."""
    return any(Path(RAW_DIR).rglob("*production data.xlsx")) and any(
        Path(RAW_DIR).rglob("train_FD001.txt")
    )


requires_raw_data = pytest.mark.skipif(
    not raw_data_available(),
    reason="raw source datasets (Volve / C-MAPSS) not present; they are shipped via the datasets-v1 release",
)
