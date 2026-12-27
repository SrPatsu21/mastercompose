FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir irpf-local
COPY entrypoint.py /entrypoint.py
EXPOSE 8765
CMD ["python", "/entrypoint.py"]
