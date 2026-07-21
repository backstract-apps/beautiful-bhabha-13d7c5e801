from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if isinstance(date_string, datetime):
        return date_string
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def get_homework_assignments(
    request: Request,
    db: Session,
):

    query = db.query(models.HomeworkAssignments)

    homework_assignments_all = query.all()
    homework_assignments_all = (
        [new_data.to_dict() for new_data in homework_assignments_all]
        if homework_assignments_all
        else homework_assignments_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"homework_assignments_all": homework_assignments_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """8A5eu-iPKuTQIu6vXbpbMEU3_smK6PdZ09dN2vrD6u8=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res


async def get_messages(
    request: Request,
    db: Session,
):

    query = db.query(models.Messages)

    messages_all = query.all()
    messages_all = (
        [new_data.to_dict() for new_data in messages_all]
        if messages_all
        else messages_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_all": messages_all},
    }
    return res


async def get_messages_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Messages)
    query = query.filter(and_(models.Messages.id == id))

    messages_one = query.first()

    messages_one = (
        (
            messages_one.to_dict()
            if hasattr(messages_one, "to_dict")
            else vars(messages_one)
        )
        if messages_one
        else messages_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_one": messages_one},
    }
    return res


async def post_messages(
    request: Request,
    db: Session,
    raw_data: schemas.PostMessages,
):
    sender_id: Union[int, float] = raw_data.sender_id
    receiver_id: Union[int, float] = raw_data.receiver_id
    content: str = raw_data.content
    message_category: str = raw_data.message_category
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "content": content,
        "sender_id": sender_id,
        "receiver_id": receiver_id,
        "created_at_dt": created_at_dt,
        "message_category": message_category,
    }
    new_messages = models.Messages(**record_to_be_added)
    db.add(new_messages)
    db.commit()
    db.refresh(new_messages)
    messages_inserted_record = new_messages.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_inserted_record": messages_inserted_record},
    }
    return res


async def get_students(
    request: Request,
    db: Session,
):

    query = db.query(models.Students)

    students_all = query.all()
    students_all = (
        [new_data.to_dict() for new_data in students_all]
        if students_all
        else students_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"students_all": students_all},
    }
    return res


async def get_students_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Students)
    query = query.filter(and_(models.Students.id == id))

    students_one = query.first()

    students_one = (
        (
            students_one.to_dict()
            if hasattr(students_one, "to_dict")
            else vars(students_one)
        )
        if students_one
        else students_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"students_one": students_one},
    }
    return res


async def get_study_tasks(
    request: Request,
    db: Session,
):

    query = db.query(models.StudyTasks)

    study_tasks_all = query.all()
    study_tasks_all = (
        [new_data.to_dict() for new_data in study_tasks_all]
        if study_tasks_all
        else study_tasks_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_tasks_all": study_tasks_all},
    }
    return res


async def get_study_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StudyTasks)
    query = query.filter(and_(models.StudyTasks.id == id))

    study_tasks_one = query.first()

    study_tasks_one = (
        (
            study_tasks_one.to_dict()
            if hasattr(study_tasks_one, "to_dict")
            else vars(study_tasks_one)
        )
        if study_tasks_one
        else study_tasks_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_tasks_one": study_tasks_one},
    }
    return res


async def get_subjects(
    request: Request,
    db: Session,
):

    query = db.query(models.Subjects)

    subjects_all = query.all()
    subjects_all = (
        [new_data.to_dict() for new_data in subjects_all]
        if subjects_all
        else subjects_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_all": subjects_all},
    }
    return res


async def get_subjects_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Subjects)
    query = query.filter(and_(models.Subjects.id == id))

    subjects_one = query.first()

    subjects_one = (
        (
            subjects_one.to_dict()
            if hasattr(subjects_one, "to_dict")
            else vars(subjects_one)
        )
        if subjects_one
        else subjects_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_one": subjects_one},
    }
    return res


async def post_subjects(
    request: Request,
    db: Session,
    raw_data: schemas.PostSubjects,
):
    name: str = raw_data.name
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {"name": name, "created_at_dt": created_at_dt}
    new_subjects = models.Subjects(**record_to_be_added)
    db.add(new_subjects)
    db.commit()
    db.refresh(new_subjects)
    subjects_inserted_record = new_subjects.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_inserted_record": subjects_inserted_record},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def get_calendar_events(
    request: Request,
    db: Session,
):

    query = db.query(models.CalendarEvents)

    calendar_events_all = query.all()
    calendar_events_all = (
        [new_data.to_dict() for new_data in calendar_events_all]
        if calendar_events_all
        else calendar_events_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_all": calendar_events_all},
    }
    return res


async def get_calendar_events_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CalendarEvents)
    query = query.filter(and_(models.CalendarEvents.id == id))

    calendar_events_one = query.first()

    calendar_events_one = (
        (
            calendar_events_one.to_dict()
            if hasattr(calendar_events_one, "to_dict")
            else vars(calendar_events_one)
        )
        if calendar_events_one
        else calendar_events_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_one": calendar_events_one},
    }
    return res


async def post_calendar_events(
    request: Request,
    db: Session,
    raw_data: schemas.PostCalendarEvents,
):
    student_id: Union[int, float] = raw_data.student_id
    event_title: str = raw_data.event_title
    event_start_dt: str = convert_to_datetime(raw_data.event_start_dt)
    event_end_dt: str = convert_to_datetime(raw_data.event_end_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "student_id": student_id,
        "event_title": event_title,
        "event_end_dt": event_end_dt,
        "created_at_dt": created_at_dt,
        "event_start_dt": event_start_dt,
    }
    new_calendar_events = models.CalendarEvents(**record_to_be_added)
    db.add(new_calendar_events)
    db.commit()
    db.refresh(new_calendar_events)
    calendar_events_inserted_record = new_calendar_events.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_inserted_record": calendar_events_inserted_record},
    }
    return res


async def put_calendar_events_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutCalendarEventsId,
):
    id: str = raw_data.id
    student_id: Union[int, float] = raw_data.student_id
    event_title: str = raw_data.event_title
    event_start_dt: str = convert_to_datetime(raw_data.event_start_dt)
    event_end_dt: str = convert_to_datetime(raw_data.event_end_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.CalendarEvents)
    query = query.filter(and_(models.CalendarEvents.id == id))
    calendar_events_edited_record = query.first()

    if calendar_events_edited_record:
        for key, value in {
            "id": id,
            "student_id": student_id,
            "event_title": event_title,
            "event_end_dt": event_end_dt,
            "created_at_dt": created_at_dt,
            "event_start_dt": event_start_dt,
        }.items():
            setattr(calendar_events_edited_record, key, value)

        db.commit()

        db.refresh(calendar_events_edited_record)

        calendar_events_edited_record = (
            calendar_events_edited_record.to_dict()
            if hasattr(calendar_events_edited_record, "to_dict")
            else vars(calendar_events_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_edited_record": calendar_events_edited_record},
    }
    return res


async def post_study_tasks(
    request: Request,
    db: Session,
    raw_data: schemas.PostStudyTasks,
):
    student_id: Union[int, float] = raw_data.student_id
    task_title: str = raw_data.task_title
    task_description: str = raw_data.task_description
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    is_completed: Union[int, float] = raw_data.is_completed
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "student_id": student_id,
        "task_title": task_title,
        "due_date_dt": due_date_dt,
        "is_completed": is_completed,
        "created_at_dt": created_at_dt,
        "task_description": task_description,
    }
    new_study_tasks = models.StudyTasks(**record_to_be_added)
    db.add(new_study_tasks)
    db.commit()
    db.refresh(new_study_tasks)
    study_tasks_inserted_record = new_study_tasks.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_tasks_inserted_record": study_tasks_inserted_record},
    }
    return res


async def put_study_tasks_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutStudyTasksId,
):
    id: str = raw_data.id
    student_id: Union[int, float] = raw_data.student_id
    task_title: str = raw_data.task_title
    task_description: str = raw_data.task_description
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    is_completed: Union[int, float] = raw_data.is_completed
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.StudyTasks)
    query = query.filter(and_(models.StudyTasks.id == id))
    study_tasks_edited_record = query.first()

    if study_tasks_edited_record:
        for key, value in {
            "id": id,
            "student_id": student_id,
            "task_title": task_title,
            "due_date_dt": due_date_dt,
            "is_completed": is_completed,
            "created_at_dt": created_at_dt,
            "task_description": task_description,
        }.items():
            setattr(study_tasks_edited_record, key, value)

        db.commit()

        db.refresh(study_tasks_edited_record)

        study_tasks_edited_record = (
            study_tasks_edited_record.to_dict()
            if hasattr(study_tasks_edited_record, "to_dict")
            else vars(study_tasks_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_tasks_edited_record": study_tasks_edited_record},
    }
    return res


async def delete_study_tasks_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.StudyTasks)
    query = query.filter(and_(models.StudyTasks.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        study_tasks_deleted = record_to_delete.to_dict()
    else:
        study_tasks_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"study_tasks_deleted": study_tasks_deleted},
    }
    return res


async def get_ai_tutor_chats(
    request: Request,
    db: Session,
):

    query = db.query(models.AiTutorChats)

    ai_tutor_chats_all = query.all()
    ai_tutor_chats_all = (
        [new_data.to_dict() for new_data in ai_tutor_chats_all]
        if ai_tutor_chats_all
        else ai_tutor_chats_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ai_tutor_chats_all": ai_tutor_chats_all},
    }
    return res


async def get_ai_tutor_chats_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AiTutorChats)
    query = query.filter(and_(models.AiTutorChats.id == id))

    ai_tutor_chats_one = query.first()

    ai_tutor_chats_one = (
        (
            ai_tutor_chats_one.to_dict()
            if hasattr(ai_tutor_chats_one, "to_dict")
            else vars(ai_tutor_chats_one)
        )
        if ai_tutor_chats_one
        else ai_tutor_chats_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ai_tutor_chats_one": ai_tutor_chats_one},
    }
    return res


async def post_ai_tutor_chats(
    request: Request,
    db: Session,
    raw_data: schemas.PostAiTutorChats,
):
    student_id: Union[int, float] = raw_data.student_id
    question_text: str = raw_data.question_text
    answer_text: str = raw_data.answer_text
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "student_id": student_id,
        "answer_text": answer_text,
        "created_at_dt": created_at_dt,
        "question_text": question_text,
    }
    new_ai_tutor_chats = models.AiTutorChats(**record_to_be_added)
    db.add(new_ai_tutor_chats)
    db.commit()
    db.refresh(new_ai_tutor_chats)
    ai_tutor_chats_inserted_record = new_ai_tutor_chats.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ai_tutor_chats_inserted_record": ai_tutor_chats_inserted_record},
    }
    return res


async def put_ai_tutor_chats_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutAiTutorChatsId,
):
    id: str = raw_data.id
    student_id: Union[int, float] = raw_data.student_id
    question_text: str = raw_data.question_text
    answer_text: str = raw_data.answer_text
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.AiTutorChats)
    query = query.filter(and_(models.AiTutorChats.id == id))
    ai_tutor_chats_edited_record = query.first()

    if ai_tutor_chats_edited_record:
        for key, value in {
            "id": id,
            "student_id": student_id,
            "answer_text": answer_text,
            "created_at_dt": created_at_dt,
            "question_text": question_text,
        }.items():
            setattr(ai_tutor_chats_edited_record, key, value)

        db.commit()

        db.refresh(ai_tutor_chats_edited_record)

        ai_tutor_chats_edited_record = (
            ai_tutor_chats_edited_record.to_dict()
            if hasattr(ai_tutor_chats_edited_record, "to_dict")
            else vars(ai_tutor_chats_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ai_tutor_chats_edited_record": ai_tutor_chats_edited_record},
    }
    return res


async def delete_ai_tutor_chats_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.AiTutorChats)
    query = query.filter(and_(models.AiTutorChats.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        ai_tutor_chats_deleted = record_to_delete.to_dict()
    else:
        ai_tutor_chats_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"ai_tutor_chats_deleted": ai_tutor_chats_deleted},
    }
    return res


async def get_quizzes(
    request: Request,
    db: Session,
):

    query = db.query(models.Quizzes)

    quizzes_all = query.all()
    quizzes_all = (
        [new_data.to_dict() for new_data in quizzes_all] if quizzes_all else quizzes_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"quizzes_all": quizzes_all},
    }
    return res


async def get_quizzes_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Quizzes)
    query = query.filter(and_(models.Quizzes.id == id))

    quizzes_one = query.first()

    quizzes_one = (
        (
            quizzes_one.to_dict()
            if hasattr(quizzes_one, "to_dict")
            else vars(quizzes_one)
        )
        if quizzes_one
        else quizzes_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"quizzes_one": quizzes_one},
    }
    return res


async def post_quizzes(
    request: Request,
    db: Session,
    raw_data: schemas.PostQuizzes,
):
    subject_id: Union[int, float] = raw_data.subject_id
    question_text: str = raw_data.question_text
    answer_text: str = raw_data.answer_text
    quiz_format: str = raw_data.quiz_format
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "subject_id": subject_id,
        "answer_text": answer_text,
        "quiz_format": quiz_format,
        "created_at_dt": created_at_dt,
        "question_text": question_text,
    }
    new_quizzes = models.Quizzes(**record_to_be_added)
    db.add(new_quizzes)
    db.commit()
    db.refresh(new_quizzes)
    quizzes_inserted_record = new_quizzes.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"quizzes_inserted_record": quizzes_inserted_record},
    }
    return res


async def put_quizzes_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutQuizzesId,
):
    id: str = raw_data.id
    subject_id: Union[int, float] = raw_data.subject_id
    question_text: str = raw_data.question_text
    answer_text: str = raw_data.answer_text
    quiz_format: str = raw_data.quiz_format
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Quizzes)
    query = query.filter(and_(models.Quizzes.id == id))
    quizzes_edited_record = query.first()

    if quizzes_edited_record:
        for key, value in {
            "id": id,
            "subject_id": subject_id,
            "answer_text": answer_text,
            "quiz_format": quiz_format,
            "created_at_dt": created_at_dt,
            "question_text": question_text,
        }.items():
            setattr(quizzes_edited_record, key, value)

        db.commit()

        db.refresh(quizzes_edited_record)

        quizzes_edited_record = (
            quizzes_edited_record.to_dict()
            if hasattr(quizzes_edited_record, "to_dict")
            else vars(quizzes_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"quizzes_edited_record": quizzes_edited_record},
    }
    return res


async def delete_quizzes_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Quizzes)
    query = query.filter(and_(models.Quizzes.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        quizzes_deleted = record_to_delete.to_dict()
    else:
        quizzes_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"quizzes_deleted": quizzes_deleted},
    }
    return res


async def get_homework_assignments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.HomeworkAssignments)
    query = query.filter(and_(models.HomeworkAssignments.id == id))

    homework_assignments_one = query.first()

    homework_assignments_one = (
        (
            homework_assignments_one.to_dict()
            if hasattr(homework_assignments_one, "to_dict")
            else vars(homework_assignments_one)
        )
        if homework_assignments_one
        else homework_assignments_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"homework_assignments_one": homework_assignments_one},
    }
    return res


async def post_homework_assignments(
    request: Request,
    db: Session,
    raw_data: schemas.PostHomeworkAssignments,
):
    subject_id: Union[int, float] = raw_data.subject_id
    assigned_by_student_id: Union[int, float] = raw_data.assigned_by_student_id
    title: str = raw_data.title
    description: str = raw_data.description
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "title": title,
        "subject_id": subject_id,
        "description": description,
        "due_date_dt": due_date_dt,
        "created_at_dt": created_at_dt,
        "assigned_by_student_id": assigned_by_student_id,
    }
    new_homework_assignments = models.HomeworkAssignments(**record_to_be_added)
    db.add(new_homework_assignments)
    db.commit()
    db.refresh(new_homework_assignments)
    homework_assignments_inserted_record = new_homework_assignments.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "homework_assignments_inserted_record": homework_assignments_inserted_record
        },
    }
    return res


async def put_homework_assignments_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutHomeworkAssignmentsId,
):
    id: str = raw_data.id
    subject_id: Union[int, float] = raw_data.subject_id
    assigned_by_student_id: Union[int, float] = raw_data.assigned_by_student_id
    title: str = raw_data.title
    description: str = raw_data.description
    due_date_dt: str = convert_to_datetime(raw_data.due_date_dt)
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.HomeworkAssignments)
    query = query.filter(and_(models.HomeworkAssignments.id == id))
    homework_assignments_edited_record = query.first()

    if homework_assignments_edited_record:
        for key, value in {
            "id": id,
            "title": title,
            "subject_id": subject_id,
            "description": description,
            "due_date_dt": due_date_dt,
            "created_at_dt": created_at_dt,
            "assigned_by_student_id": assigned_by_student_id,
        }.items():
            setattr(homework_assignments_edited_record, key, value)

        db.commit()

        db.refresh(homework_assignments_edited_record)

        homework_assignments_edited_record = (
            homework_assignments_edited_record.to_dict()
            if hasattr(homework_assignments_edited_record, "to_dict")
            else vars(homework_assignments_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "homework_assignments_edited_record": homework_assignments_edited_record
        },
    }
    return res


async def post_students(
    request: Request,
    db: Session,
    raw_data: schemas.PostStudents,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    phone: str = raw_data.phone
    standard: str = raw_data.standard
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "phone": phone,
        "user_id": user_id,
        "standard": standard,
        "created_at_dt": created_at_dt,
    }
    new_students = models.Students(**record_to_be_added)
    db.add(new_students)
    db.commit()
    db.refresh(new_students)
    students_inserted_record = new_students.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"students_inserted_record": students_inserted_record},
    }
    return res


async def put_students_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutStudentsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    phone: str = raw_data.phone
    standard: str = raw_data.standard
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Students)
    query = query.filter(and_(models.Students.id == id))
    students_edited_record = query.first()

    if students_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "phone": phone,
            "user_id": user_id,
            "standard": standard,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(students_edited_record, key, value)

        db.commit()

        db.refresh(students_edited_record)

        students_edited_record = (
            students_edited_record.to_dict()
            if hasattr(students_edited_record, "to_dict")
            else vars(students_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"students_edited_record": students_edited_record},
    }
    return res


async def delete_students_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Students)
    query = query.filter(and_(models.Students.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        students_deleted = record_to_delete.to_dict()
    else:
        students_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"students_deleted": students_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """8A5eu-iPKuTQIu6vXbpbMEU3_smK6PdZ09dN2vrD6u8="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzYXVteWFAbWF5c29uLmRldiIsICJ1c2VyX2lkIjogIjMxYTNhMjQ4M2NlMDRlNmM5MTA4ZTQxZGI3MjAxZWQ2IiwgIm9yZ19pZCI6ICJOQSIsICJzdGF0ZSI6ICJzaWdudXAiLCAicm9sZV9uYW1lIjogIk5BIiwgInJvbGVfaWQiOiAiTkEiLCAicGxhbl9pZCI6ICIxMTIiLCAiYWNjb3VudF92ZXJpZmllZCI6ICIxIiwgImFjY291bnRfc3RhdHVzIjogIjAiLCAidXNlcl9uYW1lIjogIjMxYTNhMjQ4M2NlMDRlNmM5MTA4ZTQxZGI3MjAxZWQ2IiwgInNpZ251cF9xdWVzdGlvbiI6IDMsICJ0b2tlbl9saW1pdCI6IG51bGwsICJ0b2tlbl90eXBlIjogImFjY2VzcyIsICJleHAiOiAxNzg1MjMwMDQwLCAiZXhwaXJ5X3RpbWUiOiAxNzg1MjMwMDQwfTw-YH_l65CjucgV2hdnzj_hma4rpaHe0kqkCj7CxtH6XgMUBbXxxQHiYvtOoVWcYloYHy7JyPEim6AyUsjYGg4",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_130ad0d7ba5f467cbeafd4e626fff2db",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """8A5eu-iPKuTQIu6vXbpbMEU3_smK6PdZ09dN2vrD6u8="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def put_messages_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutMessagesId,
):
    id: str = raw_data.id
    sender_id: Union[int, float] = raw_data.sender_id
    receiver_id: Union[int, float] = raw_data.receiver_id
    content: str = raw_data.content
    message_category: str = raw_data.message_category
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Messages)
    query = query.filter(and_(models.Messages.id == id))
    messages_edited_record = query.first()

    if messages_edited_record:
        for key, value in {
            "id": id,
            "content": content,
            "sender_id": sender_id,
            "receiver_id": receiver_id,
            "created_at_dt": created_at_dt,
            "message_category": message_category,
        }.items():
            setattr(messages_edited_record, key, value)

        db.commit()

        db.refresh(messages_edited_record)

        messages_edited_record = (
            messages_edited_record.to_dict()
            if hasattr(messages_edited_record, "to_dict")
            else vars(messages_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_edited_record": messages_edited_record},
    }
    return res


async def delete_messages_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Messages)
    query = query.filter(and_(models.Messages.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        messages_deleted = record_to_delete.to_dict()
    else:
        messages_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"messages_deleted": messages_deleted},
    }
    return res


async def put_subjects_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutSubjectsId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Subjects)
    query = query.filter(and_(models.Subjects.id == id))
    subjects_edited_record = query.first()

    if subjects_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(subjects_edited_record, key, value)

        db.commit()

        db.refresh(subjects_edited_record)

        subjects_edited_record = (
            subjects_edited_record.to_dict()
            if hasattr(subjects_edited_record, "to_dict")
            else vars(subjects_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_edited_record": subjects_edited_record},
    }
    return res


async def delete_subjects_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Subjects)
    query = query.filter(and_(models.Subjects.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        subjects_deleted = record_to_delete.to_dict()
    else:
        subjects_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"subjects_deleted": subjects_deleted},
    }
    return res


async def delete_calendar_events_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.CalendarEvents)
    query = query.filter(and_(models.CalendarEvents.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        calendar_events_deleted = record_to_delete.to_dict()
    else:
        calendar_events_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"calendar_events_deleted": calendar_events_deleted},
    }
    return res


async def delete_homework_assignments_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.HomeworkAssignments)
    query = query.filter(and_(models.HomeworkAssignments.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        homework_assignments_deleted = record_to_delete.to_dict()
    else:
        homework_assignments_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"homework_assignments_deleted": homework_assignments_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res
