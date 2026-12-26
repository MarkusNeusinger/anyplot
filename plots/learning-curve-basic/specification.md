# learning-curve-basic: Model Learning Curve

## Description

A learning curve visualizes model performance (training and validation scores) as a function of training set size. It is essential for diagnosing bias vs variance tradeoffs, determining whether collecting more data would improve model performance, and guiding model selection decisions. The plot typically shows two lines with shaded bands representing variability across cross-validation folds.

## Applications

- Diagnosing underfitting (high bias) when both training and validation scores are low
- Diagnosing overfitting (high variance) when training score is high but validation score is low with a large gap
- Determining if collecting more training data would improve model performance
- Judging one model's learning behavior, as a base for comparing architectures

## Data

- `train_sizes` (numeric) - the training set size the row was evaluated at; one row per training set size and cross-validation fold
- `fold` (string or int, optional) - the cross-validation fold the row's scores come from
- `train_scores` (numeric) - the training score at that size in that fold
- `validation_scores` (numeric) - the validation score at that size in that fold
- Size: 5-20 different training set sizes, typically with 5-10 cross-validation folds each
- Example: Scikit-learn's `learning_curve` function output, with its two score arrays (sizes × folds) stacked into one row per size and fold
- In invented data the scores follow the typical pattern: the training score is best at the smallest size and gets worse or stays level as the set grows, the validation score improves toward it, and no single fold's accuracy exceeds 1 (100%)

## Notes

- Compute each curve as the mean score across folds at each training set size, from the rows
- Where several folds share a training set size, show the spread across folds as shaded bands (e.g., ±1 standard deviation), ideally with that measure stated in the legend or the axis title; with one row per size, the lines stand without bands
- Clearly label the y-axis with the metric being evaluated (accuracy, F1, MSE, etc.)
- Include a legend distinguishing training from validation curves
- X-axis should show actual sample sizes or percentages of total training data
- Consider using distinct colors (e.g., blue for training, orange for validation) for clarity

## What a good version looks like

- A good version shows: the training score and the validation score as two lines against training set size, each passing through its mean across folds at every evaluated size and not smoothed between them; in invented data the training score starts at or near its best and the gap between the two narrows as the set grows.
- A good version shows: where several folds share a size, a shaded band around each line for the variability across folds, as the Notes ask, translucent enough that the other curve and band stay visible where they overlap, in both themes.
- A good version shows: a legend that distinguishes the training curve from the validation curve, as the Notes ask, with the two told apart at a glance, by distinct colors if the Notes' suggestion is followed.
- A good version shows: the x axis in actual sample sizes or percentages of the training data and the y axis labeled with the metric being evaluated, as the Notes ask.
- A good version shows: the basic variant's single model and metric: the training and validation curves, their bands where the folds give them, and the legend the Notes ask for, and no second model, no reference, target or mean lines, no highlighted regions or points, no callouts and no second panel.
- Expected, not a defect: a gap between the two curves, a training score that falls while the validation score rises, bands that are wider at small training sizes or overlap each other, and curves that have not converged at the largest size.
