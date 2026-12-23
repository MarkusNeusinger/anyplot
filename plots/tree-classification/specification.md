# tree-classification: Fitted Classification Tree Diagram with Split Rules

## Description

A top-down tree diagram of a fitted classification model. Every inner node shows the rule that splits its data in two, and every leaf shows the predicted class; each node also carries its sample count and the share of its predicted class. It turns a model learned from data into plain if-then rules a non-specialist can follow from the root to a leaf, and the node colors show at a glance where the model is confident and where classes stay mixed.

## Applications

- Explaining to a marketing team which customers a fitted purchase model expects to buy, and why
- Reviewing the rules of a credit scoring model before it goes into production
- Showing which measurements separate patient groups in a medical study

## Data

- `node_id` (string) - unique ID of the node, for example `n2`
- `parent_id` (string) - ID of the parent node, empty for the root
- `branch` (string: yes/no) - the answer to the parent's rule that leads to this node, empty for the root
- `split_rule` (string) - the rule tested at the node, for example `petal_width_cm <= 1.75`, empty for leaves
- `n_samples` (integer) - number of samples in the node
- `prediction` (string) - the most frequent class in the node
- `class_share` (numeric, 0 to 1) - share of the predicted class among the node's samples
- Size: 7 to 15 nodes, 2 or 3 classes
- Example: invented customers, rows `n1,,,recency_days <= 45,1000,no purchase,0.66`; `n2,n1,yes,visits_90d >= 3,412,purchase,0.64`; `n3,n1,no,,588,no purchase,0.87`; or a tree the code fits itself to the 150 Iris flowers, limited to three levels of splits

## Notes

- The sample counts of two child nodes add up to their parent's count, and the class shares are consistent with these counts
- The yes branch is always on the left; at least the two branches of the first split are labeled yes and no
- Every node shows its sample count, prediction and class share; inner nodes also show their split rule
- Where classes tie for the most frequent one, as all three do at the root of the Iris tree, the node takes the tied class that comes first in the alphabet; it may mark the tie
- The data holds a split rule as an expression with the column name; in the picture it reads in plain words, with the unit where the column name gives one, for example petal width ≤ 1.75 cm for `petal_width_cm <= 1.75`
- Node color shows the predicted class, in a stronger tone for purer nodes (higher class share)
- Root at the top, leaves at the bottom; node positions come from the tree layout, not from data, so no axes or grid
- Check values: a tree the code itself fits to the 150 Iris flowers with the Gini criterion (scikit-learn `DecisionTreeClassifier`) first isolates all 50 setosa, with petal length ≤ 2.45 cm or petal width ≤ 0.80 cm, which separate them equally well; it then splits the other 100 at petal width 1.75 cm into 54 flowers (versicolor, share 0.91) and 46 flowers (virginica, share 0.98), see https://scikit-learn.org/stable/_images/iris.svg
- Differs from `tree-decision`, which weighs options by payoffs and expected values, and from `network-hierarchical`, which has no split rules, counts or class shares
- Reference: https://en.wikipedia.org/wiki/Decision_tree_learning

## What a good version looks like

- A good version shows: the root at the top and the leaves below, each inner node joined to exactly two children, with the yes child always on the left and at least the first split's branches labeled yes and no.
- A good version shows: every inner node with its split rule, and every node with its sample count, predicted class and class share, all legible inside or directly beside the node.
- A good version shows: node fill colored by predicted class, with a stronger tone of that color for purer nodes, and a legend or key that names each class and says what the tone means.
- A good version shows: child sample counts that add up to their parent's count, and with Iris data the 50 setosa isolated first and the 54 versicolor (0.91) and 46 virginica (0.98) split at petal width 1.75 cm.
- Expected, not a defect: leaves at different depths, a text-heavy diagram, wide node boxes for long rules, and empty canvas beside shallow branches.
- A good version shows: where node boxes are wide or the tree is deep, enough horizontal spacing that no two boxes or edge labels overlap and every edge stays traceable to its parent.
