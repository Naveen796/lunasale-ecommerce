# Paste this into your PythonAnywhere WSGI file
# (Web tab -> "WSGI configuration file" link). Replace YOUR_USERNAME.
import sys

project_home = "/home/YOUR_USERNAME/lunasale"
if project_home not in sys.path:
    sys.path.insert(0, project_home)

from app import app as application  # noqa: E402
