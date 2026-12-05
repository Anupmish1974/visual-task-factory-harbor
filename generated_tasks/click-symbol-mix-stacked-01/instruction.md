# Classes vs Functions (stacked bars)

The image `/workspace/stacked_chart.png` stacks public classes (orange) and public functions (blue) for the eight modules of `pallets/click @ cf19179` with the most public symbols.

## Definitions
- **Public symbols** = public top-level functions and classes in the module (names not starting with `_`).

## Questions
1. Which module has the most public classes, and how many?
2. What is the total number of public classes over all eight bars?
3. What is the total number of public functions over all eight bars?
4. For the module with the most classes, what percentage of its symbols are classes (2 decimals)?

## Output
Write your final answers to `/workspace/answer.json` as a single JSON object with exactly these keys:

```json
{
  "most_classes_module": "<string>",
  "most_classes_count": "<integer>",
  "total_classes": "<integer>",
  "total_functions": "<integer>",
  "class_share_percent_of_most_classes_module": "<number, 2 decimals>"
}
```

Rules:
- Module names are file names including the `.py` extension (for example `core.py`).
- Lists of names must be sorted alphabetically.
- Integers and decimals must be JSON numbers (`3`, `12.5`), not strings (`"3"`). Booleans are the JSON literals `true` / `false`.
- Round decimals to 2 places. Do not add comments or extra text to the JSON file.
- Use only the information in the provided image(s); the answer must be derivable from them.
