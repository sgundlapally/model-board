# Model Board

A small public catalog of current AI models from OpenAI, Anthropic, Google, and xAI. Company watchers read the official pages, a checker holds back any field the source does not support, and a publisher writes only checked cards.

The catalog is the public site. A-Proof stays a separate monitor for the agents and is not linked from Model Board.

## Run locally

```bash
python3 -m agents.run
python3 -m http.server 8080 --directory web
```

Open http://127.0.0.1:8080. Start with the job, then compare the models that fit.

## What the agents do

| Agent | Job |
| --- | --- |
| OpenAI watcher | Read OpenAI model docs and propose cards |
| Anthropic watcher | Read Claude model docs and propose cards |
| Google watcher | Read Gemini model and pricing docs and propose cards |
| xAI watcher | Read Grok model docs and propose cards |
| Checker | Confirm every proposed field appears on the source page |
| Publisher | Write the site catalog only after the check passes |

A failed fetch, a missing source, or a field the page does not support stays unpublished.

## A-Proof

Catalog agents write events to `.data/events.jsonl`. A-Proof loads that file as the Model Board application. Open Fleet to see the six agents.

## Host on AWS

The site is a static catalog on S3 and CloudFront. The same agents can run on a schedule in Lambda. See `infra/`.
