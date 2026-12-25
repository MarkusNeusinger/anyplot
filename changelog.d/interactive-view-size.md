### Fixed

- **The interactive view shows every chart in the middle of its panel and as large as its shape allows.** The page
  behind the view tells the site how large it is, but it measured its own body, which is always as wide as the frame
  around it, and added 40 pixels at every report. So a Plotly, Altair, or Lets-Plot chart sat small in the left half: the
  Plotly Sankey diagram filled 15 % of the panel and now fills 73 %. The page now reports the size of what is drawn,
  menus and toolbars included, and repeats the same size in every report. ECharts plots were not visible at all: the
  script that reports the size went in before every `</body>`, and the ECharts library carries one inside its own code,
  so the library broke off there and its source text filled the view. The script now goes in once, before the last one.
  Fourteen Pygal pages opened blank, because their page template gives the drawing no width; the view now gives such a
  drawing the size it was made for (`api/routers/proxy.py`). (#23977)
