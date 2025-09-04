# pull-agent/Dockerfile
FROM alpine:3.20
RUN apk add --no-cache python3 py3-pip git bash
WORKDIR /app
COPY entrypoint.py /app/entrypoint.py
COPY projects.json   /app/projects.json  
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
ENTRYPOINT ["python3", "/app/entrypoint.py"]
