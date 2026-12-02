import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { ColumnDef } from '@tanstack/react-table';
import { describe, expect, it, vi } from 'vitest';
import { DataTable } from '@/components/DataTable';
import { EmptyState } from '@/components/EmptyState';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { getErrorCode, getErrorMessage } from '@/utils/errors';

function Boom(): never {
  throw new Error('render failure');
}

describe('ErrorBoundary', () => {
  it('shows a fallback instead of crashing the tree, without leaking the error text', () => {
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});
    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('Something went wrong');
    expect(screen.queryByText('render failure')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Reload page' })).toBeInTheDocument();
    spy.mockRestore();
  });

  it('renders children normally when nothing fails', () => {
    render(
      <ErrorBoundary>
        <p>fine</p>
      </ErrorBoundary>,
    );
    expect(screen.getByText('fine')).toBeInTheDocument();
  });
});

describe('DataTable', () => {
  type Row = { name: string };
  const columns: ColumnDef<Row, unknown>[] = [{ header: 'Name', accessorKey: 'name' }];

  it('renders rows with an accessible caption', () => {
    render(
      <DataTable
        caption="Things"
        columns={columns}
        data={[{ name: 'A' }, { name: 'B' }]}
        empty={<p>none</p>}
      />,
    );
    expect(screen.getByRole('table', { name: 'Things' })).toBeInTheDocument();
    expect(screen.getAllByRole('row')).toHaveLength(3);
  });

  it('renders the empty state when there is no data', () => {
    render(
      <DataTable
        caption="Things"
        columns={columns}
        data={[]}
        empty={<EmptyState title="Nothing here" />}
      />,
    );
    expect(screen.getByText('Nothing here')).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });
});

describe('error helpers', () => {
  it('extracts the API envelope message and code', () => {
    const err = {
      status: 400,
      data: { error: { code: 'validation_error', message: 'Bad input', details: null } },
    };
    expect(getErrorMessage(err)).toBe('Bad input');
    expect(getErrorCode(err)).toBe('validation_error');
  });
  it('handles network failures, timeouts and unknown shapes', () => {
    expect(getErrorMessage({ status: 'FETCH_ERROR', error: 'x' })).toMatch(
      /Cannot reach the server/,
    );
    expect(getErrorMessage({ status: 'TIMEOUT_ERROR', error: 'x' })).toMatch(/too long/);
    expect(getErrorMessage({ status: 500, data: 'html' })).toMatch(/Something went wrong/);
    expect(getErrorMessage(undefined, 'custom')).toBe('custom');
    expect(getErrorCode(undefined)).toBeUndefined();
  });
});

describe('mobile navigation', () => {
  it('opens and closes the sidebar drawer', async () => {
    const { renderApp, mockApi, json, makeUser, emptyOrgs } = await import('./utils');
    mockApi({
      'GET /auth/me/': () => json(makeUser('customer')),
      'GET /organizations/': emptyOrgs,
    });
    renderApp('/customer');
    const open = await screen.findByRole('button', { name: 'Open menu' });
    expect(open).toHaveAttribute('aria-expanded', 'false');
    await userEvent.click(open);
    expect(open).toHaveAttribute('aria-expanded', 'true');
    await userEvent.click(screen.getByRole('button', { name: 'Close menu' }));
    expect(open).toHaveAttribute('aria-expanded', 'false');
    vi.unstubAllGlobals();
  });
});
