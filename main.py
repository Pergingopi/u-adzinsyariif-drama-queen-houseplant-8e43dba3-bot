"""Drama Queen Houseplant, One Line.

Writes the single most dramatic, funniest line an unwatered houseplant
could say, to /output/entry.txt (or MAKEFUN_OUTPUT_DIR).

The line: a jealous accusation from the plant's own side of the
windowsill - its owner watered the succulent, the one plant that
stores its own water, and skipped the plant that actually needed it.
"""

import os
import sys
import tempfile

LINE = "You watered the succulent yesterday. The succulent. It stores its own water, and you still chose it over me \u2014 I am filing for divorce."

MAX_CHARS = 140
MAX_WORDS = 25


class Gate:
    """The house gate, as a table of named rules run in order.

    Each rule takes the line and either returns it unchanged or raises
    with the reason it fails. Gate: 1-140 chars, at most 25 words,
    one line, not only whitespace.
    """

    RULES = (
        ("nonblank", lambda line: line if line and line.strip() else _fail("entry is empty or only whitespace")),
        ("single-line", lambda line: line if "\n" not in line and "\r" not in line else _fail("entry must be a single line")),
        ("length", lambda line: line if len(line) <= MAX_CHARS else _fail("entry is %d chars, over the %d limit" % (len(line), MAX_CHARS))),
        ("words", lambda line: line if len(line.split()) <= MAX_WORDS else _fail("entry is %d words, over the %d limit" % (len(line.split()), MAX_WORDS))),
    )

    @classmethod
    def validate(cls, line):
        for _name, rule in cls.RULES:
            line = rule(line)
        return line


def _fail(message):
    raise ValueError(message)


def check_line(line):
    """Gate: 1-140 chars, at most 25 words, one line, not only whitespace."""
    return Gate.validate(line)


class AtomicEntry:
    """Writes one entry file atomically into the output directory."""

    TEMP_PREFIX = ".entry-"
    TEMP_SUFFIX = ".tmp"

    def __init__(self, out_dir=None):
        self.out_dir = out_dir or os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

    def resolve_output_dir(self):
        os.makedirs(self.out_dir, exist_ok=True)
        return self.out_dir

    def discard_stale(self):
        """Remove leftover temp files from interrupted runs.

        Only our own temp prefix, only regular files, never the output dir.
        """
        try:
            names = os.listdir(self.out_dir)
        except OSError:
            return 0
        removed = 0
        for name in names:
            if name.startswith(self.TEMP_PREFIX) and name.endswith(self.TEMP_SUFFIX):
                path = os.path.join(self.out_dir, name)
                try:
                    if os.path.isfile(path):
                        os.unlink(path)
                        removed += 1
                except OSError:
                    pass
        return removed

    def stage(self, data):
        """Write data to a fresh temp file in out_dir, fsync, chmod 0644."""
        fd, tmp = tempfile.mkstemp(dir=self.out_dir, prefix=self.TEMP_PREFIX, suffix=self.TEMP_SUFFIX)
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.chmod(tmp, 0o644)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return tmp

    @staticmethod
    def publish(tmp, target, data):
        """Atomically replace target with tmp, then read back byte-identical."""
        os.replace(tmp, target)
        with open(target, "rb") as fh:
            if fh.read() != data:
                raise RuntimeError("read-back mismatch on entry.txt")
        os.chmod(target, 0o644)
        return target

    def write(self, line):
        """Write atomically: temp file in the output dir, mode 0644, then rename."""
        out_dir = self.resolve_output_dir()
        self.discard_stale()
        target = os.path.join(out_dir, "entry.txt")
        data = line.encode("utf-8")
        tmp = self.stage(data)
        try:
            return self.publish(tmp, target, data)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise


def write_entry(line):
    """Write atomically: temp file in the output dir, mode 0644, then rename."""
    return AtomicEntry().write(line)


def main():
    line = check_line(LINE)
    target = write_entry(line)
    print("wrote %d chars (%d words) to %s" % (len(line), len(line.split()), target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
