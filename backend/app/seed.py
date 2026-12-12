"""Seed the catalog and manage teachers and admins.

    python -m app.seed                          # AKTU CSE semester 3 catalog, the first admin (ADMIN_EMAIL and
                                                # ADMIN_PASSWORD) and sample notes and papers; all idempotent
    python -m app.seed sample                   # load the invented sample outline (tests, throwaway demos)
    python -m app.seed notes EMAIL              # upload the sample notes as official material, owned by a teacher
    python -m app.seed papers EMAIL             # same for the sample past papers (they become practice questions)
    python -m app.seed admin EMAIL              # make a registered user an admin (all subjects, no per-subject list)
    python -m app.seed teacher EMAIL CODE...    # make a registered user a teacher of subjects

AKTU_CATALOG follows the official "Evaluation Scheme & Syllabus for B.Tech. 2nd Year (CS/CSE/CSIT), AICTE model
curriculum, effective 2019-20" (aktu.ac.in): unit headings and topic names, shortened. Check that your batch is on
this scheme (subject codes KCS301-303) before relying on it; newer batches may use other codes.
The sample notes in app/sample_notes are written for testing and are not official material.
"""

import secrets
import sys
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes.admin import SYSTEM_EMAIL
from app.core import config
from app.core.security import hash_password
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
    # Labs: the experiment lists of the same AKTU PDF (page 8), one unit each.
    "KCS351": ("Data Structures Using C Lab", [
        ("Experiments", [
            "Sorting algorithms, non-recursive", "Sorting algorithms, recursive", "Searching algorithm",
            "Stack using array", "Queue using array", "Circular queue using array", "Stack using linked list",
            "Queue using linked list", "Circular queue using linked list",
            "Binary tree, traversal and binary search tree insertion and deletion",
            "Graph implementation, BFS, DFS, spanning tree and shortest path"]),
    ]),
    "KCS352": ("Computer Organization Lab", [
        ("Experiments", [
            "Half adder and full adder using logic gates", "Binary to Gray and Gray to binary conversion",
            "3-8 line decoder", "4x1 and 8x1 multiplexers", "Excitation tables of flip-flops",
            "8-bit input/output system with four 8-bit registers", "8-bit arithmetic logic unit",
            "Data path from a register transfer description", "Control unit: hardwired or microprogrammed",
            "Simple instruction set computer with control unit and data path"]),
    ]),
    "KCS353": ("Discrete Structure and Logic Lab", [
        ("Experiments", [
            "Digital ICs, data sheets and truth tables of logic gates", "Boolean function in SOP and POS form",
            "State tables of RS, JK, T and D flip-flops", "Decoder using logic gates", "Encoder using logic gates",
            "4:1 multiplexer", "1:4 demultiplexer", "4-bit parallel adder using the 7483 IC",
            "4-bit synchronous counter", "4-bit asynchronous counter"]),
    ]),
    # Python: unit topics from the AKTU common 2nd-year courses document (listed there as BCC302; the 2019-20
    # scheme calls the same course KNC302). Not in the PDF above: check it against your own scheme.
    "KNC302": ("Python Programming", [
        ("Introduction to Python", [
            "Python variables and basic operators", "Understanding Python blocks", "Numeric data types"]),
        ("Program Flow Control", [
            "Conditional blocks: if, else, elif", "For loops with ranges, strings, lists and dictionaries",
            "While loops", "Loop control: pass, continue, break, else"]),
        ("Complex Data Types and Functions", [
            "Strings and string operations", "Lists and list slicing", "Tuples", "Dictionaries",
            "Functions and organizing code"]),
        ("File Operations", [
            "Reading files: read, readline, readlines", "Writing files: write, writelines", "File pointer and seek"]),
        ("Packages and GUI", [
            "Built-in packages: matplotlib, numpy, pandas", "Tkinter and widgets"]),
    ]),
    # OUTLINES: the official unit lists of these two were not found, so these are headings from public
    # summaries of the AKTU course. Replace them with the official text before relying on them.
    "KAS302": ("Mathematics IV (outline, verify)", [
        ("Partial Differential Equations", ["Formation of PDEs", "Lagrange's linear equation", "Charpit's method"]),
        ("Applications of PDE", ["Wave equation", "Heat equation", "Laplace equation and separation of variables"]),
        ("Statistical Techniques I", [
            "Moments, skewness and kurtosis", "Curve fitting and least squares", "Correlation and regression"]),
        ("Probability and Distributions", [
            "Probability and random variables", "Binomial distribution", "Poisson distribution",
            "Normal distribution"]),
        ("Hypothesis Testing", ["Tests of significance", "t-test and chi-square test"]),
    ]),
    "KAS301": ("Technical Communication (outline, verify)", [
        ("Fundamentals of Technical Communication", [
            "Types of communication", "Barriers to communication", "Voice dynamics"]),
        ("Career Building", ["Resume writing", "Interviews", "Networking"]),
        ("Technical Writing", ["Reports", "Proposals", "Manuals and research papers"]),
        ("Business Correspondence and Presentations", [
            "Business letters", "Oral presentations", "Presentation strategies"]),
        ("Language and Style", ["Style of technical documents", "Editing and proofreading"]),
    ]),
}

SAMPLE_NOTES = Path(__file__).parent / "sample_notes"
SAMPLE_PAPERS = Path(__file__).parent / "sample_papers"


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


def _upload_samples(db: Session, email: str, folder: Path, kind: str, label: str) -> int:
    """Upload each <CODE>[-<year>].txt in folder as official material of that subject; the worker indexes it."""
    owner = db.scalar(select(User).where(User.email == email.lower()))
    if owner is None or owner.role not in {"teacher", "admin"}:
        sys.exit(f"{email} must be a registered teacher (see: python -m app.seed teacher EMAIL CODE...)")
    added = 0
    for path in sorted(folder.glob("*.txt")):
        code, _, year = path.stem.partition("-")
        subject = db.scalar(select(Subject).where(Subject.code == code))
        if subject is None:
            continue  # catalog not seeded for this subject
        filename = f"{path.stem}-sample-{label}.txt"
        if db.scalar(select(Resource.id).where(Resource.subject_id == subject.id, Resource.filename == filename)):
            continue  # already loaded
        key = f"{uuid.uuid4().hex}.txt"
        storage.save(key, path.read_bytes())
        title = f"{code} sample {label}" + (f" {year}" if year else "")
        db.add(Resource(owner_id=owner.id, visibility="official", subject_id=subject.id, kind=kind,
                        title=title, filename=filename, object_key=key))
        added += 1
    db.commit()
    return added


def load_sample_notes(db: Session, email: str) -> int:
    return _upload_samples(db, email, SAMPLE_NOTES, "notes", "notes")


def load_sample_papers(db: Session, email: str) -> int:
    """Two invented past papers per subject: the worker turns them into questions and "asked before" badges."""
    return _upload_samples(db, email, SAMPLE_PAPERS, "pyq", "paper")


def ensure_admin(db: Session, email: str, password: str) -> None:
    """The first admin, from ADMIN_EMAIL / ADMIN_PASSWORD. An existing account keeps its password."""
    if len(password) < 8:
        sys.exit("ADMIN_PASSWORD must be at least 8 characters")
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        db.add(User(email=email, password_hash=hash_password(password), role="admin"))
    else:
        user.role = "admin"
    db.commit()


def load_samples_as_system(db: Session) -> int:
    """Sample notes and papers for every subject, owned by an account nobody can log in as (random password)."""
    owner = db.scalar(select(User).where(User.email == SYSTEM_EMAIL))
    if owner is None:
        db.add(User(email=SYSTEM_EMAIL, password_hash=hash_password(secrets.token_urlsafe(32)), role="teacher"))
        db.commit()
    return load_sample_notes(db, SYSTEM_EMAIL) + load_sample_papers(db, SYSTEM_EMAIL)


def make_admin(db: Session, email: str) -> None:
    user = db.scalar(select(User).where(User.email == email.lower()))
    if user is None:
        sys.exit(f"No user {email}: they must register first")
    user.role = "admin"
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
            seed_catalog(session, AKTU_CATALOG)
            print("AKTU catalog seeded")
            if config.ADMIN_EMAIL and config.ADMIN_PASSWORD:
                ensure_admin(session, config.ADMIN_EMAIL, config.ADMIN_PASSWORD)
                print(f"Admin account ready: {config.ADMIN_EMAIL}")
            if config.LOAD_SAMPLE_MATERIAL:
                print(f"{load_samples_as_system(session)} new sample files queued")
        elif args == ["sample"]:
            seed_catalog(session)
            print("Sample catalog seeded")
        elif args[0] == "notes" and len(args) == 2:
            print(f"{load_sample_notes(session, args[1])} sample notes uploaded; the worker will index them")
        elif args[0] == "papers" and len(args) == 2:
            print(f"{load_sample_papers(session, args[1])} sample papers uploaded; the worker will index them")
        elif args[0] == "admin" and len(args) == 2:
            make_admin(session, args[1])
            print(f"{args[1]} is now an admin (sees every subject, can review questions and upload official files)")
        elif args[0] == "teacher" and len(args) >= 3:
            make_teacher(session, args[1], args[2:])
            print(f"{args[1]} is now a teacher of {', '.join(args[2:])}")
        else:
            sys.exit(__doc__)
