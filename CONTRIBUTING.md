# Contributing to FORGE

## Development setup

Requirements: git, bash, python3 (3.10+), and an OpenCode installation for
live agent checks (optional; tests skip when absent).

  git clone <repository>
  cd forge
  python3 -m unittest discover -s tests
  tools/forge-validate distribution
  tools/forge-bench --mode deterministic

## Ground rules

- Keep the tree portable: no machine-specific paths, no personal data, no
  credentials, no provider/model pins in distributable agents.
- No wildcard allow permissions. Run tools/forge-validate before committing.
- Tests must be deterministic and offline where possible; live checks skip
  when the environment is unavailable.
- Never claim verification you did not run. Mark unverified items clearly.
- One logical change per commit with a meaningful message.

## Pull requests

Describe the problem, the change, and the evidence (commands + actual
results). CI must pass. Security-sensitive changes should explain the
threat model impact.

## License

By contributing you agree that your contribution is licensed under the MIT
License (see LICENSE).
