import pytest
import os

from ...preprocessors import CheckCellMetadata
from .base import BaseTestPreprocessor
from .. import create_grade_cell, create_solution_cell
from nbformat.v4 import new_markdown_cell, new_notebook
from ...nbgraderformat import ValidationError

@pytest.fixture
def preprocessor():
    return CheckCellMetadata()


class TestCheckCellMetadata(BaseTestPreprocessor):

    def test_duplicate_grade_ids(self, preprocessor):
        """Check that an error is raised when there are duplicate grade ids"""
        nb = self._read_nb(os.path.join("files", "duplicate-grade-ids.ipynb"), validate=False)
        with pytest.raises(ValidationError, match="Duplicate grade id: id1"):
            preprocessor.preprocess(nb, {})

    def test_validation_error_keeps_specific_reason(self, preprocessor):
        """The raised error must say what failed, not only that metadata
        may be corrupted (see #1933)."""
        cell = new_markdown_cell(
            metadata=dict(
                nbgrader=dict(
                    grade_id="my_id",
                    grade=False,
                    solution=False,
                    locked=True,
                    schema_version=3,
                )
            )
        )
        duplicate = new_markdown_cell(metadata=dict(cell.metadata))
        nb = new_notebook(cells=[cell, duplicate])
        with pytest.raises(ValidationError, match="Duplicate grade id: my_id") as excinfo:
            preprocessor.preprocess(nb, {})
        # The original validator error is chained, not discarded.
        assert excinfo.value.__cause__ is not None
        assert "Duplicate grade id: my_id" in str(excinfo.value.__cause__)

    def test_blank_grade_id(self, preprocessor):
        """Check that an error is raised when the grade id is blank"""
        nb = self._read_nb(os.path.join("files", "blank-grade-id.ipynb"), validate=False)
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, {})

    def test_invalid_grade_cell_id(self, preprocessor):
        """Check that an error is raised when the grade cell id is invalid"""
        resources = dict(grade_ids=[])
        nb = new_notebook()

        nb.cells = [create_grade_cell("", "code", "", 1)]
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, resources)

        nb.cells = [create_grade_cell("", "code", "a b", 1)]
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, resources)

        nb.cells = [create_grade_cell("", "code", "a\"b", 1)]
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, resources)

        nb.cells = [create_solution_cell("", "code", "abc-ABC_0")]
        preprocessor.preprocess(nb, resources)

    def test_invalid_solution_cell_id(self, preprocessor):
        """Check that an error is raised when the solution id is invalid"""
        resources = dict(grade_ids=[])
        nb = new_notebook()

        nb.cells = [create_solution_cell("", "code", "")]
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, resources)

        nb.cells = [create_solution_cell("", "code", "a b")]
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, resources)

        nb.cells = [create_solution_cell("", "code", "a\"b")]
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, resources)

        nb.cells = [create_solution_cell("", "code", "abc-ABC_0")]
        preprocessor.preprocess(nb, resources)

    def test_blank_points(self, preprocessor):
        """Check that an error is raised if the points are blank"""
        nb = self._read_nb(os.path.join("files", "blank-points.ipynb"), validate=False)
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, {})

    def test_no_duplicate_grade_ids(self, preprocessor):
        """Check that no errors are raised when grade ids are unique and not blank"""
        nb = self._read_nb(os.path.join("files", "test.ipynb"), validate=False)
        preprocessor.preprocess(nb, {})

    def test_code_cell_solution_grade(self, preprocessor):
        """Check that an error is not raised when a code cell is marked as both solution and grade"""
        nb = self._read_nb(os.path.join("files", "manually-graded-code-cell.ipynb"), validate=False)
        preprocessor.preprocess(nb, {})

    def test_markdown_cell_grade(self, preprocessor):
        """Check that an error is raised when a markdown cell is only marked as grade"""
        nb = self._read_nb(os.path.join("files", "bad-markdown-cell-1.ipynb"), validate=False)
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, {})

    def test_markdown_cell_solution(self, preprocessor):
        """Check that an error is raised when a markdown cell is only marked as solution"""
        nb = self._read_nb(os.path.join("files", "bad-markdown-cell-2.ipynb"), validate=False)
        with pytest.raises(ValidationError):
            preprocessor.preprocess(nb, {})

    def test_cell_type_changed(self, preprocessor):
        nb = self._read_nb(os.path.join("files", "cell-type-changed.ipynb"), validate=False)
        preprocessor.preprocess(nb, {})

    def test_no_cell_type(self, preprocessor):
        nb = self._read_nb(os.path.join("files", "no-cell-type.ipynb"), validate=False)
        preprocessor.preprocess(nb, {})
