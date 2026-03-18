---
name: discord
description: Interact with Discord via Webhooks or API curls.
---

# Discord API Skill

This skill provides expertise in formatting and sending messages to Discord using Webhooks or the Discord REST API via `curl` in the `run_command` tool.

## Webhook Messages

Sending a basic message:
```bash
curl -H "Content-Type: application/json" \
     -d '{"content": "Hello from Jarvis!"}' \
     $DISCORD_WEBHOOK_URL
```

Sending an Embed (Rich UI):
```bash
curl -H "Content-Type: application/json" \
     -d '{
       "embeds": [{
         "title": "Task Completed",
         "description": "The deployment has finished successfully.",
         "color": 65280
       }]
     }' \
     $DISCORD_WEBHOOK_URL
```

## Guidelines
- **Avoid Markdown Tables**: Discord's markdown table support is limited; prefer lists or code blocks.
- **Mentions**: Mention users using `<@USER_ID>` and channels using `<#CHANNEL_ID>`.
- **Security**: Never hardcode webhook URLs or Bot tokens in scripts. Always use environment variables (e.g., `os.environ.get('DISCORD_WEBHOOK_URL')`).
