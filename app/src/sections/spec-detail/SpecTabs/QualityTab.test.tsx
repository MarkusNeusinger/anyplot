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

  describe('a score held because the code draws the data itself', () => {
    const capped = (reason: string) => ({
      ...criteriaChecklist,
      score_cap: { max: 79, reason },
    });
    const renderCapped = (checklist: Record<string, unknown>) =>
      render(
        <QualityTab
          qualityScore={79}
          criteriaChecklist={checklist}
          libraryName="seaborn"
          expandedCategories={{ visual_quality: true }}
          onToggleCategory={() => undefined}
        />
      );

    it.each([
      ['unused', "At most 79: the code doesn't use seaborn to draw the data."],
      ['no_data', "At most 79: seaborn doesn't draw this chart's data, the code paints it itself."],
      ['file', "At most 79: seaborn doesn't draw this chart's data, the code paints it itself."],
    ])('says why (%s)', (reason, text) => {
      renderCapped(capped(reason));
      expect(screen.getByText('79/100')).toBeInTheDocument();
      expect(screen.getByText(text)).toBeInTheDocument();
    });

    it('shows the criteria and their comments, but no points that add up to another score', () => {
      renderCapped(capped('file'));
      expect(screen.getByText('visual quality')).toBeInTheDocument();
      expect(screen.getByText('Color harmony')).toBeInTheDocument();
      expect(screen.getByText('Great palette')).toBeInTheDocument();
      expect(screen.queryByText('18/20')).not.toBeInTheDocument();
      expect(screen.queryByText('9/10')).not.toBeInTheDocument();
      expect(screen.queryByText('score cap')).not.toBeInTheDocument();
    });

    it.each([[null], ['79'], [{ reason: 'file' }]])('ignores a malformed cap (%j)', cap => {
      renderCapped({ ...criteriaChecklist, score_cap: cap });
      expect(screen.queryByText(/At most/)).not.toBeInTheDocument();
      expect(screen.getByText('18/20')).toBeInTheDocument();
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
