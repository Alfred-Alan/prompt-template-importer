---
name: prompt-template-importer
description: Convert prompt sources into IntelAlloc Studio prompt-template import JSON. Use when the user provides markdown, txt, pasted prompt content, a local file or folder, a GitHub repository/path, or a website URL and wants JSON compatible with the Studio template-library private token/admin import flow.
---

# Prompt Template Importer

Use this skill to turn unstructured or semi-structured prompt collections into the Studio prompt-template import payload:

```json
{
  "source": "source-id",
  "items": []
}
```

The output must be ready for `POST /api/v1/private/prompt-templates/import` or admin draft import. It creates draft candidates only; publishing, preview generation, and safety review remain admin work.

Studio display metadata is Chinese-first: every emitted item must have a Simplified Chinese `title`, `summary`, `category`, and `tags`, even when the executable `prompt` remains in English.

## Workflow

1. Gather source material.
   - For pasted markdown/txt, parse it directly.
   - For local files/folders, read only relevant text-like files first: `.md`, `.txt`, `.json`, `.jsonl`, `.yaml`, `.yml`, `.csv`.
   - For GitHub or website URLs, fetch/read the requested page or repository content. Prefer primary content over navigation, boilerplate, comments, or ads.
   - If the source is large, sample structure first with `rg --files`, headings, file names, or tables of contents, then process in batches.

2. Extract prompt candidates.
   - Treat each distinct reusable image prompt as one item.
   - Keep executable prompts in the original language when possible, especially English source prompts.
   - Do not invent missing prompt bodies. If a page only describes a template but has no executable prompt, skip it or mark it as needing source clarification.
   - Preserve source attribution with `source_url`, `author`, and a stable `source_key`.

3. Normalize metadata.
   - `title`: required Simplified Chinese display title. Translate or rewrite the source idea into natural Chinese; do not preserve English source titles in `title`.
   - `summary`: required Simplified Chinese sentence describing what the prompt creates and when to use it.
   - Never emit mixed labels such as `UI素材 - Anime Girl and Man Date Photo Collage`, category-prefix titles, or Chinese category plus English title. Prefer natural titles like `动漫约会照片拼贴素材`.
   - Avoid Latin letters in `title` and `summary`; translate common terms into Chinese (`UI` -> `界面`, `logo` -> `标志`, `3D` -> `三维`, `poster` -> `海报`) unless the term is an unavoidable brand/name.
   - `category`: required Simplified Chinese public category. Use a controlled category when possible: `电商`, `海报`, `摄影`, `人像角色`, `界面素材`, `广告创意`, `对比参考`, `插画设计`, `建筑空间`, `美食`, `时尚`, `品牌标志`, `教育`, `社媒内容`.
   - `tags`: 2-8 Simplified Chinese short tags for user-visible search and filtering. Use controlled tags when possible, such as `商品图`, `广告`, `香水`, `奢华`, `摄影`, `标志`, `品牌`, `护肤`, `美妆`, `海报`, `样机`, `时尚`, `室内`, `汽水`, `包装`, `三维`, `人物`, `插画`, `动漫`, `电影感`, `界面`, `社媒`, `对比`, `参考`, `社区`, `活动`, `创意`, `食物`, `建筑`, `故事板`.
   - Never emit English category or tag values such as `ecommerce`, `poster`, `ui`, `product`, `advertisement`, `3d`, or `social_media`.
   - `source_key`: stable unique key within `source`, derived from filename, heading slug, URL slug, row id, or a short hash.

4. Normalize image params.
   - Prefer explicit params from source.
   - If absent, use conservative defaults:
     - `model`: `gpt-image-2`
     - `quality`: `auto`
     - `output_format`: `png`
     - `background`: `auto`
   - Include either:
     - `width`, `height`, and optionally `aspect_ratio`, or
     - `aspect_ratio` only when size is not specified, or
     - no size fields if the prompt should stay smart/auto.
   - Only use known values:
     - `quality`: `auto`, `low`, `medium`, `high`
     - `output_format`: `png`, `jpeg`, `webp`
     - `background`: `auto`, `opaque`

5. Emit import JSON only when the user asks for the final artifact.
   - Return a complete JSON object, not fragments.
   - Keep unknown or admin-only fields out unless supported by the import schema.
   - Do not include preview images, generated result URLs, status, run data, publish fields, or local admin role fields.

6. Validate before delivery.
   - Save the generated payload to a temp or requested output file.
   - Run `scripts/validate_import_json.py <payload.json>`.
   - Fix validation errors before presenting final JSON.
   - If the user wants import execution too, use the validated JSON against the private token endpoint only when they provide/confirm the target base URL and token.

## Output Contract

Every final payload should follow `references/import-schema.md`.

Minimum item:

```json
{
  "source_key": "stable-id",
  "title": "中文标题",
  "summary": "一句话说明这个模板适合什么。",
  "prompt": "Executable original prompt...",
  "category": "海报",
  "tags": ["海报", "商业", "插画"],
  "params": {
    "model": "gpt-image-2",
    "quality": "auto",
    "output_format": "png",
    "background": "auto"
  }
}
```

## Quality Bar

- Deduplicate near-identical prompts.
- Keep prompts executable; remove markdown fences, list markers, unrelated explanation, and prompt labels.
- Keep titles and summaries natural, concise, Simplified Chinese, and ready for public cards.
- Keep category and tags natural, concise, Simplified Chinese, and suitable for user-visible search/filter UI.
- Do not use a category name as a title prefix; category belongs in `category`, not in `title`.
- Prefer fewer high-quality templates over many noisy candidates.
- Include `source_url` for every item when source URLs are available.
- Use `author` only when the source clearly names one.
- Preserve placeholders only if they are already part of the prompt. If using Studio `{argument ...}` placeholders, include `default="..."` values so admin runs can execute.

## Resources

- Read `references/import-schema.md` when uncertain about fields or values.
- Use `scripts/validate_import_json.py` to validate generated JSON before delivering it.
