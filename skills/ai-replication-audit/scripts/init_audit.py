"""Set up a separate My Audit folder offline. Existing files stay untouched."""
import argparse
from pathlib import Path
import stat

from check_package import checked_root, local


START = """# Does It Hold Up? · My Audit

Start with P001. Check what the agreement permits before any AI assistant
reads or indexes files, even locally. If AI access is restricted or unclear,
have an authorized researcher run the code outside the assistant's reach and
screen the results before sharing any permitted summaries.

Tell the assistant which files it may use, where they are and whether it
may run code.

Leave originals in place or put authorized copies of the paper, appendix and
analysis files in Internal/P001/. Keep the originals intact. Save plans,
review decisions and tests in Internal/ and the evidence report in Audit/P001/.

After review, the assistant puts Errata.md and Errata.pdf in Papers/P001/
alongside one replication folder. The errata open with the audit date and
what the evidence supports. Major, minor and labeling issues follow.

- Replication/ is the first package prepared for this audit from your files.
- Updated replication/ revises a package you previously made public.

Both include a short README and any permitted scripts in the study's language.
If rights are unclear, link to the source where possible and share only
permitted changes. Identify any historical files readers may need.
Keep scores and review history separate. You have the final say on what to
include and whether to share it. Keep the working folder private.
"""


def directory(path):
    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        if not stat.S_ISDIR(local(path).st_mode):
            raise ValueError(f"Expected a directory at {path.name}")
    return path


def template(path, contents):
    try:
        with path.open("x", encoding="utf-8") as stream:
            stream.write(contents)
    except FileExistsError:
        if not stat.S_ISREG(local(path).st_mode):
            raise ValueError(f"Expected a regular file at {path.name}")


def initialize(parent, papers=1):
    if papers < 1:
        raise ValueError("Choose at least one paper")
    if not stat.S_ISDIR(checked_root(parent).st_mode):
        raise ValueError("Choose an existing local folder")
    skill = Path(__file__).resolve().parents[1]
    checkout = skill.parents[1]
    toolkit = checkout if (checkout / "INSTALL_FOR_AI.md").is_file() else skill
    if parent.resolve().is_relative_to(toolkit):
        raise ValueError("Choose a parent folder outside the toolkit")

    root = directory(parent / "My Audit")
    template(root / "Start here.md", START)
    internal = directory(root / "Internal")
    directory(internal / "ledger")
    audit = directory(root / "Audit")
    directory(root / "Papers")  # The exporter creates each finished paper in a new folder.
    for number in range(1, papers + 1):
        key = f"P{number:03d}"
        directory(audit / key)
        directory(directory(internal / key) / "Original replication")
    return root


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--parent", type=Path, default=Path.cwd(),
                     help="Existing local folder outside the toolkit (default is the current folder)")
    cli.add_argument("--papers", type=int, default=1, help="Total paper folders to prepare")
    args = cli.parse_args()
    try:
        initialize(args.parent, args.papers)
    except (OSError, ValueError) as error:
        cli.error(str(error))
    print("Open My Audit/Start here.md. Existing files are unchanged.")
