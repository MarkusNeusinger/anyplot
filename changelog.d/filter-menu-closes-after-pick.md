### Changed

- **The gallery's filter menu closes once a filter is picked.** It used to open again by itself after every pick, and
  while it is open it covers the page: the next click on a plot only closed the menu, and on a phone the tap could hit
  another filter category instead. A pick in the menu now closes it and the search field, so the next click or tap
  opens the plot. After a pick with Enter the field keeps the focus: typing, an arrow key or a click in the field opens
  the menu again for a second filter, and another Enter picks nothing while the menu is closed
  (`app/src/sections/plots-gallery/FilterBar/FilterSearch.tsx`). (#25513)
