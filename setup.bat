@echo off

echo Creating virtual environment...
python -m venv venv

echo Activating virtual environment...
call venv\Scripts\activate

echo Upgrading pip...
python -m pip install --upgrade pip

echo Installing requirements...
python -m pip install -r requirements.txt

echo Creating folders...
mkdir logs
mkdir media
mkdir static

echo Running migrations...
python manage.py makemigrations
python manage.py migrate

echo Seeding database...
python manage.py seed_data

echo Creating superuser...
python manage.py createsuperuser

echo Starting server...
python manage.py runserver