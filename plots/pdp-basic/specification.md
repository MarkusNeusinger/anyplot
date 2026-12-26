# pdp-basic: Partial Dependence Plot

## Description

A partial dependence plot (PDP) showing the marginal effect of one feature on the predicted outcome of a machine learning model. The plot displays how predictions change as a feature varies across its range, while averaging over the effects of all other features. This visualization is essential for understanding the relationship between individual features and model predictions in interpretable machine learning.

## Applications

- Interpreting complex models like gradient boosting or random forests by revealing how features influence predictions
- Validating that learned relationships align with domain knowledge (e.g., higher prices lead to lower demand)
- Communicating model behavior to non-technical stakeholders by showing intuitive feature-response curves

## Data

- `feature_values` (numeric) - the grid value of the feature being analyzed, on the x-axis; one row per grid value
- `partial_dependence` (numeric) - the average predicted outcome at that grid value, on the y-axis
- `ci_lower`, `ci_upper` (numeric, optional) - the lower and upper bound of the band at that grid value, such as two percentiles of the individual predictions or the ends of a confidence interval of their average
- Size: 50-100 grid points along feature range recommended for smooth curves
- Example: PDP from sklearn's `PartialDependenceDisplay` for a feature in a GradientBoostingRegressor

## Notes

- The y-axis represents partial dependence, the average prediction, in the unit of the model's output; for a classifier that can be an average predicted probability
- Draw a band where the Data's bounds are given, ideally named by what it covers if that is known, such as the spread of the individual predictions or a confidence interval of their average; neither is a prediction interval; individual conditional expectation (ICE) curves belong to ice-basic
- Consider centering the partial dependence at zero for easier interpretation of relative effects
- For categorical features, use a bar or step plot instead of a continuous line

## What a good version looks like

- A good version shows: the partial dependence as one prominent line through the average prediction at every grid value across the feature's range, not smoothed beyond the grid; a categorical feature gets bars or steps instead, as the Notes ask.
- A good version shows: the band, where the Data's bounds are given, as the Notes ask, running from the lower to the upper bound at every grid value, fainter than the partial dependence line and behind it, so the average stays the strongest mark in both themes; a name printed for the band, if any, is true to its bounds.
- A good version shows: a y axis that reads as partial dependence, the average prediction, as the Notes ask, not as a probability unless the model predicts one, and that says so when the curve is centered at zero as the Notes allow.
- A good version shows: the basic variant's one feature and one model: besides the band the Notes ask for and the zero-centering they allow, no ICE lines, rug or second feature, no reference or mean lines other than a zero line on a centered plot, no highlighted regions or points, no callouts and no second panel.
- Expected, not a defect: flat stretches, steps and kinks from a tree-based model, a curve that rises and falls, and a band that changes width along the range.
