import js from "@eslint/js";
import globals from "globals";
import react from "eslint-plugin-react";

export default [
  js.configs.recommended,
  {
    files: ["**/*.{js,jsx}"],
    plugins: { react },
    rules: {
      "no-unused-vars": "warn",
      "no-console": "off",
      // Catch names that are used but never defined or imported.
      "no-undef": "error",
      "react/jsx-no-undef": "error",
      // Count variables used only inside JSX as "used".
      "react/jsx-uses-vars": "error",
      // Style rules: warnings only, because .jsx files were not linted before.
      "no-empty": "warn",
      "no-useless-escape": "warn",
      "no-constant-condition": "warn",
    },
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: "module",
      globals: {
        ...globals.browser,
      },
      parserOptions: {
        ecmaFeatures: {
          jsx: true
        }
      }
    }
  },
  {
    files: ["src/**/__tests__/**", "src/**/*.test.{js,jsx}", "src/setupTests.js", "src/test/**"],
    languageOptions: {
      globals: {
        ...globals.node,
        ...globals.vitest,
      },
    },
  },
];
