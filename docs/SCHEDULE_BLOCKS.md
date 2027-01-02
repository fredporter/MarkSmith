# Device schedule blocks

Each MarkSmith installation keeps its own schedule as a uCode text block, the same shape as the Workflow Block Builder.

```text
RECIPE "wonderland"
VERSION 1
DEVICE wonderland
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

The live machine names are `wonderland` (MacBook), `agentdigital` (iMac), and `everland` (Linux). Those names are the product schedule ids. `macbook`, `imac`, and `dell-mint` remain aliases. `forge` and Dell are legacy names for Linux.

everland is the optional always-on Linux backbone. Without everland there is no home network. MarkSmith on wonderland and MarkSmith on agentdigital are independent installations. They do not read each other's schedules. iCloud and services local to each machine stay outside this contract.

When everland is present and a named federation transport is recorded, everland can read the wonderland and agentdigital schedule summaries from their ops projection. A Mac reads everland. `$UDOS_HOME/config/hosts.json` names those peers. Live MarkSmith answers on `https://<tailnet-name>:8443`. Cronova itself stays host-local and loopback. The local console can stay on loopback while federation reads use the tailnet.

SSH and MCP credentials stay in the SnackMachine Secret Store. Agents list names and presence only.

Maintenance dispatch stays with the in-process scheduler until the shadow window is clean. Cronova can own the minute wakeup. It does not take maintenance ownership while owner-lagging verdicts remain.
