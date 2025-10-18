import os

class Config:
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://your_username:your_password@your_host/your_database'
    SECRET_KEY = os.urandom(24)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
