import { beforeEach, describe, expect, it, vi } from 'vitest';

import { render, screen, styleAt, userEvent } from 'src/test-utils';
import { colors } from 'src/theme';

const trackEvent = vi.fn();
const navigate = vi.fn();

vi.mock('src/hooks', async () => {
  const actual = await vi.importActual<typeof import('src/hooks')>('src/hooks');
  return {
    ...actual,
    useAnalytics: () => ({ trackEvent }),
    useAppData: () => ({
      specsData: [],
      librariesData: [
        {
          id: 'matplotlib',
          name: 'Matplotlib',
          language: 'python',
          framework: 'none',
          documentation_url: 'https://matplotlib.org',
        },
        { id: 'muix', name: 'MUI X Charts', language: 'javascript', framework: 'react' },
      ],
      stats: { specs: 100, plots: 900, libraries: 15, lines_of_code: 50000 },
    }),
  };
});

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return { ...actual, useNavigate: () => navigate };
});

import { LibrariesPage } from 'src/pages/LibrariesPage';

describe('LibrariesPage', () => {
  beforeEach(() => {
    trackEvent.mockClear();
    navigate.mockClear();
  });

  it('lists every library, including the muix React entry, by default', () => {
    render(<LibrariesPage />);
    expect(screen.getByText('muix')).toBeInTheDocument();
    expect(screen.getByText('matplotlib')).toBeInTheDocument();
  });

  it('lets a click on a docs link reach the document, where the tracker counts outbound links', () => {
    // The tracker script listens on the document. A handler that stopped the click would hide the
    // link from it, and the app sends no link event of its own.
    const seen = vi.fn();
    const stay = (event: MouseEvent) => {
      seen(event.target);
      event.preventDefault(); // jsdom does not navigate; keep it from trying
    };
    document.addEventListener('click', stay);
    try {
      render(<LibrariesPage />);
      const docs = screen.getByRole('link', { name: 'docs ↗' });
      expect(docs).toHaveAttribute('href', 'https://matplotlib.org');

      docs.click();

      expect(seen).toHaveBeenCalledWith(docs);
      expect(navigate).not.toHaveBeenCalled();
      expect(trackEvent).not.toHaveBeenCalled();
    } finally {
      document.removeEventListener('click', stay);
    }
  });

  it('shows a React framework badge on the muix card', () => {
    render(<LibrariesPage />);
    const badge = screen.getByLabelText('Framework: React');
    expect(badge).toBeInTheDocument();
    expect(styleAt(badge).color).toBe('var(--ink-success)');
  });

  it('sets the active filter in the green ink on the tint', async () => {
    const user = userEvent.setup();
    render(<LibrariesPage />);

    const [all, react] = ['all libraries', 'React-compatible'].map(name =>
      screen.getByRole('button', { name })
    );
    expect(styleAt(all).color).toBe(colors.highlight.text);
    expect(styleAt(react).color).toBe('var(--ink-muted)');
    await user.click(react);
    expect(styleAt(all).color).toBe('var(--ink-muted)');
    expect(styleAt(react).color).toBe(colors.highlight.text);
    expect(styleAt(react).backgroundColor).toBe(colors.highlight.bg);
  });

  it('filters to React-compatible libraries only (built generically off LIB_TO_FRAMEWORK)', async () => {
    const user = userEvent.setup();
    render(<LibrariesPage />);

    // Both visible before filtering.
    expect(screen.getByText('matplotlib')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'React-compatible' }));

    // muix stays (framework: react); matplotlib (framework: none) is filtered out.
    expect(screen.getByText('muix')).toBeInTheDocument();
    expect(screen.queryByText('matplotlib')).not.toBeInTheDocument();
    expect(trackEvent).toHaveBeenCalledWith('ui_feature', { feature: 'library_filter' });
  });

  it('restores the full list when "all libraries" is reselected', async () => {
    const user = userEvent.setup();
    render(<LibrariesPage />);

    await user.click(screen.getByRole('button', { name: 'React-compatible' }));
    expect(screen.queryByText('matplotlib')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'all libraries' }));
    expect(screen.getByText('matplotlib')).toBeInTheDocument();
    expect(screen.getByText('muix')).toBeInTheDocument();
  });
});
