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

  describe('a plot without library-mastery points, because the code draws the data itself', () => {
    const points = (mastery: number) => ({
      visual_quality: {
        score: 80,
        max: 90,
        items: [
          { id: 'VQ-01', name: 'Text legibility', score: 8, max: 8, passed: true, comment: 'Fine' },
        ],
      },
      library_mastery: { score: mastery, max: 10, items: [] },
    });
    const renderPlot = (checklist: Record<string, unknown>) =>
      render(
        <QualityTab
          qualityScore={80}
          criteriaChecklist={checklist}
          libraryName="seaborn"
          expandedCategories={{ visual_quality: true }}
          onToggleCategory={() => undefined}
        />
      );

    it.each([
      ['unused', "Library mastery 0 of 10: the code doesn't use seaborn to draw the data."],
      [
        'no_data',
        'Library mastery 0 of 10: the code paints the data itself instead of handing it to seaborn.',
      ],
      [
        'file',
        'Library mastery 0 of 10: the code draws the data past seaborn, by itself or with another library.',
      ],
    ])('says so under the score, and why (%s)', (reason, text) => {
      renderPlot({ ...points(0), drawn_by_file: reason });
      expect(screen.getByText('80/100')).toBeInTheDocument();
      expect(screen.getByText(text)).toBeInTheDocument();
    });

    it('shows the points as on every plot, and they add up to the score', () => {
      renderPlot({ ...points(0), drawn_by_file: 'file' });
      expect(screen.getByText('80/90')).toBeInTheDocument();
      expect(screen.getByText('0/10')).toBeInTheDocument();
      expect(screen.getByText('8/8')).toBeInTheDocument();
      expect(screen.getByText('Fine')).toBeInTheDocument();
      expect(screen.queryByText('drawn by file')).not.toBeInTheDocument();
    });

    it.each([
      ['the library has points', { ...points(4), drawn_by_file: 'file' }],
      ['there is no reason', points(0)],
      ['the reason is empty', { ...points(0), drawn_by_file: '' }],
      ['the reason is none', { ...points(0), drawn_by_file: 79 }],
      ['there is no such category', { drawn_by_file: 'file' }],
    ])('says nothing when %s', (_, checklist) => {
      renderPlot(checklist);
      expect(screen.queryByText(/Library mastery 0 of 10/)).not.toBeInTheDocument();
      expect(screen.queryByText('drawn by file')).not.toBeInTheDocument();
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
