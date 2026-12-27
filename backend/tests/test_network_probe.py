"""Server > Network: LAN-direct first, Tailscale fallback, sync debt."""
import subprocess

from app.services.network_probe import (
    DEVICES,
    local_repos,
    preferred_route,
    sync_state,
    tailnet_host,
)


def test_land_is_everland_agentdigital_wonderland():
    assert [d["id"] for d in DEVICES] == [
        "everland", "agentdigital", "wonderland"]
    assert tailnet_host("everland") == "everland.tailc7bdeb.ts.net"
    assert DEVICES[0]["space"] == "wizard"
    assert DEVICES[1]["lan_hosts"] == ["agentdigital.local"]


def test_lan_direct_wins_and_tailscale_is_the_away_fallback():
    assert preferred_route(True, True, False) == "lan-direct"
    assert preferred_route(False, True, False) == "tailscale-fallback"
    assert preferred_route(False, False, False) == "unreachable"
    assert preferred_route(False, False, True) == "self"


def test_sync_state_names_the_debt():
    assert sync_state(0, 0, 0, True) == "clean"
    assert sync_state(2, 0, 0, True) == "dirty"
    assert sync_state(0, 3, 0, True) == "ahead"
    assert sync_state(0, 0, 1, True) == "behind"
    assert sync_state(0, 3, 1, True) == "diverged"
    assert sync_state(0, 0, 0, False) == "no-upstream"


def test_local_repos_reads_real_git_state(tmp_path):
    repo = tmp_path / "MarkSmith"
    repo.mkdir()
    (repo / "package.json").write_text('{"version": "9.9.9"}')
    for args in (["init", "-q"], ["config", "user.email", "t@example.com"],
                 ["config", "user.name", "Test"], ["add", "."],
                 ["commit", "-qm", "seed"]):
        subprocess.run(["git", *args], cwd=repo, check=True)
    (repo / "dirty.txt").write_text("x")
    (tmp_path / "not-a-repo").mkdir()
    rows = local_repos(tmp_path)
    assert len(rows) == 1
    assert rows[0]["name"] == "MarkSmith"
    assert rows[0]["version"] == "9.9.9"
    assert rows[0]["dirty"] == 1
    assert rows[0]["sync"] == "dirty"
    assert rows[0]["head"]
