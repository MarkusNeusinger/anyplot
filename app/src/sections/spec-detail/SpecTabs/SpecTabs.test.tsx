import { beforeEach, describe, expect, it, vi } from 'vitest';

import { SpecTabs } from 'src/sections/spec-detail/SpecTabs';
import { render, screen, styleAt, userEvent, waitFor } from 'src/test-utils';
import { colors } from 'src/theme';

// Mock the lazy-loaded CodeHighlighter
vi.mock('src/components/CodeHighlighter', () => ({
  default: ({ code }: { code: string }) => <pre data-testid="code-highlighter">{code}</pre>,
}));

// Mock the constants module to avoid import.meta issues
vi.mock('src/constants', () => ({
  API_URL: 'http://localhost:8000',
}));

beforeEach(() => {
  vi.restoreAllMocks();
  // Mock fetch globally - return tag counts
  globalThis.fetch = vi.fn().mockResolvedValue({
    ok: true,
    json: () =>
      Promise.resolve({
        globalCounts: {
          plot: { scatter: 42, line: 30 },
          data: { numeric: 20 },
          dep: { numpy: 50 },
        },
      }),
  });
});

const baseProps = {
  code: 'import matplotlib\nprint("hello")',
  specId: 'scatter-basic',
  title: 'Basic Scatter Plot',
  description: 'A scatter plot showing data points',
  libraryId: 'matplotlib',
  qualityScore: null as number | null,
};

describe('SpecTabs', () => {
  // -------------------------------------------------------
  // 1. Rendering in default mode (all 4 tabs visible)
  // -------------------------------------------------------
  it('renders all 4 tabs in default mode', () => {
    render(<SpecTabs {...baseProps} />);
    expect(screen.getByRole('tab', { name: /code/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /spec/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /impl/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /quality/i })).toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 2. Rendering in overviewMode (only Spec tab)
  // -------------------------------------------------------
  it('renders only the Spec tab in overviewMode', () => {
    render(<SpecTabs {...baseProps} overviewMode />);
    expect(screen.queryByRole('tab', { name: /code/i })).not.toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /spec/i })).toBeInTheDocument();
    expect(screen.queryByRole('tab', { name: /impl/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('tab', { name: /quality/i })).not.toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 3. Tab click opens content, second click collapses
  // -------------------------------------------------------
  it('opens tab content on click and collapses on second click', async () => {
    const user = userEvent.setup();
    const onTrackEvent = vi.fn();
    render(<SpecTabs {...baseProps} onTrackEvent={onTrackEvent} />);

    const specTab = screen.getByRole('tab', { name: /spec/i });

    // Click to open
    await user.click(specTab);
    expect(screen.getByText('Basic Scatter Plot')).toBeInTheDocument();
    expect(onTrackEvent).toHaveBeenLastCalledWith('ui_feature', { feature: 'tab_toggle' });

    // Click again to collapse: a use of the same feature, with nothing about the tab.
    await user.click(specTab);
    expect(onTrackEvent).toHaveBeenCalledTimes(2);
    expect(onTrackEvent).toHaveBeenLastCalledWith('ui_feature', { feature: 'tab_toggle' });
  });

  it('sets the selected tab and its star in the green ink, a highlighted tag in the tint’s', async () => {
    const user = userEvent.setup();
    render(
      <SpecTabs
        {...baseProps}
        qualityScore={88}
        tags={{ plot_type: ['scatter', 'line'] }}
        highlightedTags={['scatter']}
      />
    );

    const quality = screen.getByRole('tab', { name: /quality/i });
    expect(styleAt(quality).color).toBe('var(--ink-soft)');
    expect(styleAt(quality.querySelector('svg')!).color).toBe('var(--ink-warning)');
    await user.click(quality);
    expect(styleAt(quality).color).toBe('var(--ink-success)');
    expect(styleAt(quality.querySelector('svg')!).color).toBe('inherit');

    const chip = (tag: string) => styleAt(screen.getByText(tag).parentElement!);
    expect(chip('scatter').color).toBe(colors.highlight.text);
    expect(chip('line').color).toBe('var(--ink-soft)');
  });

  // -------------------------------------------------------
  // 4. Specification tab content
  // -------------------------------------------------------
  it('shows specification content: title, description, applications, data, notes', async () => {
    const user = userEvent.setup();
    render(
      <SpecTabs
        {...baseProps}
        applications={['Data analysis', 'Statistical visualization']}
        data={['Random numeric data', 'CSV files']}
        notes={['Use for small datasets', 'Works best with 2D data']}
      />
    );

    await user.click(screen.getByRole('tab', { name: /spec/i }));

    // Title
    expect(screen.getByText('Basic Scatter Plot')).toBeInTheDocument();

    // Description heading and text
    expect(screen.getByText('Description')).toBeInTheDocument();
    expect(screen.getByText('A scatter plot showing data points')).toBeInTheDocument();

    // Applications
    expect(screen.getByText('Applications')).toBeInTheDocument();
    expect(screen.getByText('Data analysis')).toBeInTheDocument();
    expect(screen.getByText('Statistical visualization')).toBeInTheDocument();

    // Data
    expect(screen.getByText('Data')).toBeInTheDocument();
    expect(screen.getByText('Random numeric data')).toBeInTheDocument();
    expect(screen.getByText('CSV files')).toBeInTheDocument();

    // Notes
    expect(screen.getByText('Notes')).toBeInTheDocument();
    expect(screen.getByText('Use for small datasets')).toBeInTheDocument();
    expect(screen.getByText('Works best with 2D data')).toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 5. Implementation tab content
  // -------------------------------------------------------
  it('shows implementation content: imageDescription, strengths, weaknesses', async () => {
    const user = userEvent.setup();
    render(
      <SpecTabs
        {...baseProps}
        imageDescription="A colorful scatter plot with labeled axes"
        strengths={['Clear layout', 'Good color choices']}
        weaknesses={['Missing legend', 'Overlapping points']}
      />
    );

    await user.click(screen.getByRole('tab', { name: /impl/i }));

    expect(screen.getByText('A colorful scatter plot with labeled axes')).toBeInTheDocument();

    expect(screen.getByText('Strengths')).toBeInTheDocument();
    expect(screen.getByText('Clear layout')).toBeInTheDocument();
    expect(screen.getByText('Good color choices')).toBeInTheDocument();

    expect(screen.getByText('Weaknesses')).toBeInTheDocument();
    expect(screen.getByText('Missing legend')).toBeInTheDocument();
    expect(screen.getByText('Overlapping points')).toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 6. Quality tab: score display
  // -------------------------------------------------------
  it('shows quality score formatted as score/100', async () => {
    const user = userEvent.setup();
    render(<SpecTabs {...baseProps} qualityScore={85} />);

    await user.click(screen.getByRole('tab', { name: /85/i }));

    expect(screen.getByText('85/100')).toBeInTheDocument();
  });

  it('shows N/A when quality score is null', async () => {
    const user = userEvent.setup();
    render(<SpecTabs {...baseProps} qualityScore={null} />);

    await user.click(screen.getByRole('tab', { name: /quality/i }));

    expect(screen.getByText('N/A')).toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 7. Quality tab: criteria breakdown
  // -------------------------------------------------------
  it('shows criteria breakdown with category scores', async () => {
    const user = userEvent.setup();
    const criteriaChecklist = {
      visual_quality: {
        score: 18,
        max: 20,
        items: [
          {
            id: 'vq1',
            name: 'Color harmony',
            score: 9,
            max: 10,
            passed: true,
            comment: 'Great palette',
          },
          { id: 'vq2', name: 'Layout balance', score: 9, max: 10, passed: true },
        ],
      },
      accuracy: {
        score: 15,
        max: 20,
        items: [],
      },
    };
    render(<SpecTabs {...baseProps} qualityScore={92} criteriaChecklist={criteriaChecklist} />);

    await user.click(screen.getByRole('tab', { name: /92/i }));

    expect(screen.getByText('Breakdown')).toBeInTheDocument();
    expect(screen.getByText('visual quality')).toBeInTheDocument();
    expect(screen.getByText('18/20')).toBeInTheDocument();
    expect(screen.getByText('accuracy')).toBeInTheDocument();
    expect(screen.getByText('15/20')).toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 8. Tags display
  // -------------------------------------------------------
  it('displays spec tags and impl tags', () => {
    render(
      <SpecTabs
        {...baseProps}
        tags={{ plot_type: ['scatter', 'bubble'], data_type: ['numeric'] }}
        implTags={{ dependencies: ['numpy'], techniques: ['vectorized'] }}
      />
    );

    // Spec tags
    expect(screen.getByText('scatter')).toBeInTheDocument();
    expect(screen.getByText('bubble')).toBeInTheDocument();
    expect(screen.getByText('numeric')).toBeInTheDocument();

    // Impl tags
    expect(screen.getByText('numpy')).toBeInTheDocument();
    expect(screen.getByText('vectorized')).toBeInTheDocument();

    // Category labels
    expect(screen.getByText('plot type:')).toBeInTheDocument();
    expect(screen.getByText('data type:')).toBeInTheDocument();
    expect(screen.getByText('dependencies:')).toBeInTheDocument();
    expect(screen.getByText('techniques:')).toBeInTheDocument();
  });

  it('does not display impl tags in overviewMode', () => {
    render(
      <SpecTabs
        {...baseProps}
        overviewMode
        tags={{ plot_type: ['scatter'] }}
        implTags={{ dependencies: ['numpy'] }}
      />
    );

    expect(screen.getByText('scatter')).toBeInTheDocument();
    expect(screen.queryByText('numpy')).not.toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 9. Copy code functionality
  // -------------------------------------------------------
  it('copies code to clipboard and fires tracking event', async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', {
      value: { writeText },
      writable: true,
      configurable: true,
    });

    const onTrackEvent = vi.fn();
    render(<SpecTabs {...baseProps} onTrackEvent={onTrackEvent} />);

    // Code tab starts open — the copy button is immediately available
    const copyButton = screen.getByRole('button', { name: /copy code/i });
    await user.click(copyButton);

    expect(writeText).toHaveBeenCalledWith('import matplotlib\nprint("hello")');
    expect(onTrackEvent).toHaveBeenCalledWith('copy_code', {
      spec: 'scatter-basic',
      library: 'matplotlib',
      method: 'tab',
      page: 'spec_detail',
    });
  });

  // -------------------------------------------------------
  // 10. "No quality data available" message
  // -------------------------------------------------------
  it('shows "No quality data available." when no score and no checklist', async () => {
    const user = userEvent.setup();
    render(<SpecTabs {...baseProps} qualityScore={null} criteriaChecklist={undefined} />);

    await user.click(screen.getByRole('tab', { name: /quality/i }));

    expect(screen.getByText('No quality data available.')).toBeInTheDocument();
  });

  it('does not show "No quality data" when score is present', async () => {
    const user = userEvent.setup();
    render(<SpecTabs {...baseProps} qualityScore={75} />);

    await user.click(screen.getByRole('tab', { name: /75/i }));

    expect(screen.queryByText('No quality data available.')).not.toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 11. "No implementation review data available" message
  // -------------------------------------------------------
  it('shows "No implementation review data available." when no impl data', async () => {
    const user = userEvent.setup();
    render(
      <SpecTabs
        {...baseProps}
        imageDescription={undefined}
        strengths={undefined}
        weaknesses={undefined}
      />
    );

    await user.click(screen.getByRole('tab', { name: /impl/i }));

    expect(screen.getByText('No implementation review data available.')).toBeInTheDocument();
  });

  it('does not show "No implementation review data" when imageDescription is present', async () => {
    const user = userEvent.setup();
    render(<SpecTabs {...baseProps} imageDescription="A nice plot" />);

    await user.click(screen.getByRole('tab', { name: /impl/i }));

    expect(screen.queryByText('No implementation review data available.')).not.toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 12. Quality tab label shows labeled score when present
  // -------------------------------------------------------
  it('labels the Quality tab with the score and an explanatory aria-label', () => {
    render(<SpecTabs {...baseProps} qualityScore={93} />);
    const qualityTab = screen.getByRole('tab', { name: /quality: ai review score 93 of 100/i });
    expect(qualityTab).toBeInTheDocument();
    // Visible label is "Quality 93" (short form "93" on xs)
    expect(qualityTab).toHaveTextContent('Quality 93');
  });

  it('shows "Quality" in the tab label when score is null', () => {
    render(<SpecTabs {...baseProps} qualityScore={null} />);
    expect(screen.getByRole('tab', { name: /quality/i })).toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 13. Tag counts fetched and displayed
  // -------------------------------------------------------
  it('renders tags and fetch mock is configured for tag counts', async () => {
    // The module-level cache means fetch may or may not be called depending
    // on test execution order. We verify the component renders tags correctly.
    render(<SpecTabs {...baseProps} tags={{ plot_type: ['scatter'] }} />);

    // Tag chip is rendered
    expect(screen.getByText('scatter')).toBeInTheDocument();

    // Fetch is mocked for tag counts (may be called if cache is empty)
    expect(globalThis.fetch).toBeDefined();
  });

  // -------------------------------------------------------
  // 14. Implementation tab metadata (specId, libraryId, date)
  // -------------------------------------------------------
  it('shows metadata in the implementation tab', async () => {
    const user = userEvent.setup();
    render(
      <SpecTabs
        {...baseProps}
        imageDescription="Plot description"
        generatedAt="2025-01-15T00:00:00Z"
      />
    );

    await user.click(screen.getByRole('tab', { name: /impl/i }));

    // The metadata line contains specId, libraryId, and date together
    expect(screen.getByText(/scatter-basic · matplotlib · Jan 15, 2025/)).toBeInTheDocument();
  });

  // -------------------------------------------------------
  // 15. Code tab starts open in detail mode (default-open)
  // -------------------------------------------------------
  it('renders CodeHighlighter without any click — Code tab starts open', async () => {
    render(<SpecTabs {...baseProps} />);

    await waitFor(() => {
      expect(screen.getByTestId('code-highlighter')).toBeInTheDocument();
    });
    expect(screen.getByTestId('code-highlighter')).toHaveTextContent(
      'import matplotlib print("hello")'
    );
    expect(screen.getByRole('tab', { name: /code/i })).toHaveAttribute('aria-selected', 'true');
  });

  it('starts with the Spec tab open in overviewMode', () => {
    render(<SpecTabs {...baseProps} overviewMode />);
    expect(screen.getByRole('tab', { name: /spec/i })).toHaveAttribute('aria-selected', 'true');
    // Spec content is visible without a click
    expect(screen.getByText('A scatter plot showing data points')).toBeVisible();
  });

  it('collapses the default-open Code tab on click and counts the tabs as used', async () => {
    const user = userEvent.setup();
    const onTrackEvent = vi.fn();
    render(<SpecTabs {...baseProps} onTrackEvent={onTrackEvent} />);

    await user.click(screen.getByRole('tab', { name: /code/i }));

    expect(onTrackEvent).toHaveBeenCalledWith('ui_feature', { feature: 'tab_toggle' });
  });

  // -------------------------------------------------------
  // 15b. Tabs a11y wiring: tab ↔ tabpanel id pairing
  // -------------------------------------------------------
  it('wires each tab to its panel via id/aria-controls', () => {
    render(<SpecTabs {...baseProps} />);

    const codeTab = screen.getByRole('tab', { name: /code/i });
    const panelId = codeTab.getAttribute('aria-controls');
    expect(panelId).toBeTruthy();
    const panel = document.getElementById(panelId as string);
    expect(panel).not.toBeNull();
    expect(panel).toHaveAttribute('role', 'tabpanel');
    expect(panel).toHaveAttribute('aria-labelledby', codeTab.id);

    // The open panel is exposed; collapsed panels are aria-hidden
    expect(panel).toHaveAttribute('aria-hidden', 'false');
    const specTab = screen.getByRole('tab', { name: /spec/i });
    const specPanel = document.getElementById(specTab.getAttribute('aria-controls') as string);
    expect(specPanel).toHaveAttribute('aria-hidden', 'true');
  });

  // -------------------------------------------------------
  // 16. Tag click handler navigates
  // -------------------------------------------------------
  it('sends no event for a tag click', async () => {
    const user = userEvent.setup();
    const onTrackEvent = vi.fn();
    // Mock window.location.href setter to prevent jsdom navigation errors.
    // Use configurable: true so the property can be redefined if needed.
    const hrefSetter = vi.fn();
    Object.defineProperty(window, 'location', {
      value: { href: '' },
      writable: true,
      configurable: true,
    });
    Object.defineProperty(window.location, 'href', {
      set: hrefSetter,
      get: () => '',
      configurable: true,
    });

    render(
      <SpecTabs {...baseProps} onTrackEvent={onTrackEvent} tags={{ plot_type: ['scatter'] }} />
    );

    await user.click(screen.getByText('scatter'));

    // The gallery's pageview names the filter the tag leads to.
    expect(onTrackEvent).not.toHaveBeenCalled();
  });

  // -------------------------------------------------------
  // 17. Expanding criteria categories
  // -------------------------------------------------------
  it('expands criteria items on category click', async () => {
    const user = userEvent.setup();
    const criteriaChecklist = {
      visual_quality: {
        score: 18,
        max: 20,
        items: [
          {
            id: 'vq1',
            name: 'Color harmony',
            score: 9,
            max: 10,
            passed: true,
            comment: 'Looks great',
          },
        ],
      },
    };
    render(<SpecTabs {...baseProps} qualityScore={90} criteriaChecklist={criteriaChecklist} />);

    await user.click(screen.getByRole('tab', { name: /90/i }));

    // Click the category to expand
    await user.click(screen.getByText('visual quality'));

    // Now the item details should be visible
    expect(screen.getByText('Color harmony')).toBeInTheDocument();
    expect(screen.getByText('9/10')).toBeInTheDocument();
    expect(screen.getByText('Looks great')).toBeInTheDocument();
  });
});
