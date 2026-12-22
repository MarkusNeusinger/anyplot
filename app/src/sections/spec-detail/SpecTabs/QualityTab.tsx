import ExpandLessIcon from '@mui/icons-material/ExpandLess';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import Box from '@mui/material/Box';
import ButtonBase from '@mui/material/ButtonBase';
import Collapse from '@mui/material/Collapse';
import Typography from '@mui/material/Typography';

import { MdHeading } from 'src/sections/spec-detail/SpecTabs/md';
import { colors, semanticColors, statusInk, typography } from 'src/theme';

interface QualityTabProps {
  qualityScore: number | null;
  criteriaChecklist?: Record<string, unknown>;
  libraryName?: string;
  expandedCategories: Record<string, boolean>;
  onToggleCategory: (category: string) => void;
}

interface Category {
  score?: number;
  max?: number;
  items?: Array<{
    id: string;
    name: string;
    score: number;
    max: number;
    passed: boolean;
    comment?: string;
  }>;
}

// The key beside the six categories that says why there are no points for library mastery
// (sync_to_postgres.py, stored_checklist). Its value is a string, so it is no category.
const DRAWN_BY_FILE_KEY = 'drawn_by_file';
const MASTERY_KEY = 'library_mastery';

/**
 * Why library mastery has no points, or null when that is not the reason: the code draws the
 * data itself instead of handing it to the library. Only said beside the 0 it explains.
 */
function noMasteryText(
  reason: unknown,
  categories: Array<[string, Category]>,
  libraryName: string
): string | null {
  const mastery = categories.find(([name]) => name === MASTERY_KEY)?.[1];
  if (typeof reason !== 'string' || !reason || mastery?.score !== 0) return null;
  const points = `Library mastery 0 of ${mastery.max ?? 10}`;
  if (reason === 'unused') {
    return `${points}: the code doesn't use ${libraryName} to draw the data.`;
  }
  // 'file' is the review's word, and it may mean that another library draws the main content.
  return reason === 'no_data'
    ? `${points}: the code paints the data itself instead of handing it to ${libraryName}.`
    : `${points}: the code draws the data past ${libraryName}, by itself or with another library.`;
}

export function QualityTab({
  qualityScore,
  criteriaChecklist,
  libraryName = 'the library',
  expandedCategories,
  onToggleCategory,
}: QualityTabProps) {
  const categories = Object.entries(criteriaChecklist ?? {}).filter(
    (entry): entry is [string, Category] => typeof entry[1] === 'object' && entry[1] !== null
  );
  const noMastery = noMasteryText(criteriaChecklist?.[DRAWN_BY_FILE_KEY], categories, libraryName);

  return (
    <Box
      sx={{
        bgcolor: 'var(--bg-page)',
        p: 3,
        borderRadius: 1,
        fontFamily: typography.fontFamily,
      }}
    >
      {/* Score */}
      <MdHeading level={2}>Score</MdHeading>
      <Typography
        sx={{
          fontFamily: typography.fontFamily,
          fontSize: '2rem',
          fontWeight: 700,
          color:
            qualityScore !== null && qualityScore >= 90
              ? statusInk.success
              : qualityScore !== null && qualityScore >= 70
                ? statusInk.warning
                : statusInk.error,
        }}
      >
        {qualityScore !== null ? `${Math.round(qualityScore)}/100` : 'N/A'}
      </Typography>
      {noMastery && (
        <Typography
          sx={{
            fontFamily: typography.fontFamily,
            fontSize: '0.95rem',
            color: semanticColors.labelText,
            maxWidth: '60ch',
          }}
        >
          {noMastery}
        </Typography>
      )}

      {/* Criteria Checklist */}
      {categories.length > 0 && (
        <>
          <MdHeading level={2}>Breakdown</MdHeading>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
            {categories.map(([category, catData]) => {
              const score = catData.score ?? 0;
              const max = catData.max ?? 0;
              const pct = max > 0 ? (score / max) * 100 : 0;
              const items = catData.items || [];
              const isExpanded = expandedCategories[category] ?? false;

              return (
                <Box key={category}>
                  {/* Category header - clickable */}
                  <ButtonBase
                    onClick={() => items.length > 0 && onToggleCategory(category)}
                    disabled={items.length === 0}
                    disableRipple
                    aria-expanded={items.length > 0 ? isExpanded : undefined}
                    sx={{
                      width: '100%',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      mb: 0.5,
                      textAlign: 'left',
                      cursor: items.length > 0 ? 'pointer' : 'default',
                      '&:hover': items.length > 0 ? { opacity: 0.8 } : {},
                    }}
                  >
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                      {items.length > 0 &&
                        (isExpanded ? (
                          <ExpandLessIcon sx={{ fontSize: '1rem', color: 'var(--ink-muted)' }} />
                        ) : (
                          <ExpandMoreIcon sx={{ fontSize: '1rem', color: 'var(--ink-muted)' }} />
                        ))}
                      <Typography
                        sx={{
                          fontFamily: typography.fontFamily,
                          fontSize: '0.85rem',
                          color: semanticColors.labelText,
                        }}
                      >
                        {category.replace(/_/g, ' ')}
                      </Typography>
                    </Box>
                    <Typography
                      sx={{
                        fontFamily: typography.fontFamily,
                        fontSize: '0.85rem',
                        color: semanticColors.mutedText,
                      }}
                    >
                      {score}/{max}
                    </Typography>
                  </ButtonBase>
                  {/* Progress bar */}
                  <Box
                    sx={{
                      height: 4,
                      bgcolor: 'var(--rule)',
                      borderRadius: 2,
                      overflow: 'hidden',
                    }}
                  >
                    <Box
                      sx={{
                        height: '100%',
                        width: `${pct}%`,
                        bgcolor:
                          pct >= 90 ? colors.success : pct >= 70 ? colors.warning : colors.error,
                        borderRadius: 2,
                      }}
                    />
                  </Box>
                  {/* Expandable items */}
                  <Collapse in={isExpanded}>
                    <Box
                      sx={{
                        mt: 1,
                        ml: 2,
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 0.75,
                      }}
                    >
                      {items.map(item => (
                        <Box
                          key={item.id}
                          sx={{ display: 'flex', flexDirection: 'column', gap: 0.25 }}
                        >
                          <Box
                            sx={{
                              display: 'flex',
                              alignItems: 'center',
                              justifyContent: 'space-between',
                            }}
                          >
                            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                              <Box
                                sx={{
                                  width: 6,
                                  height: 6,
                                  borderRadius: '50%',
                                  bgcolor:
                                    item.score === 0
                                      ? colors.error
                                      : item.score === item.max
                                        ? colors.success
                                        : colors.warning,
                                }}
                              />
                              <Typography
                                sx={{
                                  fontFamily: typography.fontFamily,
                                  fontSize: '0.85rem',
                                  color: semanticColors.labelText,
                                }}
                              >
                                {item.name}
                              </Typography>
                            </Box>
                            <Typography
                              sx={{
                                fontFamily: typography.fontFamily,
                                fontSize: '0.8rem',
                                color: 'var(--ink-muted)',
                              }}
                            >
                              {item.score}/{item.max}
                            </Typography>
                          </Box>
                          {item.comment && (
                            <Typography
                              sx={{
                                fontFamily: typography.fontFamily,
                                fontSize: '0.85rem',
                                color: semanticColors.mutedText,
                                ml: 1.5,
                                fontStyle: 'italic',
                              }}
                            >
                              {item.comment}
                            </Typography>
                          )}
                        </Box>
                      ))}
                    </Box>
                  </Collapse>
                </Box>
              );
            })}
          </Box>
        </>
      )}

      {/* No data message */}
      {qualityScore === null && categories.length === 0 && (
        <Typography
          sx={{
            fontFamily: typography.fontFamily,
            fontSize: '0.85rem',
            color: 'var(--ink-muted)',
          }}
        >
          No quality data available.
        </Typography>
      )}
    </Box>
  );
}
