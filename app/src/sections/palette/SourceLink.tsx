import type { ReactNode } from 'react';

import Box from '@mui/material/Box';

import { colors } from 'src/theme';

/** The works the palette page cites more than once. */
export const PETROFF_2021 = 'https://arxiv.org/abs/2107.02270';
// The authors' own page: it holds the paper and the simulation matrices, without the publisher's paywall.
export const MACHADO_2009 =
  'https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html';

/** A link to a source or a person inside running text. It takes its font from the text around it. */
export function SourceLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Box
      component="a"
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      sx={{
        color: 'var(--ink-soft)',
        textDecoration: 'underline',
        textDecorationColor: 'var(--rule)',
        '&:hover': { color: colors.primary, textDecorationColor: colors.primary },
      }}
    >
      {children}
    </Box>
  );
}
