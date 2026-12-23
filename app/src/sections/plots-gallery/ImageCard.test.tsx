import { describe, expect, it, vi } from 'vitest';

import { LIB_ABBREV, LIBRARIES } from 'src/constants';
import { ImageCard } from 'src/sections/plots-gallery/ImageCard';
import { render, screen, styleAt } from 'src/test-utils';
import type { PlotImage } from 'src/types';

// Mock useCodeFetch to avoid actual API calls; mirrors the real hook contract
// (fetchCode, getCode, isLoading) so contract drift breaks this test.
vi.mock('src/hooks/useCodeFetch', () => ({
  useCodeFetch: () => ({
    fetchCode: vi.fn().mockResolvedValue('print("hello")'),
    getCode: vi.fn().mockReturnValue(null),
    isLoading: false,
  }),
}));

const baseImage: PlotImage = {
  library: 'matplotlib',
  language: 'python',
  url: 'https://example.com/plot.png',
  spec_id: 'scatter-basic',
  title: 'Basic Scatter Plot',
};

const rImage: PlotImage = {
  library: 'ggplot2',
  language: 'r',
  url: 'https://example.com/biplot.png',
  spec_id: 'biplot-pca',
  title: 'PCA Biplot',
};

const defaultProps = {
  image: baseImage,
  index: 0,
  viewMode: 'library' as const,
  selectedSpec: '',
  openTooltip: null,
  imageSize: 'normal' as const,
  onTooltipToggle: vi.fn(),
  onClick: vi.fn(),
};

describe('ImageCard', () => {
  it('renders the card with spec_id label', () => {
    render(<ImageCard {...defaultProps} />);
    expect(screen.getByText('scatter-basic')).toBeInTheDocument();
  });

  it('renders library name in normal mode', () => {
    render(<ImageCard {...defaultProps} />);
    expect(screen.getByText('matplotlib')).toBeInTheDocument();
  });

  it('renders the plot image with responsive fallback src', () => {
    render(<ImageCard {...defaultProps} />);
    const img = screen.getByRole('img');
    expect(img).toHaveAttribute('src', 'https://example.com/plot_800.png');
  });

  it('calls onClick when card is clicked', async () => {
    const { userEvent } = await import('src/test-utils');
    const user = userEvent.setup();
    const onClick = vi.fn();

    render(<ImageCard {...defaultProps} onClick={onClick} />);
    await user.click(screen.getByRole('button', { name: /view scatter-basic plot/i }));
    expect(onClick).toHaveBeenCalledWith(baseImage);
  });

  it('has correct aria-label for library view mode', () => {
    render(<ImageCard {...defaultProps} viewMode="library" />);
    expect(screen.getByRole('button', { name: /view scatter-basic plot/i })).toHaveAttribute(
      'aria-label',
      'View scatter-basic plot in fullscreen'
    );
  });

  it('toggles spec tooltip on spec_id click', async () => {
    const { userEvent } = await import('src/test-utils');
    const user = userEvent.setup();
    const onTooltipToggle = vi.fn();

    render(<ImageCard {...defaultProps} onTooltipToggle={onTooltipToggle} />);

    // Click on the spec_id text
    await user.click(screen.getByText('scatter-basic'));
    expect(onTooltipToggle).toHaveBeenCalledWith('spec-scatter-basic-matplotlib');
  });

  it('shows spec description when tooltip is open', () => {
    render(
      <ImageCard
        {...defaultProps}
        specDescription="A basic scatter plot example"
        openTooltip="spec-scatter-basic-matplotlib"
      />
    );
    expect(screen.getByText('A basic scatter plot example')).toBeInTheDocument();
  });

  it.each([
    ['spec', 'scatter-basic'],
    ['lang', 'Python'],
    ['lib', 'matplotlib'],
  ])('sets the name whose tooltip is open in the green ink (%s)', (kind, name) => {
    const { rerender } = render(<ImageCard {...defaultProps} />);
    expect(styleAt(screen.getByText(name)).color).toBe('var(--ink-soft)');

    rerender(<ImageCard {...defaultProps} openTooltip={`${kind}-scatter-basic-matplotlib`} />);
    expect(styleAt(screen.getByText(name)).color).toBe('var(--ink-success)');
  });

  describe('language token', () => {
    it('renders the language token in normal mode for python', () => {
      render(<ImageCard {...defaultProps} />);
      expect(screen.getByLabelText('Language: Python')).toHaveTextContent('Python');
    });

    it('renders the language token in normal mode for r', () => {
      render(<ImageCard {...defaultProps} image={rImage} />);
      expect(screen.getByLabelText('Language: R')).toHaveTextContent('R');
    });

    it('toggles the language tooltip on click', async () => {
      const { userEvent } = await import('src/test-utils');
      const user = userEvent.setup();
      const onTooltipToggle = vi.fn();
      render(<ImageCard {...defaultProps} onTooltipToggle={onTooltipToggle} />);

      await user.click(screen.getByLabelText('Language: Python'));
      expect(onTooltipToggle).toHaveBeenCalledWith('lang-scatter-basic-matplotlib');
    });

    it('shows the language description + docs link when its tooltip is open', () => {
      render(
        <ImageCard
          {...defaultProps}
          languageDescription="High-level programming language."
          languageDocUrl="https://www.python.org"
          openTooltip="lang-scatter-basic-matplotlib"
        />
      );
      expect(screen.getByText('High-level programming language.')).toBeInTheDocument();
      const link = screen.getByRole('link', { name: /www\.python\.org/i });
      expect(link).toHaveAttribute('href', 'https://www.python.org');
      expect(link).toHaveAttribute('target', '_blank');
    });

    it('does not show the language token in compact mode', () => {
      render(<ImageCard {...defaultProps} imageSize="compact" />);
      expect(screen.queryByLabelText('Language: Python')).not.toBeInTheDocument();
    });

    it('embeds the language as a file-extension suffix on the library in compact mode (python)', () => {
      render(<ImageCard {...defaultProps} imageSize="compact" />);
      expect(screen.getByText('mpl.py')).toBeInTheDocument();
    });

    it('embeds the language as a file-extension suffix on the library in compact mode (r)', () => {
      render(<ImageCard {...defaultProps} image={rImage} imageSize="compact" />);
      expect(screen.getByText('gg.r')).toBeInTheDocument();
    });

    it.each([
      ['makie', 'julia', 'mk.jl'],
      ['muix', 'javascript', 'mui.tsx'],
      ['d3', 'javascript', 'd3.js'],
    ])('abbreviates %s in compact mode as %s', (library, language, label) => {
      render(
        <ImageCard
          {...defaultProps}
          image={{ ...baseImage, library, language }}
          imageSize="compact"
        />
      );
      expect(screen.getByText(label)).toBeInTheDocument();
    });
  });

  it('has a short compact name for every supported library', () => {
    // A library missing from LIB_ABBREV would fall back to its full id, as muix once read "muix.tsx".
    for (const library of LIBRARIES) {
      expect(LIB_ABBREV[library], library).toBeTruthy();
    }
  });
});
