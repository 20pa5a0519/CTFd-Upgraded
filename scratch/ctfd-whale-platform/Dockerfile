FROM ctfd/ctfd:3.5.3

USER root

# Freeze all current package versions, then install only new packages
# This prevents any existing package from being upgraded/downgraded
RUN pip freeze > /tmp/constraints.txt && \
    pip install "docker>=5.0.0" "Flask-APScheduler>=1.12.0" "flask-redis>=0.4.0" \
    -c /tmp/constraints.txt

# Copy the plugin
COPY whale-plugin/ /opt/CTFd/CTFd/plugins/ctfd-whale/

USER 1001
