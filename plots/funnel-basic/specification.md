# funnel-basic: Basic Funnel Chart

## Description

A funnel chart visualizes sequential stages of a process where values progressively decrease from one stage to the next. Each stage is a horizontal segment centered on one vertical axis, either a trapezoid whose slanted sides lead to the next stage or a plain bar, so that the stack narrows from top to bottom and the drop-offs between stages stand out. This chart is ideal for tracking conversion rates, sales pipelines, and multi-step processes where understanding stage-to-stage transitions is critical.

## Applications

- Marketing teams tracking website visitor conversion from awareness through purchase
- Sales organizations visualizing pipeline stages from leads to closed deals
- HR departments analyzing recruitment funnel from applications to hires
- E-commerce platforms monitoring checkout abandonment at each step

## Data

- `stage` (string) - Name of each sequential stage in the process
- `value` (numeric) - Count or amount at each stage, typically decreasing
- Size: 3-8 stages (too many stages reduce readability)
- Example: invented counts for one process followed from start to finish, all stages counted in the same unit, with uneven losses so that one step clearly loses more than the others, and with a last stage still wide enough to read as a segment

## Notes

- Stages should be ordered from largest (top) to smallest (bottom)
- Use distinct colors for each stage to improve visual differentiation
- Label every segment with its value or its percentage, on the segment or next to it
- The width of each segment is proportional to its value relative to the first stage, counted from zero and without a minimum width for small stages

## What a good version looks like

- A good version shows: one segment per stage, stacked in process order and centered on one vertical axis, each as wide as its value's share of the first stage, the smallest ones too. Where the sides slant, the upper edge carries the value and the sides run toward the next stage.
- A good version shows: one distinct color per stage, as the Notes ask, and each stage's name found together with its segment: on it, close beside it, or level with it in a column next to the funnel, where a faint line may bridge a wide gap to a narrow stage.
- A good version shows: every segment labeled with its value or its percentage of the first stage, on the segment where the text fits inside it, or close beside it or with the stage name; the text is readable in both themes, and what is counted is clear from the stage names, the labels or the title.
- A good version shows: the basic variant's single funnel: one segment per stage and no second funnel, comparison series, reference or target lines, a stage highlighted beyond its own color, or callouts such as drop-off notes between the stages.
- Expected, not a defect: plain centered bars as well as trapezoids, connectors between bars, widths that shrink at every step, a last stage that is only a narrow strip or tapers further, and drops of very different size between stages; the narrowing is how a funnel is built.
