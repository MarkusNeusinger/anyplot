import { describe, expect, it, vi } from 'vitest';

import { QualityTab } from 'src/sections/spec-detail/SpecTabs/QualityTab';
import { fireEvent, render, screen, userEvent } from 'src/test-utils';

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
    ],
  },
  accuracy: {
    score: 15,
    max: 20,
    items: [],
  },
};

describe('QualityTab', () => {
  it('shows the rounded score over 100', () => {
    render(
      <QualityTab qualityScore={87.4} expandedCategories={{}} onToggleCategory={() => undefined} />
    );
    expect(screen.getByText('87/100')).toBeInTheDocument();
  });

  it('shows N/A when the score is null', () => {
    render(
      <QualityTab qualityScore={null} expandedCategories={{}} onToggleCategory={() => undefined} />
    );
    expect(screen.getByText('N/A')).toBeInTheDocument();
  });

  it('calls onToggleCategory when a category with items is clicked', async () => {
    const user = userEvent.setup();
    const onToggleCategory = vi.fn();
    render(
      <QualityTab
        qualityScore={90}
        criteriaChecklist={criteriaChecklist}
        expandedCategories={{}}
        onToggleCategory={onToggleCategory}
      />
    );

    await user.click(screen.getByText('visual quality'));
    expect(onToggleCategory).toHaveBeenCalledWith('visual_quality');
  });

  it('disables the header for categories without items', () => {
    const onToggleCategory = vi.fn();
    render(
      <QualityTab
        qualityScore={90}
        criteriaChecklist={criteriaChecklist}
        expandedCategories={{}}
        onToggleCategory={onToggleCategory}
      />
    );

    const header = screen.getByText('accuracy').closest('button');
    expect(header).toBeDisabled();
    fireEvent.click(screen.getByText('accuracy'));
    expect(onToggleCategory).not.toHaveBeenCalled();
  });

  it('renders item details when the category is expanded via props', () => {
    render(
      <QualityTab
        qualityScore={90}
        criteriaChecklist={criteriaChecklist}
        expandedCategories={{ visual_quality: true }}
        onToggleCategory={() => undefined}
      />
    );

    expect(screen.getByTestId('ExpandLessIcon')).toBeInTheDocument();
    expect(screen.getByText('Color harmony')).toBeInTheDocument();
    expect(screen.getByText('9/10')).toBeInTheDocument();
    expect(screen.getByText('Great palette')).toBeInTheDocument();
  });

  it('shows the collapsed expand icon when the category is not expanded', () => {
    render(
      <QualityTab
        qualityScore={90}
        criteriaChecklist={criteriaChecklist}
        expandedCategories={{}}
        onToggleCategory={() => undefined}
      />
    );

    expect(screen.getByTestId('ExpandMoreIcon')).toBeInTheDocument();
    expect(screen.queryByTestId('ExpandLessIcon')).not.toBeInTheDocument();
  });

  describe('a score reduced because the code draws the data itself', () => {
    const points = (visual: number, design: number) => ({
      visual_quality: {
        score: visual,
        max: 60,
        items: [
          { id: 'VQ-01', name: 'Text legibility', score: 8, max: 8, passed: true, comment: 'Fine' },
        ],
      },
      design_excellence: { score: design, max: 40, items: [] },
    });
    const renderCapped = (checklist: Record<string, unknown>, qualityScore: number | null = 79) =>
      render(
        <QualityTab
          qualityScore={qualityScore}
          criteriaChecklist={checklist}
          libraryName="seaborn"
          expandedCategories={{ visual_quality: true }}
          onToggleCategory={() => undefined}
        />
      );

    it.each([
      ['unused', "Reduced from 86 to 79: the code doesn't use seaborn to draw the data."],
      [
        'no_data',
        'Reduced from 86 to 79: the code paints the data itself instead of handing it to seaborn.',
      ],
      [
        'file',
        'Reduced from 86 to 79: the code paints the data itself instead of handing it to seaborn.',
      ],
    ])('says from what, to what and why (%s)', (reason, text) => {
      renderCapped({ ...points(54, 32), score_cap: { max: 79, reason } });
      expect(screen.getByText('79/100')).toBeInTheDocument();
      expect(screen.getByText(text)).toBeInTheDocument();
    });

    it('shows the points as on every plot, and they add up to the first number', () => {
      renderCapped({ ...points(54, 32), score_cap: { max: 79, reason: 'file' } });
      expect(screen.getByText('54/60')).toBeInTheDocument();
      expect(screen.getByText('32/40')).toBeInTheDocument();
      expect(screen.getByText('8/8')).toBeInTheDocument();
      expect(screen.getByText('Fine')).toBeInTheDocument();
      expect(screen.queryByText('score cap')).not.toBeInTheDocument();
    });

    it.each([
      ['the points add up to the score', points(47, 32), 79],
      ['the points add up to less', points(40, 32), 72],
      ['another cap holds the score lower', points(54, 32), 75],
      ['there is no score', points(54, 32), null],
      ['there are no categories', {}, 79],
    ])('says nothing when nothing was reduced to it: %s', (_, checklist, score) => {
      renderCapped({ ...checklist, score_cap: { max: 79, reason: 'file' } }, score);
      expect(screen.queryByText(/Reduced/)).not.toBeInTheDocument();
      expect(screen.queryByText('score cap')).not.toBeInTheDocument();
    });

    it.each([[null], ['79'], [{ reason: 'file' }]])('ignores a malformed cap (%j)', cap => {
      renderCapped({ ...points(54, 32), score_cap: cap });
      expect(screen.queryByText(/Reduced/)).not.toBeInTheDocument();
      expect(screen.getByText('54/60')).toBeInTheDocument();
      expect(screen.queryByText('score cap')).not.toBeInTheDocument();
    });
  });

  it('skips the scalars older reviews stored beside the categories', () => {
    render(
      <QualityTab
        qualityScore={90}
        criteriaChecklist={{ ...criteriaChecklist, total_score: 90, score_caps_applied: 'none' }}
        expandedCategories={{}}
        onToggleCategory={() => undefined}
      />
    );
    expect(screen.getByText('visual quality')).toBeInTheDocument();
    expect(screen.queryByText('total score')).not.toBeInTheDocument();
    expect(screen.queryByText('score caps applied')).not.toBeInTheDocument();
  });

  it('shows the no-data message only when score and checklist are missing', () => {
    const { rerender } = render(
      <QualityTab qualityScore={null} expandedCategories={{}} onToggleCategory={() => undefined} />
    );
    expect(screen.getByText('No quality data available.')).toBeInTheDocument();

    rerender(
      <QualityTab qualityScore={75} expandedCategories={{}} onToggleCategory={() => undefined} />
    );
    expect(screen.queryByText('No quality data available.')).not.toBeInTheDocument();
  });
});
