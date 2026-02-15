FROM python:3.9-slim

WORKDIR /app
COPY . /app

RUN pip install flask && \
    mkdir -p /app/uploads && \
    echo "flag{git_exposed_info_disclosure_2024}" > /app/.git_flag && \
    mkdir -p /app/.git && \
    echo "flag{git_exposed_info_disclosure_2024}" > /app/.git/config

EXPOSE 80
CMD ["python", "app.py"]
