import traceback

from ..nbgraderformat import MetadataValidator, ValidationError
from . import NbGraderPreprocessor
from nbformat.notebooknode import NotebookNode
from typing import Dict, Tuple

class CheckCellMetadata(NbGraderPreprocessor):
    """A preprocessor for checking that grade ids are unique."""

    def preprocess(self, nb: NotebookNode, resources: Dict) -> Tuple[NotebookNode, Dict]:
        try:
            MetadataValidator().validate_nb(nb)
        except ValidationError as e:
            self.log.error(traceback.format_exc())
            # Keep the validator's specific reason (e.g. which grade_id is
            # duplicated) in the raised error: callers and users otherwise
            # only see a generic "metadata may be corrupted" message and
            # cannot tell what to fix. See #1933.
            detail = getattr(e, "message", None) or str(e)
            msg = (
                "Notebook failed to validate; the nbgrader metadata may be "
                "corrupted: {}".format(detail)
            )
            self.log.error(msg)
            raise ValidationError(msg) from e

        return nb, resources
