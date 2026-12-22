import Divider from '@mui/material/Divider';
import ListItemText from '@mui/material/ListItemText';
import Menu, { type MenuProps } from '@mui/material/Menu';
import MenuItem from '@mui/material/MenuItem';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';

import { fontSize, semanticColors, typography } from 'src/theme';
import type { ActiveFilters, FilterCategory, FilterCounts } from 'src/types';
import { FILTER_CATEGORIES, FILTER_LABELS, FILTER_TOOLTIPS } from 'src/types';
import { getAvailableValues, type SearchResult } from 'src/utils';

/**
 * A keyboard-navigable entry of the dropdown: a category, a concrete value, or
 * the `.search_all()` offer of an empty search inside the filters.
 */
export type DropdownItem =
  | { type: 'category'; category: FilterCategory }
  | ({ type: 'value' } & SearchResult)
  | { type: 'search_all' };

export interface FilterMenuProps {
  anchorEl: HTMLElement | null;
  open: boolean;
  filterCounts: FilterCounts | null;
  activeFilters: ActiveFilters;
  specTitles: Record<string, string>; // Mapping spec_id -> title for tooltips
  selectedCategory: FilterCategory | null;
  hasQuery: boolean;
  searchResults: SearchResult[];
  hiddenMatchCount: number; // Hits the same search finds in all plots, when the filters leave none
  dropdownItems: DropdownItem[]; // Visible items, for keyboard-highlight mapping
  highlightedIndex: number;
  // The press on the backdrop, or the key, that asks the menu to close, and which of the two.
  onClose: NonNullable<MenuProps['onClose']>;
  onCategorySelect: (category: FilterCategory) => void;
  onValueSelect: (category: FilterCategory, value: string) => void;
  onSearchAll: () => void; // Drop the filters, keep the query
  onBack: () => void; // Back from a selected category to the category list
}

/**
 * Category dropdown of the filter search: lists categories, drills into a
 * category's values, and shows exact/fuzzy search results.
 */
export function FilterMenu({
  anchorEl,
  open,
  filterCounts,
  activeFilters,
  specTitles,
  selectedCategory,
  hasQuery,
  searchResults,
  hiddenMatchCount,
  dropdownItems,
  highlightedIndex,
  onClose,
  onCategorySelect,
  onValueSelect,
  onSearchAll,
  onBack,
}: FilterMenuProps) {
  return (
    <Menu
      anchorEl={anchorEl}
      open={open}
      onClose={onClose}
      autoFocus={false}
      disableAutoFocus
      disableRestoreFocus
      disableEnforceFocus
      slotProps={{
        paper: {
          sx: {
            maxHeight: 350,
            minWidth: 240,
            mt: 0.5,
          },
        },
        root: {
          slotProps: {
            backdrop: {
              invisible: true,
              // The backdrop covers the whole page, the search field and its clear cross
              // included, so every press outside the menu lands here. Its default would move
              // the focus and blur the field, which sends a pending search miss before
              // `onClose` can tell a press on the cross (drop it) from one elsewhere (send it).
              onMouseDown: (event: React.MouseEvent) => event.preventDefault(),
            },
          },
        },
      }}
    >
      {!selectedCategory && !hasQuery
        ? // Show categories
          FILTER_CATEGORIES.map(category => {
            const availableVals = getAvailableValues(filterCounts, activeFilters, category);
            if (availableVals.length === 0) return null;
            // Calculate actual index among visible items
            const visibleIdx = dropdownItems.findIndex(
              item => item.type === 'category' && item.category === category
            );
            return (
              <Tooltip key={category} title={FILTER_TOOLTIPS[category]} placement="right" arrow>
                <MenuItem
                  onClick={() => onCategorySelect(category)}
                  selected={visibleIdx === highlightedIndex}
                  sx={{ fontFamily: typography.fontFamily }}
                >
                  <ListItemText
                    primary={FILTER_LABELS[category]}
                    secondary={`${availableVals.length} options`}
                    slotProps={{
                      primary: {
                        sx: {
                          fontFamily: typography.fontFamily,
                          fontSize: fontSize.lg,
                        },
                      },
                      secondary: {
                        sx: {
                          fontFamily: typography.fontFamily,
                          fontSize: fontSize.sm,
                          color: semanticColors.mutedText,
                        },
                      },
                    }}
                  />
                </MenuItem>
              </Tooltip>
            );
          })
        : // Show search results or category values
          [
            ...(selectedCategory
              ? [
                  <MenuItem
                    key="back"
                    // Keeps the focus in the search field: a blur there would send the text the
                    // visitor is throwing away with this click.
                    onMouseDown={event => event.preventDefault()}
                    onClick={onBack}
                    sx={{ fontFamily: typography.fontFamily, color: semanticColors.mutedText }}
                  >
                    &larr; {FILTER_LABELS[selectedCategory]}
                  </MenuItem>,
                  <Divider key="divider" />,
                ]
              : []),
            ...(() => {
              // Use searchResults if query exists, otherwise show all available values for selected category
              const resultsToShow: SearchResult[] = hasQuery
                ? searchResults
                : selectedCategory
                  ? getAvailableValues(filterCounts, activeFilters, selectedCategory).map(
                      ([value, count]) => ({
                        category: selectedCategory,
                        value,
                        count,
                        matchType: 'exact' as const,
                      })
                    )
                  : [];

              if (resultsToShow.length > 0) {
                // Split results into exact and fuzzy matches
                const exactResults = resultsToShow.filter(r => r.matchType === 'exact');
                const fuzzyResults = resultsToShow.filter(r => r.matchType === 'fuzzy');

                const renderMenuItem = (result: SearchResult, idx: number) => {
                  const { category, value, count } = result;
                  const specTitle = category === 'spec' ? specTitles[value] : undefined;
                  const menuItem = (
                    <MenuItem
                      key={`${category}-${value}`}
                      onClick={() => onValueSelect(category, value)}
                      selected={idx === highlightedIndex}
                      sx={{ fontFamily: typography.fontFamily }}
                    >
                      <ListItemText
                        primary={value}
                        secondary={!selectedCategory ? FILTER_LABELS[category] : undefined}
                        slotProps={{
                          primary: {
                            sx: {
                              fontFamily: typography.fontFamily,
                              fontSize: fontSize.base,
                            },
                          },
                          secondary: {
                            sx: {
                              fontFamily: typography.fontFamily,
                              fontSize: fontSize.xs,
                              color: semanticColors.mutedText,
                            },
                          },
                        }}
                      />
                      <Typography
                        sx={{
                          fontFamily: typography.fontFamily,
                          fontSize: fontSize.sm,
                          color: semanticColors.mutedText,
                          ml: 2,
                        }}
                      >
                        ({count})
                      </Typography>
                    </MenuItem>
                  );
                  return specTitle ? (
                    <Tooltip key={`${category}-${value}`} title={specTitle} placement="right" arrow>
                      <span>{menuItem}</span>
                    </Tooltip>
                  ) : (
                    menuItem
                  );
                };

                const items: React.ReactNode[] = [];
                // Add exact matches
                exactResults.forEach((result, i) => {
                  items.push(renderMenuItem(result, i));
                });
                // Add fuzzy label/divider if there are fuzzy results
                if (fuzzyResults.length > 0) {
                  items.push(
                    <Divider key="exact-fuzzy-divider" sx={{ my: 0.5 }}>
                      <Typography
                        sx={{
                          fontSize: fontSize.xs,
                          color: semanticColors.mutedText,
                          fontFamily: typography.fontFamily,
                          px: 1,
                        }}
                      >
                        fuzzy
                      </Typography>
                    </Divider>
                  );
                }
                // Add fuzzy matches
                fuzzyResults.forEach((result, i) => {
                  items.push(renderMenuItem(result, exactResults.length + i));
                });
                return items;
              } else {
                const matches = `${hiddenMatchCount} ${hiddenMatchCount === 1 ? 'match' : 'matches'}`;
                return [
                  <MenuItem key="no-results" disabled>
                    <Typography
                      aria-label="No matches"
                      sx={{
                        fontFamily: typography.mono,
                        fontSize: fontSize.base,
                        color: semanticColors.mutedText,
                      }}
                    >
                      {/* One tone: the line is in muted ink already, the subject's own. */}
                      results.empty()
                    </Typography>
                  </MenuItem>,
                  ...(hiddenMatchCount > 0
                    ? [
                        <Divider key="search-all-divider" sx={{ my: 0.5 }} />,
                        <MenuItem
                          key="search-all"
                          onClick={onSearchAll}
                          selected={highlightedIndex === 0}
                          aria-label={`Search all plots: ${matches} without the filters`}
                          sx={{ fontFamily: typography.mono }}
                        >
                          <ListItemText
                            primary=".search_all()"
                            secondary={`${matches} without the filters`}
                            slotProps={{
                              primary: {
                                sx: {
                                  fontFamily: typography.mono,
                                  fontSize: fontSize.base,
                                  color: 'var(--ink)',
                                },
                              },
                              secondary: {
                                sx: {
                                  fontFamily: typography.mono,
                                  fontSize: fontSize.xs,
                                  color: semanticColors.mutedText,
                                },
                              },
                            }}
                          />
                        </MenuItem>,
                      ]
                    : []),
                ];
              }
            })(),
          ]}
    </Menu>
  );
}
