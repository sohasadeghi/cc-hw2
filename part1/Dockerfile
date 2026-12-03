# Corrected layer order for cache: copy requirements first, install, then copy code.
# Changing only app.py must leave the pip install layer CACHED.

FROM python:3.12
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py /app/app.py
CMD ["python", "app.py"]
