import { expect, test } from "@playwright/test";
import * as path from "path";

test("submission shortcuts distinguish shifted punctuation from a literal period", async ({ page }) => {
  const root = path.resolve(__dirname, "../../server_extensions/formgrader/static");
  for (const script of [
    "node_modules/jquery/dist/jquery.js",
    "node_modules/underscore/underscore.js",
    "js/formgrade_keyboardmanager.js",
  ]) {
    await page.addScriptTag({ path: path.join(root, script) });
  }
  await page.evaluate(() => {
    const manager = new (window as any).KeyboardManager();
    for (const keybinding of ["control-.", "control-shift-.", "control-,", "control-shift-,"]) {
      manager.register({
        keybinding,
        handler: () => { document.title = keybinding; },
      });
    }
  });

  for (const [key, keyCode, shiftKey, expected] of [
    [".", 59, true, "control-."], // French AZERTY: Shift + semicolon
    [".", 190, true, "control-shift-."], // Recognized legacy key code
    [",", 188, false, "control-,"],
    [".", 190, false, "control-."],
    [">", 190, true, "control-shift-."],
    ["<", 188, true, "control-shift-,"],
  ] as const) {
    await page.evaluate(() => { document.title = ""; });
    await page.dispatchEvent("body", "keydown", { key, keyCode, which: keyCode, ctrlKey: true, shiftKey });
    expect(await page.title()).toBe(expected);
  }
});
