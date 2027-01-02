"""Fred content tiers: where content may live, enforced fail-closed.

Copied from PublishSmith ``udos_publishing/src/content_tiers.py`` for the
2027 MarkSmith GitHub Pages absorb. Same fail-closed rules; this is the
one checker, not a second invention.

Exactly two tiers:

``published-cloud+mirrored-locally``
    Published to the cloud (e.g. udo.guide / udo.place / WordPress) *and*
    mirrored onto the local home network / decentralised server network
    (everland, iMac, tailnet peers), so it remains accessible offline
    when the cloud or the internet connection is down. The same pattern
    as Depot (``~/Code/Depot``): local installers, latest downloaders
    and updates are fetched once, pinned, and served locally thereafter.

``local-only``
    Never leaves the local machine / home network. No cloud publish, no
    public feed, no WordPress sharing sync, no mirror pull from cloud.

Fail-closed rules:

* Frontmatter without a ``tier:`` line defaults to ``local-only`` --
  silence never publishes.
* A publish manifest must carry an explicit, valid ``tier``; a missing
  or unknown tier stops the publish/feed/package path.
* A ``local-only`` manifest (or a ``local-only`` record inside a
  published manifest) stops the publish path instead of being quietly
  included or quietly dropped.
* ``local-only`` combined with shared/public access is a contradiction
  and raises, rather than guessing which field wins.
"""

from __future__ import annotations

import re
from typing import Any, Mapping, Optional

TIER_PUBLISHED_CLOUD_MIRRORED_LOCALLY = "published-cloud+mirrored-locally"
TIER_LOCAL_ONLY = "local-only"

CONTENT_TIERS = (TIER_PUBLISHED_CLOUD_MIRRORED_LOCALLY, TIER_LOCAL_ONLY)

# Silence is private: undeclared content stays local.
DEFAULT_CONTENT_TIER = TIER_LOCAL_ONLY


class ContentTierError(ValueError):
    """Raised when a content tier is missing, unknown, or contradictory."""


def validate_tier(value: Any, *, context: str = "content") -> str:
    """Return the canonical tier string, or raise (fail-closed)."""
    if isinstance(value, str):
        value = value.strip().strip("\"'")
    if value not in CONTENT_TIERS:
        raise ContentTierError(
            f"{context} tier must be one of {list(CONTENT_TIERS)}, got {value!r}"
        )
    return value


def is_publishable(tier: str) -> bool:
    """True only for the published-cloud+mirrored-locally tier."""
    return validate_tier(tier) == TIER_PUBLISHED_CLOUD_MIRRORED_LOCALLY


def tier_from_frontmatter(
    frontmatter: Mapping[str, Any], *, context: str = "frontmatter"
) -> str:
    """Tier declared in frontmatter; missing/empty defaults to local-only."""
    raw = frontmatter.get("tier")
    if raw is None or (isinstance(raw, str) and not raw.strip().strip("\"'")):
        return DEFAULT_CONTENT_TIER
    return validate_tier(raw, context=context)


def tier_from_markdown(text: str, *, context: str = "frontmatter") -> str:
    """Tier from a markdown document's leading frontmatter block, if any."""
    match = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not match:
        return DEFAULT_CONTENT_TIER
    frontmatter = {}
    for line in match.group(1).splitlines():
        if ":" not in line or line.startswith((" ", "\t")):
            continue
        key, _, value = line.partition(":")
        frontmatter[key.strip()] = value.strip()
    return tier_from_frontmatter(frontmatter, context=context)


def assert_access_matches_tier(tier: str, access: str, *, context: str = "frontmatter") -> str:
    """Reject local-only content claiming shared/public access."""
    tier = validate_tier(tier, context=context)
    if tier == TIER_LOCAL_ONLY and access != "private":
        raise ContentTierError(
            f"{context} tier is {TIER_LOCAL_ONLY} but access is {access!r}; "
            f"declare tier: {TIER_PUBLISHED_CLOUD_MIRRORED_LOCALLY} to share "
            "or publish, or set access: private"
        )
    return tier


def validate_manifest_tier(
    manifest: Any, *, require_publishable: bool = True
) -> str:
    """Validate a publish manifest's tier field, fail-closed.

    Unlike frontmatter, a manifest has no safe default: it is the
    explicit publish instruction, so the tier must be declared.
    """
    if not isinstance(manifest, Mapping):
        raise ContentTierError("publish manifest must be a mapping with a tier field")
    if "tier" not in manifest:
        raise ContentTierError(
            "publish manifest is missing the required tier field "
            f"(one of {list(CONTENT_TIERS)}); refusing to publish undeclared content"
        )
    tier = validate_tier(manifest["tier"], context="publish manifest")
    if require_publishable and tier != TIER_PUBLISHED_CLOUD_MIRRORED_LOCALLY:
        raise ContentTierError(
            f"publish manifest tier is {tier}; local-only content must not "
            "enter the publish/feed/cloud-mirror path"
        )
    return tier


def validate_record_tier(
    record: Mapping[str, Any], manifest_tier: str, *, path: Optional[str] = None
) -> str:
    """A record may repeat the manifest tier, never contradict it.

    A local-only record inside a published manifest is a leak risk and
    raises instead of being silently included or silently dropped.
    """
    if "tier" not in record:
        return manifest_tier
    where = f" {path}" if path else ""
    tier = validate_tier(record["tier"], context=f"manifest record{where}")
    if tier != manifest_tier:
        raise ContentTierError(
            f"manifest record{where} tier {tier!r} contradicts manifest "
            f"tier {manifest_tier!r}; refusing to publish"
        )
    return tier
