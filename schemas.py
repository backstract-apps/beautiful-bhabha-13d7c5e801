from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class AiTutorChats(BaseModel):
    student_id: Optional[Union[int, float]]=None
    question_text: Optional[str]=None
    answer_text: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadAiTutorChats(BaseModel):
    student_id: Optional[Union[int, float]]=None
    question_text: Optional[str]=None
    answer_text: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class CalendarEvents(BaseModel):
    student_id: Optional[Union[int, float]]=None
    event_title: str
    event_start_dt: Optional[Any]=None
    event_end_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadCalendarEvents(BaseModel):
    student_id: Optional[Union[int, float]]=None
    event_title: str
    event_start_dt: Optional[Any]=None
    event_end_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class HomeworkAssignments(BaseModel):
    subject_id: Optional[Union[int, float]]=None
    assigned_by_student_id: Optional[Union[int, float]]=None
    title: str
    description: Optional[str]=None
    due_date_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None


class ReadHomeworkAssignments(BaseModel):
    subject_id: Optional[Union[int, float]]=None
    assigned_by_student_id: Optional[Union[int, float]]=None
    title: str
    description: Optional[str]=None
    due_date_dt: Optional[Any]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Messages(BaseModel):
    sender_id: Optional[Union[int, float]]=None
    receiver_id: Optional[Union[int, float]]=None
    content: Optional[str]=None
    message_category: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadMessages(BaseModel):
    sender_id: Optional[Union[int, float]]=None
    receiver_id: Optional[Union[int, float]]=None
    content: Optional[str]=None
    message_category: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Quizzes(BaseModel):
    subject_id: Optional[Union[int, float]]=None
    question_text: Optional[str]=None
    answer_text: Optional[str]=None
    quiz_format: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadQuizzes(BaseModel):
    subject_id: Optional[Union[int, float]]=None
    question_text: Optional[str]=None
    answer_text: Optional[str]=None
    quiz_format: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Students(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    phone: Optional[str]=None
    standard: Optional[str]=None
    created_at_dt: Optional[Any]=None


class ReadStudents(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    phone: Optional[str]=None
    standard: Optional[str]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class StudyTasks(BaseModel):
    student_id: Optional[Union[int, float]]=None
    task_title: str
    task_description: Optional[str]=None
    due_date_dt: Optional[Any]=None
    is_completed: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadStudyTasks(BaseModel):
    student_id: Optional[Union[int, float]]=None
    task_title: str
    task_description: Optional[str]=None
    due_date_dt: Optional[Any]=None
    is_completed: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Subjects(BaseModel):
    name: str
    created_at_dt: Optional[Any]=None


class ReadSubjects(BaseModel):
    name: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PostMessages(BaseModel):
    sender_id: Optional[int]=None
    receiver_id: Optional[int]=None
    content: Optional[str]=None
    message_category: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostSubjects(BaseModel):
    name: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostCalendarEvents(BaseModel):
    student_id: Optional[int]=None
    event_title: str = Field(..., max_length=255)
    event_start_dt: Optional[str]=None
    event_end_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutCalendarEventsId(BaseModel):
    id: str = Field(..., max_length=100)
    student_id: Optional[int]=None
    event_title: str = Field(..., max_length=255)
    event_start_dt: Optional[str]=None
    event_end_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostStudyTasks(BaseModel):
    student_id: Optional[Union[int, float]]=None
    task_title: str = Field(..., max_length=255)
    task_description: Optional[str]=None
    due_date_dt: Optional[str]=None
    is_completed: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutStudyTasksId(BaseModel):
    id: str = Field(..., max_length=100)
    student_id: Optional[Union[int, float]]=None
    task_title: str = Field(..., max_length=255)
    task_description: Optional[str]=None
    due_date_dt: Optional[str]=None
    is_completed: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostAiTutorChats(BaseModel):
    student_id: Optional[Union[int, float]]=None
    question_text: Optional[str]=None
    answer_text: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutAiTutorChatsId(BaseModel):
    id: str = Field(..., max_length=100)
    student_id: Optional[Union[int, float]]=None
    question_text: Optional[str]=None
    answer_text: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostQuizzes(BaseModel):
    subject_id: Optional[Union[int, float]]=None
    question_text: Optional[str]=None
    answer_text: Optional[str]=None
    quiz_format: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutQuizzesId(BaseModel):
    id: str = Field(..., max_length=100)
    subject_id: Optional[Union[int, float]]=None
    question_text: Optional[str]=None
    answer_text: Optional[str]=None
    quiz_format: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostHomeworkAssignments(BaseModel):
    subject_id: Optional[Union[int, float]]=None
    assigned_by_student_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    due_date_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutHomeworkAssignmentsId(BaseModel):
    id: str = Field(..., max_length=100)
    subject_id: Optional[Union[int, float]]=None
    assigned_by_student_id: Optional[Union[int, float]]=None
    title: str = Field(..., max_length=255)
    description: Optional[str]=None
    due_date_dt: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostStudents(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str = Field(..., max_length=100)
    phone: Optional[str]=None
    standard: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutStudentsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    name: str = Field(..., max_length=100)
    phone: Optional[str]=None
    standard: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PutMessagesId(BaseModel):
    id: str = Field(..., max_length=100)
    sender_id: Optional[Union[int, float]]=None
    receiver_id: Optional[Union[int, float]]=None
    content: Optional[str]=None
    message_category: Optional[str]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutSubjectsId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=50)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class GetMessagesIdQueryParams(BaseModel):
    """Query parameter validation for get_messages_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetStudentsIdQueryParams(BaseModel):
    """Query parameter validation for get_students_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetStudyTasksIdQueryParams(BaseModel):
    """Query parameter validation for get_study_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetSubjectsIdQueryParams(BaseModel):
    """Query parameter validation for get_subjects_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetCalendarEventsIdQueryParams(BaseModel):
    """Query parameter validation for get_calendar_events_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteStudyTasksIdQueryParams(BaseModel):
    """Query parameter validation for delete_study_tasks_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetAiTutorChatsIdQueryParams(BaseModel):
    """Query parameter validation for get_ai_tutor_chats_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteAiTutorChatsIdQueryParams(BaseModel):
    """Query parameter validation for delete_ai_tutor_chats_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetQuizzesIdQueryParams(BaseModel):
    """Query parameter validation for get_quizzes_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteQuizzesIdQueryParams(BaseModel):
    """Query parameter validation for delete_quizzes_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetHomeworkAssignmentsIdQueryParams(BaseModel):
    """Query parameter validation for get_homework_assignments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteStudentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_students_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteMessagesIdQueryParams(BaseModel):
    """Query parameter validation for delete_messages_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteSubjectsIdQueryParams(BaseModel):
    """Query parameter validation for delete_subjects_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteCalendarEventsIdQueryParams(BaseModel):
    """Query parameter validation for delete_calendar_events_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteHomeworkAssignmentsIdQueryParams(BaseModel):
    """Query parameter validation for delete_homework_assignments_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
