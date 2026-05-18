# Studio Prompt Template Import Schema

The private token import endpoint accepts JSON, JSON arrays, JSONL, and Markdown, but this skill should emit the canonical JSON object below.

```json
{
  "source": "source-id",
  "source_url": "https://optional.source/",
  "author": "@optional",
  "items": []
}
```

## Top-Level Fields

- `source` required string. Stable source identifier such as `awesome-gpt-image-2`, `repo-owner-name`, `docs-site-name`, or `manual-import-2026-05-18`.
- `source_url` optional string. Source collection URL.
- `author` optional string. Collection-level author.
- `items` required array.

## Item Fields

Required:

- `source_key` string, unique within `source`.
- `title` string. Simplified Chinese public display title; do not preserve English source titles or category-prefix hybrids.
- `summary` string. Simplified Chinese public summary for Studio reviewers/public cards.
- `prompt` string, executable image prompt.

Recommended:

- `category` string. Simplified Chinese public category for user-visible filtering.
- `tags` array of strings. Simplified Chinese public tags for user-visible search/filter UI.
- `params` object.
- `source_url` string for item-level source.
- `author` string for item-level author.

Accepted aliases seen in source can be normalized before output:

- `description` -> `summary`
- `original_prompt`, `executable_prompt`, `text` -> `prompt`
- `aspectRatio` -> `aspect_ratio`
- `outputFormat` -> `output_format`

## Params

Common params:

```json
{
  "model": "gpt-image-2",
  "width": 1536,
  "height": 2048,
  "aspect_ratio": "3:4",
  "quality": "high",
  "output_format": "png",
  "background": "opaque"
}
```

Rules:

- `model` defaults to `gpt-image-2` if not specified.
- `width` and `height` must be positive integers when present.
- `aspect_ratio` should be `W:H`, such as `1:1`, `3:4`, `4:3`, `16:9`, `9:16`, `2:3`, `3:2`, or `21:9`.
- `quality`: `auto`, `low`, `medium`, `high`.
- `output_format`: `png`, `jpeg`, `webp`.
- `background`: `auto`, `opaque`.

Do not include:

- `status`, `published_at`, `reviewed_by`, `runs`, `preview_assets`, `preview_urls`.
- API tokens, cookies, local user IDs, or admin role fields.
- Generated image outputs unless they are source metadata and the importer explicitly supports them later.

## Example

```json
{
  "source": "awesome-gpt-image-2",
  "source_url": "https://github.com/example/awesome-gpt-image-2",
  "items": [
    {
      "source_key": "case-151",
      "title": "电商护肤品微缩场景主图",
      "summary": "用微缩立体布景呈现高端护肤品，适合电商主图和广告图。",
      "prompt": "Create a premium e-commerce skincare advertisement...",
      "category": "电商",
      "tags": ["商品图", "广告", "护肤"],
      "params": {
        "model": "gpt-image-2",
        "width": 1536,
        "height": 2048,
        "aspect_ratio": "3:4",
        "quality": "high",
        "output_format": "png",
        "background": "opaque"
      },
      "source_url": "https://example.com/case-151",
      "author": "@source"
    }
  ]
}
```
