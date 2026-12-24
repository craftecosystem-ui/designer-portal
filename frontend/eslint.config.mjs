import nextVitals from "eslint-config-next/core-web-vitals";

const NO_SELECT = { selector: "JSXOpeningElement[name.name='select']", message: "Use the Select primitive from components/ui, never a plain <select>." };
const NO_DATE_INPUT = { selector: "JSXAttribute[name.name='type'][value.value='date']", message: "Use the date picker primitive, never a native date input." };
const NO_CRAFT_TEXT = { selector: "JSXAttribute[name.name='name'][value.value=/^(craftName|newCraftName)$/]", message: "Crafts are chosen from the catalogue, never typed." };
const NO_MAP_SERVICE = "maplibre|maptiler|mapbox|leaflet|googleapis|tile\\.openstreetmap";
const NO_MAP_LITERAL = { selector: `Literal[value=/${NO_MAP_SERVICE}/i]`, message: "The coverage view draws its own shapes: no tile server and no mapping library." };
const NO_MAP_TEMPLATE = { selector: `TemplateElement[value.raw=/${NO_MAP_SERVICE}/i]`, message: "The coverage view draws its own shapes: no tile server and no mapping library." };

const config = [
  {
    ignores: [".next/**", "node_modules/**", "next-env.d.ts"]
  },
  ...nextVitals,
  {
    rules: {
      "react-hooks/set-state-in-effect": "off"
    }
  },
  {
    files: ["lib/trace/engine/**/*.ts"],
    rules: {
      "no-restricted-properties": [
        "error",
        { object: "Math", property: "pow", message: "V8's Math.pow is not fdlibm, so Kotlin cannot match it to the bit; use DetMath.pow." },
        { object: "Math", property: "cbrt", message: "V8's Math.cbrt is not fdlibm, so Kotlin cannot match it to the bit; use DetMath.cbrt." },
        { object: "Math", property: "hypot", message: "Math.hypot is not correctly rounded and differs between engines; use DetMath.hypot." }
      ],
      "no-restricted-syntax": [
        "error",
        { selector: "BinaryExpression[operator='**']", message: "** is Math.pow; use DetMath.pow." },
        { selector: "AssignmentExpression[operator='**=']", message: "**= is Math.pow; use DetMath.pow." }
      ]
    }
  },
  {
    files: ["app/**/*.tsx", "components/**/*.tsx"],
    ignores: ["components/ui/calendar.tsx"],
    rules: {
      "no-restricted-syntax": ["error", NO_SELECT, NO_DATE_INPUT, NO_CRAFT_TEXT]
    }
  },
  {
    files: ["components/ui/calendar.tsx"],
    rules: {
      "no-restricted-syntax": ["error", NO_DATE_INPUT, NO_CRAFT_TEXT]
    }
  },
  {
    files: ["components/map/coverage/**/*.ts", "components/map/coverage/**/*.tsx", "components/map/shapeGeometry.ts"],
    rules: {
      "no-restricted-syntax": ["error", NO_SELECT, NO_DATE_INPUT, NO_CRAFT_TEXT, NO_MAP_LITERAL, NO_MAP_TEMPLATE]
    }
  },
  {
    files: ["components/artisans/**/*.tsx"],
    rules: {
      "react/no-danger": "error"
    }
  }
];

export default config;
