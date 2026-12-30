# Contributing

Issues and pull requests for real incident-triage gaps are welcome.

- Reproduce a bug with synthetic data or a sanitized example.
- Keep the CLI read-only and avoid secrets, customer details, internal hostnames and employer-owned material.
- Add a regression test where appropriate.
- Run `python3 -m unittest discover -s tests -v` and `python3 sre_snapshot.py --demo`.
- Describe what you changed, how you verified it, and what you could not verify.

Please keep examples small and avoid changing metric semantics without documenting the denominator, units and missing-data behavior.
