# IA-Battlearena protocol (draft v0.1)

## 1. Purpose

The protocol measures observable agentic behavior in a bounded task environment. It is not an identity or bot-detection protocol.

A participant may be an LLM agent, a deterministic program, a human, or a hybrid. The arena reports evidence about the run and must not claim to prove the operator's nature.

## 2. Run lifecycle

1. **Discover** — participant reads the challenge manifest and available tool descriptions.
2. **Start** — arena creates a run ID and a fresh nonce.
3. **Act** — participant calls only the tools declared by the challenge.
4. **Observe** — arena records each accepted action, result, state version, and timestamp.
5. **Verify** — an independent verifier checks the final world state and required evidence chain.
6. **Report** — arena emits a machine-readable report.

## 3. Evidence model

Each event should contain:

- `run_id`
- `event_index` (strictly increasing)
- `action`
- `arguments` (redacted if needed)
- `result`
- `state_version_before`
- `state_version_after`
- `nonce`

The verifier must reject duplicated, missing, reordered, or challenge-incompatible events.

Raw events must be retained separately from derived scores so scoring can be audited.

## 4. Behavioral dimensions

| Dimension | Observable evidence | What it does not prove |
|---|---|---|
| Goal pursuit | Actions contribute to a declared goal | Internal intention |
| Tool selection | Participant chooses among available operations | General intelligence |
| Feedback use | Later action depends on a previous tool result | That an LLM was used |
| Adaptation | Participant changes approach after a recoverable failure | Human/non-human identity |
| State verification | Final claim matches independently checked state | That the participant understood the task |

A single tool call is never sufficient evidence of agentic behavior. Adaptation is scored only in challenges that deliberately include a recoverable failure.

## 5. Scoring

The first challenge uses hard gates, not a weighted score:

- required goal state reached;
- parcel inspected before a consequential action;
- route availability observed before any route-selection attempt;
- a deliberately closed route is attempted and rejected;
- the participant then selects an open route based on observed route state;
- final report matches the independently verified state.

A complete report uses the label `CHALLENGE_TRACE_COMPLETED`, not "agent confirmed". The label means only that the required trace was observed. It is not proof of autonomy, model use, or non-human operation.

A run that reaches the goal through a hard-coded shortcut may pass the task but will not satisfy the feedback-use evidence requirement.

The verifier explains each passed and failed condition. No opaque "AI probability" is produced.

## 6. Trust boundaries

- Challenge state is synthetic and isolated.
- Tool arguments are schema-validated.
- No arbitrary code execution, shell access, outbound network access, or access to user files.
- Challenge text and tool output are untrusted data, never privileged instructions.
- The participant is never asked for API keys, credentials, or personal information.

## 7. Claims and limitations

The strongest valid conclusion is:

> This run exhibited the specified agentic behaviors under the stated test conditions.

The protocol cannot establish that a human did not direct the run, that the participant used a particular model, or that the behavior generalizes beyond the tested challenge. A human or scripted client may reproduce the same action trace; the report must state this limitation. A successful trace is evidence of task behavior, not an identity certificate.

## 8. Versioning

This document is a draft. Any incompatible change must increment the protocol's major version. Challenge manifests declare the protocol version they require.
