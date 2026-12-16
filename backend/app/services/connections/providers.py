"""Connection provider adapters. Apple local-apps only.

The Google direct-cloud adapter was retired on 16 December 2026 with
uCoreGoo; Muse connectors own cloud Google access. Existing Google
connection records remain readable in the store but fail closed in
the engine.
"""
from .apple import AppleAdapter  # noqa: F401
from .capabilities import provider_capabilities  # noqa: F401
