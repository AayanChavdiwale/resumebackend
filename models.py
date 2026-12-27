from sqlalchemy import Column, Integer, String, Text
from database import Base

class User(Base):
    __tablename__="users"
    username=Column(String(100),primary_key=True)
    password=Column(String(500))
    role=Column(String(10))


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True)
    name = Column(String(100))
    skills = Column(Text)
    content = Column(Text)
    username=Column(String(100))

class Job(Base):
    __tablename__="jobs"

    id = Column(Integer, primary_key=True)
    title = Column(String(100))
    description = Column(Text)
    skills = Column(Text)