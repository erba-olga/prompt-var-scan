# prompt-var-scan

Prompt files often grow a small vocabulary of template variables. prompt-var-scan scans Markdown prompts, lists the variables each file declares with `@var`, and compares that set with the `{{ name }}` placeholders the prompt actually uses.

## What it checks
- Declarations use a line that starts with `@var name` and may include a default after `=`.
- Placeholders use `{{ name }}` with optional spaces.
- Unused declarations are variables that never appear in a placeholder.
- Unknown placeholders are references without a matching declaration in the same file.
- Every file is evaluated on its own; variables do not leak between prompts.

## Usage
```sh
pvars prompts/*.md
pvars prompts/*.md --strict
pvars prompts/*.md --json
```

Example output:
```
prompts/dns.md: 3 declared, 2 used
  unused: ttl
  unknown: zone_name
```

`--strict` exits with status 1 when any file has unused or unknown variables. Without `--strict`, the report is printed and the command exits 0.

## Edge cases
- A declaration with no default is valid.
- A placeholder inside a default value is still scanned as a reference.
- Duplicate declarations are reported through the counts, not merged.
- Missing files return exit status 2 and an error on stderr.
- The scanner reads UTF-8 text and does not parse YAML front matter.

## Tests
```sh
python -m unittest discover -s tests
```
