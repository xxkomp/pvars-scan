# pvars-scan

Find `${variable}` references in prompt files, compare them with declared
variables, and fail strict runs when a declared variable is never used.

## Quick start

```sh
python -m pvars prompts/*.md --strict
```

Declare variables in an HTML comment at the top of a prompt:

```md
<!-- vars: audience, product, tone -->

Write for ${audience} about ${product} in a ${tone} voice.
```

Run the same scan as JSON:

```sh
python -m pvars prompts --json --db :memory:
```

## Flags

| Flag | Default | Behavior |
| --- | --- | --- |
| `paths` | required | Files, directories, or glob patterns. Directories scan `*.md`. |
| `--strict` | off | Exit 1 when a declared variable is unused. |
| `--json` | off | Emit machine-readable results. |
| `--db PATH` | `.pvars.sqlite3` | SQLite file for scan history. |
| `--no-db` | off | Skip persistence. |
| `-h`, `--help` | n/a | Show usage. |

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Scan completed; no strict violations. |
| `1` | Strict mode found unused declared variables. |
| `2` | Usage error, missing path, or unreadable file. |

## Sample output

```text
prompts/launch.md
  declared  audience, product, tone
  used      product, tone
  unused    audience
1 file, 3 vars, 1 unused
```

## Notes

- Declarations are optional. Without them, variables are extracted but never
  marked unused.
- Names match `[A-Za-z_][A-Za-z0-9_.]*` inside `${...}`.
- Duplicate references collapse to one used name per file.
- The SQLite store records each run; use `--no-db` for a pure scan.

## Tests

```sh
python -m unittest discover -s tests -v
```
