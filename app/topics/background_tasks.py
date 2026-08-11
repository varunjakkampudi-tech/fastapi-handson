"""Topic: Background Tasks — run work after the response has been sent."""
import time
from fastapi import APIRouter, BackgroundTasks

router = APIRouter(prefix="/background", tags=["background-tasks"])


def send_welcome_email(email: str):
    # Simulates slow work (e.g. an email API call) that shouldn't delay the response
    time.sleep(1)
    print(f"[background] welcome email sent to {email}")


def write_audit_log(action: str):
    print(f"[background] audit log: {action} at {time.strftime('%X')}")


@router.post("/signup")
async def signup(email: str, background_tasks: BackgroundTasks):
    # Both tasks below run AFTER this function returns the response to the client —
    # the client sees a fast response even though the email "takes 1 second".
    background_tasks.add_task(send_welcome_email, email)
    background_tasks.add_task(write_audit_log, f"signup:{email}")
    return {"message": "Signup received — confirmation email is on its way"}
