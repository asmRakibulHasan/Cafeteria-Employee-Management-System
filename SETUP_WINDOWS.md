# Windows Setup Guide

Follow these steps one by one to run the Cafeteria Employee Management System on Windows.

## 1. Install Python

1. Go to https://www.python.org/downloads/
2. Download the latest Python 3 installer.
3. Run the installer.
4. **Tick the box "Add python.exe to PATH"** at the bottom of the first screen.
5. Click **Install Now**.

## 2. Open Command Prompt

1. Press the **Windows key**.
2. Type `cmd` and press **Enter**.

Use Command Prompt (not PowerShell) for all the steps below.

Check that Python works:

```
python --version
```

You should see something like `Python 3.12.0`.

## 3. Go to the project folder

Copy the project folder to your computer, for example to `C:\Projects\Cafeteria Employee Management System`.

Then go into it:

```
cd "C:\Projects\Cafeteria Employee Management System"
```

## 4. Make a virtual environment

```
python -m venv venv
```

Turn it on:

```
venv\Scripts\activate
```

You will now see `(venv)` at the start of the line. Do this `activate` step every time you open a new Command Prompt.

## 5. Install Django

```
pip install django==4.2
```

## 6. Set up the database

Go into the inner `cafeteria` folder:

```
cd cafeteria
```

Make the tables:

```
python manage.py migrate
```

Add the sample data (manager, departments, shifts and 8 staff):

```
python manage.py shell < sample_data.py
```

## 7. Run the website

```
python manage.py runserver
```

Open your browser and go to http://127.0.0.1:8000/

To stop the server, press **Ctrl + C** in Command Prompt.

## 8. Log in

| Role | Username | Password |
|------|----------|----------|
| Manager | `admin` | `admin123` |
| Staff | `rahim` (or `karim`, `nusrat`, ...) | `staff123` |

## 9. Run the tests

```
python manage.py test staff
```

## Common problems

**`'python' is not recognized`**
Python is not on PATH. Run the installer again, choose **Modify**, and tick **Add Python to environment variables**. Or use `py` instead of `python`.

**`venv\Scripts\activate` gives an error in PowerShell**
Use Command Prompt (`cmd`) instead of PowerShell.

**`The '<' operator is reserved for future use`**
You are in PowerShell. Use Command Prompt, or run this instead:

```
Get-Content sample_data.py | python manage.py shell
```

**`No module named django`**
The virtual environment is not on. Run `venv\Scripts\activate` again from the project folder.

**Port 8000 is already in use**
Run on another port:

```
python manage.py runserver 8080
```

Then open http://127.0.0.1:8080/
