import pytest
import io
import os

from textwrap import dedent
from nbformat.v4 import new_output, new_notebook
import nbformat
from traitlets.config import Config

from ..validator import Validator
from . import (
    create_code_cell, create_text_cell, create_grade_cell,
    create_solution_cell)
from io import StringIO
from nbgrader.validator import Validator


@pytest.fixture
def validator() -> Validator:
    return Validator()


@pytest.fixture
def stream() -> StringIO:
    return io.StringIO()


class TestValidator(object):

    def _add_error(self, cell):
        cell.outputs.append(new_output(
            "error",
            ename="Error",
            evalue="oh noes, an error occurred!",
            traceback=["oh noes, an error occurred!"]
        ))
        return cell

    def _add_error_2(self, cell):
        cell.outputs.append(new_output(
            "stream",
            name="stderr",
            text="Error Message"
        ))
        return cell

    def test_indent(self, validator):
        # test normal indenting
        assert validator._indent("Hello, world!") == "    Hello, world!"
        assert validator._indent("Hello,\n world!") == "    Hello,\n     world!"

        # test truncation
        validator.width = 10
        assert validator._indent("Hello, world!") == "    Hel..."
        assert validator._indent("Hello,\n world!") == "    Hel...\n     wo..."

        # test that ansi escape sequences are removed and not counted towards
        # the line width
        assert validator._indent("\x1b[30mHello, world!\x1b[0m") == "    Hel..."
        assert validator._indent("\x1b[30mHello,\n world!\x1b[0m") == "    Hel...\n     wo..."

    def test_print_type_changed(self, validator, stream):
        cell = create_code_cell()
        validator.stream = stream
        validator.width = 20
        validator._print_type_changed("markdown", "code", cell.source.strip())

        expected = dedent(
            """
            ====================
            The following markdown cell has changed to a code cell:

                print("someth...
                ### BEGIN SOL...
                print("hello"...
                ### END SOLUT...

            """
        )

        assert stream.getvalue() == expected

    def test_print_changed(self, validator, stream):
        cell = create_code_cell()
        validator.stream = stream
        validator.width = 20
        validator._print_changed(cell.source.strip())

        expected = dedent(
            """
            ====================
            The following cell has changed:

                print("someth...
                ### BEGIN SOL...
                print("hello"...
                ### END SOLUT...

            """
        )

        assert stream.getvalue() == expected

    def test_print_error_code_cell(self, validator, stream):
        cell = create_code_cell()
        validator.stream = stream
        validator.width = 20
        validator._print_error(cell.source.strip(), validator._extract_error(cell))

        expected = dedent(
            """
            ====================
            The following cell failed:

                print("someth...
                ### BEGIN SOL...
                print("hello"...
                ### END SOLUT...

            The error was:

                You did not p...

            """
        )

        assert stream.getvalue() == expected

    def test_print_error_code_cell_error(self, validator, stream):
        cell = self._add_error(create_code_cell())
        validator.stream = stream
        validator.width = 20
        validator._print_error(cell.source.strip(), validator._extract_error(cell))

        expected = dedent(
            """
            ====================
            The following cell failed:

                print("someth...
                ### BEGIN SOL...
                print("hello"...
                ### END SOLUT...

            The error was:

                oh noes, an e...

            """
        )

        assert stream.getvalue() == expected

    def test_print_error_code_cell_error_2(self, validator, stream):
        cell = self._add_error_2(create_code_cell())
        validator.stream = stream
        validator.width = 20
        validator._print_error(cell.source.strip(), validator._extract_error(cell))

        expected = dedent(
            """
            ====================
            The following cell failed:
    
                print("someth...
                ### BEGIN SOL...
                print("hello"...
                ### END SOLUT...
    
            The error was:
    
                Error Message
    
            """
        )
        print(stream.getvalue())
        assert stream.getvalue() == expected

    def test_print_error_markdown_cell(self, validator, stream):
        cell = create_text_cell()
        validator.stream = stream
        validator.width = 20
        validator._print_error(cell.source.strip(), validator._extract_error(cell))

        expected = dedent(
            """
            ====================
            The following cell failed:

                this is the a...

            The error was:

                You did not p...

            """
        )

        assert stream.getvalue() == expected

    def test_print_pass(self, validator, stream):
        cell = create_code_cell()
        validator.stream = stream
        validator.width = 20
        validator._print_pass(cell.source.strip())

        expected = dedent(
            """
            ====================
            The following cell passed:

                print("someth...
                ### BEGIN SOL...
                print("hello"...
                ### END SOLUT...

            """
        )

        assert stream.getvalue() == expected

    def test_print_num_type_changed_0(self, validator, stream):
        validator.stream = stream
        validator._print_num_type_changed(0)
        assert stream.getvalue() == ""

    def test_print_num_type_changed_1(self, validator, stream):
        validator.stream = stream
        validator._print_num_type_changed(1)
        assert stream.getvalue().startswith("THE TYPES OF 1 CELL(S) HAVE CHANGED!")

    def test_print_num_changed_0(self, validator: Validator, stream: StringIO) -> None:
        validator.stream = stream
        validator._print_num_changed(0)
        assert stream.getvalue() == ""

    def test_print_num_changed_1(self, validator, stream):
        validator.stream = stream
        validator._print_num_changed(1)
        assert stream.getvalue().startswith("THE CONTENTS OF 1 TEST CELL(S) HAVE CHANGED!")

    def test_print_num_failed(self, validator, stream):
        validator.stream = stream
        validator._print_num_failed(0)
        assert stream.getvalue() == "Success! Your notebook passes all the tests.\n"

    def test_print_num_failed_1(self, validator, stream):
        validator.stream = stream
        validator._print_num_failed(1)
        assert stream.getvalue().startswith("VALIDATION FAILED ON 1 CELL(S)!")

    def test_print_num_passed(self, validator, stream):
        validator.stream = stream
        validator._print_num_passed(0)
        assert stream.getvalue() == "Success! The notebook does not pass any tests.\n"

    def test_print_num_passed_1(self, validator, stream):
        validator.stream = stream
        validator._print_num_passed(1)
        assert stream.getvalue().startswith("NOTEBOOK PASSED ON 1 CELL(S)!")

    def test_submitted_unchanged(self, validator, stream):
        """Does the validation fail on an unchanged notebook?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-unchanged.ipynb")
        validator.stream = stream
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "VALIDATION FAILED ON 3 CELL(S)! If you submit your assignment as it is, you WILL NOT"

    def test_submitted_changed(self, validator, stream):
        """Does the validation pass on an changed notebook?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-changed.ipynb")
        validator.stream = stream
        validator.validate_and_print(filename)
        assert stream.getvalue() == "Success! Your notebook passes all the tests.\n"

    def test_invert_submitted_unchanged(self, validator, stream):
        """Does the inverted validation pass on an unchanged notebook?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-unchanged.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "NOTEBOOK PASSED ON 1 CELL(S)!"

    def test_invert_submitted_changed(self, validator, stream):
        """Does the inverted validation fail on a changed notebook?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "NOTEBOOK PASSED ON 2 CELL(S)!"

    def test_grade_cell_changed(self, validator, stream):
        """Does the validate fail if a grade cell has changed?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-changed.ipynb")
        validator.stream = stream
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE CONTENTS OF 1 TEST CELL(S) HAVE CHANGED! This might mean that even though the tests"

    def test_grade_cell_changed_ignore_checksums(self, validator, stream):
        """Does the validate pass if a grade cell has changed but we're ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-changed.ipynb")
        validator.stream = stream
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "Success! Your notebook passes all the tests."

    def test_invert_grade_cell_changed(self, validator, stream):
        """Does the validate fail if a grade cell has changed, even with --invert?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE CONTENTS OF 1 TEST CELL(S) HAVE CHANGED! This might mean that even though the tests"

    def test_invert_grade_cell_changed_ignore_checksums(self, validator, stream):
        """Does the validate fail if a grade cell has changed with --invert and ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "NOTEBOOK PASSED ON 2 CELL(S)!"

    def test_submitted_unchanged_ignore_checksums(self, validator, stream):
        """Does the validation fail on an unchanged notebook with ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-unchanged.ipynb")
        validator.stream = stream
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "VALIDATION FAILED ON 1 CELL(S)! If you submit your assignment as it is, you WILL NOT"

    def test_locked_cell_changed(self, validator, stream):
        """Does the validate fail if a locked cell has changed?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-locked-cell-changed.ipynb")
        validator.stream = stream
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE CONTENTS OF 2 TEST CELL(S) HAVE CHANGED! This might mean that even though the tests"

    def test_locked_cell_changed_ignore_checksums(self, validator: Validator, stream: StringIO) -> None:
        """Does the validate pass if a locked cell has changed but we're ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-locked-cell-changed.ipynb")
        validator.stream = stream
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "VALIDATION FAILED ON 1 CELL(S)! If you submit your assignment as it is, you WILL NOT"

    def test_invert_locked_cell_changed(self, validator, stream):
        """Does the validate fail if a locked cell has changed, even with --invert?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-locked-cell-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE CONTENTS OF 2 TEST CELL(S) HAVE CHANGED! This might mean that even though the tests"

    def test_invert_locked_cell_changed_ignore_checksums(self, validator, stream):
        """Does the validate fail if a locked cell has changed with --invert and ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-locked-cell-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "NOTEBOOK PASSED ON 1 CELL(S)!"

    def test_submitted_unchanged_json(self, validator):
        """Does the validation fail on an unchanged notebook?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-unchanged.ipynb")
        output = validator.validate(filename)
        assert list(output.keys()) == ["failed"]
        assert len(output["failed"]) == 3
        assert output["failed"][0]["source"] == "assert a == 1"
        assert output["failed"][1]["source"] == "YOUR ANSWER HERE"
        assert output["failed"][1]["error"] == "You did not provide a response."
        assert output["failed"][2]["source"] == "# YOUR CODE HERE\nraise NotImplementedError()"

    def test_submitted_changed_json(self, validator):
        """Does the validation pass on an changed notebook?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-changed.ipynb")
        output = validator.validate(filename)
        assert list(output.keys()) == []

    def test_invert_submitted_unchanged_json(self, validator):
        """Does the inverted validation pass on an unchanged notebook?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-unchanged.ipynb")
        validator.invert = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["passed"]
        assert len(output["passed"]) == 1
        assert output["passed"][0]["source"] == 'print("Success!")'

    def test_invert_submitted_changed_json(self, validator):
        """Does the inverted validation fail on a changed notebook?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-changed.ipynb")
        validator.invert = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["passed"]
        assert len(output["passed"]) == 2
        assert output["passed"][0]["source"] == 'print("Success!")'
        assert output["passed"][1]["source"] == 'assert a == 1'

    def test_grade_cell_changed_json(self, validator):
        """Does the validate fail if a grade cell has changed?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-changed.ipynb")
        output = validator.validate(filename)
        assert list(output.keys()) == ["changed"]
        assert len(output["changed"]) == 1
        assert output["changed"][0]["source"] == '#assert a == 1'

    def test_grade_cell_changed_ignore_checksums_json(self, validator):
        """Does the validate pass if a grade cell has changed but we're ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-changed.ipynb")
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == []

    def test_invert_grade_cell_changed_json(self, validator):
        """Does the validate fail if a grade cell has changed, even with --invert?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-changed.ipynb")
        validator.invert = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["changed"]
        assert len(output["changed"]) == 1
        assert output["changed"][0]["source"] == '#assert a == 1'

    def test_invert_grade_cell_changed_ignore_checksums_json(self, validator):
        """Does the validate fail if a grade cell has changed with --invert and ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-changed.ipynb")
        validator.invert = True
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["passed"]
        assert len(output["passed"]) == 2
        assert output["passed"][0]["source"] == 'print("Success!")'
        assert output["passed"][1]["source"] == '#assert a == 1'

    def test_submitted_unchanged_ignore_checksums_json(self, validator):
        """Does the validation fail on an unchanged notebook with ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-unchanged.ipynb")
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["failed"]
        assert len(output["failed"]) == 1
        assert output["failed"][0]["source"] == 'assert a == 1'

    def test_locked_cell_changed_json(self, validator):
        """Does the validate fail if a locked cell has changed?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-locked-cell-changed.ipynb")
        output = validator.validate(filename)
        assert list(output.keys()) == ["changed"]
        assert len(output["changed"]) == 2
        assert output["changed"][0]["source"] == '#print("Don\'t change this cell!")'
        assert output["changed"][1]["source"] == "This cell shouldn't \nbe changed."

    def test_locked_cell_changed_ignore_checksums_json(self, validator):
        """Does the validate pass if a locked cell has changed but we're ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-locked-cell-changed.ipynb")
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["failed"]
        assert len(output["failed"]) == 1
        assert output["failed"][0]["source"] == 'assert a == 1'

    def test_invert_locked_cell_changed_json(self, validator):
        """Does the validate fail if a locked cell has changed, even with --invert?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-locked-cell-changed.ipynb")
        validator.invert = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["changed"]
        assert len(output["changed"]) == 2
        assert output["changed"][0]["source"] == '#print("Don\'t change this cell!")'
        assert output["changed"][1]["source"] == "This cell shouldn't \nbe changed."

    def test_invert_locked_cell_changed_ignore_checksums_json(self, validator):
        """Does the validate fail if a locked cell has changed with --invert and ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-locked-cell-changed.ipynb")
        validator.invert = True
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["passed"]
        assert len(output["passed"]) == 1
        assert output["passed"][0]["source"] == 'print("Success!")'

    def test_answer_cell_type_changed(self, validator: Validator, stream: StringIO) -> None:
        """Does the validate fail if the type of a answer cell has changed?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-answer-cell-type-changed.ipynb")
        validator.stream = stream
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE TYPES OF 1 CELL(S) HAVE CHANGED! This might mean that even though the tests are"

    def test_answer_cell_type_changed_ignore_checksums(self, validator, stream):
        """Does the validate fail if the type of a answer cell has changed but we're ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-answer-cell-type-changed.ipynb")
        validator.stream = stream
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE TYPES OF 1 CELL(S) HAVE CHANGED! This might mean that even though the tests are"

    def test_invert_answer_cell_type_changed(self, validator, stream):
        """Does the validate fail if the type of a answer cell has changed, even with --invert?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-answer-cell-type-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE TYPES OF 1 CELL(S) HAVE CHANGED! This might mean that even though the tests are"

    def test_invert_answer_cell_type_changed_ignore_checksums(self, validator, stream):
        """Does the validate fail if the type of a answer cell has changed with --invert and ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-answer-cell-type-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE TYPES OF 1 CELL(S) HAVE CHANGED! This might mean that even though the tests are"

    def test_answer_cell_type_changed_json(self, validator):
        """Does the validate fail if the type of a answer cell has changed?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-answer-cell-type-changed.ipynb")
        output = validator.validate(filename)
        assert list(output.keys()) == ["type_changed"]
        assert len(output["type_changed"]) == 1
        assert output["type_changed"][0]["source"] == "# YOUR CODE HERE\nraise NotImplementedError()"

    def test_answer_cell_type_changed_ignore_checksums_json(self, validator):
        """Does the validate pass if the type of a answer cell has changed but we're ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-answer-cell-type-changed.ipynb")
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["type_changed"]
        assert len(output["type_changed"]) == 1
        assert output["type_changed"][0]["source"] == "# YOUR CODE HERE\nraise NotImplementedError()"

    def test_invert_answer_cell_type_changed_json(self, validator):
        """Does the validate fail if the type of a answer cell has changed, even with --invert?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-answer-cell-type-changed.ipynb")
        validator.invert = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["type_changed"]
        assert len(output["type_changed"]) == 1
        assert output["type_changed"][0]["source"] == "# YOUR CODE HERE\nraise NotImplementedError()"

    def test_invert_answer_cell_type_changed_ignore_checksums_json(self, validator):
        """Does the validate fail if the type of a answer cell has changed with --invert and ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-answer-cell-type-changed.ipynb")
        validator.invert = True
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["type_changed"]
        assert len(output["type_changed"]) == 1
        assert output["type_changed"][0]["source"] == "# YOUR CODE HERE\nraise NotImplementedError()"

    def test_grade_cell_type_changed(self, validator, stream):
        """Does the validate fail if the type of a grade cell has changed?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-type-changed.ipynb")
        validator.stream = stream
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE TYPES OF 1 CELL(S) HAVE CHANGED! This might mean that even though the tests are"

    def test_grade_cell_type_changed_ignore_checksums(self, validator, stream):
        """Does the validate fail if the type of a grade cell has changed but we're ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-type-changed.ipynb")
        validator.stream = stream
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE TYPES OF 1 CELL(S) HAVE CHANGED! This might mean that even though the tests are"

    def test_invert_grade_cell_type_changed(self, validator, stream):
        """Does the validate fail if the type of a grade cell has changed, even with --invert?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-type-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE TYPES OF 1 CELL(S) HAVE CHANGED! This might mean that even though the tests are"

    def test_invert_grade_cell_type_changed_ignore_checksums(self, validator, stream):
        """Does the validate fail if the type of a grade cell has changed with --invert and ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-type-changed.ipynb")
        validator.stream = stream
        validator.invert = True
        validator.ignore_checksums = True
        validator.validate_and_print(filename)
        assert stream.getvalue().split("\n")[0] == "THE TYPES OF 1 CELL(S) HAVE CHANGED! This might mean that even though the tests are"

    def test_grade_cell_type_changed_json(self, validator):
        """Does the validate fail if the type of a grade cell has changed?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-type-changed.ipynb")
        output = validator.validate(filename)
        assert list(output.keys()) == ["type_changed"]
        assert len(output["type_changed"]) == 1
        assert output["type_changed"][0]["source"] == "assert a == 1"

    def test_grade_cell_type_changed_ignore_checksums_json(self, validator):
        """Does the validate pass if the type of a grade cell has changed but we're ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-type-changed.ipynb")
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["type_changed"]
        assert len(output["type_changed"]) == 1
        assert output["type_changed"][0]["source"] == "assert a == 1"

    def test_invert_grade_cell_type_changed_json(self, validator):
        """Does the validate fail if the type of a grade cell has changed, even with --invert?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-type-changed.ipynb")
        validator.invert = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["type_changed"]
        assert len(output["type_changed"]) == 1
        assert output["type_changed"][0]["source"] == "assert a == 1"

    def test_invert_grade_cell_type_changed_ignore_checksums_json(self, validator):
        """Does the validate fail if the type of a grade cell has changed with --invert and ignoring checksums?"""
        filename = os.path.join(os.path.dirname(__file__), "preprocessors", "files", "submitted-grade-cell-type-changed.ipynb")
        validator.invert = True
        validator.ignore_checksums = True
        output = validator.validate(filename)
        assert list(output.keys()) == ["type_changed"]
        assert len(output["type_changed"]) == 1
        assert output["type_changed"][0]["source"] == "assert a == 1"

    def _timeout_output(self, ename="CellTimeoutError"):
        return new_output(
            "error",
            ename=ename,
            evalue="",
            traceback=["{}: No reply from kernel before timeout".format(ename)]
        )

    def test_timed_out_solution_cell_fails(self, validator):
        """A timeout in a solution cell fails even if the tests pass."""
        solution = create_solution_cell("while True:\n    pass", "code", "sol")
        solution.outputs.append(self._timeout_output())
        grade = create_grade_cell("assert True", "code", "test", 1)
        nb = new_notebook(cells=[solution, grade])
        failed = validator._get_failed_cells(nb)
        assert failed == [solution]

    def test_timed_out_solution_cell_custom_ename(self, validator):
        """The configured Execute.error_on_timeout name is honoured."""
        validator._timeout_ename = "CustomError"
        solution = create_solution_cell("while True:\n    pass", "code", "sol")
        solution.outputs.append(self._timeout_output("CustomError"))
        nb = new_notebook(cells=[solution])
        assert validator._get_failed_cells(nb) == [solution]

    def test_other_error_in_solution_cell_not_failed(self, validator):
        """Only timeouts get this treatment, not every solution error."""
        solution = create_solution_cell("raise ValueError", "code", "sol")
        solution.outputs.append(self._timeout_output("ValueError"))
        grade = create_grade_cell("assert True", "code", "test", 1)
        nb = new_notebook(cells=[solution, grade])
        assert validator._get_failed_cells(nb) == []

    def test_validate_infinite_loop_solution(self, tmp_path):
        """End to end: an infinite loop must not validate as a success."""
        solution = create_solution_cell("while True:\n    pass", "code", "sol")
        grade = create_grade_cell("assert True", "code", "test", 1)
        nb = new_notebook(
            cells=[solution, grade],
            metadata={
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3",
                },
                "language_info": {"name": "python"},
            },
        )
        filename = str(tmp_path / "timeout.ipynb")
        with open(filename, "w") as fh:
            nbformat.write(nb, fh)
        config = Config()
        config.Execute.timeout = 3
        output = Validator(config=config).validate(filename)
        assert list(output.keys()) == ["failed"]
        assert len(output["failed"]) == 1
        assert "while True" in output["failed"][0]["source"]
        assert "CellTimeoutError" in output["failed"][0]["raw_error"]
