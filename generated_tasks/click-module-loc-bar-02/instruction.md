# Reference-Line Audit (unsorted horizontal bars)

The image `/workspace/loc_chart.png` shows eight modules of `pallets/click @ cf19179` in alphabetical (not size) order, with a dashed reference line at 500 LOC.

## Definitions
- **LOC** = number of physical lines in the module file (what `wc -l` reports).

## Questions
1. Which module is the smallest?
2. Which modules are strictly above the dashed reference line (500 LOC)?
3. How many are there?
4. What is the mean LOC of the eight modules (2 decimals)?

## Output
Write your final answers to `/workspace/answer.json` as a single JSON object with exactly these keys:

```json
{
  "smallest_module": "<string>",
  "modules_above_reference": [
    "<string>",
    "..."
  ],
  "count_above_reference": "<integer>",
  "mean_loc": "<number, 2 decimals>"
}
```

Rules:
- Module names are file names including the `.py` extension (for example `core.py`).
- Lists of names must be sorted alphabetically.
- Integers and decimals must be JSON numbers (`3`, `12.5`), not strings (`"3"`). Booleans are the JSON literals `true` / `false`.
- Round decimals to 2 places. Do not add comments or extra text to the JSON file.
- Use only the information in the provided image(s); the answer must be derivable from them.
