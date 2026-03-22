import sys
import os

# Add your project directory to the sys.path
path = '/home/YOUR_USERNAME/DataEntryApp'
if path not in sys.path:
    sys.path.append(path)

# Set the working directory to your project directory
os.chdir(path)

# Import your Flask app
from app import app as application
