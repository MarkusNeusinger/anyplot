import type { ThemeOptions } from '@mui/material/styles';

import { fontSize, statusInk, typography } from 'src/theme/tokens';

export const components: ThemeOptions['components'] = {
  MuiCssBaseline: {
    styleOverrides: {
      body: {
        backgroundColor: 'var(--bg-page)',
        color: 'var(--ink)',
        transition: 'background-color 0.3s, color 0.3s',
      },
    },
  },
  // A stock component takes its colors from the theme's palette, which has both themes
  // (palette.ts). The overrides below only name what differs from it: a softer ink, the site's rule,
  // a hairline on dark popups.
  // The primary color is the brand green, for fills: as words it reads 3.1:1 in light. A text or
  // outlined button and a selected tab are words in it, so they take the ink.
  MuiButton: {
    styleOverrides: {
      root: {
        variants: (['text', 'outlined'] as const).map(variant => ({
          props: { variant, color: 'primary' as const },
          style: { color: statusInk.success },
        })),
      },
    },
  },
  MuiTab: {
    styleOverrides: {
      root: {
        color: 'var(--ink-soft)',
        '&.Mui-selected': { color: statusInk.success },
      },
    },
  },
  MuiDivider: {
    styleOverrides: {
      root: {
        borderColor: 'var(--rule)',
        // Dividers with children render their lines via ::before/::after,
        // which carry their own borderTop — the root borderColor alone
        // doesn't reach them.
        '&::before, &::after': {
          borderColor: 'var(--rule)',
        },
      },
    },
  },
  // MUI lightens a raised surface on dark with a white overlay; the site's surfaces are --bg-*.
  MuiPaper: {
    styleOverrides: { root: { backgroundImage: 'none' } },
  },
  // Menu and Popover paper take the elevated surface: the light palette's own
  // paper is pure white. The default elevation shadow is kept, plus a hairline
  // border in dark mode where black shadows barely separate the surface from
  // the page.
  MuiMenu: {
    styleOverrides: {
      paper: {
        backgroundColor: 'var(--bg-elevated)',
        color: 'var(--ink)',
        "[data-theme='dark'] &": {
          border: '1px solid var(--rule)',
        },
      },
    },
  },
  MuiPopover: {
    // No scroll lock for a popover (a menu too, which is one). The site clips the root's
    // overflow-x, so the body's `overflow: hidden` never stops the page from scrolling; the lock
    // only padded the body by the scrollbar's width, and the masthead and every right-aligned
    // control jumped sideways as a popover opened (15 px with a classic scrollbar).
    defaultProps: { disableScrollLock: true },
    styleOverrides: {
      paper: {
        backgroundColor: 'var(--bg-elevated)',
        color: 'var(--ink)',
        "[data-theme='dark'] &": {
          border: '1px solid var(--rule)',
        },
      },
    },
  },
  MuiSkeleton: {
    styleOverrides: {
      root: {
        backgroundColor: 'var(--rule)',
      },
    },
  },
  MuiAlert: {
    styleOverrides: {
      root: {
        backgroundColor: 'var(--bg-elevated)',
        color: 'var(--ink)',
        border: '1px solid var(--rule)',
      },
    },
  },
  MuiTooltip: {
    defaultProps: {
      enterDelay: 200,
      placement: 'top' as const,
    },
    styleOverrides: {
      tooltip: {
        backgroundColor: 'rgba(0,0,0,0.8)',
        fontFamily: typography.fontFamily,
        fontSize: fontSize.xs,
        padding: '4px 8px',
        borderRadius: 4,
      },
      arrow: {
        color: 'rgba(0,0,0,0.8)',
      },
    },
  },
};
