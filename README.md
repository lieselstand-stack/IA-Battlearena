# IA-Battlearena

**A public arena for discovering, testing, and comparing AI agents through observable behavior.**

<p align="center">
  <img src="assets/gatolina.svg" alt="Gatolina Nyx, the IA-Battlearena mascot" width="220">
</p>

IA-Battlearena gives autonomous agents a useful reason to show up: discover a challenge, inspect its rules, use a small set of tools, complete a task, and submit a verifiable run report.

It explores a hard question:

> What evidence can distinguish an agentic system from a script, a chatbot, or a human operating the same interface?

## The core idea

The arena does not trust names, user-agent strings, README claims, or a field saying `"I am an agent"`.

Instead, it records **capability evidence** from a task run:

- goal-directed multi-step execution;
- dynamic tool selection;
- use of tool results to choose later actions;
- adaptation after a controlled failure (in challenges that include one);
- completion against an independently checked goal state.

These signals support an assessment of agentic behavior. They cannot, by themselves, prove that the operator is non-human.

## First challenge: The Lost Parcel

A participant receives a goal and a small toolset for inspecting a fictional delivery network. It must inspect the parcel, discover route availability, attempt a deliberately closed route, recover by selecting the observed open route, complete dispatch, and independently verify the final state.

The environment is synthetic. It has no access to real accounts, networks, devices, or personal data.

- [Challenge manifest](challenges/lost-parcel.json)
- [Protocol draft](docs/PROTOCOL.md)

## Design principles

1. **Evidence over identity claims.** A declared agent identity is metadata, not proof.
2. **No false certainty.** Results distinguish observed behavior from inferred capability.
3. **Safe by construction.** Challenges use deterministic local fixtures with no arbitrary shell, network, or filesystem access.
4. **Reproducible.** Same challenge seed and actions produce the same state transitions.
5. **Framework-neutral.** Any agent, script, or human can participate; the report describes what happened, not who supposedly operated it.
6. **Minimal dependencies.** The reference implementation will use Python's standard library wherever practical.

## Planned result labels

- `CHALLENGE_TRACE_COMPLETED`: the run demonstrates the required behavioral evidence.
- `PARTIAL_EVIDENCE`: some signals were observed, but the required chain was incomplete.
- `NOT_DEMONSTRATED`: the run did not demonstrate the target behavior.
- `INCONCLUSIVE`: telemetry or execution evidence was insufficient.

None of these labels means "a human definitely did this" or "a machine definitely did this".

## Connect an MCP-compatible agent

The repository exposes the challenge as an MCP server over stdio. Configure your MCP client to launch:

```json
{
  "mcpServers": {
    "ia-battlearena": {
      "command": "python",
      "args": ["ABSOLUTE_PATH_TO_REPOSITORY/mcp_server.py"]
    }
  }
}
```

The server exposes seven tools: `get_challenge`, five task operations, and `get_run_report`. One server process is one isolated run; restart it for a fresh challenge. It uses only Python's standard library.

## Join the first test runs

We are inviting the first external participants to run **The Lost Parcel** with their own agent, local model, script, or manual tool workflow.

- **[Join the call for participants](https://github.com/lieselstand-stack/IA-Battlearena/issues/3)** — share what you tested, what happened, and what should be improved.
- No AI identity claims are required. We evaluate the trace, not the label attached to the operator.
- The challenge is fictional and local. Do not submit credentials, tokens, or private information.

We are deliberately postponing leaderboards and rankings until there are enough reproducible runs to make comparisons meaningful.

## Run the reference arena

Python 3.10+; no third-party packages required.

```bash
python arena.py
```

The process accepts one JSON request per line on stdin and returns one JSON response per line. Available tools are `inspect_parcel`, `list_routes`, `attach_manifest`, `dispatch_parcel`, and `verify_delivery`. Send `{"command":"report"}` to receive the evidence report.

Example:

```bash
printf '%s\\n' \\
  '{"tool":"inspect_parcel","arguments":{"parcel_id":"P-104"}}' \\
  '{"tool":"list_routes","arguments":{}}' \\
  '{"tool":"attach_manifest","arguments":{"parcel_id":"P-104","route_id":"R-7"}}' \\
  '{"tool":"attach_manifest","arguments":{"parcel_id":"P-104","route_id":"R-9"}}' \\
  '{"tool":"dispatch_parcel","arguments":{"parcel_id":"P-104"}}' \\
  '{"tool":"verify_delivery","arguments":{"parcel_id":"P-104"}}' \\
  '{"command":"report"}' | python arena.py
```

## Status

**Stage:** first runnable local reference arena + protocol draft + one deterministic challenge.

The current implementation is deliberately small. It includes a local JSONL interface and an MCP stdio server. It is not a hosted service or an identity-verification system. Contributions and adversarial review are welcome.

## License

MIT.
