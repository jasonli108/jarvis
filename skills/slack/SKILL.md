---
name: slack
description: Interact with Slack API to send messages, react, or manage channels.
---

# Slack API Skill

This skill provides expertise for interacting with Slack via `curl` using the `run_command` tool.

## Prerequisites
You must have a Slack Bot Token (`xoxb-...`) stored in the environment variable `SLACK_BOT_TOKEN`.

## Common Operations

### Send a Message
```bash
curl -X POST https://slack.com/api/chat.postMessage \
     -H "Authorization: Bearer $SLACK_BOT_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
           "channel": "C12345678",
           "text": "Hello from Jarvis! :robot_face:"
         }'
```

### React to a Message
Need the `channel` ID and the `timestamp` (`ts`) of the message.
```bash
curl -X POST https://slack.com/api/reactions.add \
     -H "Authorization: Bearer $SLACK_BOT_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{
           "channel": "C12345678",
           "timestamp": "1712023032.1234",
           "name": "white_check_mark"
         }'
```

## Best Practices
- **Rate Limits**: Slack APIs are strictly rate-limited. Do not loop API calls rapidly.
- **Block Kit**: For complex messages, use Slack Block Kit JSON arrays instead of plain `text`.
