# Build a portable definition

This reference covers schema `20261128.01`. Use the server's supported schema for new flows. Preserve the existing version on edits. If it differs, check the installed schema before changing fields. Flow IDs are server-assigned decimal strings. The source goes in `flow_definition`. Never insert read-response metadata into it.

## Resolve choices

Every tenant-scoped lookup includes `tenant_key`. For page-based results continue through `pagination.total_pages` with `page_size` up to 50. For cursor results pass `next_cursor` as `cursor` with the same scope until null. A permission error, unavailable catalog or truncated result cannot establish that a resource is absent. If the installed server lacks a lookup, obtain an authorized exact choice before saving a dependent field.

| Input | Resolution |
| --- | --- |
| Provider and credential | `list_services(capability)` gives connected choices including permitted inherited services. Use native `provider_id` and `credential_name` together. Never include secret payloads. |
| Model | `list_provider_models(provider, capability)` returns IDs. Use one matching the selected service, speech mode and languages. A public model listing alone does not establish access. |
| Voice | `list_flow_voices(provider, capability, model, credential_name)` for speech synthesis or native speech. Use supported search, cursor or exact `voice_id`. Store the returned ID at the option named by `voices.parameter`, e.g. `options.voice` or `options.speaker`. Preserve inactive selections too. |
| Tool | `list_flow_tools` supplies `type`, `tool`, optional `integration`. Filter by the saved MCP service ID from `list_services(capability="tools")`. Use a short unique local alias starting with a letter. Keep registered names, remote tool names and integration IDs distinct. Never expose a server URL or OAuth token as integration. |
| Approved receiver | `list_flow_destinations` returns the exact URL for `data_request.settings.url`. Query-bearing URLs may be omitted. Verify which fields the receiver expects and returns, who may see them and whether sharing was authorized. Ask for the contract if absent. Never infer it from the URL. |
| Human telephone connection | `list_flow_connections` gives service keys and paired SIP choices. Copy only `service`, `connection_type` and `sip_credential_id` when present. For Asterisk use the exact returned pair. Never derive it or use a password. |
| Carrier number | `list_flow_numbers(service, flow_id?)` requires flow write access. For edits pass the current flow ID. Check incoming availability and avoid route collisions. A staff dial target or extension comes from the approved brief. |
| Local references | Resolve participant keys, tool aliases, variable sections and property paths inside the candidate. Keep `participant_key_sequence` monotonic and allocate new p-numbers above both the existing high water mark and returned `participant_key_floor`. Never reuse a retired key. Preserve existing guardrail IDs on their owner and omit IDs for new questions. |

## Starting shape

This incoming web example is a template. Replace every uppercase placeholder with a discovered value or appropriate option key. Remove unneeded options only when the model allows it. Check the names and descriptions against the actual brief.

```json
{
  "schema_version": "20261128.01",
  "name": "Appointment desk",
  "incoming_call": {"caller": "visitor", "handled_by": "desk"},
  "defaults": {
    "model_type": "llm",
    "capabilities": {
      "speech_to_text": {"provider": "STT", "model": "STT_MODEL", "credential_name": "STT_BINDING"},
      "model_inference": {"provider": "LLM", "model": "LLM_MODEL", "credential_name": "LLM_BINDING"},
      "text_to_speech": {"provider": "TTS", "model": "TTS_MODEL", "credential_name": "TTS_BINDING", "options": {"VOICE_PARAMETER": "VOICE_ID"}}
    }
  },
  "media_policy": {"record_audio": false, "save_transcripts": false},
  "participants": {
    "visitor": {"type": "human", "name": "Visitor", "connection": {"service": "web", "mode": "receive", "admission": "start_call"}},
    "desk": {
      "type": "agent", "name": "Reception",
      "first_message": {"mode": "fixed_text", "text": "Welcome. How can I help?"},
      "prompt": "Help visitors understand how to request an appointment. Ask one question at a time. Never promise a booking. If the visitor is finished, say goodbye and end the call.",
      "tools": {"finish": {"type": "platform", "tool": "hangup"}}
    }
  }
}
```
