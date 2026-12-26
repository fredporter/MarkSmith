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

CMMint is the optional always-on Linux backbone. The product device id for that machine remains `dell-mint`.

Without CMMint there is no home network. MarkSmith on the MacBook and MarkSmith on the iMac are independent installations. They do not read each other's schedules. iCloud and services local to each machine stay outside this contract.

When CMMint is present and a named federation transport is recorded, CMMint can read the MacBook and iMac schedule summaries from their ops projection. A Mac reads CMMint. Cronova itself stays host-local and loopback.

Maintenance dispatch stays with the in-process scheduler until the shadow window is clean. Cronova can own the minute wakeup. It does not take maintenance ownership while owner-lagging verdicts remain.
