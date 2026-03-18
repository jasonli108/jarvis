---
name: notion
description: Notion API expertise for creating and managing pages, databases, and blocks.
---

# Notion API Skill

Use the Notion API via `curl` to read/update pages, data sources (databases), and blocks.

## API Basics
All requests require the Authorization token and the Notion-Version header. Ensure `NOTION_API_KEY` is set in the environment.

```bash
# Base structure for requests
curl -X GET "https://api.notion.com/v1/..." \
  -H "Authorization: Bearer $NOTION_API_KEY" \
  -H "Notion-Version: 2022-06-28" \
  -H "Content-Type: application/json"
```

## Common Operations

### Search
```bash
curl -X POST "https://api.notion.com/v1/search" \
  -H "Authorization: Bearer $NOTION_API_KEY" \
  -H "Notion-Version: 2022-06-28" \
  -H "Content-Type: application/json" \
  -d '{"query": "Meeting Notes"}'
```

### Create a Page in a Database
```bash
curl -X POST "https://api.notion.com/v1/pages" \
  -H "Authorization: Bearer $NOTION_API_KEY" \
  -H "Notion-Version: 2022-06-28" \
  -H "Content-Type: application/json" \
  -d '{
    "parent": {"database_id": "YOUR_DB_ID"},
    "properties": {
      "Name": {"title": [{"text": {"content": "New Task"}}]},
      "Status": {"select": {"name": "To Do"}}
    }
  }'
```

### Add Blocks to a Page
```bash
curl -X PATCH "https://api.notion.com/v1/blocks/YOUR_PAGE_ID/children" \
  -H "Authorization: Bearer $NOTION_API_KEY" \
  -H "Notion-Version: 2022-06-28" \
  -H "Content-Type: application/json" \
  -d '{
    "children": [
      {
        "object": "block",
        "type": "paragraph",
        "paragraph": {"rich_text": [{"text": {"content": "Task description here."}}]}
      }
    ]
  }'
```

## Property Notes
- IDs are UUIDs.
- The Notion API structure is highly nested. Always ensure JSON structure precisely matches the official API spec.
