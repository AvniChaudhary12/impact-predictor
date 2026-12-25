FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt pytest
COPY . .
CMD ["sh", "-c", "python -m pytest -q tests && python rank.py old_code new_code"]
