FROM python:3.9-slim
WORKDIR /app
COPY . /app
RUN pip install flask && \
    echo "flag{lf1_l0cal_f1le_1nclus10n}" > /etc/flag.txt && \
    mkdir -p /app/uploads && \
    echo "flag{d1rect0ry_l1st1ng_exp0sed}" > /app/uploads/secret_backup.sql
EXPOSE 80
CMD ["python", "app.py"]
