# Smallest Modules (ratio)

The image `/workspace/loc_chart.png` shows the seven *smallest* module files of `pallets/click @ cf19179`, including the package `__init__.py` and private modules.

## Definitions
- **LOC** = number of physical lines in the module file (what `wc -l` reports).

## Questions
1. Which shown module is the smallest and how many lines does it have?
2. Which shown module is the largest and how many lines does it have?
3. What is the ratio largest / smallest, rounded to 2 decimals?

## Output
Write your final answers to `/workspace/answer.json` as a single JSON object with exactly these keys:

```json
{
  "smallest_module": "<string>",
  "smallest_lines": "<integer>",
  "largest_shown_module": "<string>",
  "largest_shown_lines": "<integer>",
  "ratio_largest_to_smallest": "<number, 2 decimals>"
}
```

Rules:
- Module names are file names including the `.py` extension (for example `core.py`).
- Lists of names must be sorted alphabetically.
- Integers and decimals must be JSON numbers (`3`, `12.5`), not strings (`"3"`). Booleans are the JSON literals `true` / `false`.
- Round decimals to 2 places. Do not add comments or extra text to the JSON file.
- Use only the information in the provided image(s); the answer must be derivable from them.
