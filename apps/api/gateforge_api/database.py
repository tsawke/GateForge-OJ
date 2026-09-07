from __future__ import annotations

import uuid

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from packages.shared.config import load_board_profile, load_problem_config

from .models import (
    Artifact,
    Base,
    BoardDeviceRecord,
    BoardProfileRecord,
    BuildJob,
    Course,
    HardwareJob,
    Lab,
    Problem,
    Submission,
    Testcase,
    User,
    VerdictRecord,
)
from .settings import settings


engine = create_engine(settings.database_url, future=True, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False, class_=Session)


def init_db() -> None:
    settings.storage_root.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_demo_data(db)


def get_db() -> Session:
    with SessionLocal() as db:
        yield db


def seed_demo_data(db: Session) -> None:
    board = load_board_profile(settings.board_dir)
    problem_dirs = sorted(
        path
        for path in settings.problem_dir.parent.iterdir()
        if path.is_dir() and (path / "problem.yaml").exists()
    )

    if db.scalar(select(User).where(User.id == "demo-student")) is None:
        db.add(User(id="demo-student", email="student@example.edu", display_name="Demo Student"))
    if db.scalar(select(Course).where(Course.id == "computer-organization")) is None:
        db.add(Course(id="computer-organization", title="Computer Organization and Digital Logic"))
    if db.scalar(select(Lab).where(Lab.id == "lab-uart-smoke")) is None:
        db.add(
            Lab(
                id="lab-uart-smoke",
                course_id="computer-organization",
                title="Lab 0: FPGA UART Smoke Test",
            )
        )
    for problem_dir in problem_dirs:
        problem = load_problem_config(problem_dir)
        record = db.scalar(select(Problem).where(Problem.id == problem.id))
        if record is None:
            db.add(
                Problem(
                    id=problem.id,
                    lab_id="lab-uart-smoke",
                    title=problem.name,
                    problem_dir=str(problem_dir),
                    board_profile_id=board.id,
                )
            )
        else:
            record.title = problem.name
            record.problem_dir = str(problem_dir)
            record.board_profile_id = board.id
    if db.scalar(select(BoardProfileRecord).where(BoardProfileRecord.id == board.id)) is None:
        db.add(
            BoardProfileRecord(
                id=board.id,
                name=board.name,
                board_dir=str(settings.board_dir),
                fpga_part=board.fpga_part,
            )
        )
    for device in board.devices:
        if db.scalar(select(BoardDeviceRecord).where(BoardDeviceRecord.id == device.id)) is None:
            db.add(
                BoardDeviceRecord(
                    id=device.id,
                    profile_id=board.id,
                    hw_server_url=device.hw_server_url,
                    jtag_filter=device.jtag_filter,
                    uart_port=device.uart_port,
                    baudrate=device.baudrate,
                    power_relay_id=device.power_relay_id,
                )
            )
    db.commit()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


__all__ = [
    "Artifact",
    "Base",
    "BoardDeviceRecord",
    "BoardProfileRecord",
    "BuildJob",
    "Course",
    "HardwareJob",
    "Lab",
    "Problem",
    "SessionLocal",
    "Submission",
    "Testcase",
    "User",
    "VerdictRecord",
    "get_db",
    "init_db",
    "new_id",
]
