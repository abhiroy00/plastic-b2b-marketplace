import js from '@eslint/js';
import prettier from 'eslint-config-prettier';
import reactHooks from 'eslint-plugin-react-hooks';
import reactRefresh from 'eslint-plugin-react-refresh';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['dist', 'coverage', 'playwright-report', 'test-results'] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  {
    files: ['**/*.{ts,tsx}'],
    languageOptions: { globals: { ...globals.browser } },
    plugins: { 'react-hooks': reactHooks, 'react-refresh': reactRefresh },
    rules: {
      ...reactHooks.configs.recommended.rules,
      'react-refresh/only-export-components': ['warn', { allowConstantExport: true }],
      '@typescript-eslint/consistent-type-imports': 'error',
      // Auth tokens must never touch browser-accessible storage.
      'no-restricted-globals': ['error', 'localStorage', 'sessionStorage'],
      'no-restricted-properties': [
        'error',
        {
          object: 'window',
          property: 'localStorage',
          message: 'Do not store tokens in web storage.',
        },
        {
          object: 'window',
          property: 'sessionStorage',
          message: 'Do not store tokens in web storage.',
        },
      ],
    },
  },
  { files: ['src/routes/router.tsx'], rules: { 'react-refresh/only-export-components': 'off' } },
  { files: ['**/*.config.{js,ts}', 'tests/**'], languageOptions: { globals: { ...globals.node } } },
  prettier,
);
