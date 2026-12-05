# Cross-Chart Reasoning (two images)

Two images describe the same seven modules of `pallets/click @ cf19179`: `/workspace/loc_chart.png` (lines of code) and `/workspace/symbols_chart.png` (public classes + functions, stacked). Bars are in the same alphabetical order but you must still match modules by name.

## Definitions
- **LOC** = number of physical lines in the module file (what `wc -l` reports).
- **Public symbols** = public top-level functions and classes in the module (names not starting with `_`).
- **Symbol density** = public symbols per 100 LOC = 100 × symbols / LOC.

## Questions
1. Which module has the highest symbol density, and what is it (2 decimals)?
2. Which module has the lowest symbol density, and what is it (2 decimals)?

## Output
Write your final answers to `/workspace/answer.json` as a single JSON object with exactly these keys:

```json
{
  "highest_density_module": "<string>",
  "highest_density_symbols_per_100_loc": "<number, 2 decimals>",
  "lowest_density_module": "<string>",
  "lowest_density_symbols_per_100_loc": "<number, 2 decimals>"
}
```

Rules:
- Module names are file names including the `.py` extension (for example `core.py`).
- Lists of names must be sorted alphabetically.
- Integers and decimals must be JSON numbers (`3`, `12.5`), not strings (`"3"`). Booleans are the JSON literals `true` / `false`.
- Round decimals to 2 places. Do not add comments or extra text to the JSON file.
- Use only the information in the provided image(s); the answer must be derivable from them.
