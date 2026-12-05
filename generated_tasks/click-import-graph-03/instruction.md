# Reachability on the Import Graph

The image `/workspace/graph.png` is a directed import graph among eleven modules of `pallets/click @ cf19179`. Edges are drawn with arrowheads at the *imported* module; pairs of modules that import each other are drawn in red as two opposite curved arrows.

## Definitions
- **Import edge A → B** = module A contains an import of sibling module B from the same package (`from .B import …`, `from . import B`, or `import <pkg>.B`), at any nesting level.
- A **path** follows arrows in their drawn direction; its length is the number of edges used.

## Questions
1. What is the length of the shortest directed path from `termui.py` to `parser.py`?
2. How many *other* modules are reachable from `termui.py` by following arrows (not counting `termui.py` itself)?
3. Can `formatting.py` reach `utils.py` by following arrows? (true/false)

## Output
Write your final answers to `/workspace/answer.json` as a single JSON object with exactly these keys:

```json
{
  "shortest_path_length": "<integer>",
  "reachable_from_termui_count": "<integer>",
  "formatting_can_reach_utils": "<true|false>"
}
```

Rules:
- Module names are file names including the `.py` extension (for example `core.py`).
- Lists of names must be sorted alphabetically.
- Integers and decimals must be JSON numbers (`3`, `12.5`), not strings (`"3"`). Booleans are the JSON literals `true` / `false`.
- Round decimals to 2 places. Do not add comments or extra text to the JSON file.
- Use only the information in the provided image(s); the answer must be derivable from them.
