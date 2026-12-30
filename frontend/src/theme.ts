import { createTheme } from "@mui/material/styles";

/** Colours of American road signs. */
export const SIGN = { green: "#00633a", red: "#a4161a", blue: "#1f4fa3" };

const TOUCH_SIZE = 52; // easy to hit with a thumb or a glove

export const theme = createTheme({
  palette: {
    primary: { main: SIGN.blue },
    success: { main: SIGN.green },
    text: { primary: "#1b2430", secondary: "#4e5968" },
    divider: "#d0d7de",
  },
  shape: { borderRadius: 8 },
  typography: {
    // Overpass is based on Highway Gothic, the lettering of American road signs.
    fontFamily: '"Overpass Variable", system-ui, sans-serif',
    h1: { fontSize: "1.625rem", fontWeight: 800, lineHeight: 1.2, letterSpacing: "-0.01em" },
    h2: { fontSize: "1.375rem", fontWeight: 700, lineHeight: 1.25 },
    h3: { fontSize: "1.125rem", fontWeight: 700 },
    body1: { fontSize: "1.0625rem" },
    body2: { fontSize: "0.9375rem" },
    button: { fontWeight: 700, textTransform: "none", fontSize: "1.0625rem" },
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: { body: { fontVariantNumeric: "tabular-nums" } },
    },
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: { sizeLarge: { minHeight: 56, fontSize: "1.1875rem" } },
    },
    MuiTextField: { defaultProps: { fullWidth: true } },
    MuiFormHelperText: { styleOverrides: { root: { fontSize: "0.9375rem" } } },
    MuiToggleButton: { styleOverrides: { root: { minHeight: TOUCH_SIZE, whiteSpace: "nowrap" } } },
    MuiSlider: {
      styleOverrides: {
        rail: { height: 8 },
        track: { height: 8 },
        thumb: { width: 30, height: 30, border: "3px solid #fff" },
        markLabel: { fontSize: "0.9375rem" },
      },
    },
  },
});
