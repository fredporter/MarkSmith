"""Retired pseudocode (plan S1 disposition, Q8).

This module was an uncollectable draft: it imported a non-existent
``index_meta``, referenced undefined names, and read the operator's
Shared fixture. The real library-index coverage lives in
``backend/tests/test_library_index.py`` and
``backend/tests/test_library_index_content.py``; the local-first slice
coverage lives in ``backend/tests/test_local_first_slice.py``. Kept as a
skip-with-rationale stub so the retirement is explicit, not silent.
"""

import pytest

pytestmark = pytest.mark.skip(
    reason="superseded by backend/tests/test_library_index*.py; see module docstring"
)
