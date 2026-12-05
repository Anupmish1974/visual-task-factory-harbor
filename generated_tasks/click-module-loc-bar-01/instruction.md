# Module Size Audit (bar chart)

The image `/workspace/loc_chart.png` is a bar chart of the 4 largest modules of `pallets/click @ cf19179`.

## Definitions
- **LOC** = number of physical lines in the module file (what `wc -l` reports).

## Questions
1. Which module is the largest, and how many lines does it have?
2. Which module is second largest, and how many lines does it have?
3. What is the difference in lines between the two?
4. What is the total LOC across all 4 bars?

## Output
Write your final answers to `/workspace/answer.json` as a single JSON object with exactly these keys:

```json
{
  "largest_module": "<string>",
  "largest_lines": "<integer>",
  "second_largest_module": "<string>",
  "second_largest_lines": "<integer>",
  "line_difference": "<integer>",
  "total_lines": "<integer>"
}
```

Rules:
- Module names are file names including the `.py` extension (for example `core.py`).
- Lists of names must be sorted alphabetically.
- Integers and decimals must be JSON numbers (`3`, `12.5`), not strings (`"3"`). Booleans are the JSON literals `true` / `false`.
- Round decimals to 2 places. Do not add comments or extra text to the JSON file.
- Use only the information in the provided image(s); the answer must be derivable from them.
