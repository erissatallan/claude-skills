"""Print a lesson without its collapsed '??? solution' blocks (they can be thousands of lines), keeping one
marker line per block and the real line numbers, so you can read a lesson and then edit the real file.

usage: python3 without_solutions.py <lesson.md>
       python3 without_solutions.py <course-dir> <lesson id>      (finds part<N>/<id>-*.md)
"""
import sys
from pathlib import Path


def main():
    if len(sys.argv) == 3:
        course, lid = Path(sys.argv[1]), sys.argv[2]
        hits = sorted((course / f"part{lid.split('.')[0]}").glob(f"{lid}-*.md"))
        if not hits:
            raise SystemExit(f"no lesson file for {lid} under {course}")
        path = hits[0]
    elif len(sys.argv) == 2:
        path = Path(sys.argv[1])
    else:
        raise SystemExit(__doc__)
    skip = None
    for n, line in enumerate(path.read_text().split("\n"), 1):
        ind = len(line) - len(line.lstrip())
        if skip is not None and (not line.strip() or ind > skip):
            continue
        skip = None
        if line.lstrip().startswith('??? solution "'):
            skip = ind
            print(f"{n:5d}  {line}   [solution block hidden]")
            continue
        print(f"{n:5d}  {line}")


if __name__ == "__main__":
    main()
