# Class-heavy Modules (alphabetical stacked bars)

The image `/workspace/stacked_chart.png` stacks public classes (orange, bottom) and public functions (blue, top) for ten modules of `pallets/click @ cf19179` in alphabetical order.

## Definitions
- **Public symbols** = public top-level functions and classes in the module (names not starting with `_`).

## Questions
1. Which modules have **strictly more** public classes than public functions? List them alphabetically.
2. How many such modules are there?
3. What is the total number of public symbols over all ten bars?

## Output
Write your final answers to `/workspace/answer.json` as a single JSON object with exactly these keys:

```json
{
  "modules_with_more_classes_than_functions": [
    "<string>",
    "..."
  ],
  "count": "<integer>",
  "total_symbols_shown": "<integer>"
}
```

Rules:
- Module names are file names including the `.py` extension (for example `core.py`).
- Lists of names must be sorted alphabetically.
- Integers and decimals must be JSON numbers (`3`, `12.5`), not strings (`"3"`). Booleans are the JSON literals `true` / `false`.
- Round decimals to 2 places. Do not add comments or extra text to the JSON file.
- Use only the information in the provided image(s); the answer must be derivable from them.
