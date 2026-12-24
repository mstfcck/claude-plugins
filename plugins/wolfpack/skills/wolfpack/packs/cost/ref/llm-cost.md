# LLM and AI call cost

LLM cost is tokens × price, and both can grow without anyone noticing: prompts gain context, users send longer input, agents loop. Model prices, names, context sizes, caching and batch discounts change often: look them up on the provider's pricing and model pages (Context7 or the provider's docs), with URL and date. Never quote a price from memory.

## The cost formula per call

```text
cost = input_tokens × input_price
     + cached_input_tokens × cached_price (+ cache write price, where charged)
     + output_tokens × output_price
     (+ tool, search or image charges, where the provider bills them)
```

Monthly cost = cost per call × calls per user per day × active users × 30. Measure real token counts from the API's usage fields on a sample of real prompts; do not guess from word counts.

## Levers, in the order to try them

| Lever | What it does | When it fits | Check |
|---|---|---|---|
| Right-size the model | use the smallest model that passes the task's eval | classification, extraction, routing, short rewrites | a small eval set with pass criteria, run on each candidate model |
| Bound the output | set max output tokens; ask for a short or structured answer | every call | the bound is in code, not only in the prompt |
| Trim the input | send only the context needed; summarise history; retrieve top-k instead of whole documents | chats, RAG, agents | token count per call stays flat as data grows |
| Prompt caching | reuse a fixed prefix (system prompt, tool definitions, documents) at a lower price | the same long prefix is sent many times | the provider's cache rules: minimum length, time to live, where the cache breakpoint goes; measure the cache hit rate in the usage fields |
| Batch processing | send non-urgent work through the provider's batch API at a discount | nightly jobs, back-fills, evaluations | the provider's turnaround time fits the job |
| Cache results | store answers to identical requests in the product | repeated identical questions, deterministic tasks | cache key includes the model and prompt version |
| Route | a small model first, a bigger one only when needed | mixed difficulty | the router's own cost and error rate |
| Limit agent loops | cap the number of steps and tool calls per task | agents, tool use | a hard cap and a stop reason logged |

## Guardrails in code

1. Max output tokens on every call.
2. A cap on input size from users (characters or tokens) before the call.
3. Per-user and global rate limits; per-user daily quotas on free plans.
4. Timeouts and a retry cap with backoff; do not retry on errors that will repeat (invalid request, content refusal).
5. Log per call: model, input tokens, cached tokens, output tokens, latency, user or tenant ID (not the prompt text if it holds personal data: privacy pack). This makes cost per user visible.
6. A kill switch (feature flag) to turn the AI feature off without a deploy.

## Model choice record

Record each model choice with `wp decide --class directional` (or foundational when it sets the product's cost structure): the task, the models tried, the eval result, the cost per 1,000 calls for each, the pricing source and date, and the reason for the pick.

## Pitfalls

- Sending the whole conversation every turn, so cost grows with the square of the chat length.
- A system prompt that changes a timestamp or ID on every call and so never hits the cache.
- Embedding the same documents again on every deploy.
- Using the most capable model as the default for every task "to be safe".
- Streaming responses that the user abandoned but the server keeps generating.
- Provider keys in client code, where anyone can spend on them (security pack).
- Free trial credits hiding the real cost until they run out: estimate as if they did not exist.
