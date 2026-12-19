FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir websockets==16.0
COPY index.html ./
COPY assets/ assets/
COPY audio/ audio/
COPY private1v1/server.py private1v1/client.js private1v1/
ENV HOSTED=1 BIND=0.0.0.0 PYTHONUNBUFFERED=1
USER 65534
CMD ["python","private1v1/server.py"]
