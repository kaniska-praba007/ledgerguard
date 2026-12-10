import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // Visible text in the product screens comes from messages/, in all four locales, so no
  // screen shows English mid-flow. Punctuation and symbols are allowed as literals.
  {
    files: [
      "src/components/story/**/*.tsx",
      "src/components/session/**/*.tsx",
      "src/components/demo/**/*.tsx",
      "src/components/icons/**/*.tsx",
    ],
    rules: {
      "react/jsx-no-literals": [
        "error",
        {
          noStrings: false,
          ignoreProps: true,
          // GST abbreviations stay in English in every language (the owner sees them on bills).
          allowedStrings: ["IGST", "CGST", "SGST", "GSTIN", "HSN", "· POS", "·", "*", "—", "–", "✓", "✗", "⏳", ":", "(", ")", "/", "₹", "…", "“", "”", ",", ".", "+", "−", "=", "×", "|"],
        },
      ],
    },
  },
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
  ]),
]);

export default eslintConfig;
