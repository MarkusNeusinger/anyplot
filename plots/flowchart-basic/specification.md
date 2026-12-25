# flowchart-basic: Flowchart with Process Steps, Decisions and a Loop

## Description

A flowchart shows a process as shapes joined by arrows: rounded shapes for start and end, rectangles for the steps, and diamonds for the decisions, whose exits carry the possible answers. It shows what happens next under which condition, where branches meet again and where the process goes back to an earlier step. Teams that document processes, support desks, programmers and teachers use it to explain or check a procedure.

## Applications

- Documenting how a returned parcel, an application or an invoice is handled in an office
- Guiding a technician through the search for a fault in a machine
- Explaining an algorithm in a programming course, such as a guessing game or a search in a list
- Showing the steps of a first aid or safety procedure on a poster

## Data

- `step_id` (string) - ID of the step the arrow leaves, for example S3
- `label` (string) - the text in the shape, for example Item in stock?
- `step_type` (string) - start, process, decision or end; it decides the shape
- `next_step` (string) - ID of the step the arrow leads to, for example S4; empty for an end
- `exit_label` (string) - the answer on an arrow that leaves a decision, for example yes; empty for all other steps
- `row`, `column` (integer, optional) - the place of the step in the layout, for example 3 and 1; when given, the layout follows them, otherwise the implementation places the steps by the rules in the Notes
- One row per arrow and one row per end, so a decision with two answers has two rows with the same `step_id`, `label` and `step_type`
- Size: 9 to 14 steps, at most 8 of them on the main path so that their texts stay readable, with 2 or 3 decisions, at least one branch that rejoins the main path and at least one loop back to an earlier step
- Example rows: `S3,Item in stock?,decision,S4,yes`; `S3,Item in stock?,decision,S7,no`; `S4,Pack the item,process,S5,`
- Example process: a returned parcel with the main path Parcel returned → Scan the return label → Label readable? → Inspect the item → Item undamaged? → Book the refund → Payment confirmed? → Case closed; "no" at Label readable? leads to Look up the order by hand, which rejoins at Inspect the item; "no" at Item undamaged? leads to Note the damage → Send the item back → Refund refused; "no" at Payment confirmed? loops back to Book the refund

## Notes

- The process is believable from the texts in the shapes alone, and each step makes sense after the step or answer before it. A side branch that rejoins the main path further down has dealt with the answer that started it, so that the step it rejoins makes sense: its last step does the missing thing, such as Look up the order by hand or Receive the transfer, and does not only ask for it, such as Request the papers. Where an earlier step has to be done again before the process can go on, the branch leads back to that step
- The process is an example and not a professional procedure, so a simplified process, a left-out detail or another order that also works is fine
- The shape follows the step type: fully rounded ends (a stadium) for start and end, a rectangle for a process step, a diamond for a decision. Shapes of one step type have the same size, large enough for the longest text of that type; start and end are two types and may differ in size
- The main path is one route from the start to an end, following at each decision the answer that continues it. It runs straight down from the start at the top to that end at the bottom, its shapes share one vertical center line, and the spacing along it is even (equal gaps between the shapes or equal distances between their centers, either is fine), with gaps wide enough that each arrow is clearly seen as a line with a head and that an exit answer standing in a gap touches neither of the two shapes. The other branches stand beside it, in columns to its left, its right or both
- Every arrow runs in horizontal and vertical pieces only, begins at the border of one shape and ends with its arrowhead tip on the border of the next, without a gap and without reaching into the shape. All arrows share one line width and one arrowhead style
- Every decision has at least two exits, each from its own corner of the diamond, and each exit's answer stands right beside the corner it leaves, next to its own arrow and not to another line. The exit that continues the main path leaves at the bottom corner. A decision with three answers uses three corners
- No arrow runs through a shape or a text, and arrows do not cross where the layout can avoid it; where a crossing cannot be avoided, one line shows a small gap or hop at the crossing
- Two branches that meet either end at different sides of the same step, each with its own arrowhead, or join in one line before the arrowhead, the joining line ending on the other at a right angle (a junction dot or a small arrowhead at the junction is allowed), so that a join cannot be mistaken for a crossing
- A loop runs on its own vertical track, between two columns of shapes, outside all of them or through a free part of a side column, and enters the earlier step by one of the two ways above, so its arrowhead or its junction shows at which earlier step it enters
- There is one start. Every step can be reached from it and leads on to an end, so every loop has a way out, for which a question in the loop that can be answered the other way the next time is enough, and only an end has no arrow that leaves
- Every text lies completely inside its shape, horizontal and on two lines where needed, and a decision is worded as a short question ending in a question mark. Exit answers are short words such as yes and no
- Color, if used, shows only the step type, one color per type; the shapes already name the types, so no legend is needed, and a legend that only names the step types is allowed. Yes and no are told apart by their words, not by green and red
- No axes, ticks or grid, because positions carry no scale. Input and output shapes, lanes per team, a highlighted path, step numbers in the shapes and time or cost values are not part of this basic form
- Hover text, where a version has it, names the step wherever it opens on the shape, not only its ID or type
- Check values: the arrow count follows from the step types: the start and every process step have one arrow that leaves, a decision has one per answer, and an end has none. One start, 6 process steps, 3 decisions with two answers each and 2 ends (the example process) therefore give 13 arrows, and the drawn arrows match this rule for whatever configuration was chosen; an arrow that joins another one still counts as an arrow of its own, also without its own head (source: the flow line and decision rules of FIPS PUB 24, https://nvlpubs.nist.gov/nistpubs/Legacy/FIPS/fipspub24.pdf)
- Differs from the existing `network-directed` spec, whose nodes all look alike and have no labeled exits, and from `tree-decision` and `tree-classification`, whose branches never meet again or lead back
- Reference: https://nvlpubs.nist.gov/nistpubs/Legacy/FIPS/fipspub24.pdf (US standard of 1970 for flowchart symbols, flow direction, junctions and exits) and https://en.wikipedia.org/wiki/Flowchart

## What a good version looks like

- A good version shows: stadium shapes for start and end, rectangles for process steps and diamonds for decisions, one size per step type, with every text horizontal and fully inside its shape.
- A good version shows: the main path running straight down on one center line from the start at the top to its end at the bottom, evenly spaced, with the side branches in columns beside it.
- A good version shows: every arrow in horizontal and vertical pieces from the border of one shape to an arrowhead tip on the border of the next or to a clear join, never through a shape or a text, and each loop on its own track clear of the shapes.
- A good version shows: each decision exit leaving its own corner with its answer right beside that corner and clear of the shapes, the main-path exit at the bottom, and joins drawn so they cannot be read as crossings.
- A good version shows: the basic variant's shapes, arrows, exit answers and step-type color only, with no axes, grid, lanes, input or output shapes, highlighted path, step numbers, time and cost values, reference lines or callouts.
- Expected, not a defect: a loop or side branch taking a long detour around the shapes, empty space beside the main path, side columns that are not filled, and a text-heavy diagram.
