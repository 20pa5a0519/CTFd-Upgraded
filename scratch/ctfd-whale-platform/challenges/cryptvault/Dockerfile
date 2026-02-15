FROM python:3.9-slim
WORKDIR /app
COPY . /app
RUN pip install flask lxml && \
    echo "flag{p4th_tr4versal_f1le_r3ad}" > /etc/flag.txt && \
    mkdir -p /app/uploads /app/.git && \
    echo "flag{g1t_exp0sed_s0urce_c0de}" > /app/.git/HEAD
EXPOSE 80
CMD ["python", "app.py"]
