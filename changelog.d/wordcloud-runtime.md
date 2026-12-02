### Changed

- **The Python plotting runtime includes `wordcloud` for every library.** Every per-library extra installs the word-placement package, and the generator's and the review's package lists name it, with `WordCloud.layout_` as the example. Before, only the `plotting` extra had it, so `wordcloud-basic` for matplotlib imported a package that no per-library environment installed, and the other libraries had to place their words without help. (#16772)
