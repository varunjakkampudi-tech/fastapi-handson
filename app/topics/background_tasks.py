"""In-process background tasks; this lesson does not send email."""

from time import sleep, strftime
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Query
from pydantic import EmailStr

router = APIRouter(prefix="/background", tags=["background-tasks"])


def simulate_welcome_job() -> None:
    # A blocking task runs in a thread pool after the response body is sent.
    sleep(1)
    print("[background] simulated welcome job completed")


def write_audit_log(action: str) -> None:
    print(f"[background] audit log: {action} at {strftime('%X')}")


@router.post("/signup")
async def signup(
    email: Annotated[EmailStr, Query(description="Example address only. Use synthetic data.")],
    background_tasks: BackgroundTasks,
):
    """Simulate accepting a signup and doing two jobs after the response."""
    background_tasks.add_task(simulate_welcome_job)
    background_tasks.add_task(write_audit_log, "signup requested")
    return {"message": "Signup received for the lab. No email is sent."}
