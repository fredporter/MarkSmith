<!-- GENERATED from config/agent-shells.toml by scripts/generate_agent_shells.py — edit the registry, regenerate. -->
# Ecosystem map — lanes, hosts, repos, products, shells, skills

## Lanes

| id | name | detail |
|---|---|---|
| user-workflow | User Workflow | Shows/email (FST, Baby Shark, Grindr, ABBA) — side chat, skills + low-power agents |
| engineering | Engineering Dev Flow | MarkSmith family development — main chat, coding agents for backend + skillset |
| echo | Echo Nation | Echo International Aid / Barrel Well — separate again |

## Hosts

| id | name | role | space | detail |
|---|---|---|---|---|
| everland | everland (Dell, Mint) | always-on Linux hub, vault source of truth | wizard | MarkSmith Linux Server; global-knowledge; Beacon; late shift |
| agentdigital | agentdigital (iMac M4) | always-on Apple host | fitzroysttheatre | MarkSmith for Mac; Ollama qwen3.5:9b; SnackMachine bridge; Apple Intelligence |
| wonderland | wonderland (MacBook) | workstation, often offline | fredporter | MarkSmith for Mac; Cursor; sync debt lands on wake |

## Repos

| id | path | lane | detail |
|---|---|---|---|
| MarkSmith | ~/Code/MarkSmith | engineering | core hub, binders, Universal shells/skills registry |
| SnackMachine | ~/Code/Snackbar | engineering | secret store, Popcorn, device skills, bridge |
| FeedMaster | ~/Code/Feedmachine | engineering | feeds, CogSend social Spaces |
| PublishSmith | ~/Code/PublishSmith | engineering | clean-edition publishing, WordPress |
| SnackMachine | ~/Code/SnackMachine | engineering | snack runtime |
| SonicScrewdriver | ~/Code/SonicScrewdriver | engineering | installer, host plan/apply/check/story, Depot |
| uCode | ~/Code/uCode | engineering | grid algebra, Modes 1/7/9, library |
| wp-operations | ~/Code/wp-operations | engineering | WordPress dev kanban, manual-only |
| CogSocial | ~/Code/CogSocial | engineering | social config |
| Groovebox | ~/Code/Groovebox | engineering | music surface |
| HomeNook | ~/Code/HomeNook | engineering | home surface, Music Rewind |
| OllamaAddon | ~/Code/OllamaAddon | engineering | Ollama lane |
| global-knowledge | ~/Code/global-knowledge | engineering | Wizard-owned canonical wiki, Submission updates |
| Depot | ~/Code/Depot | engineering | pinned third-party installers, local only |

## Products

| id | name | repo | detail |
|---|---|---|---|
| marksmith | MarkSmith | MarkSmith | markdown librarian / orchestrator |
| snackbar | SnackMachine | SnackMachine | secrets + device skills |
| feedmachine | FeedMaster | FeedMaster | feeds + social |
| publishsmith | PublishSmith | PublishSmith | publishing |
| sonic | SonicScrewdriver | SonicScrewdriver | install + Setup Story |
| ucode | uCode | uCode | grid library |
| wp-operations | WordPress Operations | wp-operations | manual dev dashboard |

## Shells

| id | name | role | instructions |
|---|---|---|---|
| muse-code | Muse Code | primary | AGENTS.md |
| codex | Codex CLI | batch | AGENTS.md |
| gemini | Gemini CLI | daily | GEMINI.md |
| grok | Grok CLI / Grok Build | daily | AGENTS.md |
| wizolt | wizolt | byok | AGENTS.md |
| claude-code | Claude Code | reference | CLAUDE.md |
| copilot | Copilot CLI | backup | AGENTS.md |
| cursor | Cursor | daily | .cursor/rules/universal.mdc + AGENTS.md |
| mivia | Mivia | watchlist | unverified |
| gary | Gary (marketing) | excluded | n/a |

Canonical skills: 27 in `skills/<name>/SKILL.md`, installed per shell as symlinks by the generator. Registry: `GET /api/agent-shells/skills`.
