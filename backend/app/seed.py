"""Seed the catalog and manage teachers.

    python -m app.seed                          # load/refresh the catalog (idempotent)
    python -m app.seed teacher EMAIL CODE...    # make a registered user a teacher of subjects

SAMPLE DATA: unit and topic titles are a working outline, not the official AKTU syllabus.
Replace them with the real syllabus before showing this to students.
"""

import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import Program, Subject, TeacherSubject, Topic, Unit, User

UNIVERSITY, PROGRAM, SEMESTER = "AKTU", "B.Tech CSE", 3

# code -> (name, [(unit title, [topics])])
CATALOG = {
    "KCS-301": ("Data Structures", [
        ("Introduction and Arrays", ["Complexity analysis", "Arrays and sparse matrices", "Searching"]),
        ("Stacks and Queues", ["Stack operations", "Expression conversion", "Queues and deques"]),
        ("Linked Lists", ["Singly and doubly linked lists", "Circular lists", "Applications"]),
        ("Trees", ["Binary trees and traversals", "BST", "AVL and B-trees"]),
        ("Graphs and Sorting", ["BFS and DFS", "Shortest paths", "Sorting and hashing"]),
    ]),
    "KCS-302": ("Computer Organization and Architecture", [
        ("Basic Structure", ["Number systems", "Instruction formats", "Addressing modes"]),
        ("Control Unit", ["Hardwired control", "Microprogrammed control"]),
        ("Arithmetic", ["Adders and multipliers", "Floating point"]),
        ("Memory", ["Cache memory", "Virtual memory"]),
        ("Input/Output", ["Interrupts", "DMA"]),
    ]),
    "KCS-303": ("Discrete Structures and Theory of Logic", [
        ("Sets and Relations", ["Set operations", "Relations", "Functions"]),
        ("Logic", ["Propositional logic", "Predicate logic"]),
        ("Algebraic Structures", ["Groups", "Rings and fields"]),
        ("Combinatorics", ["Counting", "Recurrence relations"]),
        ("Graph Theory", ["Graph basics", "Trees and planar graphs"]),
    ]),
}


def seed_catalog(db: Session) -> None:
    program = db.scalar(
        select(Program).where(Program.university == UNIVERSITY, Program.name == PROGRAM)
    ) or Program(university=UNIVERSITY, name=PROGRAM)
    db.add(program)
    db.flush()
    for code, (name, units) in CATALOG.items():
        subject = db.scalar(
            select(Subject).where(Subject.program_id == program.id, Subject.code == code)
        )
        if subject:  # already seeded: leave it alone so manual edits survive
            continue
        subject = Subject(program_id=program.id, semester=SEMESTER, code=code, name=name)
        subject.units = [
            Unit(number=i, title=title, topics=[Topic(position=j, title=t) for j, t in enumerate(topics, 1)])
            for i, (title, topics) in enumerate(units, 1)
        ]
        db.add(subject)
    db.commit()


def make_teacher(db: Session, email: str, codes: list[str]) -> None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None:
        sys.exit(f"No user {email}: they must register first")
    subjects = db.scalars(select(Subject).where(Subject.code.in_(codes))).all()
    missing = set(codes) - {s.code for s in subjects}
    if missing:
        sys.exit(f"Unknown subject code(s): {', '.join(sorted(missing))}")
    user.role = "teacher"
    for s in subjects:
        if db.get(TeacherSubject, (user.id, s.id)) is None:
            db.add(TeacherSubject(teacher_id=user.id, subject_id=s.id))
    db.commit()


if __name__ == "__main__":
    args = sys.argv[1:]
    with SessionLocal() as session:
        if not args:
            seed_catalog(session)
            print("Catalog seeded")
        elif args[0] == "teacher" and len(args) >= 3:
            make_teacher(session, args[1], args[2:])
            print(f"{args[1]} is now a teacher of {', '.join(args[2:])}")
        else:
            sys.exit(__doc__)
