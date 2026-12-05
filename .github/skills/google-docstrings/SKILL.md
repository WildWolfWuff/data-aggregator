---
name: google-docstrings
description: 'Add, update, or review Python function, method, and class docstrings in Google style. Use when asked to document Python APIs or convert docstrings to Google style.'
argument-hint: 'Files, modules, or symbols to document'
---

# Google-Style Docstrings

Use the [Napoleon Google-style example](https://sphinxcontrib-napoleon.readthedocs.io/en/latest/example_google.html) as the style reference.

## Checklist

1. Identify the requested files or symbols and inspect their signatures, implementations, existing docstrings, and relevant tests or call sites. When no symbols are specified, target public functions, methods, and classes; include private symbols when explicitly requested. Do not infer behavior from names alone.
2. Add or update docstrings for functions, methods, and classes in the requested scope. Preserve accurate existing details and examples; do not change runtime behavior. Follow the repository's indentation and formatting conventions.
3. Begin with a concise summary; add further description only when useful. Use Google-style sections as applicable: `Args`, `Returns` or `Yields`, `Raises`, and class `Attributes`. Describe parameter names, return values, exceptions, and attributes accurately; omit sections that do not apply. Do not document `self` or `cls` as arguments. Avoid duplicating types already clear from annotations unless local conventions require them.
4. Document only behavior supported by the code or its established contract. Do not invent exceptions, side effects, guarantees, or examples. Preserve meaningful inherited or existing documentation and note uncertainties instead of guessing.
5. Check the edited docstrings against signatures and behavior, then run relevant documentation linting or focused checks when available. Report any checks not run and any unresolved uncertainties.