import '@testing-library/jest-dom/vitest';
import { cleanup, configure } from '@testing-library/react';
import { afterEach } from 'vitest';

// Route-level lazy chunks are transformed on first import, which can be slow on cold CI runners.
configure({ asyncUtilTimeout: 5000 });
afterEach(() => cleanup());
