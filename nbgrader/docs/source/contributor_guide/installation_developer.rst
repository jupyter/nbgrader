Developer installation
======================

Getting the source code
-----------------------
The source files for nbgrader and its documentation are hosted on GitHub. To
clone the nbgrader repository::

    git clone https://github.com/jupyter/nbgrader
    cd nbgrader

Installing and building nbgrader
-------------------------------------
Building nbgrader jupyterlab extension requires nodejs to be installed.
We recommand using `miniconda environment <https://www.anaconda.com/docs/getting-started/miniconda/main>`_ with `mamba <https://mamba.readthedocs.io/en/latest/>`_::

    # create a new environment
    mamba create -n nbgrader -c conda-forge python nodejs -y

    # activate the environment
    mamba activate nbgrader

    pip install -e ".[dev,docs,tests]"

Installing Jupyter labextensions
--------------------------------
The labextensions are compiled during installation, and should be in the ``nbgrader/labextension`` directory.
There are 5 of them (*formgrader*, *assignment list*, *course list*, *validate assignment* and *create assignment*).

All of the labextensions and server extensions are automatically installed and
enabled when installing ``nbgrader``.

To install lab extension in developer mode::

    jupyter-builder develop --overwrite .

.. _installing-firefox-headless-webdriver:

Installing the headless browser for UI tests
--------------------------------------------
nbgrader no longer uses Firefox, Selenium, or ``geckodriver`` for its
browser-based tests, so there is no system Firefox or WebDriver to install.
The UI tests run headlessly in Chromium through
`Playwright <https://playwright.dev/>`_ (via ``@jupyterlab/galata``; see
``playwright.config.ts``), and Playwright downloads the exact browser build
matching the ``@playwright/test`` version pinned in ``package.json``. This is
the same setup used by the ``ui-test`` job in
``.github/workflows/test-extensions.yml``.

From the root of the repository, after the developer installation above (which
installs the JavaScript dependencies; if ``npx`` offers to download a
``playwright`` package instead of using the local one, run ``jlpm install``
first), install the headless Chromium shell::

    npx playwright install chromium --only-shell

``--only-shell`` downloads just the headless shell used by the test suite,
rather than the full Chromium browser. If you want to debug a test in a
visible browser window (for example with ``jlpm playwright test --headed``),
install the full browser instead::

    npx playwright install chromium

On Linux, Chromium also needs a set of system libraries. If the tests fail
to launch the browser with an error about missing shared libraries, install
those dependencies as well (this uses your system package manager and may ask
for ``sudo``)::

    npx playwright install-deps chromium

No extra system packages are needed on macOS or Windows, and no display
server (such as Xvfb) is required on any platform because the tests run
headlessly by default.

To verify the setup, check that the local Playwright is found and then run
the labextension UI tests::

    npx playwright --version
    python tasks.py tests --group=labextensions

Re-run ``npx playwright install chromium --only-shell`` whenever
``@playwright/test`` is upgraded in ``package.json``, so the downloaded
browser stays in sync with the pinned Playwright version.
