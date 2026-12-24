# heatmap-missingness: Missing Data Matrix (Nullity Matrix)

## Description

A missing data matrix, also called a nullity matrix, has one column per variable and one thin row per record. A present cell is filled and a missing cell stays empty, so the gaps of a table show up as breaks in otherwise solid columns. Analysts draw it as a first step in data cleaning, because it shows at a glance where a table has gaps, which variables are complete, and which variables are missing together in the same records.

## Applications

- Checking a patient or survey table for gaps before an analysis
- Finding the period in which a sensor or a data source delivered nothing
- Deciding which variables are complete enough to use in a model

## Data

- `record` (integer) - position of the record in the source table, for example 17
- `variable_1` to `variable_n` (any type, may be empty) - the raw columns of the table, for example `age` 47, `income` empty, `blood_pressure` 128, `visit_date` 2026-03-02
- Size: about 200 records and 8 to 12 variables of an invented table
- Example: an invented patient table with columns such as `age`, `sex`, `income`, `blood_pressure`, `cholesterol`, `bmi`, `smoker`, `visit_date` and `follow_up_score`
- Whether a cell is present and the share of present values per variable are calculated from the table and are not columns

## Notes

- Only an empty cell counts as missing; a zero or the value false is present
- The records keep the order of the table, because a block of gaps along the rows can point to a period or a source with a problem
- The example data has scattered gaps, one variable without gaps, and one block of consecutive records that is missing in several variables at once
- The share of present values is printed for every variable, for example as a percentage at the top or bottom of its column; only a variable without any gap reads as 100%
- A single missing cell stays visible, and gaps of one record look equally thick everywhere in the matrix
- Neighboring variables are separated from each other, for example by a thin gap or line between columns
- A legend names the two states, present and missing, because some tools draw the missing cells dark instead; the two states differ clearly on a light and on a dark background
- Differs from `heatmap-basic`, which colors each cell by the size of its value: here color shows only whether a value exists, and no value is shown or filled in
- Optional: a narrow sparkline beside the matrix that shows how many variables are present in each record, as in the `missingno` package; where it is drawn, its line, plain or stepped, reaches each record's own count at the height of that record's row
- Where the matrix cells have hover text, it is a short box that names the variable, present or missing, and the record or run of records under the pointer
- Reference: https://book.the-turing-way.org/project-design/missing-data/missing-data-visualising-missingness

## What a good version looks like

- A good version shows: one column per variable labeled with its name and one thin row per record in table order, each cell drawn only in a present color or a missing color, with a legend naming both states.
- A good version shows: the share of present values printed for every variable, with the complete variable reading as fully present and the variables hit by the block reading visibly lower.
- A good version shows: the block of consecutive records missing in several variables at once as an aligned horizontal band across those columns, distinct from the scattered single gaps elsewhere.
- Expected, not a defect: rows far too thin to label individually, many single-record gaps that look like thin specks, and a fully solid column with no gaps.
- A good version shows: where a gap is a single record, it is still visible as a break in its column, neighboring columns stay separated, and the two states contrast clearly in both themes.
- A good version shows: presence only, with no cell colored by its value, no imputed or filled-in values, and no value text inside the cells.
