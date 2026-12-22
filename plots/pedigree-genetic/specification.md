# pedigree-genetic: Pedigree Chart for Genetic Inheritance

## Description

A pedigree chart is a family tree drawn in the standard notation of medical genetics. Generations sit in rows, partners are joined by a horizontal mating line, and their children hang from a sibship line below it. Filled symbols mark the people who have a trait, so a reader can follow how the trait passes from parents to children and judge which inheritance pattern fits the family.

## Applications

- Recording a family history in genetic counseling, with the proband who brought the family to the clinic marked by an arrow
- Teaching dominant and recessive inheritance in a biology class, where students infer the mode of inheritance from the chart
- Tracing a trait such as a coat color or a hereditary disease through several generations in animal breeding

## Data

- `person_id` (string) - generation in Roman numerals and position in the row from the left, for example `III-2`
- `father_id` (string) - ID of the father; empty when the parents are not in the chart
- `mother_id` (string) - ID of the mother; empty when the parents are not in the chart
- `sex` (string) - `male`, `female` or `unknown`
- `affected` (boolean) - whether the person has the trait
- `deceased` (boolean, optional) - whether the person has died
- `proband` (boolean, optional) - true for the one affected person through whom the family was first studied
- Size: 15 to 25 people in 3 or 4 generations, each person with at most one partner; in every couple at least one partner has no parents in the chart, so no lines cross
- Example: an invented family, with rows such as `I-1,,,male,true,true,false`; `II-2,I-1,I-2,female,true,false,false`; `III-2,II-1,II-2,female,true,false,true`

## Notes

- Squares are males, circles females and diamonds people of unknown sex; a legend explains the shapes and the affected, deceased and proband markings
- Affected people have a filled symbol and unaffected people an open one; a diagonal line through the symbol marks the deceased, and an arrow points at the proband
- Couples follow from shared children: a horizontal line joins the two partners, with the male on the left as is customary; a vertical line drops from the middle of that line to one horizontal sibship line, from which a short vertical line leads to each child
- Siblings stand in birth order from left to right, in the order of their IDs
- Roman numerals label the generations at the left of each row, and Arabic numerals label the people in each row, under or beside their symbols
- The family fits one inheritance pattern; with a fully penetrant dominant trait, for example, two unaffected parents have only unaffected children, and every affected child has an affected parent
- Differs from the existing `network-hierarchical` spec, which gives each node one parent: here every child has two parents, and each couple has its own line
- Reference: https://opengenetics.pressbooks.tru.ca/chapter/pedigree-analysis/

## What a good version looks like

- A good version shows: generations in horizontal rows labeled with Roman numerals (I, II, III and so on) at the left, each person numbered within the row, the numbers rising from left to right.
- A good version shows: squares for males, circles for females and, where the family has one, diamonds for unknown sex, at one common size, filled when affected and open when not, with a legend that explains every marking in use.
- A good version shows: each couple joined by a horizontal mating line, a vertical line from it down to one sibship line, and a short drop from that line to each child, all in right angles.
- A good version shows: where deceased people or a proband are given, a diagonal line across the symbol of every deceased person and one arrow pointing at the proband, both readable in both themes.
- A good version shows: an affected pattern that a reader can follow from parents to children down the rows, consistent with the one inheritance pattern the family was built to fit.
- Expected, not a defect: rows of different widths, couples where only one partner has parents in the chart, and unequal gaps between families in a row.
