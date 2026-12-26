# Device schedule blocks

Each MarkSmith installation keeps its own schedule as a uCode text block, the same shape as the Workflow Block Builder.

```text
RECIPE "macbook"
VERSION 1
DEVICE macbook
TIMEZONE host

CONTAINER "Night"
STEP "Backup"
  USE backup
  AT 03:00
```

`TIMEZONE host` follows that machine's clock. The runtime file is `$UDOS_HOME/config/schedules/<device>.ucode`. Repo templates live in `config/schedules/`.

Terminal:

```sh
python3 scripts/schedule_block.py show
python3 scripts/schedule_block.py compile
python3 scripts/schedule_block.py chips
```

The visual scheduler is Workflow → Blocks. Containers and chip times edit the same text block.

## Home network

The live machine names are `wonderland` (MacBook), `agentdigital` (iMac), and `everland` (Linux). `forge` and Dell are legacy names for Linux. Product schedule ids remain `macbook`, `imac`, and `dell-mint`.

everland is the optional always-on Linux backbone. Without everland there is no home network. MarkSmith on wonderland and MarkSmith on agentdigital are independent installations. They do not read each other's schedules. iCloud and services local to each machine stay outside this contract.

When everland is present and a named federation transport is recorded, everland can read the wonderland and agentdigital schedule summaries from their ops projection. A Mac reads everland. Cronova itself stays host-local and loopback.

SSH and MCP credentials stay in the Snackbar Secret Store. Agents list names and presence only.

Maintenance dispatch stays with the in-process scheduler until the shadow window is clean. Cronova can own the minute wakeup. It does not take maintenance ownership while owner-lagging verdicts remain.
