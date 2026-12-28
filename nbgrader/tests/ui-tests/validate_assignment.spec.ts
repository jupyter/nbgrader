import { test as jupyterLabTest, galata, IJupyterLabPageFixture } from "@jupyterlab/galata";
import { expect } from "@playwright/test";
import * as path from "path";
import * as fs from 'fs';

import { test as notebookTest } from "./utils/notebook_fixtures";

import {
  waitForSuccessModal,
  closeSuccessModal,
  waitForErrorModal,
  closeErrorModal,
} from "./utils/test_utils";

const testDir = process.env.NBGRADER_TEST_DIR || '';
if (!testDir){
  throw new Error('Test directory not provided');
}
if (!fs.existsSync(testDir)){
  throw new Error(`Test directory ${testDir} doesn't exists`);
}

const tempPath = 'nbgrader-validate-assignments-test';

let test = jupyterLabTest;

const baseTestUse = {
  tmpPath: tempPath,
  mockSettings: {
    '@jupyterlab/apputils-extension:notification': {
      fetchNews: 'false'
    }
  }
}

const isNotebook = process.env.NBGRADER_TEST_IS_NOTEBOOK;
if (isNotebook) {
  test = notebookTest;
  test.use({
    ...baseTestUse,
    autoGoto: false
  });
}
else {
  test.use(baseTestUse);
}

const nbFiles = [
  "data.txt",
  "submitted-changed.ipynb",
  "submitted-unchanged.ipynb",
  "submitted-grade-cell-changed.ipynb",
  "submitted-locked-cell-changed.ipynb",
  "open_relative_file.ipynb",
  "submitted-grade-cell-type-changed.ipynb",
  "submitted-answer-cell-type-changed.ipynb",
];

/*
 * Copy notebook files before each test
 */
test.beforeEach(async ({ request, tmpPath }) => {
  if (request === undefined) throw new Error("Request is undefined.");

  const contents = galata.newContentsHelper(request);

  if (await contents.fileExists("nbgrader_config.py")) {
    await contents.deleteFile("nbgrader_config.py");
  }
  await contents.uploadFile(
    path.resolve(__dirname, "./files/nbgrader_config.py"),
    "nbgrader_config.py"
  );

  await contents.createDirectory(tmpPath);

  nbFiles.forEach((elem) => {
    contents.uploadFile(
      path.resolve(__dirname, `./files/${elem}`),
      `${tmpPath}/${elem}`
    );
  });
});

/*
 * Delete temp directory at the end of test
 */
test.afterEach(async ({ request, page, tmpPath }) => {
  if (request === undefined) throw new Error("Request is undefined.");

  if (!isNotebook) {
    // Close opened notebook.
    while (await page.notebook.isAnyActive()) {
      await page.notebook.close();
    }
  }
  await page.kernel.shutdownAll();

  const contents = galata.newContentsHelper(request, page);
  await contents.deleteDirectory(tmpPath);
});

/*
 * Test validation success
 */
test("Validation success", async ({ page, tmpPath }) => {

  // open the notebook
  if (isNotebook) {
    await page.goto(`notebooks/${tmpPath}/submitted-changed.ipynb`);
  } else {
    await page.notebook.open("submitted-changed.ipynb");
    await page.notebook.activate("submitted-changed.ipynb");
  }

  // click on validate, and expect a success modal
  await page.locator("jp-button.validate-button").click();
  await waitForSuccessModal(page);

  // close the modal
  await closeSuccessModal(page);
});

/*
 * Test validation failure
 */
test("Validation failure", async ({ page, tmpPath }) => {

  // open the notebook
  if (isNotebook) {
    await page.goto(`notebooks/${tmpPath}/submitted-unchanged.ipynb`);
  } else {
    await page.notebook.open("submitted-unchanged.ipynb");
    await page.notebook.activate("submitted-unchanged.ipynb");
  }

  // click on validate, and expect an error modal
  await page.locator("jp-button.validate-button").click();
  await waitForErrorModal(page);

  await page.locator(".nbgrader-ErrorDialog .validation-failed").waitFor();

  // close the modal
  await closeErrorModal(page);
});

test("Validation shows the HTTP status for an HTML error page", async ({ page, tmpPath }) => {
  if (isNotebook) {
    await page.goto(`notebooks/${tmpPath}/submitted-unchanged.ipynb`);
  } else {
    await page.notebook.open("submitted-unchanged.ipynb");
    await page.notebook.activate("submitted-unchanged.ipynb");
  }

  await page.route(/\/assignments\/validate(?:\?|$)/, route => route.fulfill({
    status: 504,
    contentType: "text/html",
    body: "<html>Gateway Timeout</html>"
  }));
  await page.locator("jp-button.validate-button").click();
  await waitForErrorModal(page);
  const message = await page.locator(".nbgrader-ErrorDialog").innerText();
  await closeErrorModal(page);
  expect(message).toContain("504");
});

/*
 * Test validation with grade cell changed
 */
test("Validation grade cell changed", async ({ page, tmpPath }) => {

  // open the notebook
  if (isNotebook) {
    await page.goto(`notebooks/${tmpPath}/submitted-grade-cell-changed.ipynb`);
  } else {
    await page.notebook.open("submitted-grade-cell-changed.ipynb");
    await page.notebook.activate("submitted-grade-cell-changed.ipynb");
  }

  // click on validate, and expect an error modal
  await page.locator("jp-button.validate-button").click();
  await waitForErrorModal(page);

  await page.locator(".nbgrader-ErrorDialog .validation-changed").waitFor();

  // close the modal
  await closeErrorModal(page);
});

/*
 * Test validation with locked cell changed
 */
test("Validation locked cell changed", async ({ page, tmpPath }) => {

  // open the notebook
  if (isNotebook) {
    await page.goto(`notebooks/${tmpPath}/submitted-locked-cell-changed.ipynb`);
  } else {
    await page.notebook.open("submitted-locked-cell-changed.ipynb");
    await page.notebook.activate("submitted-locked-cell-changed.ipynb");
  }

  // click on validate, and expect an error modal
  await page.locator("jp-button.validate-button").click();
  await waitForErrorModal(page);

  await page.locator(".nbgrader-ErrorDialog .validation-changed").waitFor();

  // close the modal
  await closeErrorModal(page);
});

/*
 * Test validation opening relative file
 */
test("Validation open relative file", async ({ page, tmpPath }) => {

  // open the notebook
  if (isNotebook) {
    await page.goto(`notebooks/${tmpPath}/open_relative_file.ipynb`);
  } else {
    await page.notebook.open("open_relative_file.ipynb");
    await page.notebook.activate("open_relative_file.ipynb");
  }

  // click on validate, and expect a success modal
  await page.locator("jp-button.validate-button").click();
  await waitForSuccessModal(page);

  await page.locator(".nbgrader-SuccessDialog .validation-success").waitFor();

  // close the modal
  await closeSuccessModal(page);
});

/*
 * Test validation with grade cell type changed
 */
test("Validation grade cell type changed", async ({ page, tmpPath }) => {

  // open the notebook
  if (isNotebook) {
    await page.goto(`notebooks/${tmpPath}/submitted-grade-cell-type-changed.ipynb`);
  } else {
    await page.notebook.open("submitted-grade-cell-type-changed.ipynb");
    await page.notebook.activate("submitted-grade-cell-type-changed.ipynb");
  }

  // click on validate, and expect an error modal
  await page.locator("jp-button.validate-button").click();
  await waitForErrorModal(page);

  await page.locator(".nbgrader-ErrorDialog .validation-type-changed").waitFor();

  // close the modal
  await closeErrorModal(page);
});

/*
 * Test validation with answer cell type changed
 */
test("Validation answer cell type changed", async ({ page, tmpPath }) => {

  // open the notebook
  if (isNotebook) {
    await page.goto(`notebooks/${tmpPath}/submitted-answer-cell-type-changed.ipynb`);
  } else {
    await page.notebook.open("submitted-answer-cell-type-changed.ipynb");
    await page.notebook.activate("submitted-answer-cell-type-changed.ipynb");
  }

  // click on validate, and expect an error modal
  await page.locator("jp-button.validate-button").click();
  await waitForErrorModal(page);

  await page.locator(".nbgrader-ErrorDialog .validation-type-changed").waitFor();

  // close the modal
  await closeErrorModal(page);
});
