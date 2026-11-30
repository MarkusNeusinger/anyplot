# A chart its library didn't draw loses library mastery and nothing else

- Date: 2026-11-30
- Proposed: since the day before, a file that draws its data itself scored at most 79
  ([the decision](2026-11-29-a-score-of-80-means-the-library-drew-the-chart.md)). The owner came back
  to it from the visitor's side: a visitor doesn't understand why a plot has so few points, or why so
  many stand at 79, and whoever wants a plot with seaborn doesn't mind that a part of it comes from
  matplotlib, as long as the chart looks great. He suggested a deduction, about 15 points. The agents
  ran the variants over the 242 files the source names: the cap put 223 of them at exactly 79, and a
  deduction of 15 solved that but left most in the sixties or low seventies. They proposed a third
  way: 0 of 10 for library mastery, and no cap.
- Decided: 0 of 10 for library mastery, for painted charts and for charts that another library draws
  almost alone, and no cap anywhere, the regeneration gate included. His reason: the picture can
  still look good, and this way it's clear that there was a proper deduction because the chart was
  really faked past the library, which a visitor grasps best. Given up with it: an 8 in front no
  longer says that the library drew the chart. The question, its two sources, the rule that a
  drawing never replaces a chart the library drew, and the reason a visitor reads above the points
  stay as decided the day before. How well each library's drawings are recognised is to be improved
  step by step.
- Where: #15207, and the pull request that carries this file out
