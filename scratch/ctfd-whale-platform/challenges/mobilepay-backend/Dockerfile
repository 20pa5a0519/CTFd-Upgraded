FROM python:3.9-slim
WORKDIR /app
COPY . /app
RUN pip install flask pyjwt && \
    echo "flag{1ns3cure_d4ta_st0rage_m0bile}" > /tmp/debug_storage.txt
EXPOSE 80
CMD ["python", "app.py"]
