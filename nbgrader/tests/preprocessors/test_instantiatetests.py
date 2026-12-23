import pytest
import shutil
import os
from textwrap import dedent
from ...preprocessors import InstantiateTests
from .base import BaseTestPreprocessor
from .. import create_code_cell, create_text_cell, create_autotest_solution_cell, create_autotest_test_cell, create_file_loader_cell
from nbformat.v4 import new_notebook
from nbclient.client import NotebookClient


@pytest.fixture
def preprocessor():
    return InstantiateTests()


class TestInstantiateTests(BaseTestPreprocessor):

    def test_load_test_template_file(self, preprocessor):
        resources = {
            'kernel_name': 'python3',
            'metadata': {'path': 'nbgrader/docs/source/user_guide'}
        }
        preprocessor._load_test_template_file(resources=resources)
        assert preprocessor.test_templates_by_type is not None
        assert preprocessor.dispatch_template is not None
        assert preprocessor.success_code is not None
        assert preprocessor.hash_template is not None
        assert preprocessor.check_template is not None
        assert preprocessor.normalize_template is not None
        assert preprocessor.setup_code is not None

    def test_has_sanitizers(self, preprocessor):
        assert 'python' in preprocessor.sanitizers.keys()
        assert 'python3' in preprocessor.sanitizers.keys()
        assert 'ir' in preprocessor.sanitizers.keys()

    def test_has_comment_strs(self, preprocessor):
        assert 'python' in preprocessor.comment_strs.keys()
        assert 'python3' in preprocessor.comment_strs.keys()
        assert 'ir' in preprocessor.comment_strs.keys()

    # test that autotest generates assert statements
    def test_replace_autotest_code(self, preprocessor):
        sol_cell = create_autotest_solution_cell()
        test_cell = create_autotest_test_cell()
        test_cell.metadata['nbgrader'] = {'grade': True}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb, resources = preprocessor.preprocess(nb, resources)
        assert 'assert' in nb['cells'][1]['source']

    # test that autotest generates consistent output given the same input
    def test_consistent_release_version(self, preprocessor):
        sol_cell = create_autotest_solution_cell()
        test_cell = create_autotest_test_cell()
        test_cell.metadata['nbgrader'] = {'grade': True}

        # create and process first notebook
        nb1 = new_notebook()
        nb1.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb1.cells.append(sol_cell)
        nb1.cells.append(test_cell)
        resources1 = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb1, resources1 = preprocessor.preprocess(nb1, resources1)

        # create and process second notebook
        nb2 = new_notebook()
        nb2.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb2.cells.append(sol_cell)
        nb2.cells.append(test_cell)
        resources2 = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb2, resources2 = preprocessor.preprocess(nb2, resources2)
        assert nb1['cells'][1]['source'] == nb2['cells'][1]['source']

    # test that autotest starts a kernel that uses the `path` metadata as working directory
    # with the right path, the kernel should load the file
    def test_kernel_right_workingdir(self, preprocessor, caplog):
        sol_cell = create_autotest_solution_cell()
        test_cell = create_autotest_test_cell()
        load_cell = create_file_loader_cell('grades.csv')
        test_cell.metadata['nbgrader'] = {'grade': True}

        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        nb.cells.append(load_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb, resources = preprocessor.preprocess(nb, resources)

    # test that autotest starts a kernel that uses the `path` metadata as working directory
    # without the right path, the kernel should report an error
    def test_kernel_wrong_workingdir(self, preprocessor, caplog):
        sol_cell = create_autotest_solution_cell()
        test_cell = create_autotest_test_cell()
        load_cell = create_file_loader_cell('grades.csv')
        test_cell.metadata['nbgrader'] = {'grade': True}

        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        nb.cells.append(load_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/source/'}
        }
        # make sure autotest doesn't fail prior to running the
        # preprocessor because it can't find autotests.yml
        # we want it to fail because it can't find a resource file
        shutil.copyfile('nbgrader/docs/source/user_guide/autotests.yml', 'nbgrader/docs/source/user_guide/source/autotests.yml')
        with pytest.raises(Exception):
            nb, resources = preprocessor.preprocess(nb, resources)
        # remove the temporary resource
        os.remove('nbgrader/docs/source/user_guide/source/autotests.yml')

        assert "FileNotFoundError" in caplog.text

    # test that a warning is thrown when we set enforce_metadata = False and have an AUTOTEST directive in a
    # non-grade cell
    def test_warning_autotest_nongrade(self, preprocessor, caplog):
        preprocessor.enforce_metadata = False
        sol_cell = create_autotest_solution_cell()
        test_cell = create_autotest_test_cell()
        test_cell.metadata['nbgrader'] = {'grade': False}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }

        nb, resources = preprocessor.preprocess(nb, resources)
        assert "AutoTest region detected in a non-grade cell; " in caplog.text

    # test that an error is thrown when we have an AUTOTEST directive in a non-grade cell
    def test_error_autotest_nongrade(self, preprocessor, caplog):
        sol_cell = create_autotest_solution_cell()
        test_cell = create_autotest_test_cell()
        test_cell.metadata['nbgrader'] = {'grade': False}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        with pytest.raises(Exception):
            nb, resources = preprocessor.preprocess(nb, resources)

        assert "AutoTest region detected in a non-grade cell; " in caplog.text

    # test that invalid python statements in AUTOTEST directives cause errors
    def test_error_bad_autotest_code(self, preprocessor):
        sol_cell = create_autotest_solution_cell()
        test_cell = create_autotest_test_cell()
        test_cell.source = """
            ### AUTOTEST length(answer)
            """
        test_cell.metadata['nbgrader'] = {'grade': True}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        with pytest.raises(Exception):
            nb, resources = preprocessor.preprocess(nb, resources)

    # test that output without a text/plain entry in a regular cell doesn't stop the tests from being generated
    def test_display_without_text_plain(self, preprocessor):
        sol_cell = create_autotest_solution_cell()
        sol_cell.source = dedent("""
            from IPython.display import display
            answer = 7
            display({'text/html': '<b>hello</b>'}, raw=True)
            """)
        test_cell = create_autotest_test_cell()
        test_cell.source = "display({'text/html': '<b>hello</b>'}, raw=True)\n### AUTOTEST answer"
        test_cell.metadata['nbgrader'] = {'grade': True}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb, resources = preprocessor.preprocess(nb, resources)
        assert 'assert str(answer) == """7"""' in nb['cells'][1]['source']

    # test that an error is thrown when the kernel doesn't return a value for a test
    def test_error_autotest_no_result(self, preprocessor, tmp_path):
        with open('nbgrader/docs/source/user_guide/autotests.yml', 'r') as f:
            templates = f.read()
        # printed text is not a result, so there is no value to compare against
        templates = templates.replace('normalize: "str({{snippet}})"', 'normalize: "print({{snippet}})"')
        (tmp_path / 'autotests.yml').write_text(templates)

        sol_cell = create_autotest_solution_cell()
        test_cell = create_autotest_test_cell()
        test_cell.metadata['nbgrader'] = {'grade': True}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': str(tmp_path)}
        }
        with pytest.raises(ValueError, match="did not return a text/plain result .* 'answer'"):
            nb, resources = preprocessor.preprocess(nb, resources)

    # test the code generated for some basic types; ensure correct solution gives success, a few wrong solutions give
    # failures
    def test_int_autotest(self, preprocessor):
        sol_cell = create_autotest_solution_cell()
        sol_cell.source = """
                        answer = 7
                        """
        test_cell = create_autotest_test_cell()

        test_cell.metadata['nbgrader'] = {'grade': True}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb, resources = preprocessor.preprocess(nb, resources)
        executed_nb = NotebookClient(nb=nb).execute()
        assert executed_nb['cells'][1]['outputs'][0]['text'] == 'Success!\n'

    def test_float_autotest(self, preprocessor):
        sol_cell = create_autotest_solution_cell()
        sol_cell.source = """
                        answer = 7.7
                        """
        test_cell = create_autotest_test_cell()

        test_cell.metadata['nbgrader'] = {'grade': True}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb, resources = preprocessor.preprocess(nb, resources)
        executed_nb = NotebookClient(nb=nb).execute()
        assert executed_nb['cells'][1]['outputs'][0]['text'] == 'Success!\n'

    def test_string_autotest(self, preprocessor):
        sol_cell = create_autotest_solution_cell()
        sol_cell.source = """
                        answer = 'seven'
                        """
        test_cell = create_autotest_test_cell()

        test_cell.metadata['nbgrader'] = {'grade': True}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb, resources = preprocessor.preprocess(nb, resources)
        executed_nb = NotebookClient(nb=nb).execute()
        assert executed_nb['cells'][1]['outputs'][0]['text'] == 'Success!\n'

    def test_list_autotest(self, preprocessor):
        sol_cell = create_autotest_solution_cell()
        sol_cell.source = """
                        answer = [1, 2, 3, 4, 5, 6, 7]
                        """
        test_cell = create_autotest_test_cell()

        test_cell.metadata['nbgrader'] = {'grade': True}
        nb = new_notebook()
        nb.metadata['kernelspec'] = {
            "name": "python3"
        }
        nb.cells.append(sol_cell)
        nb.cells.append(test_cell)
        resources = {
            'metadata': {'path': 'nbgrader/docs/source/user_guide/'}
        }
        nb, resources = preprocessor.preprocess(nb, resources)
        executed_nb = NotebookClient(nb=nb).execute()
        assert executed_nb['cells'][1]['outputs'][0]['text'] == 'Success!\n'



