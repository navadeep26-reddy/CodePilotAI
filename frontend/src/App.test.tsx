import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import App from './App';

describe('App', () => {
  it('renders the workspace and initial connection status', () => {
    const html = renderToStaticMarkup(createElement(App));
    expect(html).toContain('CodePilot AI');
    expect(html).toContain('Checking backend');
    expect(html).toContain('in development');
  });
});
