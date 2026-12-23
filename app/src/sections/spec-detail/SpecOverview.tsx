/**
 * SpecOverview component - Grid of implementations for a specification.
 *
 * Displays all implementations in a 3-column grid with hover actions.
 */

import { useMemo } from 'react';

import { Link } from 'react-router-dom';

import ContentCopyIcon from '@mui/icons-material/ContentCopy';
import DownloadIcon from '@mui/icons-material/Download';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import Box from '@mui/material/Box';
import ClickAwayListener from '@mui/material/ClickAwayListener';
import IconButton from '@mui/material/IconButton';
import MuiLink from '@mui/material/Link';
import Skeleton from '@mui/material/Skeleton';
import Tooltip from '@mui/material/Tooltip';
import Typography from '@mui/material/Typography';

import type { TrackEvent } from 'src/hooks/useAnalytics';
import { useTheme } from 'src/hooks/useLayoutContext';
import { specPath } from 'src/routes/paths';
import {
  colors,
  fontSize,
  overlayButtonSx,
  semanticColors,
  statusInk,
  typography,
} from 'src/theme';
import type { Implementation } from 'src/types';
import { buildSrcSet, OVERVIEW_SIZES } from 'src/utils/responsiveImage';
import { selectPreviewUrl } from 'src/utils/themedPreview';

interface LibraryMeta {
  id: string;
  name: string;
  description?: string;
  documentation_url?: string;
}

interface SpecOverviewProps {
  specId: string;
  specTitle: string;
  implementations: Implementation[];
  codeCopied: string | null;
  downloadDone: string | null;
  openTooltip: string | null;
  onImplClick: (libraryId: string) => void;
  onCopyCode: (impl: Implementation) => void;
  onDownload: (impl: Implementation) => void;
  onTooltipToggle: (tooltipId: string | null) => void;
  getLibraryMeta: (libraryId: string) => LibraryMeta | undefined;
  onTrackEvent: TrackEvent;
}

export function SpecOverview({
  specId,
  specTitle,
  implementations,
  codeCopied,
  downloadDone,
  openTooltip,
  onImplClick,
  onCopyCode,
  onDownload,
  onTooltipToggle,
  getLibraryMeta,
  onTrackEvent,
}: SpecOverviewProps) {
  // Sort implementations alphabetically — memoised so the sort doesn't run
  // on every parent re-render (this component re-renders on tooltip-toggle,
  // copy-state changes, etc., but `implementations` rarely changes).
  const sortedImpls = useMemo(
    () => [...implementations].sort((a, b) => a.library_id.localeCompare(b.library_id)),
    [implementations]
  );

  return (
    <Box
      sx={{
        maxWidth: { xs: '100%', md: 1200, lg: 1400, xl: 1800 },
        mx: 'auto',
        mt: 4,
        display: 'grid',
        gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(3, 1fr)' },
        gap: 3,
      }}
    >
      {sortedImpls.map(impl => (
        <ImplementationCard
          key={impl.library_id}
          impl={impl}
          specId={specId}
          specTitle={specTitle}
          codeCopied={codeCopied}
          downloadDone={downloadDone}
          openTooltip={openTooltip}
          onImplClick={onImplClick}
          onCopyCode={onCopyCode}
          onDownload={onDownload}
          onTooltipToggle={onTooltipToggle}
          getLibraryMeta={getLibraryMeta}
          onTrackEvent={onTrackEvent}
        />
      ))}
    </Box>
  );
}

interface ImplementationCardProps {
  impl: Implementation;
  specId: string;
  specTitle: string;
  codeCopied: string | null;
  downloadDone: string | null;
  openTooltip: string | null;
  onImplClick: (libraryId: string) => void;
  onCopyCode: (impl: Implementation) => void;
  onDownload: (impl: Implementation) => void;
  onTooltipToggle: (tooltipId: string | null) => void;
  getLibraryMeta: (libraryId: string) => LibraryMeta | undefined;
  onTrackEvent: TrackEvent;
}

function ImplementationCard({
  impl,
  specId,
  specTitle,
  codeCopied,
  downloadDone,
  openTooltip,
  onImplClick,
  onCopyCode,
  onDownload,
  onTooltipToggle,
  getLibraryMeta,
  onTrackEvent,
}: ImplementationCardProps) {
  const libMeta = getLibraryMeta(impl.library_id);
  const tooltipId = `lib-${impl.library_id}`;
  const isTooltipOpen = openTooltip === tooltipId;
  const { isDark } = useTheme();
  const previewUrl = selectPreviewUrl(impl, isDark);

  return (
    <Box>
      {/* Card */}
      <Box
        onClick={() => onImplClick(impl.library_id)}
        sx={{
          position: 'relative',
          borderRadius: 3,
          overflow: 'hidden',
          // imprint blue (#4467A3, slot 2) — was an off-palette hardcoded blue
          border: '2px solid rgba(68, 103, 163, 0.2)',
          boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
          cursor: 'pointer',
          transition: 'all 0.3s ease',
          '&:hover': {
            border: '2px solid rgba(68, 103, 163, 0.4)',
            boxShadow: '0 8px 30px rgba(0,0,0,0.15)',
            transform: 'scale(1.03)',
          },
          // Reveal on keyboard focus too, not just hover (WCAG 2.4.7)
          '&:hover .action-buttons, &:focus-within .action-buttons': {
            opacity: 1,
          },
        }}
      >
        {previewUrl ? (
          <Box component="picture" sx={{ display: 'contents' }} key={previewUrl}>
            <source
              type="image/webp"
              srcSet={buildSrcSet(previewUrl, 'webp')}
              sizes={OVERVIEW_SIZES}
            />
            <source
              type="image/png"
              srcSet={buildSrcSet(previewUrl, 'png')}
              sizes={OVERVIEW_SIZES}
            />
            <Box
              component="img"
              src={`${previewUrl.replace(/\.png$/, '')}_800.png`}
              alt={`${specTitle} - ${impl.library_id}`}
              sx={{
                display: 'block',
                width: '100%',
                aspectRatio: '16/10',
                objectFit: 'contain',
                bgcolor: 'var(--bg-surface)',
              }}
              onError={(e: React.SyntheticEvent<HTMLImageElement>) => {
                const target = e.target as HTMLImageElement;
                if (!target.dataset.fallback) {
                  target.dataset.fallback = '1';
                  target
                    .closest('picture')
                    ?.querySelectorAll('source')
                    .forEach(s => s.remove());
                  target.removeAttribute('srcset');
                  target.src = previewUrl;
                }
              }}
            />
          </Box>
        ) : (
          <Skeleton variant="rectangular" sx={{ width: '100%', aspectRatio: '16/10' }} />
        )}

        {/* Copied/Downloaded confirmation overlay */}
        {(codeCopied === impl.library_id || downloadDone === impl.library_id) && (
          <Box
            sx={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              bgcolor: 'rgba(0,0,0,0.7)',
              color: '#fff',
              px: 1.5,
              py: 0.5,
              borderRadius: 1,
              fontFamily: typography.fontFamily,
              fontSize: fontSize.sm,
              pointerEvents: 'none',
              zIndex: 2,
            }}
          >
            {codeCopied === impl.library_id ? '>>> .copied' : '>>> .downloaded'}
          </Box>
        )}

        {/* Action Buttons (top-right) */}
        <Box
          className="action-buttons"
          onClick={e => e.stopPropagation()}
          sx={{
            position: 'absolute',
            top: 8,
            right: 8,
            display: 'flex',
            gap: 0.5,
            opacity: 0,
            transition: 'opacity 0.2s',
            // Hover-only reveal excludes touch users — keep the actions
            // visible on coarse/hoverless pointers.
            '@media (hover: none)': { opacity: 1 },
          }}
        >
          <Tooltip title=".copy()" disableFocusListener>
            <IconButton
              onClick={(e: React.MouseEvent) => {
                (e.currentTarget as HTMLElement).blur();
                onCopyCode(impl);
              }}
              aria-label="Copy code"
              sx={overlayButtonSx(isDark)}
              size="medium"
            >
              <ContentCopyIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title=".download()" disableFocusListener>
            <IconButton
              onClick={(e: React.MouseEvent) => {
                (e.currentTarget as HTMLElement).blur();
                onDownload(impl);
              }}
              aria-label="Download PNG"
              sx={overlayButtonSx(isDark)}
              size="medium"
            >
              <DownloadIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          {impl.preview_html && (
            <Tooltip title=".open()" disableFocusListener>
              <IconButton
                component={Link}
                to={`${specPath(specId, impl.language, impl.library_id)}?view=interactive`}
                aria-label="Open interactive"
                onClick={(e: React.MouseEvent) => {
                  e.stopPropagation();
                  onTrackEvent('interactive_open', { spec: specId, library: impl.library_id });
                }}
                sx={overlayButtonSx(isDark)}
                size="medium"
              >
                <OpenInNewIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          )}
        </Box>
      </Box>

      {/* Label below card with library tooltip */}
      <Box
        sx={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          mt: 1.5,
          gap: 0.5,
        }}
      >
        <ClickAwayListener onClickAway={() => isTooltipOpen && onTooltipToggle(null)}>
          <Box component="span">
            <Tooltip
              title={
                <Box>
                  <Typography
                    sx={{ fontSize: fontSize.md, mb: libMeta?.documentation_url ? 1 : 0 }}
                  >
                    {libMeta?.description || 'No description available'}
                  </Typography>
                  {libMeta?.documentation_url && (
                    <MuiLink
                      href={libMeta.documentation_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      onClick={e => e.stopPropagation()}
                      sx={{
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: 0.5,
                        fontSize: fontSize.xs,
                        color: colors.tooltipLight,
                        textDecoration: 'underline',
                        '&:hover': { color: '#fff' },
                      }}
                    >
                      {libMeta.documentation_url.replace(/^https?:\/\//, '')}
                      <OpenInNewIcon sx={{ fontSize: 12 }} />
                    </MuiLink>
                  )}
                </Box>
              }
              arrow
              placement="bottom"
              open={isTooltipOpen}
              disableFocusListener
              disableHoverListener
              disableTouchListener
              slotProps={{
                tooltip: {
                  sx: {
                    maxWidth: { xs: '80vw', sm: 400 },
                    fontFamily: typography.fontFamily,
                    fontSize: fontSize.md,
                  },
                },
              }}
            >
              <Typography
                onClick={e => {
                  e.stopPropagation();
                  onTooltipToggle(isTooltipOpen ? null : tooltipId);
                }}
                sx={{
                  fontSize: fontSize.md,
                  fontWeight: 600,
                  fontFamily: typography.fontFamily,
                  color: isTooltipOpen ? statusInk.success : semanticColors.labelText,
                  textTransform: 'lowercase',
                  cursor: 'pointer',
                  '&:hover': { color: isTooltipOpen ? statusInk.success : colors.primary },
                }}
              >
                {impl.library_id}
              </Typography>
            </Tooltip>
          </Box>
        </ClickAwayListener>
        {impl.quality_score && (
          <>
            <Typography sx={{ color: semanticColors.mutedText, fontSize: fontSize.md }}>
              ·
            </Typography>
            <Typography
              sx={{
                fontSize: fontSize.md,
                fontWeight: 600,
                fontFamily: typography.fontFamily,
                color: semanticColors.labelText,
              }}
            >
              {Math.round(impl.quality_score)}
            </Typography>
          </>
        )}
      </Box>
    </Box>
  );
}
