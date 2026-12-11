# Codex CLI memory audit

Run `hyprkill optimize codex` from the workstation you want to measure.
The command samples Linux process memory and reads the current user's
`$CODEX_HOME/config.toml`, with `~/.codex/config.toml` as the default. Use
`--pid PID` to include a known launcher or wrapper and `--config FILE` to
inspect a different ordinary, user-owned TOML file.

The report follows PID and parent PID links from detected Codex processes
and explicit roots. It counts each process once and groups recognized MCP
and browser processes with their descendants. Other helper processes are
reported as generic descendants. A separate browser, a detached helper,
or an MCP server running on another machine may be outside the sampled
trees. A generic interpreter can host multiple kinds of tools, and its
name alone cannot identify a particular plugin or service. The report
omits command lines, environment variables, paths, and executable names.

Use the sum of proportional set size (PSS) to compare attributed RAM.
PSS divides shared pages among the processes mapping them. Resident set
size (RSS) includes the full shared mappings for each process, and unique
set size (USS) counts resident private pages. Sizes are in KiB. Check the
sample counts for each metric to see how much of the tree contributed to
the totals. A `null` total means the audit obtained no readings for that
metric.

The config section reports explicit agent settings and counts of MCP,
plugin, and app entries by their declared activation state. It summarizes
one file. Profiles, trusted project settings, managed requirements, and
account configuration can affect the settings a session actually uses.
The audit returns neither endpoint details nor service identifiers.
[OpenAI configuration basics](https://developers.openai.com/codex/config-basic)

## Try a smaller concurrency limit in a new session

For a task that benefits from a little parallel work, try a limit of two
open subagent threads. On Codex CLI 0.175.0, the bundled help lists
`-c key=value` as a deprecated per-invocation override. The versioned
schema and the current Codex documentation both list the concurrency key.
The limit excludes the primary thread.
[Codex 0.175.0 configuration schema](https://github.com/openai/codex/blob/rust-v0.175.0/codex-rs/core/config.schema.json)
[OpenAI subagent configuration](https://developers.openai.com/codex/multi-agent)

```bash
codex -c 'agents.max_concurrent_threads_per_session=2'
```

If the active configuration uses the legacy `agents.max_threads` alias,
use that key for the override. [Codex 0.175.0 configuration source](https://github.com/openai/codex/blob/rust-v0.175.0/codex-rs/config/src/config_toml.rs)

Invoke this only when starting the next comparable workload. Run the
usual invocation again to drop the override. Compare the same task and
tool usage with and without the cap. A lower cap can reduce overlapping
local helpers when subagents would otherwise run concurrently. Measure
PSS during those operations to determine the effect on this workstation.
