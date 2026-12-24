# Voice prompts and bindings

Write instructions for a conversation the caller can hear. Use at least 100 trimmed characters for editor compatibility and at most 32,768 UTF-8 bytes. Put role and scope first. Separate successful actions, missing data, interruptions, failed tools, handoffs and closing. Keep each spoken turn short. Ask one question and wait. Read dates naturally and confirm ambiguous names. Do not speak markup, IDs or tool mechanics. On interruption, answer the new request before resuming. Never report success before the action completes.

For a narrow follow-up, lead with the requested detail. If the caller asks “Which room was that?” and the confirmed result is still current and safe to share, say “Room twelve.” Skip the recap and avoid repeating the lookup. When comparing recordings, measure both the pause before speech and the time until the caller hears the answer.

Give each tool a clear trigger and a nearby example where the agent should answer without using it. For example, “Can you help with bookings?” asks about the service. “Check Tuesday morning” requests a lookup. If the request is unclear, ask one short question. When a lookup takes time, explain the wait in everyday language and answer once the result arrives.

Test both examples and inspect actual tool starts. For sensitive actions, verify that the flow enforces the required permission before any data leaves the call. If the same agent handles general enquiries and verification, consider separating those responsibilities and limiting tool access to the verifier. A handoff alone cannot prove consent.

Example for a scheduling assistant with an enabled availability lookup and a staff transfer:

> Help callers find an appointment time. Ask for the day, then wait. Check availability before offering at most two choices. Say times in the caller's timezone after confirming it. If no slots are available, ask for another day. If the check fails, offer a coordinator. Never claim a booking. On a request for a person, transfer with a brief reason and no personal details. If they decline further help, say goodbye and end the call.

An enabled tool or destination is required for every action. Use actual bindings below when referring to names. The system already supplies action schemas and permitted variable access. Avoid duplicating schemas or placing dynamic records in the prompt. Set the first message separately. For native audio, allow natural pauses and avoid asking the model to emit text tags. Test the actual spoken output.

## Blocked transfers

When the original agent receives a transfer denial, use the relevant `guardrails.before_outgoing_transfer` check’s `response` for private guidance. Add general fallback wording to the agent prompt only if needed. Adapt this example to the caller’s language and the help the agent can provide.

> If a transfer is blocked, explain once that you’re still on the line. Say something like “I couldn’t connect you to a librarian. I can still help you find a book.” Let the caller respond. Don’t repeat the transfer automatically, guess why it failed or read internal instructions aloud.

A keypad action can run without a model turn. If the engine never passes the denial to the agent, wording alone cannot produce a reply. The engine also controls the connection beep. [Check both paths](verification.md#verify-a-blocked-transfer) before changing instructions.

## Lookups and retries

Separate permission to transfer from permission to send information. For example, “Yes, connect me” answers the transfer question. An agent should still answer “Is this the library?” without starting a card lookup. If the front desk only offers help, give the lookup tool to a dedicated verifier. Check which earlier messages the verifier can see and collect missing details there. A prompt alone cannot enforce consent.

For an LLM agent, ask a question on its own turn and wait. Once authorized, invoke `data_request` silently with no arguments. A mixed speech and lookup response is withheld for repair. The agent gets a separate turn for the wait announcement. Avoid polling or using silence as a result.

For automatic retries, describe what to say and how to stop. The engine owns the next request. Leave `idle` and repeated tool instructions out of this path. Adapt the following to the configured limit.

> When the caller asks you to check their card and supplies the required details, start the lookup. If a retry is scheduled, say “I haven't heard back yet, so I'll try once more.” Wait for the result. If the check ends without approval, offer general help. Share card details only after the check succeeds.

For agent-directed retries, state what the agent should do on an eligible timeout, such as asking permission before one more attempt. Include a final fallback. Keep tool bindings aligned with the edited text.

## What gets compiled

Markdown prose supports explicit typed mentions. Pasted labels and email addresses remain literal. Treat inline and fenced code as literal examples. Agent prompts do not perform Liquid interpolation. A bound `{{case.status}}` becomes the reference `case.status`. Instruct the agent to read the value with read_variables before using it. For spaces use `{{case["claim number"]}}`. The participant must have read access. Human transfer notices have a different [Liquid contract](settings.md).

Every selected occurrence needs an entry in `prompt_mentions`. Start is a zero-based UTF-8 byte offset. End is exclusive. Ranges must be sorted, disjoint and match the exact token. Do not count code points, UTF-16 units or bytes in JSON-escaped text. Preserve existing legacy participant labels with their original binding when editing unrelated prose.

Use `python3 scripts/bind_prompt.py` from the installed skill directory. Pipe a JSON array of literal strings and explicitly chosen mention objects to stdin. It writes the prompt and mentions for that agent. For example, with p5 in transfers and read access to case:

```json
[
  "You answer billing questions. Read the current value of ",
  {"kind":"variable","section":"case","field":"status","text":"{{case.status}}"},
  " before describing a case. If the caller asks for a person, use ",
  {"kind":"tool","text":"@tool:transfer","tool_ref":"transfer","target":{"type":"participant_transfer"}},
  " to reach ",
  {"kind":"participant","syntax":"qualified","text":"@participant:p5","participant_ref":"p5"},
  ". Give only the issue category as the reason. If unavailable, offer to continue helping."
]
```

Include literal spacing and punctuation. Pass ordinary text as strings even if it looks like a token. Rebuild ranges whenever prose changes. For an edit, split the original UTF-8 bytes at saved ranges and preserve unchanged mention objects. The helper replaces offsets. It cannot verify permissions, Markdown context or resource availability. Validate on the server.

Tool text is `@tool:<local alias>` and tool_ref is the alias. Choose the exact target:

| Source | Target |
| --- | --- |
| Transfer | `{"type":"participant_transfer"}` |
| Variable access | `{"type":"call_variable","tool":"read_variables"}` |
| Built-in | `{"type":"platform","tool":"hangup"}` |
| Host | `{"type":"host","tool":"<host action>"}` |
| Saved MCP | `{"type":"mcp","integration":"<connection ID>","tool":"<remote name>"}` |

On rename, update the alias token, local tool map, overrides and all affected bindings together. A display-name change alone must preserve participant keys. If a target is removed, explicitly replace or remove related instructions and bindings.
