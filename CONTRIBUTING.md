# Contributing

Thanks for considering a contribution. Early-stage project; small, focused pull requests are easiest
to review.

## Development setup

```bash
uv sync
uv run pre-commit install
uv run pytest
uv run ruff check .
uv run mypy src
```

Use `uv run uvicorn agentgov.main:app --reload` to run the API locally.

## Guidelines

- Write tests for behavior changes; API tests live in `tests/`.
- Keep governance logic deterministic and independent of the model where possible.
- Never commit secrets, `.env` files, or real API keys.
- Do not describe unimplemented behavior as finished in README or docs; mark planned items clearly.
- Record architectural decisions as ADRs under `docs/adr/`.

## Commit messages

Use short imperative subjects, optionally with a conventional-commit prefix such as `feat:`, `fix:`,
`docs:`, `test:`, or `chore:`.

## License

By contributing you agree that your contributions are licensed under the MIT License (inbound =
outbound). No separate CLA is required.
