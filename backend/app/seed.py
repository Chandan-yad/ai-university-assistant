"""Seed the catalog and manage teachers.

    python -m app.seed                          # load the AKTU CSE semester 3 catalog (idempotent)
    python -m app.seed sample                   # load the invented sample outline (tests, throwaway demos)
    python -m app.seed notes EMAIL              # upload the sample notes as official material, owned by a teacher
    python -m app.seed teacher EMAIL CODE...    # make a registered user a teacher of subjects

AKTU_CATALOG follows the official "Evaluation Scheme & Syllabus for B.Tech. 2nd Year (CS/CSE/CSIT), AICTE model
curriculum, effective 2019-20" (aktu.ac.in): unit headings and topic names, shortened. Check that your batch is on
this scheme (subject codes KCS301-303) before relying on it; newer batches may use other codes.
The sample notes in app/sample_notes are written for testing and are not official material.
"""

import sys
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models import Program, Resource, Subject, TeacherSubject, Topic, Unit, User
from app.services import storage

UNIVERSITY, PROGRAM, SEMESTER = "AKTU", "B.Tech CSE", 3

# code -> (name, [(unit title, [topics])])
# Invented outline, used by the tests. The real syllabus is AKTU_CATALOG below.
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


AKTU_CATALOG = {
    "KCS301": ("Data Structure", [
        ("Introduction", [
            "Basic terminology and data organization", "Built-in data types in C", "Algorithm and its efficiency",
            "Time and space complexity", "Asymptotic notations", "Time-space trade-off", "Abstract data types"]),
        ("Arrays and Linked Lists", [
            "Arrays and their representation", "Row major and column major order",
            "Index formulae for 1-D, 2-D, 3-D and n-D arrays", "Sparse matrices", "Singly linked list",
            "Doubly linked list", "Circular linked list", "Polynomial representation and arithmetic"]),
        ("Searching and Sorting", [
            "Sequential and index sequential search", "Binary search", "Hashing and collision resolution",
            "Insertion, selection and bubble sort", "Quick sort", "Merge sort", "Heap sort", "Radix sort"]),
        ("Graphs", [
            "Graph terminology and representations", "Adjacency matrix and adjacency list", "BFS and DFS",
            "Connected components", "Spanning trees: Prim and Kruskal", "Warshall's algorithm",
            "Dijkstra's algorithm"]),
        ("Stacks and Queues", [
            "Stack operations and implementation", "Prefix and postfix expressions",
            "Recursion and its removal", "Binary search, Fibonacci and Tower of Hanoi",
            "Queue operations and implementation", "Circular queue", "Deque and priority queue"]),
    ]),
    "KCS302": ("Computer Organization and Architecture", [
        ("Introduction", [
            "Functional units and interconnections", "Buses and bus arbitration", "Register, bus and memory transfer",
            "Processor and general register organization", "Stack organization", "Addressing modes"]),
        ("Arithmetic and Logic Unit", [
            "Look ahead carry adders", "Signed multiplication and Booth's algorithm", "Array multiplier",
            "Division and logic operations", "Floating point arithmetic", "IEEE floating point standard"]),
        ("Control Unit", [
            "Instruction types and formats", "Instruction cycle and micro-operations", "RISC", "Pipelining",
            "Hardwired control", "Microprogrammed control"]),
        ("Memory", [
            "Memory hierarchy", "Semiconductor RAM and ROM", "2D and 2 1/2D memory organization",
            "Cache memory and address mapping", "Cache replacement and performance", "Auxiliary memories",
            "Virtual memory"]),
        ("Input and Output", [
            "Peripheral devices and I/O interface", "Interrupts and exceptions",
            "Programmed and interrupt initiated I/O", "Direct memory access", "I/O channels and processors",
            "Serial communication and standard interfaces"]),
    ]),
    "KCS303": ("Discrete Structures and Theory of Logic", [
        ("Set Theory, Relations and Functions", [
            "Sets and set identities", "Relations and their properties", "Functions and their classification",
            "Growth of functions", "Mathematical induction", "Proof methods"]),
        ("Algebraic Structures", [
            "Groups and subgroups", "Cyclic groups and cosets", "Lagrange's theorem", "Normal subgroups",
            "Permutation groups", "Group homomorphisms", "Rings and fields"]),
        ("Lattices and Boolean Algebra", [
            "Lattices and their properties", "Boolean algebra axioms and theorems",
            "Simplification and Karnaugh maps", "Logic gates and digital circuits"]),
        ("Propositional and Predicate Logic", [
            "Propositions and truth tables", "Tautology and satisfiability", "Theory of inference",
            "Predicate logic and quantifiers", "Inference in predicate logic"]),
        ("Trees, Graphs and Combinatorics", [
            "Binary trees and traversal", "Binary search tree", "Graph terminology and representation",
            "Planar graphs and isomorphism", "Euler and Hamiltonian paths", "Graph coloring",
            "Recurrence relations", "Counting and pigeonhole principle"]),
    ]),
}

SAMPLE_NOTES = Path(__file__).parent / "sample_notes"


def seed_catalog(db: Session, catalog: dict = CATALOG) -> None:
    program = db.scalar(
        select(Program).where(Program.university == UNIVERSITY, Program.name == PROGRAM)
    ) or Program(university=UNIVERSITY, name=PROGRAM)
    db.add(program)
    db.flush()
    for code, (name, units) in catalog.items():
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


def load_sample_notes(db: Session, email: str) -> int:
    """Upload each app/sample_notes/<code>.txt as official notes of that subject; the worker then indexes them."""
    owner = db.scalar(select(User).where(User.email == email.lower()))
    if owner is None or owner.role not in {"teacher", "admin"}:
        sys.exit(f"{email} must be a registered teacher (see: python -m app.seed teacher EMAIL CODE...)")
    added = 0
    for path in sorted(SAMPLE_NOTES.glob("*.txt")):
        subject = db.scalar(select(Subject).where(Subject.code == path.stem))
        if subject is None:
            continue  # catalog not seeded for this subject
        filename = f"{path.stem}-sample-notes.txt"
        if db.scalar(select(Resource.id).where(Resource.subject_id == subject.id, Resource.filename == filename)):
            continue  # already loaded
        key = f"{uuid.uuid4().hex}.txt"
        storage.save(key, path.read_bytes())
        db.add(Resource(owner_id=owner.id, visibility="official", subject_id=subject.id, kind="notes",
                        title=f"{path.stem} sample notes", filename=filename, object_key=key))
        added += 1
    db.commit()
    return added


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
            seed_catalog(session, AKTU_CATALOG)
            print("AKTU catalog seeded")
        elif args == ["sample"]:
            seed_catalog(session)
            print("Sample catalog seeded")
        elif args[0] == "notes" and len(args) == 2:
            print(f"{load_sample_notes(session, args[1])} sample notes uploaded; the worker will index them")
        elif args[0] == "teacher" and len(args) >= 3:
            make_teacher(session, args[1], args[2:])
            print(f"{args[1]} is now a teacher of {', '.join(args[2:])}")
        else:
            sys.exit(__doc__)
