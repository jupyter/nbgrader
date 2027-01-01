import os
import shutil
import glob
import re
from stat import S_IRUSR, S_IWUSR, S_IXUSR, S_IRGRP, S_IWGRP, S_IXGRP, S_IXOTH, S_ISGID

from nbgrader.exchange.abc import ExchangeReleaseFeedback as ABCExchangeReleaseFeedback
from .exchange import Exchange
from nbgrader.utils import notebook_hash, make_unique_key


class ExchangeReleaseFeedback(Exchange, ABCExchangeReleaseFeedback):

    def init_src(self):
        student_id = self.coursedir.student_id if self.coursedir.student_id else '*'
        self.src_path = self.coursedir.format_path(
            self.coursedir.feedback_directory, student_id,
            self.coursedir.assignment_id)

    def init_dest(self):
        if self.coursedir.course_id == '':
            self.fail("No course id specified. Re-run with --course flag.")

        self.course_path = os.path.join(self.root, self.coursedir.course_id)
        self.outbound_feedback_path = os.path.join(self.course_path, 'feedback')
        self.dest_path = os.path.join(self.outbound_feedback_path)
        # 0755
        self.ensure_directory(
            self.outbound_feedback_path,
            (S_IRUSR | S_IWUSR | S_IXUSR | S_IXGRP | S_IXOTH |
             ((S_IRGRP|S_IWGRP|S_ISGID) if self.coursedir.groupshared else 0))
        )

    def copy_files(self):
        if self.coursedir.student_id_exclude:
            exclude_students = set(self.coursedir.student_id_exclude.split(','))
        else:
            exclude_students = set()

        html_files = glob.glob(os.path.join(self.src_path, "*.html"))
        for html_file in html_files:
            regexp = re.escape(os.path.sep).join([
                self.coursedir.format_path(
                    self.coursedir.feedback_directory,
                    "(?P<student_id>.*)",
                    self.coursedir.assignment_id, escape=True),
                "(?P<notebook_id>.*).html"
            ])

            m = re.match(regexp, html_file)
            if m is None:
                msg = "Could not match '%s' with regexp '%s'" % (html_file, regexp)
                self.log.error(msg)
                continue

            gd = m.groupdict()
            student_id = gd['student_id']
            notebook_id = gd['notebook_id']
            if student_id in exclude_students:
                self.log.debug("Skipping student '{}'".format(student_id))
                continue

            feedback_dir = os.path.split(html_file)[0]

            timestamp = open(os.path.join(feedback_dir, 'timestamp.txt')).read()
            secret_path = os.path.join(feedback_dir, "submission_secret.txt")
            if os.path.isfile(secret_path):
                with open(secret_path) as fh:
                    submission_secret = fh.read()
                checksum = notebook_hash(
                    secret=submission_secret, notebook_id=notebook_id)
            else:
                # Submissions made before submission_secret.txt existed
                # have no secret file. Fall back to the legacy hash that
                # fetch_feedback already looks for (submitted notebook
                # content + unique key) instead of failing the whole
                # release for every student.
                submitted_nb = os.path.join(
                    self.coursedir.format_path(
                        self.coursedir.submitted_directory, student_id,
                        self.coursedir.assignment_id),
                    notebook_id + ".ipynb")
                if not os.path.isfile(submitted_nb):
                    self.log.error(
                        "No submission_secret.txt and no submitted "
                        "notebook at '{}'; skipping feedback for student "
                        "'{}' on assignment '{}/{}'".format(
                            submitted_nb, student_id,
                            self.coursedir.assignment_id, notebook_id))
                    continue
                self.log.warning(
                    "No submission_secret.txt for student '{}' on "
                    "assignment '{}/{}'; releasing feedback with the "
                    "legacy notebook hash".format(
                        student_id, self.coursedir.assignment_id,
                        notebook_id))
                unique_key = make_unique_key(
                    self.coursedir.course_id,
                    self.coursedir.assignment_id,
                    notebook_id,
                    student_id,
                    timestamp.strip())
                checksum = notebook_hash(submitted_nb, unique_key)
            dest = os.path.join(self.dest_path, "{}-tmp.html".format(checksum))

            self.log.info("Releasing feedback for student '{}' on assignment '{}/{}/{}' ({})".format(
                student_id, self.coursedir.course_id, self.coursedir.assignment_id, notebook_id, timestamp))
            shutil.copy(html_file, dest)
            # Copy to temporary location and mv to update atomically.
            updated_feedback = os.path.join(self.dest_path, "{}.html". format(checksum))
            shutil.move(dest, updated_feedback)
            self.log.info("Feedback released to: {}".format(dest))
