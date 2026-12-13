# Hermes Scrollback

Keep a short preview of a large tool result in context. Read the missing lines or search the **original result** without running the command again.

Scrollback is an experimental, in-process [Hermes Agent](https://github.com/NousResearch/hermes-agent) plugin. It uses Python's SQLite and FTS5. No MCP server, external database, model or API key is required by the plugin. It does not modify Hermes core, past messages or skills.

## Example

A command prints 3,500 lines. Hermes gets the beginning, the end, the line count and an `archive_id`. An agent can use that handle with:

- `output_search(archive_id, query="1750")` to find the matching line and its neighbors.
- `output_read(archive_id, start=1749, count=3)` to read those lines exactly, including line endings.

The handle is local to the running plugin and its original owner, session, task and conversation. It expires after one hour at most. **Do not use Scrollback as a log archive.** A task change, restart or context rotation can make an earlier result unavailable.

## Try it safely

Tested with Hermes 1.0.3 at [0d114645](https://github.com/NousResearch/hermes-agent/tree/0d1146454c1f98757ec420f14ab480c29dc8367e), Python 3.14, Linux. Start with a disposable profile. From a reviewed checkout, run `hermes plugins validate .` and the [model-free probes](docs/research/README.md#reproduce) first. To install that checkout in a **new** profile from its root:

```sh
(
  set -eu
  export HERMES_HOME="$(mktemp -d)"
  mkdir -p "$HERMES_HOME/plugins/scrollback"
  cp plugin.yaml __init__.py archive.py "$HERMES_HOME/plugins/scrollback/"
  hermes plugins enable scrollback
  hermes plugins doctor scrollback
  printf 'Test profile: %s\n' "$HERMES_HOME"
)
```

The subshell leaves your regular profile selected. To use the test profile, set `HERMES_HOME` to the printed directory in a separate shell. Enable the `scrollback` toolset if you restrict tools. Use a fresh session after changing plugin settings. To disable, run `hermes plugins disable scrollback` with the same profile selected. Close any processes still serving that profile to discard their in-memory archives.

## What gets shortened?

Only complete, successful `terminal` and single-page `web_extract` results between 10 and 64 KiB that pass the [capture checks](docs/spec/README.md). Errors, short outputs and unknown shapes pass through. The plugin skips capture if Hermes cannot establish the owner or does not advertise the lookup tools. An unbound CLI session may therefore see no change. In read-only mode (`indexed: false`), the plugin still saves results but offers no search index.

**Compatibility warning:** the runtime uses two internal `gateway.session_context` readers for bound route and actor identity. Hermes validation warns about these imports. Re-run the checks after upgrades. This is not an official catalog submission, and hosted plugin isolation is not supported. Treat all tool output as untrusted; the plugin is neither a security boundary nor a substitute for redaction.

See the [specification](docs/spec/README.md) and [measurements](docs/research/README.md). The measured reductions are **tool-response bytes**, not a claim about token bills, speed or task quality. Inspired by [Context Mode](https://github.com/mksglu/context-mode); this is a native implementation, not an adapter or a dependency.
