import os
import sys
from os.path import join, exists, isfile

from ...utils import remove, notebook_hash, feedback_dirname
from .. import run_nbgrader
from .base import BaseTestApp
from .conftest import notwindows


class TestNbGraderFetchFeedback(BaseTestApp):

    def _generate_assignment(self, assignment, course_dir, db, course="abc101"):
        run_nbgrader([
            "generate_assignment", assignment,
            "--db", db
        ])

    def _release(self, assignment, exchange, cache, course_dir, course="abc101"):
        run_nbgrader([
            "release_assignment", assignment,
            "--course", course,
            "--Exchange.cache={}".format(cache),
            "--Exchange.root={}".format(exchange)
        ])

    def _fetch(self, assignment, exchange, cache, course="abc101", flags=None):
        cmd = [
            "fetch_assignment", assignment,
            "--course", course,
            "--Exchange.cache={}".format(cache),
            "--Exchange.root={}".format(exchange)
        ]

        if flags is not None:
            cmd.extend(flags)

        run_nbgrader(cmd)

    def _release_and_fetch(self, assignment, exchange, cache, course_dir, course="abc101"):
        self._release(assignment, exchange, cache, course_dir, course=course)
        self._fetch(assignment, exchange, cache, course=course)

    def _submit(self, assignment, exchange, cache, flags=None, retcode=0, course="abc101"):
        cmd = [
            "submit", assignment,
            "--course", course,
            "--Exchange.cache={}".format(cache),
            "--Exchange.root={}".format(exchange),
        ]

        if flags is not None:
            cmd.extend(flags)

        run_nbgrader(cmd, retcode=retcode)

    def _collect(self, assignment, exchange, flags=None, retcode=0):
        cmd = [
            "collect", assignment,
            "--course", "abc101",
            "--Exchange.root={}".format(exchange)
        ]

        if flags is not None:
            cmd.extend(flags)

        run_nbgrader(cmd, retcode=retcode)
    
    @notwindows
    def test_help(self):
        """Does the help display without error?"""
        run_nbgrader(["fetch_feedback", "--help-all"])

    @notwindows
    def test_single_file(self, db, course_dir, exchange, cache):
        self._copy_file(join("files", "test.ipynb"), join(course_dir, "source", "ps1", "p1.ipynb"))
        self._copy_file(join("files", "test.ipynb"), join(course_dir, "source", "ps1", "p2.ipynb"))
        run_nbgrader(["db", "assignment", "add", "ps1", "--db", db, "--duedate",
                      "2015-02-02 14:58:23.948203 America/Los_Angeles"])
        self._generate_assignment("ps1", course_dir, db)
        self._release_and_fetch("ps1", exchange, cache, course_dir)
        self._submit("ps1", exchange, cache)
        self._collect("ps1", exchange)
        run_nbgrader(["autograde", "ps1", "--create", "--db", db])
        run_nbgrader(["generate_feedback", "ps1", "--db", db])
        run_nbgrader(["release_feedback", "ps1", "--Exchange.root={}".format(exchange), '--course', 'abc101'])
        run_nbgrader(["fetch_feedback", "ps1", "--Exchange.root={}".format(exchange), "--Exchange.cache={}".format(cache), '--course', 'abc101'])
        assert os.path.isdir(join("ps1", "feedback"))
        username = os.environ["USER"]
        timestamp = open(join(course_dir, "submitted", username, "ps1", "timestamp.txt")).read()
        # The fetched feedback directory must not contain the colons from
        # the timestamp, which break tools such as jupyter-fs.
        assert ":" in timestamp
        assert ":" not in feedback_dirname(timestamp)
        assert os.path.isdir(join("ps1", "feedback", feedback_dirname(timestamp)))
        assert os.path.isfile(join("ps1", "feedback", feedback_dirname(timestamp), 'p1.html'))
        assert not os.path.exists(join("ps1", "feedback", timestamp))
