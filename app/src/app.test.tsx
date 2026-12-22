import { render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';

import { App } from 'src/app';
import { useThemeMode } from 'src/hooks/useThemeMode';

vi.mock('src/routes', () => ({
  AppRouter: () => <p>{useThemeMode().effective}</p>,
}));

beforeEach(() => {
  localStorage.clear();
  document.documentElement.removeAttribute('data-theme');
});

afterEach(() => {
  localStorage.clear();
  document.documentElement.removeAttribute('data-theme');
  vi.unstubAllGlobals();
});

it.each([
  { choice: 'light', osDark: true },
  { choice: 'dark', osDark: false },
])('keeps the visitor’s $choice theme against the OS preference', ({ choice, osDark }) => {
  localStorage.setItem('theme', choice);
  vi.stubGlobal('matchMedia', (media: string) => ({
    media,
    matches: media.includes('dark') === osDark,
    addEventListener: () => {},
    removeEventListener: () => {},
    // MUI listens through the older pair.
    addListener: () => {},
    removeListener: () => {},
  }));

  render(<App />);

  expect(screen.getByText(choice)).toBeInTheDocument();
  expect(document.documentElement.dataset.theme).toBe(choice);
  expect(Object.keys(localStorage)).toEqual(['theme']);
});
